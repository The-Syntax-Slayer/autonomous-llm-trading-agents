"""
Test suite for trading agents.
"""

import pytest
import asyncio
from datetime import datetime

import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent / "src"))

from src.agents.base_agent import BaseAgent, AgentState, DecisionStage
from src.agents.trader_agent import TraderAgent
from src.agents.research_analyst import ResearchAnalyst
from src.agents.risk_manager import RiskManager
from src.agents.market_monitor import MarketMonitor


@pytest.fixture
def trader_agent():
    """Create a trader agent for testing."""
    return TraderAgent(name="TestTrader")


@pytest.fixture
def research_agent():
    """Create a research analyst for testing."""
    return ResearchAnalyst(name="TestAnalyst")


@pytest.fixture
def risk_agent():
    """Create a risk manager for testing."""
    return RiskManager(name="TestRiskManager")


@pytest.fixture
def monitor_agent():
    """Create a market monitor for testing."""
    return MarketMonitor(name="TestMonitor")


def test_base_agent_initialization(trader_agent):
    """Test base agent initialization."""
    assert trader_agent.name == "TestTrader"
    assert trader_agent.state == AgentState.INACTIVE
    assert trader_agent.agent_id is not None
    assert len(trader_agent.decision_history) == 0


@pytest.mark.asyncio
async def test_agent_lifecycle(trader_agent):
    """Test agent start/stop lifecycle."""
    assert trader_agent.state == AgentState.INACTIVE
    
    await trader_agent.start()
    assert trader_agent.state == AgentState.ACTIVE
    
    await trader_agent.pause()
    assert trader_agent.state == AgentState.PAUSED
    
    await trader_agent.resume()
    assert trader_agent.state == AgentState.ACTIVE
    
    await trader_agent.stop()
    assert trader_agent.state == AgentState.INACTIVE


@pytest.mark.asyncio
async def test_trader_agent_decision_pipeline(trader_agent):
    """Test trader agent decision pipeline."""
    await trader_agent.start()
    
    context = {
        "market_data": {
            "prices": {"AAPL": 150.0, "GOOGL": 140.0},
            "volumes": {"AAPL": 1000000, "GOOGL": 800000},
            "spreads": {"AAPL": 0.01, "GOOGL": 0.02}
        },
        "portfolio": {
            "positions": {},
            "cash": 100000.0
        }
    }
    
    decision = await trader_agent.process_decision_pipeline(context)
    
    assert decision is not None
    assert decision.agent_id == trader_agent.agent_id
    assert decision.stage == DecisionStage.EXECUTION
    assert "decision_data" in decision.__dict__
    assert isinstance(decision.confidence, float)


@pytest.mark.asyncio
async def test_research_analyst_decision_pipeline(research_agent):
    """Test research analyst decision pipeline."""
    await research_agent.start()
    
    context = {
        "market_data": {
            "prices": {"AAPL": 150.0, "GOOGL": 140.0},
        },
        "economic_data": {
            "gdp_growth": 2.5,
            "inflation": 3.0,
            "unemployment": 3.7,
            "fed_rate": 5.25
        }
    }
    
    decision = await research_agent.process_decision_pipeline(context)
    
    assert decision is not None
    assert decision.agent_id == research_agent.agent_id
    assert "recommendations" in decision.decision_data


@pytest.mark.asyncio
async def test_risk_manager_decision_pipeline(risk_agent):
    """Test risk manager decision pipeline."""
    await risk_agent.start()
    
    context = {
        "portfolio": {
            "positions": {
                "AAPL": {"value": 50000, "quantity": 100},
                "GOOGL": {"value": 30000, "quantity": 50}
            },
            "total_value": 100000,
            "cash": 20000
        },
        "market_data": {
            "volatility": {"AAPL": 0.25, "GOOGL": 0.30},
            "correlations": {}
        }
    }
    
    decision = await risk_agent.process_decision_pipeline(context)
    
    assert decision is not None
    assert decision.agent_id == risk_agent.agent_id
    assert "risk_metrics" in decision.decision_data


@pytest.mark.asyncio
async def test_market_monitor_decision_pipeline(monitor_agent):
    """Test market monitor decision pipeline."""
    await monitor_agent.start()
    
    context = {
        "market_data": {
            "prices": {"AAPL": 150.0, "GOOGL": 140.0, "SPY": 450.0},
            "price_changes": {"AAPL": 0.02, "GOOGL": -0.01, "SPY": 0.005},
            "volumes": {"AAPL": 2000000, "GOOGL": 1500000, "SPY": 5000000},
            "vix": 25.0
        },
        "news_data": {
            "headlines": ["Market volatility increases", "Tech stocks under pressure"]
        }
    }
    
    decision = await monitor_agent.process_decision_pipeline(context)
    
    assert decision is not None
    assert decision.agent_id == monitor_agent.agent_id
    assert "market_conditions" in decision.decision_data


def test_agent_status_reporting(trader_agent):
    """Test agent status reporting."""
    status = trader_agent.get_status()
    
    assert "agent_id" in status
    assert "name" in status
    assert "state" in status
    assert "decisions_made" in status
    assert status["decisions_made"] == 0


def test_trader_agent_specific_features(trader_agent):
    """Test trader agent specific features."""
    assert hasattr(trader_agent, "max_position_size")
    assert hasattr(trader_agent, "recent_orders")
    assert hasattr(trader_agent, "active_positions")
    
    performance = trader_agent.get_trading_performance()
    assert "total_trades" in performance
    assert "total_fees" in performance


def test_research_agent_specific_features(research_agent):
    """Test research analyst specific features."""
    assert hasattr(research_agent, "research_reports")
    assert hasattr(research_agent, "watchlist")
    assert hasattr(research_agent, "analysis_history")
    
    recommendations = research_agent.get_latest_recommendations()
    assert isinstance(recommendations, dict)


def test_risk_manager_specific_features(risk_agent):
    """Test risk manager specific features."""
    assert hasattr(risk_agent, "max_portfolio_risk")
    assert hasattr(risk_agent, "risk_alerts")
    assert hasattr(risk_agent, "risk_reports")
    
    dashboard = risk_agent.get_risk_dashboard()
    assert isinstance(dashboard, dict)


def test_market_monitor_specific_features(monitor_agent):
    """Test market monitor specific features."""
    assert hasattr(monitor_agent, "monitored_symbols")
    assert hasattr(monitor_agent, "market_events")
    assert hasattr(monitor_agent, "market_alerts")
    
    status = monitor_agent.get_market_status()
    assert "monitoring_symbols" in status
    assert "recent_alerts" in status
