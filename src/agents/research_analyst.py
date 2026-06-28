"""
Research Analyst agent for market research and fundamental analysis.

This agent specializes in gathering and analyzing market information,
company fundamentals, and economic indicators.
"""

import asyncio
from datetime import datetime
from typing import Any, Dict, List, Optional

from .base_agent import BaseAgent, AgentDecision, DecisionStage


class ResearchAnalyst(BaseAgent):
    """
    Research analyst agent focused on market research and fundamental analysis.
    
    Responsible for:
    - Company financial analysis
    - Market trend identification
    - Economic indicator analysis
    - Research report generation
    """
    
    def __init__(self, agent_id: Optional[str] = None, name: Optional[str] = None, **kwargs):
        """Initialize the research analyst agent."""
        super().__init__(agent_id, name or "ResearchAnalyst", **kwargs)
        
        # Research-specific attributes
        self.research_reports: List[Dict[str, Any]] = []
        self.watchlist: List[str] = ["AAPL", "GOOGL", "MSFT", "TSLA", "AMZN"]  # Default watchlist
        self.analysis_history: Dict[str, List[Dict[str, Any]]] = {}
    
    async def _gather_information(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Gather comprehensive market and company information."""
        
        # TODO: Integrate with real data sources
        market_data = context.get("market_data", {})
        economic_data = context.get("economic_data", {})
        
        info = {
            "market_prices": market_data.get("prices", {}),
            "volume_data": market_data.get("volumes", {}),
            "market_cap_data": {},  # TODO: Fetch market cap data
            "earnings_data": {},    # TODO: Fetch earnings data
            "economic_indicators": {
                "gdp_growth": economic_data.get("gdp_growth", 2.1),
                "inflation_rate": economic_data.get("inflation", 3.2),
                "unemployment_rate": economic_data.get("unemployment", 3.7),
                "interest_rates": economic_data.get("fed_rate", 5.25),
            },
            "sector_performance": {},  # TODO: Sector analysis
            "news_sentiment": {},      # TODO: News sentiment analysis
        }
        
        # Simulate gathering company-specific data
        for symbol in self.watchlist:
            info[f"{symbol}_fundamentals"] = {
                "pe_ratio": 25.0,  # Placeholder
                "revenue_growth": 0.15,
                "profit_margin": 0.20,
                "debt_to_equity": 0.30,
            }
        
        return info
    
    async def _analyze_information(self, info_data: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """Perform comprehensive market and fundamental analysis."""
        
        analysis_prompt = f"""
        Perform a comprehensive market analysis based on:
        
        Economic Indicators:
        - GDP Growth: {info_data['economic_indicators']['gdp_growth']}%
        - Inflation: {info_data['economic_indicators']['inflation_rate']}%
        - Unemployment: {info_data['economic_indicators']['unemployment_rate']}%
        - Fed Rate: {info_data['economic_indicators']['interest_rates']}%
        
        Market Data: {info_data.get('market_prices', {})}
        
        Analyze:
        1. Overall market conditions
        2. Sector trends and rotations
        3. Individual stock opportunities
        4. Economic cycle positioning
        5. Risk factors and catalysts
        """
        
        llm_analysis = await self._llm_reasoning(analysis_prompt, context)
        
        analysis = {
            "market_outlook": "neutral",  # bullish, bearish, neutral
            "recommended_sectors": ["technology", "healthcare"],
            "economic_cycle_stage": "mid-cycle",
            "key_risks": [
                "Interest rate volatility",
                "Geopolitical tensions", 
                "Inflation persistence"
            ],
            "investment_themes": [
                "AI and automation",
                "Green energy transition",
                "Digital transformation"
            ],
            "stock_ratings": {},  # Will be populated per stock
            "llm_analysis": llm_analysis,
        }
        
        # Analyze individual stocks
        for symbol in self.watchlist:
            fundamentals = info_data.get(f"{symbol}_fundamentals", {})
            analysis["stock_ratings"][symbol] = self._analyze_stock(symbol, fundamentals)
        
        return analysis
    
    def _analyze_stock(self, symbol: str, fundamentals: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze individual stock fundamentals."""
        pe_ratio = fundamentals.get("pe_ratio", 20)
        revenue_growth = fundamentals.get("revenue_growth", 0.1)
        profit_margin = fundamentals.get("profit_margin", 0.15)
        
        # Simple scoring logic (placeholder)
        score = 0
        if pe_ratio < 20:
            score += 1
        if revenue_growth > 0.1:
            score += 1
        if profit_margin > 0.15:
            score += 1
        
        rating = "hold"
        if score >= 2:
            rating = "buy"
        elif score == 0:
            rating = "sell"
        
        return {
            "rating": rating,
            "target_price": 150.0,  # Placeholder
            "confidence": min(score / 3.0 + 0.3, 0.9),
            "key_factors": [
                f"P/E ratio: {pe_ratio}",
                f"Revenue growth: {revenue_growth:.1%}",
                f"Profit margin: {profit_margin:.1%}"
            ]
        }
    
    async def _form_strategy(self, analysis_data: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """Form research-based investment strategy."""
        
        strategy_prompt = f"""
        Based on the comprehensive market analysis:
        Market Outlook: {analysis_data.get('market_outlook')}
        Recommended Sectors: {analysis_data.get('recommended_sectors')}
        Key Investment Themes: {analysis_data.get('investment_themes')}
        
        Stock Ratings: {analysis_data.get('stock_ratings')}
        
        Formulate an investment strategy including:
        - Portfolio allocation recommendations
        - Sector weightings
        - Individual stock picks
        - Risk management approach
        - Time horizon considerations
        """
        
        llm_strategy = await self._llm_reasoning(strategy_prompt, context)
        
        # Generate portfolio recommendations
        buy_recommendations = [
            symbol for symbol, data in analysis_data.get("stock_ratings", {}).items()
            if data.get("rating") == "buy"
        ]
        
        strategy = {
            "portfolio_allocation": {
                "stocks": 70,
                "bonds": 20,
                "cash": 10,
            },
            "sector_allocation": {
                "technology": 30,
                "healthcare": 20,
                "financials": 15,
                "consumer": 15,
                "industrials": 10,
                "other": 10,
            },
            "stock_recommendations": {
                "buy": buy_recommendations,
                "sell": [s for s, d in analysis_data.get("stock_ratings", {}).items() if d.get("rating") == "sell"],
                "hold": [s for s, d in analysis_data.get("stock_ratings", {}).items() if d.get("rating") == "hold"],
            },
            "time_horizon": "medium",  # short, medium, long
            "risk_level": "moderate",
            "llm_strategy": llm_strategy,
        }
        
        return strategy
    
    async def _assess_risk(self, strategy_data: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """Assess risks of the research-based strategy."""
        
        risk_prompt = f"""
        Assess the risks of this investment strategy:
        Portfolio Allocation: {strategy_data.get('portfolio_allocation')}
        Stock Recommendations: {strategy_data.get('stock_recommendations')}
        Time Horizon: {strategy_data.get('time_horizon')}
        
        Consider:
        - Portfolio concentration risk
        - Market timing risk
        - Sector concentration
        - Economic cycle risks
        """
        
        llm_risk_assessment = await self._llm_reasoning(risk_prompt, context)
        
        # Calculate risk metrics
        stock_recommendations = strategy_data.get("stock_recommendations", {})
        total_stocks = len(stock_recommendations.get("buy", [])) + len(stock_recommendations.get("hold", []))
        
        risk_assessment = {
            "overall_risk": "moderate",
            "diversification_score": min(total_stocks / 10.0, 1.0),  # Better with more stocks
            "sector_concentration_risk": "low",  # Based on sector allocation
            "market_timing_risk": "medium",
            "economic_sensitivity": "medium",
            "key_risk_factors": [
                "Interest rate changes",
                "Economic slowdown",
                "Sector rotation"
            ],
            "risk_mitigation": [
                "Diversified portfolio",
                "Gradual position building",
                "Regular rebalancing"
            ],
            "llm_risk_assessment": llm_risk_assessment,
        }
        
        return risk_assessment
    
    async def _make_execution_decision(self, risk_data: Dict[str, Any], context: Dict[str, Any]) -> AgentDecision:
        """Generate research recommendations and reports."""
        
        # Compile research report
        analysis_context = context.get("analysis", {})
        strategy_context = context.get("strategy", {})
        
        research_report = {
            "report_type": "market_analysis",
            "market_outlook": analysis_context.get("market_outlook", "neutral"),
            "recommendations": strategy_context.get("stock_recommendations", {}),
            # Expose per-stock ratings to downstream agents (includes confidence)
            "stock_ratings": analysis_context.get("stock_ratings", {}),
            "sector_views": strategy_context.get("sector_allocation", {}),
            "risk_assessment": risk_data,
            "key_themes": analysis_context.get("investment_themes", []),
            "confidence": 0.75,
        }
        
        # Store report
        self.research_reports.append({
            "timestamp": datetime.now(),
            "report": research_report,
        })
        
        reasoning = f"Generated market analysis with {analysis_context.get('market_outlook', 'neutral')} outlook. "
        reasoning += f"Recommending {len(strategy_context.get('stock_recommendations', {}).get('buy', []))} stocks for purchase."
        
        return AgentDecision(
            agent_id=self.agent_id,
            timestamp=datetime.now(),
            stage=DecisionStage.EXECUTION,
            decision_data=research_report,
            confidence=0.75,
            reasoning=reasoning
        )
    
    async def generate_research_report(self, symbols: Optional[List[str]] = None) -> Dict[str, Any]:
        """Generate a comprehensive research report."""
        target_symbols = symbols or self.watchlist
        
        context = {
            "target_symbols": target_symbols,
            "report_type": "comprehensive",
        }
        
        decision = await self.process_decision_pipeline(context)
        return decision.decision_data
    
    def get_latest_recommendations(self) -> Dict[str, Any]:
        """Get the latest stock recommendations."""
        if not self.research_reports:
            return {"message": "No research reports available"}
        
        latest_report = self.research_reports[-1]["report"]
        return {
            "timestamp": self.research_reports[-1]["timestamp"],
            "market_outlook": latest_report.get("market_outlook"),
            "recommendations": latest_report.get("recommendations"),
            "confidence": latest_report.get("confidence"),
        }
