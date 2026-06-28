"""
Market Simulator module for creating synthetic equity market environments.

This module provides a realistic market simulation with dynamic pricing,
liquidity modeling, and market events for testing trading agents.
"""

import asyncio
import random
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
from loguru import logger


class MarketEvent:
    """Represents a market event that can affect prices."""
    
    def __init__(
        self,
        event_type: str,
        severity: float,
        duration: int,
        affected_symbols: List[str],
        description: str
    ):
        self.event_type = event_type
        self.severity = severity  # -1.0 to 1.0
        self.duration = duration  # minutes
        self.affected_symbols = affected_symbols
        self.description = description
        self.timestamp = datetime.now()


class Asset:
    """Represents a tradeable asset in the market."""
    
    def __init__(
        self,
        symbol: str,
        initial_price: float,
        volatility: float = 0.20,
        liquidity: float = 1.0,
        sector: str = "unknown"
    ):
        self.symbol = symbol
        self.current_price = initial_price
        self.initial_price = initial_price
        self.volatility = volatility
        self.liquidity = liquidity
        self.sector = sector
        
        # Price history
        self.price_history: List[Tuple[datetime, float]] = []
        self.volume_history: List[Tuple[datetime, float]] = []
        
        # Market making
        self.bid_ask_spread = 0.01  # 1% default spread
        self.market_depth = 1000000  # $1M default depth


