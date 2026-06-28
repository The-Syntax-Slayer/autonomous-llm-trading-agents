"""
Agent Manager module for managing the lifecycle of trading agents.

This module handles agent creation, lifecycle management, state tracking,
and coordination between different types of agents.
"""

import asyncio
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional, Type

from loguru import logger

from .agents import BaseAgent, TraderAgent, ResearchAnalyst, RiskManager, MarketMonitor, CoordinatorAgent


class AgentManager:
    """
    Central manager for all trading agents.
    
    Handles agent lifecycle, coordination, and state management.
    """
    
    def __init__(self):
        """Initialize the agent manager."""
        self.agents: Dict[str, BaseAgent] = {}
        self.agent_types: Dict[str, Type[BaseAgent]] = {
            "trader": TraderAgent,
            "research_analyst": ResearchAnalyst,
            "risk_manager": RiskManager,
            "market_monitor": MarketMonitor,
            "coordinator": CoordinatorAgent,
        }
        self.running = False
        self.coordination_interval = 30  # seconds
        
        logger.info("Agent Manager initialized")
    
    async def start(self) -> None:
        """Start the agent manager."""
        self.running = True
        logger.info("Agent Manager started")
        
        # Start coordination loop
        asyncio.create_task(self._coordination_loop())
    
    async def stop(self) -> None:
        """Stop the agent manager and all agents."""
        self.running = False
        
        # Stop all agents
        for agent in self.agents.values():
            await agent.stop()
        
        logger.info("Agent Manager stopped")
    
    async def create_agent(
        self, 
        agent_type: str, 
        agent_id: Optional[str] = None,
        name: Optional[str] = None,
        config: Optional[Dict[str, Any]] = None,
        portfolio_id: Optional[str] = None,
        llm_client: Optional[Any] = None
    ) -> str:
        """
        Create a new agent of the specified type.
        
        Args:
            agent_type: Type of agent to create
            agent_id: Optional specific agent ID
            name: Optional agent name
            config: Optional agent configuration
            portfolio_id: Optional portfolio ID to associate with the agent
            llm_client: Optional LLM client for agent reasoning
            
        Returns:
            Agent ID of the created agent
        """
        if agent_type not in self.agent_types:
            raise ValueError(f"Unknown agent type: {agent_type}")
        
        agent_id = agent_id or str(uuid.uuid4())
        
        if agent_id in self.agents:
            raise ValueError(f"Agent with ID {agent_id} already exists")
        
        # Create agent instance with portfolio_id and llm_client if provided
        agent_class = self.agent_types[agent_type]
        kwargs = {"agent_id": agent_id, "name": name}
        if portfolio_id:
            kwargs["portfolio_id"] = portfolio_id
        if llm_client:
            kwargs["llm_client"] = llm_client
            
        agent = agent_class(**kwargs)
        
        # Apply configuration if provided
        if config:
            self._apply_agent_config(agent, config)
        
        # Store and start agent
        self.agents[agent_id] = agent
        await agent.start()
        
        logger.info(f"Created and started {agent_type} agent: {agent_id}")
        return agent_id
    
    def _apply_agent_config(self, agent: BaseAgent, config: Dict[str, Any]) -> None:
        """Apply configuration to an agent."""
        # TODO: Implement agent-specific configuration
        for key, value in config.items():
            if hasattr(agent, key):
                setattr(agent, key, value)
    
    async def remove_agent(self, agent_id: str) -> None:
        """Remove an agent."""
        if agent_id not in self.agents:
            raise ValueError(f"Agent {agent_id} not found")
        
        agent = self.agents[agent_id]
        await agent.stop()
        del self.agents[agent_id]
        
        logger.info(f"Removed agent: {agent_id}")
    
    async def get_agent(self, agent_id: str) -> BaseAgent:
        """Get an agent by ID."""
        if agent_id not in self.agents:
            raise ValueError(f"Agent {agent_id} not found")
        
        return self.agents[agent_id]
    
    async def list_agents(self) -> List[Dict[str, Any]]:
        """List all agents and their status."""
        agent_list = []
        
        for agent_id, agent in self.agents.items():
            status = agent.get_status()
            agent_list.append({
                "agent_id": agent_id,
                "type": agent.__class__.__name__,
                "name": agent.name,
                "state": status["state"],
                "created_at": status["created_at"],
                "decisions_made": status["decisions_made"],
            })
        
        return agent_list
    
    async def run_agent_decision_cycle(
        self, 
        agent_id: str, 
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Run a single decision cycle for an agent.
        
        Args:
            agent_id: ID of the agent to run
            context: Context data for the decision
            
        Returns:
            Decision result
        """
        if agent_id not in self.agents:
            raise ValueError(f"Agent {agent_id} not found")
        
        agent = self.agents[agent_id]
        
        try:
            decision = await agent.process_decision_pipeline(context)
            
            logger.info(f"Agent {agent_id} made decision: {decision.reasoning}")
            
            return {
                "agent_id": agent_id,
                "decision": decision.model_dump(),
                "success": True,
            }
            
        except Exception as e:
            logger.error(f"Error in agent {agent_id} decision cycle: {e}")
            return {
                "agent_id": agent_id,
                "error": str(e),
                "success": False,
            }
    
    async def run_all_agents_cycle(self, global_context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Run decision cycles for all active agents.
        
        Args:
            global_context: Global context shared by all agents
            
        Returns:
            Results from all agents
        """
        results = {}
        
        # Create tasks for all active agents
        tasks = []
        for agent_id, agent in self.agents.items():
            if agent.state.value == "active":
                # Add agent-specific context
                agent_context = global_context.copy()
                agent_context["agent_type"] = agent.__class__.__name__
                
                task = asyncio.create_task(
                    self.run_agent_decision_cycle(agent_id, agent_context)
                )
                tasks.append((agent_id, task))
        
        # Wait for all tasks to complete
        for agent_id, task in tasks:
            try:
                result = await task
                results[agent_id] = result
            except Exception as e:
                logger.error(f"Error running agent {agent_id}: {e}")
                results[agent_id] = {
                    "agent_id": agent_id,
                    "error": str(e),
                    "success": False,
                }
        
        logger.info(f"Completed decision cycle for {len(results)} agents")
        return results
    
    async def coordinate_agents(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Coordinate decision making between agents.
        
        This implements a simple coordination strategy where:
        1. Market Monitor runs first (gathers market intel)
        2. Research Analyst runs second (market analysis)
        3. Risk Manager assesses current portfolio risk
        4. Trader Agent makes execution decisions
        """
        coordination_results = {}
        
        # Stage 1: Market Monitoring
        market_monitors = [
            agent_id for agent_id, agent in self.agents.items()
            if isinstance(agent, MarketMonitor) and agent.state.value == "active"
        ]
        
        market_intelligence = {}
        for monitor_id in market_monitors:
            result = await self.run_agent_decision_cycle(monitor_id, context)
            coordination_results[monitor_id] = result
            
            if result.get("success"):
                decision_data = result["decision"]["decision_data"]
                market_intelligence.update(decision_data)
        
        # Stage 2: Research Analysis
        research_analysts = [
            agent_id for agent_id, agent in self.agents.items()
            if isinstance(agent, ResearchAnalyst) and agent.state.value == "active"
        ]
        
        research_context = context.copy()
        research_context["market_intelligence"] = market_intelligence
        
        research_recommendations = {}
        for analyst_id in research_analysts:
            result = await self.run_agent_decision_cycle(analyst_id, research_context)
            coordination_results[analyst_id] = result
            
            if result.get("success"):
                decision_data = result["decision"]["decision_data"]
                research_recommendations.update(decision_data)
        
        # Stage 3: Risk Assessment
        risk_managers = [
            agent_id for agent_id, agent in self.agents.items()
            if isinstance(agent, RiskManager) and agent.state.value == "active"
        ]
        
        risk_context = context.copy()
        risk_context["market_intelligence"] = market_intelligence
        risk_context["research_recommendations"] = research_recommendations
        
        risk_assessments = {}
        for risk_manager_id in risk_managers:
            result = await self.run_agent_decision_cycle(risk_manager_id, risk_context)
            coordination_results[risk_manager_id] = result
            
            if result.get("success"):
                decision_data = result["decision"]["decision_data"]
                risk_assessments.update(decision_data)
        
        # Stage 4: Coordinator consolidates proposals
        coordinators = [
            agent_id for agent_id, agent in self.agents.items()
            if isinstance(agent, CoordinatorAgent) and agent.state.value == "active"
        ]

        coordinator_outputs = {}
        coordinator_context = context.copy()
        coordinator_context["market_intelligence"] = market_intelligence
        coordinator_context["research_recommendations"] = research_recommendations
        coordinator_context["risk_assessments"] = risk_assessments

        for coord_id in coordinators:
            result = await self.run_agent_decision_cycle(coord_id, coordinator_context)
            coordination_results[coord_id] = result
            if result.get("success"):
                coordinator_outputs = result["decision"]["decision_data"]

        # Stage 5: Trading Execution
        traders = [
            agent_id for agent_id, agent in self.agents.items()
            if isinstance(agent, TraderAgent) and agent.state.value == "active"
        ]
        
        trading_context = context.copy()
        trading_context["market_intelligence"] = market_intelligence
        trading_context["research_recommendations"] = research_recommendations
        trading_context["risk_assessments"] = risk_assessments
        trading_context["coordinator_proposal"] = coordinator_outputs
        
        for trader_id in traders:
            result = await self.run_agent_decision_cycle(trader_id, trading_context)
            coordination_results[trader_id] = result
        
        logger.info("Agent coordination cycle completed")
        
        return {
            "coordination_timestamp": datetime.now(),
            "agents_coordinated": len(coordination_results),
            "market_intelligence": market_intelligence,
            "research_recommendations": research_recommendations,
            "risk_assessments": risk_assessments,
            "agent_results": coordination_results,
        }
    
    async def _coordination_loop(self) -> None:
        """Background coordination loop."""
        while self.running:
            try:
                # TODO: Get actual market data and portfolio state
                context = {
                    "timestamp": datetime.now(),
                    "coordination_cycle": True,
                    "market_data": {},  # TODO: Integrate with market simulator
                    "portfolio": {},    # TODO: Integrate with portfolio manager
                }
                
                await self.coordinate_agents(context)
                
            except Exception as e:
                logger.error(f"Error in coordination loop: {e}")
            
            # Wait for next cycle
            await asyncio.sleep(self.coordination_interval)
    
    def get_manager_status(self) -> Dict[str, Any]:
        """Get agent manager status."""
        active_agents = sum(1 for agent in self.agents.values() if agent.state.value == "active")
        
        agent_summary = {}
        for agent_type in self.agent_types.keys():
            agent_summary[agent_type] = sum(
                1 for agent in self.agents.values()
                if agent.__class__.__name__.lower().replace("agent", "").replace("analyst", "research_analyst") == agent_type
            )
        
        return {
            "running": self.running,
            "total_agents": len(self.agents),
            "active_agents": active_agents,
            "agent_types": agent_summary,
            "coordination_interval": self.coordination_interval,
        }
    
    async def emergency_stop(self) -> None:
        """Emergency stop all agents and operations."""
        logger.warning("Emergency stop initiated")
        
        # Pause all agents immediately
        for agent in self.agents.values():
            await agent.pause()
        
        # Stop the manager
        await self.stop()
        
        logger.warning("Emergency stop completed")
