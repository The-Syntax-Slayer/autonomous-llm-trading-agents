"""
Portfolio Manager module for tracking agent portfolios and P&L.

This module handles portfolio state management, position tracking,
profit/loss calculations, and trading constraints enforcement.
"""

import asyncio
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd
from loguru import logger


class Position:
    """Represents a position in a security."""
    
    def __init__(
        self,
        symbol: str,
        quantity: float,
        average_price: float,
        timestamp: Optional[datetime] = None
    ):
        self.symbol = symbol
        self.quantity = quantity
        self.average_price = average_price
        self.timestamp = timestamp or datetime.now()
        
        # P&L tracking
        self.realized_pnl = 0.0
        self.unrealized_pnl = 0.0
        self.total_fees = 0.0
        
        # Trade history for this position
        self.trades: List[Dict[str, Any]] = []
    
    def update_price(self, current_price: float) -> None:
        """Update unrealized P&L based on current market price."""
        if self.quantity != 0:
            self.unrealized_pnl = (current_price - self.average_price) * self.quantity
    
    def add_trade(
        self,
        quantity: float,
        price: float,
        trade_type: str,
        fees: float = 0.0,
        timestamp: Optional[datetime] = None
    ) -> None:
        """Add a trade to this position."""
        timestamp = timestamp or datetime.now()
        
        trade = {
            "timestamp": timestamp,
            "quantity": quantity,
            "price": price,
            "type": trade_type,  # "buy" or "sell"
            "fees": fees,
        }
        
        self.trades.append(trade)
        self.total_fees += fees
        
        if trade_type == "buy":
            # Update average price for buy orders
            if self.quantity >= 0:  # Long position or adding to long
                total_cost = (self.average_price * self.quantity) + (price * quantity)
                self.quantity += quantity
                self.average_price = total_cost / self.quantity if self.quantity != 0 else price
            else:  # Covering short position
                if quantity >= abs(self.quantity):  # Complete cover and then some
                    # Realize P&L on short cover
                    realized = (self.average_price - price) * abs(self.quantity)
                    self.realized_pnl += realized
                    
                    # New long position
                    remaining = quantity - abs(self.quantity)
                    self.quantity = remaining
                    self.average_price = price if remaining > 0 else 0
                else:  # Partial cover
                    realized = (self.average_price - price) * quantity
                    self.realized_pnl += realized
                    self.quantity += quantity  # quantity is positive, self.quantity is negative
        
        elif trade_type == "sell":
            if self.quantity > 0:  # Selling long position
                if quantity >= self.quantity:  # Complete sale and then some
                    # Realize P&L on long sale
                    realized = (price - self.average_price) * self.quantity
                    self.realized_pnl += realized
                    
                    # New short position
                    remaining = quantity - self.quantity
                    self.quantity = -remaining
                    self.average_price = price if remaining > 0 else 0
                else:  # Partial sale
                    realized = (price - self.average_price) * quantity
                    self.realized_pnl += realized
                    self.quantity -= quantity
            else:  # Adding to short position
                total_value = (self.average_price * abs(self.quantity)) + (price * quantity)
                self.quantity -= quantity
                self.average_price = total_value / abs(self.quantity) if self.quantity != 0 else price
    
    def get_market_value(self, current_price: float) -> float:
        """Get current market value of the position."""
        return self.quantity * current_price
    
    def get_total_pnl(self) -> float:
        """Get total P&L (realized + unrealized)."""
        return self.realized_pnl + self.unrealized_pnl
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert position to dictionary."""
        return {
            "symbol": self.symbol,
            "quantity": self.quantity,
            "average_price": self.average_price,
            "realized_pnl": self.realized_pnl,
            "unrealized_pnl": self.unrealized_pnl,
            "total_pnl": self.get_total_pnl(),
            "total_fees": self.total_fees,
            "trade_count": len(self.trades),
            "timestamp": self.timestamp,
        }


class Portfolio:
    """Represents a trading portfolio."""
    
    def __init__(
        self,
        portfolio_id: str,
        initial_cash: float = 1000000.0,
        name: Optional[str] = None
    ):
        self.portfolio_id = portfolio_id
        self.name = name or f"Portfolio_{portfolio_id[:8]}"
        self.initial_cash = initial_cash
        self.cash = initial_cash
        
        # Positions and tracking
        self.positions: Dict[str, Position] = {}
        self.trade_history: List[Dict[str, Any]] = []
        
        # Performance tracking
        self.created_at = datetime.now()
        self.last_updated = datetime.now()
        
        # Risk limits (configurable)
        self.max_position_size = initial_cash * 0.2  # 20% max per position
        self.max_total_exposure = initial_cash * 0.95  # 95% max invested
        self.min_cash_reserve = initial_cash * 0.02   # 2% cash reserve
    
    def execute_trade(
        self,
        symbol: str,
        quantity: float,
        price: float,
        trade_type: str,
        fees: float = 5.0,
        timestamp: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """
        Execute a trade and update portfolio.
        
        Args:
            symbol: Asset symbol
            quantity: Number of shares (positive)
            price: Execution price
            trade_type: "buy" or "sell"
            fees: Trading fees
            timestamp: Trade timestamp
            
        Returns:
            Trade execution result
        """
        timestamp = timestamp or datetime.now()
        
        # Validate trade
        validation_result = self._validate_trade(symbol, quantity, price, trade_type, fees)
        if not validation_result["valid"]:
            return {
                "success": False,
                "error": validation_result["reason"],
                "trade_id": None,
            }
        
        # Calculate trade value
        trade_value = quantity * price
        
        # Update cash position
        if trade_type == "buy":
            self.cash -= (trade_value + fees)
        elif trade_type == "sell":
            self.cash += (trade_value - fees)
        
        # Update or create position
        if symbol not in self.positions:
            self.positions[symbol] = Position(symbol, 0, price, timestamp)
        
        self.positions[symbol].add_trade(quantity, price, trade_type, fees, timestamp)
        
        # Record trade in history
        trade_record = {
            "trade_id": f"trade_{len(self.trade_history) + 1}",
            "timestamp": timestamp,
            "symbol": symbol,
            "quantity": quantity,
            "price": price,
            "type": trade_type,
            "trade_value": trade_value,
            "fees": fees,
            "cash_after": self.cash,
        }
        
        self.trade_history.append(trade_record)
        self.last_updated = timestamp
        
        logger.info(f"Executed {trade_type} {quantity} {symbol} @ ${price:.2f} in {self.name}")
        
        return {
            "success": True,
            "trade_id": trade_record["trade_id"],
            "trade_record": trade_record,
        }
    
    def _validate_trade(
        self,
        symbol: str,
        quantity: float,
        price: float,
        trade_type: str,
        fees: float
    ) -> Dict[str, Any]:
        """Validate a trade against portfolio constraints."""
        trade_value = quantity * price
        
        if trade_type == "buy":
            # Check cash availability
            total_cost = trade_value + fees
            if total_cost > self.cash:
                return {
                    "valid": False,
                    "reason": f"Insufficient cash: need ${total_cost:.2f}, have ${self.cash:.2f}"
                }
            
            # Check position size limit
            current_position = self.positions.get(symbol, Position(symbol, 0, 0))
            new_value = (current_position.quantity + quantity) * price
            if new_value > self.max_position_size:
                return {
                    "valid": False,
                    "reason": f"Position size limit exceeded: ${new_value:.2f} > ${self.max_position_size:.2f}"
                }
            
            # Check total exposure limit
            total_exposure = self.get_total_market_value({symbol: price}) + trade_value
            if total_exposure > self.max_total_exposure:
                return {
                    "valid": False,
                    "reason": f"Total exposure limit exceeded: ${total_exposure:.2f} > ${self.max_total_exposure:.2f}"
                }
            
            # Check cash reserve
            remaining_cash = self.cash - total_cost
            if remaining_cash < self.min_cash_reserve:
                return {
                    "valid": False,
                    "reason": f"Cash reserve limit: would leave ${remaining_cash:.2f} < ${self.min_cash_reserve:.2f}"
                }
        
        elif trade_type == "sell":
            # Check position availability
            current_position = self.positions.get(symbol)
            if not current_position or current_position.quantity < quantity:
                available = current_position.quantity if current_position else 0
                return {
                    "valid": False,
                    "reason": f"Insufficient position: trying to sell {quantity}, have {available}"
                }
        
        return {"valid": True}
    
    def update_positions(self, current_prices: Dict[str, float]) -> None:
        """Update all positions with current market prices."""
        for symbol, position in self.positions.items():
            if symbol in current_prices:
                position.update_price(current_prices[symbol])
        
        self.last_updated = datetime.now()
    
    def get_total_market_value(self, current_prices: Dict[str, float]) -> float:
        """Get total market value of all positions."""
        total_value = 0.0
        
        for symbol, position in self.positions.items():
            if symbol in current_prices and position.quantity != 0:
                total_value += abs(position.get_market_value(current_prices[symbol]))
        
        return total_value
    
    def get_portfolio_value(self, current_prices: Dict[str, float]) -> float:
        """Get total portfolio value (cash + positions)."""
        return self.cash + sum(
            position.get_market_value(current_prices.get(symbol, position.average_price))
            for symbol, position in self.positions.items()
            if position.quantity != 0
        )
    
    def get_total_pnl(self) -> float:
        """Get total realized and unrealized P&L."""
        return sum(position.get_total_pnl() for position in self.positions.values())
    
    def get_performance_metrics(self, current_prices: Dict[str, float]) -> Dict[str, Any]:
        """Calculate portfolio performance metrics."""
        # Update positions first
        self.update_positions(current_prices)
        
        current_value = self.get_portfolio_value(current_prices)
        total_return = (current_value - self.initial_cash) / self.initial_cash
        total_pnl = self.get_total_pnl()
        
        # Calculate time-based metrics
        days_elapsed = (datetime.now() - self.created_at).days
        if days_elapsed == 0:
            days_elapsed = 1  # Avoid division by zero
        
        annualized_return = (total_return * 365 / days_elapsed) if days_elapsed > 0 else 0
        
        # Calculate other metrics
        total_fees = sum(trade["fees"] for trade in self.trade_history)
        total_trades = len(self.trade_history)
        
        return {
            "current_value": current_value,
            "initial_value": self.initial_cash,
            "total_return": total_return,
            "total_return_pct": total_return * 100,
            "total_pnl": total_pnl,
            "realized_pnl": sum(pos.realized_pnl for pos in self.positions.values()),
            "unrealized_pnl": sum(pos.unrealized_pnl for pos in self.positions.values()),
            "annualized_return": annualized_return,
            "annualized_return_pct": annualized_return * 100,
            "total_fees": total_fees,
            "total_trades": total_trades,
            "days_active": days_elapsed,
            "cash_position": self.cash,
            "cash_percentage": (self.cash / current_value) * 100 if current_value > 0 else 100,
        }
    
    def get_position_summary(self, current_prices: Dict[str, float]) -> List[Dict[str, Any]]:
        """Get summary of all positions."""
        self.update_positions(current_prices)
        
        positions = []
        for symbol, position in self.positions.items():
            if position.quantity != 0:  # Only show non-zero positions
                current_price = current_prices.get(symbol, position.average_price)
                market_value = position.get_market_value(current_price)
                
                pos_dict = position.to_dict()
                pos_dict.update({
                    "current_price": current_price,
                    "market_value": market_value,
                    "weight": (abs(market_value) / self.get_portfolio_value(current_prices)) * 100
                })
                positions.append(pos_dict)
        
        return sorted(positions, key=lambda x: abs(x["market_value"]), reverse=True)
    
    def to_dict(self, current_prices: Optional[Dict[str, float]] = None) -> Dict[str, Any]:
        """Convert portfolio to dictionary."""
        if current_prices is None:
            current_prices = {}
        
        return {
            "portfolio_id": self.portfolio_id,
            "name": self.name,
            "created_at": self.created_at,
            "last_updated": self.last_updated,
            "cash": self.cash,
            "initial_cash": self.initial_cash,
            "positions": {symbol: pos.to_dict() for symbol, pos in self.positions.items()},
            "performance": self.get_performance_metrics(current_prices),
            "constraints": {
                "max_position_size": self.max_position_size,
                "max_total_exposure": self.max_total_exposure,
                "min_cash_reserve": self.min_cash_reserve,
            }
        }


class PortfolioManager:
    """
    Central portfolio management system.
    
    Manages multiple portfolios, tracks performance, and enforces constraints.
    """
    
    def __init__(self):
        """Initialize portfolio manager."""
        self.portfolios: Dict[str, Portfolio] = {}
        self.is_running = False
        
        # Global risk limits
        self.global_max_leverage = 2.0
        self.global_var_limit = 0.05  # 5% VaR limit
        
        logger.info("Portfolio Manager initialized")
    
    async def start(self) -> None:
        """Start portfolio manager."""
        self.is_running = True
        
        # Start monitoring loop
        asyncio.create_task(self._monitoring_loop())
        
        logger.info("Portfolio Manager started")
    
    async def stop(self) -> None:
        """Stop portfolio manager."""
        self.is_running = False
        logger.info("Portfolio Manager stopped")
    
    def create_portfolio(
        self,
        portfolio_id: str,
        initial_cash: float = 1000000.0,
        name: Optional[str] = None
    ) -> str:
        """Create a new portfolio."""
        if portfolio_id in self.portfolios:
            raise ValueError(f"Portfolio {portfolio_id} already exists")
        
        portfolio = Portfolio(portfolio_id, initial_cash, name)
        self.portfolios[portfolio_id] = portfolio
        
        logger.info(f"Created portfolio {portfolio_id} with ${initial_cash:,.2f} initial cash")
        return portfolio_id
    
    def get_portfolio(self, portfolio_id: str) -> Portfolio:
        """Get a portfolio by ID."""
        if portfolio_id not in self.portfolios:
            raise ValueError(f"Portfolio {portfolio_id} not found")
        
        return self.portfolios[portfolio_id]
    
    async def execute_trade(
        self,
        portfolio_id: str,
        symbol: str,
        quantity: float,
        price: float,
        trade_type: str,
        fees: float = 5.0
    ) -> Dict[str, Any]:
        """Execute a trade in a specific portfolio."""
        portfolio = self.get_portfolio(portfolio_id)
        
        # Execute the trade
        result = portfolio.execute_trade(symbol, quantity, price, trade_type, fees)
        
        if result["success"]:
            logger.info(f"Trade executed in {portfolio_id}: {trade_type} {quantity} {symbol}")
        else:
            logger.warning(f"Trade rejected in {portfolio_id}: {result['error']}")
        
        return result
    
    async def update_all_portfolios(self, current_prices: Dict[str, float]) -> None:
        """Update all portfolios with current market prices."""
        for portfolio in self.portfolios.values():
            portfolio.update_positions(current_prices)
    
    def get_portfolio_summary(self, portfolio_id: str, current_prices: Dict[str, float]) -> Dict[str, Any]:
        """Get comprehensive portfolio summary."""
        portfolio = self.get_portfolio(portfolio_id)
        return portfolio.to_dict(current_prices)
    
    def get_all_portfolios_summary(self, current_prices: Dict[str, float]) -> Dict[str, Any]:
        """Get summary of all portfolios."""
        summaries = {}
        total_value = 0.0
        
        for portfolio_id, portfolio in self.portfolios.items():
            summary = portfolio.to_dict(current_prices)
            summaries[portfolio_id] = summary
            total_value += summary["performance"]["current_value"]
        
        return {
            "portfolios": summaries,
            "total_portfolios": len(self.portfolios),
            "total_value": total_value,
            "timestamp": datetime.now(),
        }
    
    async def _monitoring_loop(self) -> None:
        """Background monitoring loop for risk management."""
        while self.is_running:
            try:
                # TODO: Implement risk monitoring
                # - Check position limits
                # - Monitor leverage
                # - Calculate VaR
                # - Generate alerts
                
                await asyncio.sleep(60)  # Check every minute
                
            except Exception as e:
                logger.error(f"Error in portfolio monitoring loop: {e}")
                await asyncio.sleep(10)
    
    def get_manager_status(self) -> Dict[str, Any]:
        """Get portfolio manager status."""
        return {
            "is_running": self.is_running,
            "total_portfolios": len(self.portfolios),
            "portfolio_ids": list(self.portfolios.keys()),
            "global_limits": {
                "max_leverage": self.global_max_leverage,
                "var_limit": self.global_var_limit,
            }
        }