class MarketSimulator:
    """
    Synthetic market simulator for trading agent testing.
    
    Features:
    - Dynamic price generation with realistic volatility
    - Liquidity modeling and bid-ask spreads
    - Market events and shocks
    - Multi-asset correlation
    - Intraday patterns
    """
    
    def __init__(self):
        """Initialize the market simulator."""
        self.assets: Dict[str, Asset] = {}
        self.market_events: List[MarketEvent] = []
        self.is_running = False
        self.current_time = datetime.now()
        self.simulation_speed = 1.0  # 1x real-time
        
        # Market parameters
        self.market_hours = {
            "open": 9.5,   # 9:30 AM
            "close": 16.0  # 4:00 PM
        }
        
        # Correlation matrix for assets
        self.correlation_matrix: Optional[np.ndarray] = None
        
        # Market state
        self.market_sentiment = 0.0  # -1.0 (bearish) to 1.0 (bullish)
        self.volatility_regime = 1.0  # Multiplier for base volatility
        
        logger.info("Market Simulator initialized")
    
    def add_asset(
        self,
        symbol: str,
        initial_price: float,
        volatility: float = 0.20,
        liquidity: float = 1.0,
        sector: str = "unknown"
    ) -> None:
        """Add an asset to the market."""
        asset = Asset(symbol, initial_price, volatility, liquidity, sector)
        self.assets[symbol] = asset
        
        # Initialize price history
        asset.price_history.append((self.current_time, initial_price))
        asset.volume_history.append((self.current_time, 0))
        
        logger.info(f"Added asset {symbol} at ${initial_price:.2f}")
    
    def setup_default_market(self) -> None:
        """Set up a default market with common assets."""
        default_assets = [
            ("AAPL", 180.0, 0.25, 1.0, "technology"),
            ("GOOGL", 140.0, 0.28, 0.9, "technology"),
            ("MSFT", 420.0, 0.22, 1.0, "technology"),
            ("TSLA", 250.0, 0.45, 0.8, "automotive"),
            ("AMZN", 150.0, 0.30, 0.9, "consumer"),
            ("SPY", 450.0, 0.15, 1.0, "index"),
            ("QQQ", 380.0, 0.20, 1.0, "index"),
        ]
        
        for symbol, price, vol, liq, sector in default_assets:
            self.add_asset(symbol, price, vol, liq, sector)
        
        # Set up correlation matrix
        self._setup_correlations()
    
    def _setup_correlations(self) -> None:
        """Set up asset correlation matrix."""
        symbols = list(self.assets.keys())
        n_assets = len(symbols)
        
        if n_assets < 2:
            return
        
        # Create realistic correlation matrix
        correlations = np.eye(n_assets)
        
        # Add sector correlations
        for i, symbol1 in enumerate(symbols):
            for j, symbol2 in enumerate(symbols):
                if i != j:
                    asset1 = self.assets[symbol1]
                    asset2 = self.assets[symbol2]
                    
                    # Same sector = higher correlation
                    if asset1.sector == asset2.sector:
                        correlations[i][j] = random.uniform(0.6, 0.8)
                    else:
                        correlations[i][j] = random.uniform(0.2, 0.5)
        
        self.correlation_matrix = correlations
        logger.info(f"Set up correlation matrix for {n_assets} assets")
    
    async def start_simulation(self) -> None:
        """Start the market simulation."""
        if self.is_running:
            logger.warning("Market simulation already running")
            return
        
        self.is_running = True
        logger.info("Market simulation started")
        
        # Start price update loop
        asyncio.create_task(self._price_update_loop())
        asyncio.create_task(self._event_generation_loop())
    
    async def stop_simulation(self) -> None:
        """Stop the market simulation."""
        self.is_running = False
        logger.info("Market simulation stopped")
    
    async def advance_time(self, minutes: int = 60) -> None:
        """Manually advance simulation time and update prices.
        
        Args:
            minutes: Number of minutes to advance (default: 60 for 1 hour between trading rounds)
        """
        for _ in range(minutes):
            self.current_time += timedelta(minutes=1)
            # Always update prices for demonstration, regardless of market hours
            await self._update_all_prices()
        logger.info(f"Advanced simulation by {minutes} minutes, prices updated")
    
    async def _price_update_loop(self) -> None:
        """Main price update loop."""
        while self.is_running:
            try:
                # Update simulation time
                self.current_time += timedelta(minutes=1)
                
                # Check if market is open
                if self._is_market_open():
                    await self._update_all_prices()
                
                # Sleep based on simulation speed
                await asyncio.sleep(60 / self.simulation_speed)  # 1 minute in simulation
                
            except Exception as e:
                logger.error(f"Error in price update loop: {e}")
                await asyncio.sleep(1)
    
    def _is_market_open(self) -> bool:
        """Check if the market is currently open."""
        current_hour = self.current_time.hour + self.current_time.minute / 60.0
        is_weekday = self.current_time.weekday() < 5
        
        return (
            is_weekday and 
            self.market_hours["open"] <= current_hour <= self.market_hours["close"]
        )
    
    async def _update_all_prices(self) -> None:
        """Update prices for all assets."""
        if not self.assets:
            return
        
        symbols = list(self.assets.keys())
        
        # Generate correlated returns
        returns = self._generate_correlated_returns(symbols)
        
        # Apply market events
        for event in self.market_events:
            if self._is_event_active(event):
                returns = self._apply_market_event(returns, event)
        
        # Update asset prices
        for symbol, return_rate in zip(symbols, returns):
            asset = self.assets[symbol]
            
            # Apply return with volatility scaling
            price_change = asset.current_price * return_rate * self.volatility_regime
            new_price = max(asset.current_price + price_change, 0.01)  # Prevent negative prices
            
            # Update asset
            asset.current_price = new_price
            asset.price_history.append((self.current_time, new_price))
            
            # Generate volume
            volume = self._generate_volume(asset, abs(return_rate))
            asset.volume_history.append((self.current_time, volume))
        
        # Clean up old events
        self._cleanup_expired_events()
    
    def _generate_correlated_returns(self, symbols: List[str]) -> np.ndarray:
        """Generate correlated returns for assets."""
        n_assets = len(symbols)
        
        if n_assets == 0:
            return np.array([])
        
        # Generate independent random returns
        base_returns = np.random.normal(0, 0.003, n_assets)  # ~0.3% per minute std (more volatile for demo)
        
        # Apply correlation if matrix exists
        if self.correlation_matrix is not None and self.correlation_matrix.shape[0] == n_assets:
            # Use Cholesky decomposition for correlation
            try:
                L = np.linalg.cholesky(self.correlation_matrix)
                correlated_returns = L @ base_returns
            except np.linalg.LinAlgError:
                # Fallback to uncorrelated if matrix is not positive definite
                correlated_returns = base_returns
        else:
            correlated_returns = base_returns
        
        # Apply market sentiment
        sentiment_bias = self.market_sentiment * 0.0001  # Small sentiment effect
        correlated_returns += sentiment_bias
        
        # Apply intraday patterns
        correlated_returns = self._apply_intraday_patterns(correlated_returns)
        
        return correlated_returns
    
    def _apply_intraday_patterns(self, returns: np.ndarray) -> np.ndarray:
        """Apply realistic intraday trading patterns."""
        current_hour = self.current_time.hour + self.current_time.minute / 60.0
        
        # Higher volatility at market open and close
        if 9.5 <= current_hour <= 10.5 or 15.0 <= current_hour <= 16.0:
            volatility_multiplier = 1.5
        elif 11.0 <= current_hour <= 14.0:  # Lunch lull
            volatility_multiplier = 0.7
        else:
            volatility_multiplier = 1.0
        
        return returns * volatility_multiplier
    
    def _generate_volume(self, asset: Asset, return_magnitude: float) -> float:
        """Generate trading volume for an asset."""
        # Base volume proportional to liquidity and price movement
        base_volume = asset.liquidity * 100000  # Base 100k shares for liquid assets
        
        # Volume increases with price movement
        volume_multiplier = 1.0 + (return_magnitude * 10)  # Higher movement = more volume
        
        # Add random noise
        noise = random.uniform(0.5, 1.5)
        
        return base_volume * volume_multiplier * noise
    
    async def _event_generation_loop(self) -> None:
        """Generate random market events."""
        while self.is_running:
            try:
                # 1% chance per minute of a market event
                if random.random() < 0.01:
                    await self._generate_random_event()
                
                # Update market regime periodically
                if random.random() < 0.001:  # 0.1% chance per minute
                    self._update_market_regime()
                
                await asyncio.sleep(60 / self.simulation_speed)
                
            except Exception as e:
                logger.error(f"Error in event generation loop: {e}")
                await asyncio.sleep(1)
    
    async def _generate_random_event(self) -> None:
        """Generate a random market event."""
        event_types = [
            ("earnings_surprise", 0.3, 60, "Earnings surprise"),
            ("fed_announcement", 0.5, 120, "Federal Reserve announcement"),
            ("sector_news", 0.2, 30, "Sector-specific news"),
            ("geopolitical", 0.4, 180, "Geopolitical event"),
            ("economic_data", 0.3, 90, "Economic data release"),
        ]
        
        event_type, max_severity, duration, description = random.choice(event_types)
        severity = random.uniform(-max_severity, max_severity)
        
        # Select affected symbols
        if event_type == "sector_news":
            # Affect same sector
            sectors = list(set(asset.sector for asset in self.assets.values()))
            target_sector = random.choice(sectors)
            affected_symbols = [
                symbol for symbol, asset in self.assets.items()
                if asset.sector == target_sector
            ]
        else:
            # Affect random subset of assets
            n_affected = random.randint(1, min(3, len(self.assets)))
            affected_symbols = random.sample(list(self.assets.keys()), n_affected)
        
        event = MarketEvent(
            event_type=event_type,
            severity=severity,
            duration=duration,
            affected_symbols=affected_symbols,
            description=f"{description} affecting {', '.join(affected_symbols)}"
        )
        
        self.market_events.append(event)
        logger.info(f"Generated market event: {event.description} (severity: {severity:.2f})")
    
    def _is_event_active(self, event: MarketEvent) -> bool:
        """Check if a market event is still active."""
        elapsed = (self.current_time - event.timestamp).total_seconds() / 60  # minutes
        return elapsed < event.duration
    
    def _apply_market_event(self, returns: np.ndarray, event: MarketEvent) -> np.ndarray:
        """Apply market event effects to returns."""
        symbols = list(self.assets.keys())
        
        for i, symbol in enumerate(symbols):
            if symbol in event.affected_symbols:
                # Apply event severity as additional return
                event_impact = event.severity * 0.001  # Scale to reasonable impact
                returns[i] += event_impact
        
        return returns
    
    def _cleanup_expired_events(self) -> None:
        """Remove expired market events."""
        self.market_events = [
            event for event in self.market_events
            if self._is_event_active(event)
        ]
    
    def _update_market_regime(self) -> None:
        """Update overall market sentiment and volatility regime."""
        # Random walk for market sentiment
        sentiment_change = random.gauss(0, 0.1)
        self.market_sentiment = max(-1.0, min(1.0, self.market_sentiment + sentiment_change))
        
        # Random changes to volatility regime
        vol_change = random.gauss(0, 0.05)
        self.volatility_regime = max(0.5, min(2.0, self.volatility_regime + vol_change))
        
        logger.debug(f"Market regime updated: sentiment={self.market_sentiment:.2f}, volatility={self.volatility_regime:.2f}")
    
    def get_current_prices(self) -> Dict[str, float]:
        """Get current prices for all assets."""
        return {symbol: asset.current_price for symbol, asset in self.assets.items()}
    
    def get_market_data(self) -> Dict[str, Any]:
        """Get comprehensive market data."""
        prices = self.get_current_prices()
        
        # Calculate price changes
        price_changes = {}
        for symbol, asset in self.assets.items():
            if len(asset.price_history) >= 2:
                current_price = asset.price_history[-1][1]
                previous_price = asset.price_history[-2][1]
                price_changes[symbol] = (current_price - previous_price) / previous_price
            else:
                price_changes[symbol] = 0.0
        
        # Get volumes
        volumes = {}
        for symbol, asset in self.assets.items():
            if asset.volume_history:
                volumes[symbol] = asset.volume_history[-1][1]
            else:
                volumes[symbol] = 0
        
        # Calculate volatilities (simplified)
        volatilities = {symbol: asset.volatility for symbol, asset in self.assets.items()}
        
        return {
            "timestamp": self.current_time,
            "prices": prices,
            "price_changes": price_changes,
            "volumes": volumes,
            "volatility": volatilities,
            "market_sentiment": self.market_sentiment,
            "volatility_regime": self.volatility_regime,
            "active_events": len(self.market_events),
            "market_open": self._is_market_open(),
        }
    
    def get_asset_history(self, symbol: str, periods: int = 100) -> pd.DataFrame:
        """Get historical data for an asset."""
        if symbol not in self.assets:
            raise ValueError(f"Asset {symbol} not found")
        
        asset = self.assets[symbol]
        
        # Get recent price and volume history
        price_data = asset.price_history[-periods:] if len(asset.price_history) >= periods else asset.price_history
        volume_data = asset.volume_history[-periods:] if len(asset.volume_history) >= periods else asset.volume_history
        
        # Create DataFrame
        df = pd.DataFrame({
            "timestamp": [p[0] for p in price_data],
            "price": [p[1] for p in price_data],
            "volume": [v[1] for v in volume_data[:len(price_data)]],
        })
        
        return df
    
    def inject_market_event(
        self,
        event_type: str,
        severity: float,
        duration: int,
        affected_symbols: List[str],
        description: str
    ) -> None:
        """Manually inject a market event for testing."""
        event = MarketEvent(event_type, severity, duration, affected_symbols, description)
        self.market_events.append(event)
        logger.info(f"Injected market event: {description}")
    
    def get_simulation_status(self) -> Dict[str, Any]:
        """Get current simulation status."""
        return {
            "is_running": self.is_running,
            "current_time": self.current_time,
            "simulation_speed": self.simulation_speed,
            "market_open": self._is_market_open(),
            "total_assets": len(self.assets),
            "active_events": len(self.market_events),
            "market_sentiment": self.market_sentiment,
            "volatility_regime": self.volatility_regime,
        }
