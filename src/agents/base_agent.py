"""
Base Agent class for all LLM-powered trading agents.

This module provides the foundation for all trading agents with a 5-stage decision pipeline:
1. Info Gathering
2. Analysis  
3. Strategy Formation
4. Risk Assessment
5. Execution
"""

import asyncio
import uuid
from abc import ABC, abstractmethod
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from loguru import logger
from pydantic import BaseModel


class AgentState(Enum):
    """Agent operational states."""
    INACTIVE = "inactive"
    ACTIVE = "active"
    PAUSED = "paused"
    ERROR = "error"


class DecisionStage(Enum):
    """5-stage decision pipeline stages."""
    INFO_GATHERING = "info_gathering"
    ANALYSIS = "analysis"
    STRATEGY = "strategy"
    RISK_ASSESSMENT = "risk_assessment"
    EXECUTION = "execution"


class AgentDecision(BaseModel):
    """Represents an agent's decision output."""
    agent_id: str
    timestamp: datetime
    stage: DecisionStage
    decision_data: Dict[str, Any]
    confidence: float
    reasoning: str


class BaseAgent(ABC):
    """
    Base class for all LLM-powered trading agents.
    
    Implements the 5-stage decision pipeline and provides common functionality
    for agent lifecycle management, logging, and communication.
    """
    
    def __init__(
        self, 
        agent_id: Optional[str] = None, 
        name: Optional[str] = None,
        llm_client: Optional[Any] = None,
        portfolio_id: Optional[str] = None
    ):
        """
        Initialize the base agent.
        
        Args:
            agent_id: Unique agent identifier
            name: Human-readable agent name
            llm_client: Optional LLM client for reasoning (uses mock if not provided)
            portfolio_id: Portfolio ID this agent is associated with
        """
        self.agent_id = agent_id or str(uuid.uuid4())
        self.name = name or f"{self.__class__.__name__}_{self.agent_id[:8]}"
        self.state = AgentState.INACTIVE
        self.created_at = datetime.now()
        self.last_decision = None
        self.decision_history: List[AgentDecision] = []
        self.portfolio_id = portfolio_id  # Store portfolio ID
        
        # LLM client for reasoning (optional, uses mock by default)
        self.llm_client = llm_client
        
        logger.info(f"Agent {self.name} initialized with ID: {self.agent_id}")
    
    async def start(self) -> None:
        """Start the agent and set state to active."""
        self.state = AgentState.ACTIVE
        logger.info(f"Agent {self.name} started")
        await self._on_start()
    
    async def stop(self) -> None:
        """Stop the agent and set state to inactive."""
        self.state = AgentState.INACTIVE
        logger.info(f"Agent {self.name} stopped")
        await self._on_stop()
    
    async def pause(self) -> None:
        """Pause the agent operations."""
        self.state = AgentState.PAUSED
        logger.info(f"Agent {self.name} paused")
    
    async def resume(self) -> None:
        """Resume paused agent operations."""
        if self.state == AgentState.PAUSED:
            self.state = AgentState.ACTIVE
            logger.info(f"Agent {self.name} resumed")
    
    async def process_decision_pipeline(self, context: Dict[str, Any]) -> AgentDecision:
        """
        Execute the 5-stage decision pipeline.
        
        Args:
            context: Market and agent context data
            
        Returns:
            Final decision from the pipeline
        """
        try:
            # Stage 1: Info Gathering
            info_data = await self._gather_information(context)
            
            # Stage 2: Analysis
            analysis_data = await self._analyze_information(info_data, context)
            
            # Stage 3: Strategy Formation
            strategy_data = await self._form_strategy(analysis_data, context)
            
            # Stage 4: Risk Assessment  
            risk_data = await self._assess_risk(strategy_data, context)
            
            # Stage 5: Execution Decision - pass strategy data in context
            execution_context = context.copy()
            execution_context["info"] = info_data
            execution_context["analysis"] = analysis_data
            execution_context["strategy"] = strategy_data
            execution_decision = await self._make_execution_decision(risk_data, execution_context)
            
            # Store decision
            self.last_decision = execution_decision
            self.decision_history.append(execution_decision)
            
            return execution_decision
            
        except Exception as e:
            logger.error(f"Error in decision pipeline for {self.name}: {e}")
            self.state = AgentState.ERROR
            raise
    
    @abstractmethod
    async def _gather_information(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Stage 1: Gather relevant market and agent information."""
        pass
    
    @abstractmethod
    async def _analyze_information(self, info_data: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """Stage 2: Analyze gathered information."""
        pass
    
    @abstractmethod
    async def _form_strategy(self, analysis_data: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """Stage 3: Form trading or action strategy."""
        pass
    
    @abstractmethod
    async def _assess_risk(self, strategy_data: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """Stage 4: Assess risks of proposed strategy."""
        pass
    
    @abstractmethod
    async def _make_execution_decision(self, risk_data: Dict[str, Any], context: Dict[str, Any]) -> AgentDecision:
        """Stage 5: Make final execution decision."""
        pass
    
    async def _on_start(self) -> None:
        """Hook called when agent starts. Override for custom initialization."""
        pass
    
    async def _on_stop(self) -> None:
        """Hook called when agent stops. Override for custom cleanup."""
        pass
    
    async def _llm_reasoning(self, prompt: str, context: Dict[str, Any]) -> str:
        """
        LLM reasoning for decision making.
        
        Uses the configured LLM client if available, otherwise returns mock response.
        
        Args:
            prompt: The reasoning prompt
            context: Additional context for the LLM
            
        Returns:
            LLM response/reasoning
        """
        logger.info(f"🤖 [{self.name}] LLM Reasoning Request:")
        logger.info(f"   Prompt: {prompt[:200]}{'...' if len(prompt) > 200 else ''}")
        
        if self.llm_client:
            try:
                # Use actual LLM client
                system_prompt = f"You are {self.name}, a specialized trading agent. Provide concise, actionable insights."
                response = await self.llm_client.generate(
                    prompt=prompt,
                    system_prompt=system_prompt,
                    temperature=0.7,
                    max_tokens=1000,
                )
                
                # Log the LLM's reasoning for explainability
                logger.info(f"💡 [{self.name}] LLM Response:")
                logger.info(f"   {response[:300]}{'...' if len(response) > 300 else ''}")
                
                return response
            except Exception as e:
                logger.error(f"❌ [{self.name}] LLM reasoning error: {e}")
                # Fallback to mock response on error
                fallback = f"Mock response (LLM error): {prompt[:50]}..."
                logger.warning(f"   Using fallback: {fallback}")
                return fallback
        else:
            # Mock response when no LLM client configured
            mock_response = f"Mock LLM response for: {prompt[:50]}..."
            logger.warning(f"⚠️ [{self.name}] No LLM client - using mock: {mock_response}")
            return mock_response
    
    def get_status(self) -> Dict[str, Any]:
        """Get current agent status information."""
        return {
            "agent_id": self.agent_id,
            "name": self.name,
            "state": self.state.value,
            "created_at": self.created_at,
            "decisions_made": len(self.decision_history),
            "last_decision_time": self.last_decision.timestamp if self.last_decision else None,
        }
    
    def __repr__(self) -> str:
        """String representation of the agent."""
        return f"{self.__class__.__name__}(id={self.agent_id[:8]}, name={self.name}, state={self.state.value})"
