"""
Test suite for the portfolio manager module.
"""

import pytest
from datetime import datetime

import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent / "src"))

from src.portfolio_manager import Portfolio, PortfolioManager, Position


@pytest.fixture
def portfolio():
    """Create a portfolio for testing."""
    return Portfolio("test_portfolio", initial_cash=100000.0, name="Test Portfolio")


@pytest.fixture
async def portfolio_manager():
    """Create a portfolio manager for testing."""
    manager = PortfolioManager()
    await manager.start()
    yield manager
    await manager.stop()


def test_portfolio_initialization(portfolio):
    """Test portfolio initialization."""
    assert portfolio.portfolio_id == "test_portfolio"
    assert portfolio.initial_cash == 100000.0
    assert portfolio.cash == 100000.0
    assert len(portfolio.positions) == 0


def test_position_creation():
    """Test position creation."""
    position = Position("AAPL", 100, 150.0)
    
    assert position.symbol == "AAPL"
    assert position.quantity == 100
    assert position.average_price == 150.0
    assert position.realized_pnl == 0.0


def test_position_price_update():
    """Test position price updates."""
    position = Position("AAPL", 100, 150.0)
    position.update_price(160.0)
    
    # Unrealized P&L should be (160 - 150) * 100 = 1000
    assert position.unrealized_pnl == 1000.0


def test_buy_trade_execution(portfolio):
    """Test executing a buy trade."""
    result = portfolio.execute_trade(
        symbol="AAPL",
        quantity=100,
        price=150.0,
        trade_type="buy",
        fees=5.0
    )
    
    assert result["success"] is True
    assert "AAPL" in portfolio.positions
    
    position = portfolio.positions["AAPL"]
    assert position.quantity == 100
    assert position.average_price == 150.0
    
    # Cash should be reduced by trade value + fees
    expected_cash = 100000.0 - (100 * 150.0) - 5.0
    assert portfolio.cash == expected_cash


def test_sell_trade_execution(portfolio):
    """Test executing a sell trade."""
    # First buy some shares
    portfolio.execute_trade("AAPL", 100, 150.0, "buy", 5.0)
    
    # Then sell some
    result = portfolio.execute_trade("AAPL", 50, 160.0, "sell", 5.0)
    
    assert result["success"] is True
    
    position = portfolio.positions["AAPL"]
    assert position.quantity == 50  # 100 - 50 = 50 remaining
    
    # Check realized P&L: (160 - 150) * 50 = 500
    assert position.realized_pnl == 500.0


def test_insufficient_cash_validation(portfolio):
    """Test validation of insufficient cash."""
    # Try to buy more than we can afford
    result = portfolio.execute_trade(
        symbol="AAPL",
        quantity=1000,  # 1000 * 150 = 150k > 100k available
        price=150.0,
        trade_type="buy",
        fees=5.0
    )
    
    assert result["success"] is False
    assert "Insufficient cash" in result["error"]


def test_insufficient_position_validation(portfolio):
    """Test validation of insufficient position for selling."""
    # Try to sell shares we don't own
    result = portfolio.execute_trade(
        symbol="AAPL",
        quantity=100,
        price=150.0,
        trade_type="sell",
        fees=5.0
    )
    
    assert result["success"] is False
    assert "Insufficient position" in result["error"]


def test_portfolio_value_calculation(portfolio):
    """Test portfolio value calculation."""
    # Buy some shares
    portfolio.execute_trade("AAPL", 100, 150.0, "buy", 5.0)
    
    # Calculate portfolio value with current prices
    current_prices = {"AAPL": 160.0}
    portfolio_value = portfolio.get_portfolio_value(current_prices)
    
    # Value should be cash + position value
    # Cash after trade: 100000 - 15000 - 5 = 84995
    # Position value: 100 * 160 = 16000
    # Total: 84995 + 16000 = 100995
    expected_value = portfolio.cash + (100 * 160.0)
    assert portfolio_value == expected_value


def test_performance_metrics(portfolio):
    """Test performance metrics calculation."""
    # Execute some trades
    portfolio.execute_trade("AAPL", 100, 150.0, "buy", 5.0)
    portfolio.execute_trade("AAPL", 50, 160.0, "sell", 5.0)
    
    current_prices = {"AAPL": 165.0}
    metrics = portfolio.get_performance_metrics(current_prices)
    
    assert "current_value" in metrics
    assert "total_return" in metrics
    assert "total_pnl" in metrics
    assert "total_trades" in metrics
    assert metrics["total_trades"] == 2


@pytest.mark.asyncio
async def test_portfolio_manager_creation(portfolio_manager):
    """Test portfolio manager portfolio creation."""
    portfolio_id = portfolio_manager.create_portfolio(
        "test_portfolio",
        initial_cash=50000.0,
        name="Test Portfolio"
    )
    
    assert portfolio_id == "test_portfolio"
    assert portfolio_id in portfolio_manager.portfolios
    
    portfolio = portfolio_manager.get_portfolio(portfolio_id)
    assert portfolio.initial_cash == 50000.0


@pytest.mark.asyncio
async def test_portfolio_manager_trade_execution(portfolio_manager):
    """Test trade execution through portfolio manager."""
    portfolio_id = portfolio_manager.create_portfolio("test_portfolio", 100000.0)
    
    result = await portfolio_manager.execute_trade(
        portfolio_id=portfolio_id,
        symbol="AAPL",
        quantity=100,
        price=150.0,
        trade_type="buy",
        fees=5.0
    )
    
    assert result["success"] is True
    
    portfolio = portfolio_manager.get_portfolio(portfolio_id)
    assert "AAPL" in portfolio.positions


@pytest.mark.asyncio 
async def test_portfolio_manager_status(portfolio_manager):
    """Test portfolio manager status."""
    portfolio_manager.create_portfolio("portfolio1", 100000.0)
    portfolio_manager.create_portfolio("portfolio2", 200000.0)
    
    status = portfolio_manager.get_manager_status()
    
    assert status["is_running"] is True
    assert status["total_portfolios"] == 2
    assert "portfolio1" in status["portfolio_ids"]
    assert "portfolio2" in status["portfolio_ids"]
