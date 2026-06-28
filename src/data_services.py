"""
Data Services module for fetching and preprocessing market data.

This module handles data acquisition from various sources, data cleaning,
and providing standardized data feeds to trading agents.
"""

import asyncio
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

import pandas as pd
import numpy as np
from loguru import logger


class DataFeed:
    """Base class for data feeds."""
    
    def __init__(self, name: str):
        self.name = name
        self.is_active = False
        self.last_update = None
    
    async def start(self) -> None:
        """Start the data feed."""
        self.is_active = True
        self.last_update = datetime.now()
    
    async def stop(self) -> None:
        """Stop the data feed."""
        self.is_active = False
    
    async def get_data(self) -> Dict[str, Any]:
        """Get data from the feed."""
        raise NotImplementedError


class SimulatedDataFeed(DataFeed):
    """Simulated data feed for testing."""
    
    def __init__(self, symbols: List[str]):
        super().__init__("SimulatedFeed")
        self.symbols = symbols
        self.data_cache: Dict[str, Any] = {}
    
    async def get_data(self) -> Dict[str, Any]:
        """Generate simulated market data."""
        if not self.is_active:
            return {}
        
        data = {
            "timestamp": datetime.now(),
            "prices": {},
            "volumes": {},
            "bid_ask": {},
        }
        
        # Generate mock data for each symbol
        for symbol in self.symbols:
            # Mock price (with some randomness)
            base_price = 100 + hash(symbol) % 300
            noise = np.random.normal(0, 5)
            data["prices"][symbol] = max(base_price + noise, 1.0)
            
            # Mock volume
            data["volumes"][symbol] = np.random.lognormal(12, 1)  # ~200k average
            
            # Mock bid-ask spread
            price = data["prices"][symbol]
            spread = price * 0.001  # 0.1% spread
            data["bid_ask"][symbol] = {
                "bid": price - spread/2,
                "ask": price + spread/2,
                "spread": spread
            }
        
        self.data_cache = data
        self.last_update = datetime.now()
        return data


class HistoricalDataProvider:
    """Provider for historical market data."""
    
    def __init__(self):
        self.data_cache: Dict[str, pd.DataFrame] = {}
        
    async def get_historical_data(
        self,
        symbol: str,
        start_date: datetime,
        end_date: datetime,
        interval: str = "1m"
    ) -> pd.DataFrame:
        """
        Get historical data for a symbol.
        
        TODO: Integrate with real data sources (Yahoo Finance, Alpha Vantage, etc.)
        """
        # Generate mock historical data
        periods = self._calculate_periods(start_date, end_date, interval)
        
        # Create time series
        timestamps = pd.date_range(start=start_date, end=end_date, periods=periods)
        
        # Generate realistic price series (geometric Brownian motion)
        initial_price = 100 + hash(symbol) % 200
        returns = np.random.normal(0.0001, 0.02, len(timestamps))  # Daily returns
        prices = [initial_price]
        
        for ret in returns[1:]:
            new_price = prices[-1] * (1 + ret)
            prices.append(max(new_price, 1.0))  # Prevent negative prices
        
        # Generate volumes
        volumes = np.random.lognormal(12, 0.5, len(timestamps))
        
        # Create OHLC data
        df = pd.DataFrame({
            "timestamp": timestamps,
            "open": prices,
            "high": [p * np.random.uniform(1.0, 1.02) for p in prices],
            "low": [p * np.random.uniform(0.98, 1.0) for p in prices],
            "close": prices,
            "volume": volumes,
        })
        
        # Cache the data
        cache_key = f"{symbol}_{start_date}_{end_date}_{interval}"
        self.data_cache[cache_key] = df
        
        return df
    
    def _calculate_periods(self, start_date: datetime, end_date: datetime, interval: str) -> int:
        """Calculate number of periods between dates."""
        duration = end_date - start_date
        
        if interval == "1m":
            return int(duration.total_seconds() / 60)
        elif interval == "1h":
            return int(duration.total_seconds() / 3600)
        elif interval == "1d":
            return duration.days
        else:
            return 100  # Default


