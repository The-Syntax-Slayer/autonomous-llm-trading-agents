"""
Test suite for the agent manager module.
"""

import pytest
import asyncio
from datetime import datetime
from unittest.mock import Mock, AsyncMock

import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent / "src"))

from src.agent_manager import AgentManager
from src.agents.base_agent import BaseAgent


class MockAgent(BaseAgent):
    """Mock agent for testing."""
    
    async def _gather_information(self, context):
        return {"mock": "info"}
    
    async def _analyze_information(self, info_data, context):
        return {"mock": "analysis"}
    
    async def _form_strategy(self, analysis_data, context):
        return {"mock": "strategy"}
    
    async def _assess_risk(self, strategy_data, context):
        return {"mock": "risk"}
    
    async def _make_execution_decision(self, risk_data, context):
        from src.agents.base_agent import AgentDecision, DecisionStage
        return AgentDecision(
            agent_id=self.agent_id,
            timestamp=datetime.now(),
            stage=DecisionStage.EXECUTION,
            decision_data={"action": "hold"},
            confidence=0.5,
            reasoning="Mock decision"
        )


@pytest.fixture
async def agent_manager():
    """Create an agent manager for testing."""
    manager = AgentManager()
    await manager.start()
    yield manager
    await manager.stop()


@pytest.mark.asyncio
async def test_agent_manager_initialization():
    """Test agent manager initialization."""
    manager = AgentManager()
    assert not manager.running
    assert len(manager.agents) == 0
    assert "trader" in manager.agent_types


@pytest.mark.asyncio
async def test_create_agent(agent_manager):
    """Test agent creation."""
    agent_id = await agent_manager.create_agent("trader", name="TestTrader")
    
    assert agent_id in agent_manager.agents
    agent = agent_manager.agents[agent_id]
    assert agent.name == "TestTrader"
    assert agent.state.value == "active"


@pytest.mark.asyncio
async def test_remove_agent(agent_manager):
    """Test agent removal."""
    agent_id = await agent_manager.create_agent("trader")
    assert agent_id in agent_manager.agents
    
    await agent_manager.remove_agent(agent_id)
    assert agent_id not in agent_manager.agents


@pytest.mark.asyncio
async def test_list_agents(agent_manager):
    """Test listing agents."""
    agent_id1 = await agent_manager.create_agent("trader", name="Trader1")
    agent_id2 = await agent_manager.create_agent("research_analyst", name="Analyst1")
    
    agent_list = await agent_manager.list_agents()
    assert len(agent_list) == 2
    
    names = [agent["name"] for agent in agent_list]
    assert "Trader1" in names
    assert "Analyst1" in names


@pytest.mark.asyncio
async def test_run_agent_decision_cycle(agent_manager):
    """Test running agent decision cycle."""
    agent_id = await agent_manager.create_agent("trader")
    
    context = {"test": "context"}
    result = await agent_manager.run_agent_decision_cycle(agent_id, context)
    
    assert result["success"] is True
    assert result["agent_id"] == agent_id
    assert "decision" in result


@pytest.mark.asyncio
async def test_agent_manager_status(agent_manager):
    """Test getting agent manager status."""
    await agent_manager.create_agent("trader")
    await agent_manager.create_agent("research_analyst")
    
    status = agent_manager.get_manager_status()
    
    assert status["running"] is True
    assert status["total_agents"] == 2
    assert status["active_agents"] == 2
