"""
Test suite for the market simulator module.
"""

import pytest
import asyncio
import numpy as np
from datetime import datetime

import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent / "src"))

from src.market_simulator import MarketSimulator, Asset, MarketEvent


@pytest.fixture
def market_simulator():
    """Create a market simulator for testing."""
    return MarketSimulator()


@pytest.fixture
async def running_simulator():
    """Create and start a market simulator for testing."""
    simulator = MarketSimulator()
    simulator.setup_default_market()
    await simulator.start_simulation()
    yield simulator
    await simulator.stop_simulation()


def test_market_simulator_initialization(market_simulator):
    """Test market simulator initialization."""
    assert not market_simulator.is_running
    assert len(market_simulator.assets) == 0
    assert market_simulator.market_sentiment == 0.0


def test_add_asset(market_simulator):
    """Test adding assets to the market."""
    market_simulator.add_asset("AAPL", 150.0, 0.20, 1.0, "technology")
    
    assert "AAPL" in market_simulator.assets
    asset = market_simulator.assets["AAPL"]
    assert asset.symbol == "AAPL"
    assert asset.current_price == 150.0
    assert asset.volatility == 0.20
    assert asset.sector == "technology"


def test_setup_default_market(market_simulator):
    """Test setting up default market."""
    market_simulator.setup_default_market()
    
    assert len(market_simulator.assets) > 0
    assert "AAPL" in market_simulator.assets
    assert "SPY" in market_simulator.assets
    assert market_simulator.correlation_matrix is not None


def test_get_current_prices(market_simulator):
    """Test getting current prices."""
    market_simulator.add_asset("AAPL", 150.0)
    market_simulator.add_asset("GOOGL", 140.0)
    
    prices = market_simulator.get_current_prices()
    assert prices["AAPL"] == 150.0
    assert prices["GOOGL"] == 140.0


def test_market_data_generation(market_simulator):
    """Test market data generation."""
    market_simulator.setup_default_market()
    
    market_data = market_simulator.get_market_data()
    
    assert "timestamp" in market_data
    assert "prices" in market_data
    assert "price_changes" in market_data
    assert "volumes" in market_data
    assert "volatility" in market_data
    assert isinstance(market_data["market_sentiment"], float)


def test_inject_market_event(market_simulator):
    """Test injecting market events."""
    market_simulator.setup_default_market()
    
    market_simulator.inject_market_event(
        event_type="earnings_surprise",
        severity=0.5,
        duration=60,
        affected_symbols=["AAPL"],
        description="Apple earnings beat"
    )
    
    assert len(market_simulator.market_events) == 1
    event = market_simulator.market_events[0]
    assert event.event_type == "earnings_surprise"
    assert "AAPL" in event.affected_symbols


@pytest.mark.asyncio
async def test_simulation_status(running_simulator):
    """Test getting simulation status."""
    status = running_simulator.get_simulation_status()
    
    assert status["is_running"] is True
    assert status["total_assets"] > 0
    assert isinstance(status["market_sentiment"], float)
    assert isinstance(status["volatility_regime"], float)