class EconomicDataProvider:
    """Provider for economic indicators and fundamental data."""
    
    def __init__(self):
        self.indicators_cache: Dict[str, Any] = {}
    
    async def get_economic_indicators(self) -> Dict[str, Any]:
        """
        Get current economic indicators.
        
        TODO: Integrate with FRED, BLS, etc.
        """
        # Mock economic data
        indicators = {
            "gdp_growth": np.random.normal(2.5, 0.5),
            "inflation_rate": np.random.normal(3.0, 0.3),
            "unemployment_rate": np.random.normal(3.8, 0.2),
            "fed_funds_rate": np.random.normal(5.25, 0.25),
            "consumer_confidence": np.random.normal(100, 10),
            "housing_starts": np.random.normal(1300, 100),
            "retail_sales_growth": np.random.normal(0.5, 0.3),
            "industrial_production": np.random.normal(0.2, 0.4),
        }
        
        # Ensure realistic bounds
        indicators["inflation_rate"] = max(0, indicators["inflation_rate"])
        indicators["unemployment_rate"] = max(0, min(15, indicators["unemployment_rate"]))
        indicators["fed_funds_rate"] = max(0, min(10, indicators["fed_funds_rate"]))
        
        self.indicators_cache = {
            "timestamp": datetime.now(),
            "indicators": indicators
        }
        
        return self.indicators_cache
    
    async def get_company_fundamentals(self, symbol: str) -> Dict[str, Any]:
        """
        Get company fundamental data.
        
        TODO: Integrate with financial data APIs
        """
        # Mock fundamental data
        fundamentals = {
            "symbol": symbol,
            "market_cap": np.random.lognormal(20, 2),  # ~$500M average
            "pe_ratio": np.random.uniform(10, 40),
            "revenue": np.random.lognormal(18, 1),  # ~$65M average
            "revenue_growth": np.random.normal(0.15, 0.2),
            "profit_margin": np.random.uniform(0.05, 0.30),
            "debt_to_equity": np.random.uniform(0.1, 1.5),
            "return_on_equity": np.random.uniform(0.05, 0.25),
            "dividend_yield": np.random.uniform(0, 0.05),
            "book_value": np.random.uniform(10, 100),
            "earnings_per_share": np.random.uniform(1, 15),
        }
        
        return fundamentals


class NewsDataProvider:
    """Provider for news and sentiment data."""
    
    def __init__(self):
        self.news_cache: List[Dict[str, Any]] = []
        
    async def get_latest_news(self, symbols: Optional[List[str]] = None) -> List[Dict[str, Any]]:
        """
        Get latest news headlines and sentiment.
        
        TODO: Integrate with news APIs (NewsAPI, Bloomberg, etc.)
        """
        # Mock news headlines
        news_templates = [
            "{company} reports strong quarterly earnings",
            "{company} announces new product launch",
            "Analyst upgrades {company} price target",
            "{company} faces regulatory scrutiny",
            "Market volatility affects {company} trading",
            "{company} CEO discusses future strategy",
            "Industry trends benefit {company}",
            "{company} stock hits new highs",
        ]
        
        company_names = {
            "AAPL": "Apple Inc.",
            "GOOGL": "Alphabet Inc.",
            "MSFT": "Microsoft Corp.",
            "TSLA": "Tesla Inc.",
            "AMZN": "Amazon.com Inc.",
        }
        
        news = []
        target_symbols = symbols or list(company_names.keys())
        
        # Generate 3-5 news items
        for _ in range(np.random.randint(3, 6)):
            symbol = np.random.choice(target_symbols)
            company = company_names.get(symbol, f"{symbol} Corp.")
            
            headline = np.random.choice(news_templates).format(company=company)
            sentiment = np.random.uniform(-1, 1)  # -1 (negative) to 1 (positive)
            
            news_item = {
                "headline": headline,
                "symbol": symbol,
                "timestamp": datetime.now() - timedelta(minutes=np.random.randint(0, 120)),
                "sentiment": sentiment,
                "relevance": np.random.uniform(0.5, 1.0),
                "source": np.random.choice(["Reuters", "Bloomberg", "CNBC", "WSJ"]),
            }
            
            news.append(news_item)
        
        # Sort by timestamp (newest first)
        news.sort(key=lambda x: x["timestamp"], reverse=True)
        
        self.news_cache = news
        return news


class DataServices:
    """
    Central data services coordinator.
    
    Manages multiple data feeds and provides unified data access to agents.
    """
    
    def __init__(self):
        """Initialize data services."""
        self.data_feeds: Dict[str, DataFeed] = {}
        self.historical_provider = HistoricalDataProvider()
        self.economic_provider = EconomicDataProvider()
        self.news_provider = NewsDataProvider()
        
        self.is_running = False
        self.update_interval = 60  # seconds
        
        # Data cache
        self.latest_market_data: Dict[str, Any] = {}
        self.latest_economic_data: Dict[str, Any] = {}
        self.latest_news: List[Dict[str, Any]] = []
        
        logger.info("Data Services initialized")
    
    async def start(self) -> None:
        """Start data services."""
        self.is_running = True
        
        # Start all data feeds
        for feed in self.data_feeds.values():
            await feed.start()
        
        # Start data update loop
        asyncio.create_task(self._data_update_loop())
        
        logger.info("Data Services started")
    
    async def stop(self) -> None:
        """Stop data services."""
        self.is_running = False
        
        # Stop all data feeds
        for feed in self.data_feeds.values():
            await feed.stop()
        
        logger.info("Data Services stopped")
    
    def add_data_feed(self, feed: DataFeed) -> None:
        """Add a data feed."""
        self.data_feeds[feed.name] = feed
        logger.info(f"Added data feed: {feed.name}")
    
    def setup_default_feeds(self, symbols: List[str]) -> None:
        """Set up default data feeds."""
        # Add simulated market data feed
        sim_feed = SimulatedDataFeed(symbols)
        self.add_data_feed(sim_feed)
    
    async def _data_update_loop(self) -> None:
        """Background data update loop."""
        while self.is_running:
            try:
                # Update market data from feeds
                await self._update_market_data()
                
                # Update economic data (less frequently)
                if np.random.random() < 0.1:  # 10% chance per update
                    await self._update_economic_data()
                
                # Update news data
                if np.random.random() < 0.2:  # 20% chance per update
                    await self._update_news_data()
                
            except Exception as e:
                logger.error(f"Error in data update loop: {e}")
            
            await asyncio.sleep(self.update_interval)
    
    async def _update_market_data(self) -> None:
        """Update market data from all feeds."""
        combined_data = {
            "timestamp": datetime.now(),
            "prices": {},
            "volumes": {},
            "bid_ask": {},
        }
        
        # Collect data from all active feeds
        for feed in self.data_feeds.values():
            if feed.is_active:
                try:
                    feed_data = await feed.get_data()
                    
                    # Merge data
                    if "prices" in feed_data:
                        combined_data["prices"].update(feed_data["prices"])
                    if "volumes" in feed_data:
                        combined_data["volumes"].update(feed_data["volumes"])
                    if "bid_ask" in feed_data:
                        combined_data["bid_ask"].update(feed_data["bid_ask"])
                        
                except Exception as e:
                    logger.error(f"Error updating data from feed {feed.name}: {e}")
        
        self.latest_market_data = combined_data
    
    async def _update_economic_data(self) -> None:
        """Update economic indicators."""
        try:
            self.latest_economic_data = await self.economic_provider.get_economic_indicators()
        except Exception as e:
            logger.error(f"Error updating economic data: {e}")
    
    async def _update_news_data(self) -> None:
        """Update news data."""
        try:
            symbols = list(self.latest_market_data.get("prices", {}).keys())
            self.latest_news = await self.news_provider.get_latest_news(symbols)
        except Exception as e:
            logger.error(f"Error updating news data: {e}")
    
    async def get_market_data(self) -> Dict[str, Any]:
        """Get latest market data."""
        return self.latest_market_data.copy()
    
    async def get_economic_data(self) -> Dict[str, Any]:
        """Get latest economic data."""
        return self.latest_economic_data.copy()
    
    async def get_news_data(self) -> List[Dict[str, Any]]:
        """Get latest news data."""
        return self.latest_news.copy()
    
    async def get_historical_data(
        self,
        symbol: str,
        start_date: datetime,
        end_date: datetime,
        interval: str = "1d"
    ) -> pd.DataFrame:
        """Get historical data for a symbol."""
        return await self.historical_provider.get_historical_data(
            symbol, start_date, end_date, interval
        )
    
    async def get_company_fundamentals(self, symbol: str) -> Dict[str, Any]:
        """Get company fundamental data."""
        return await self.economic_provider.get_company_fundamentals(symbol)
    
    async def get_comprehensive_data(self, symbols: Optional[List[str]] = None) -> Dict[str, Any]:
        """Get comprehensive data package for agents."""
        # Filter market data by symbols if specified
        market_data = await self.get_market_data()
        if symbols:
            filtered_market_data = {
                "timestamp": market_data.get("timestamp"),
                "prices": {s: market_data.get("prices", {}).get(s) for s in symbols if s in market_data.get("prices", {})},
                "volumes": {s: market_data.get("volumes", {}).get(s) for s in symbols if s in market_data.get("volumes", {})},
                "bid_ask": {s: market_data.get("bid_ask", {}).get(s) for s in symbols if s in market_data.get("bid_ask", {})},
            }
            market_data = filtered_market_data
        
        return {
            "market_data": market_data,
            "economic_data": await self.get_economic_data(),
            "news_data": await self.get_news_data(),
            "timestamp": datetime.now(),
        }
    
    def get_data_status(self) -> Dict[str, Any]:
        """Get data services status."""
        feed_status = {}
        for name, feed in self.data_feeds.items():
            feed_status[name] = {
                "active": feed.is_active,
                "last_update": feed.last_update,
            }
        
        return {
            "is_running": self.is_running,
            "update_interval": self.update_interval,
            "active_feeds": len([f for f in self.data_feeds.values() if f.is_active]),
            "total_feeds": len(self.data_feeds),
            "feeds": feed_status,
            "last_market_update": self.latest_market_data.get("timestamp"),
            "last_economic_update": self.latest_economic_data.get("timestamp"),
            "recent_news_count": len(self.latest_news),
        }
