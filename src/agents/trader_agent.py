"""
Trader Agent implementation for executing trades in the synthetic market.

This agent specializes in trade execution, order management, and position tracking.
"""

import asyncio
from datetime import datetime
from typing import Any, Dict, List, Optional

from .base_agent import BaseAgent, AgentDecision, DecisionStage


class TraderAgent(BaseAgent):
    """
    Trading agent responsible for executing trades and managing positions.
    
    Focuses on order execution, position sizing, and trade timing.
    """
    
    def __init__(self, agent_id: Optional[str] = None, name: Optional[str] = None, **kwargs):
        """Initialize the trader agent."""
        super().__init__(agent_id, name or "TraderAgent", **kwargs)
        
        # Trading-specific attributes
        self.max_position_size = 1000000  # Maximum position size in USD
        self.max_orders_per_minute = 10
        self.recent_orders: List[Dict[str, Any]] = []
        self.active_positions: Dict[str, Dict[str, Any]] = {}
        # Soft-consensus knobs (can be configured via AgentManager.apply config)
        self.exploration_rate: float = 0.15  # 15% chance to explore off-consensus pick
        self.min_research_confidence: float = 0.5  # prefer ratings above this
        self.size_jitter: float = 0.15  # +/- 15% random jitter on size
    
    async def _gather_information(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Gather trading-relevant information."""
        # TODO: Integrate with market data services
        market_data = context.get("market_data", {})
        portfolio_data = context.get("portfolio", {})
        
        info = {
            "current_prices": market_data.get("prices", {}),
            "volumes": market_data.get("volumes", {}),
            "bid_ask_spreads": market_data.get("spreads", {}),
            "current_positions": portfolio_data.get("positions", {}),
            "available_cash": portfolio_data.get("cash", 0),
            "recent_trades": self.recent_orders[-10:],  # Last 10 orders
        }
        
        return info
    
    async def _analyze_information(self, info_data: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze market conditions and trading opportunities."""
        
        # TODO: Implement LLM-based analysis
        reasoning_prompt = f"""
        Analyze the current market conditions for trading:
        Current prices: {info_data.get('current_prices', {})}
        Available cash: {info_data.get('available_cash', 0)}
        Current positions: {info_data.get('current_positions', {})}
        
        IMPORTANT: This is a trading demonstration. Identify at least ONE strong BUY opportunity from available stocks.
        Focus on growth potential and recommend actionable trades.
        """
        
        llm_analysis = await self._llm_reasoning(reasoning_prompt, context)
        
        # Dynamic market trend analysis for active trading
        import random
        market_data = context.get("market_data", {})
        prices = market_data.get("prices", {})
        
        # Determine trend from observed price changes with a slight positive bias
        changes = market_data.get("price_changes", {})
        avg_change = 0.0
        if changes:
            try:
                avg_change = sum(changes.values()) / max(len(changes), 1)
            except Exception:
                avg_change = 0.0
        if avg_change > 0.001:
            trend_indicator = "bullish"
        elif avg_change < -0.001:
            trend_indicator = "bearish"
        else:
            trend_indicator = "neutral"
        
        analysis = {
            "market_trend": trend_indicator,  # Dynamic trend for active trading
            "volatility_level": random.choice(["low", "medium", "high"]),
            "liquidity_assessment": "good",
            "trading_opportunities": list(prices.keys())[:3] if prices else [],
            "llm_analysis": llm_analysis,
            "technical_indicators": {
                "rsi": random.uniform(30, 70),  # Random but realistic RSI
                "macd": random.uniform(-2, 2),
                "moving_averages": {}
            }
        }
        
        return analysis
    
    async def _form_strategy(self, analysis_data: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """Form trading strategy based on analysis."""
        
        strategy_prompt = f"""
        Based on the market analysis: {analysis_data.get('llm_analysis', '')}
        Market trend: {analysis_data.get('market_trend', 'neutral')}
        
        Formulate a trading strategy including:
        - Which assets to trade
        - Position sizing
        - Entry and exit points
        - Time horizon
        """
        
        llm_strategy = await self._llm_reasoning(strategy_prompt, context)
        
        strategy = {
            "action": "hold",  # buy, sell, hold
            "target_asset": None,
            "target_quantity": 0,
            "target_price": None,
            "stop_loss": None,
            "take_profit": None,
            "time_horizon": "short",  # short, medium, long
            "confidence": 0.5,
            "llm_strategy": llm_strategy,
        }
        
        # Coordinated strategy logic — incorporate Research and Risk inputs
        market_trend = analysis_data.get("market_trend", "neutral")
        market_data = context.get("market_data", {})
        prices = market_data.get("prices", {})
        price_changes = market_data.get("price_changes", {})

        research = context.get("research_recommendations", {})
        risk = context.get("risk_assessments", {})
        coordinator = context.get("coordinator_proposal", {}) or {}

        # Extract buy list and ratings from research if available
        buy_list: List[str] = []
        ratings: Dict[str, Dict[str, Any]] = {}
        try:
            buy_list = list(research.get("recommendations", {}).get("buy", []))
            ratings = research.get("stock_ratings", {}) or {}
        except Exception:
            buy_list = []

        # Filter research picks to tradable symbols with prices
        research_candidates = [s for s in buy_list if s in prices]

        # Prefer coordinator proposals if present
        try:
            coord_syms = [p.get("symbol") for p in (coordinator.get("proposals", []) or []) if isinstance(p, dict)]
            coord_syms = [s for s in coord_syms if s and s in prices]
            if coord_syms:
                # Keep intersection; if empty, still use research
                intersection = [s for s in research_candidates if s in coord_syms]
                research_candidates = intersection or research_candidates
        except Exception:
            pass

        # Avoid symbols risk manager suggests reducing
        try:
            adjustments = risk.get("position_adjustments", {}) or {}
            research_candidates = [s for s in research_candidates if not (
                isinstance(adjustments.get(s), dict) and adjustments.get(s, {}).get("action") == "reduce"
            )]
        except Exception:
            pass

        # Rank candidates by a blend of momentum and research confidence
        def rank_symbol(symbol: str) -> float:
            momentum = price_changes.get(symbol, 0.0)
            conf = 0.0
            r = ratings.get(symbol, {})
            if isinstance(r, dict):
                conf = float(r.get("confidence", 0.0) or 0.0)
            return momentum + 0.05 * conf

        chosen_asset: Optional[str] = None
        import random as _rnd
        if research_candidates:
            # Soft-consensus: with small probability, explore a different research pick
            if _rnd.random() < self.exploration_rate and len(research_candidates) > 1:
                # pick one of the top 2-3 candidates randomly
                sorted_cands = sorted(research_candidates, key=rank_symbol, reverse=True)
                pool = sorted_cands[: min(3, len(sorted_cands))]
                chosen_asset = _rnd.choice(pool)
            else:
                chosen_asset = max(research_candidates, key=rank_symbol)
        elif prices:
            volumes = market_data.get("volumes", {})
            if volumes:
                chosen_asset = max(volumes.items(), key=lambda x: x[1])[0]
            else:
                chosen_asset = list(prices.keys())[0]

        # Decide action based on market trend and selected asset
        if chosen_asset:
            current_price = prices.get(chosen_asset, 100)
            portfolio_value = context.get("portfolio", {}).get("total_value", 1000000)
            cash = context.get("portfolio", {}).get("cash", portfolio_value)
            # Target a smaller per-trade allocation (~3%), add a bit of human-like jitter
            base_target = min(cash * 0.25, portfolio_value * 0.03)
            jitter = 1.0 + _rnd.uniform(-self.size_jitter, self.size_jitter)
            target_position_value = max(0.0, base_target * jitter)
            target_quantity = max(1, int(target_position_value / max(current_price, 0.01)))

            if market_trend in ["bullish", "neutral"] and target_quantity > 0:
                # Downweight action if research confidence is too low
                r_conf = 0.0
                r_meta = ratings.get(chosen_asset, {}) if isinstance(ratings, dict) else {}
                if isinstance(r_meta, dict):
                    r_conf = float(r_meta.get("confidence", 0.0) or 0.0)
                if r_conf < self.min_research_confidence:
                    strategy["confidence"] = min(strategy["confidence"], 0.55)

                strategy.update({
                    "action": "buy",
                    "target_asset": chosen_asset,
                    "target_quantity": target_quantity,
                    "target_price": current_price,
                    "confidence": 0.7 if market_trend == "bullish" else 0.6
                })
            elif market_trend == "bearish" and len(context.get("portfolio", {}).get("positions", {})) > 0:
                # Sell the weakest position by recent momentum
                portfolio_positions = context.get("portfolio", {}).get("positions", {})
                if portfolio_positions:
                    weakest = min(portfolio_positions.keys(), key=lambda s: price_changes.get(s, 0.0))
                    sell_quantity = portfolio_positions[weakest].get("quantity", 0)
                    if sell_quantity > 0:
                        strategy.update({
                            "action": "sell",
                            "target_asset": weakest,
                            "target_quantity": sell_quantity,
                            "target_price": prices.get(weakest, current_price),
                            "confidence": 0.65
                        })
        
        return strategy
    
    async def _assess_risk(self, strategy_data: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """Assess risks of the proposed trading strategy."""
        
        risk_prompt = f"""
        Assess the risks of this trading strategy:
        Action: {strategy_data.get('action', 'hold')}
        Asset: {strategy_data.get('target_asset')}
        Quantity: {strategy_data.get('target_quantity', 0)}
        
        Consider market risk, liquidity risk, and position concentration.
        """
        
        llm_risk_assessment = await self._llm_reasoning(risk_prompt, context)
        
        # Calculate risk metrics
        portfolio_data = context.get("portfolio", {})
        portfolio_value = portfolio_data.get("total_value", 1000000)
        current_exposure = sum(pos.get("value", 0) for pos in portfolio_data.get("positions", {}).values())
        target_price = strategy_data.get("target_price")
        if target_price is None:
            target_price = 100  # fallback default
        proposed_value = strategy_data.get("target_quantity", 0) * target_price
        
        risk_assessment = {
            "risk_level": "medium",  # low, medium, high
            "max_loss_estimate": proposed_value * 0.1,  # 10% max loss estimate
            "position_concentration": (proposed_value / portfolio_value) * 100,  # % of total portfolio
            "liquidity_risk": "low",
            "market_risk": "medium",
            "approved": True,  # Will be set based on risk thresholds
            "llm_risk_assessment": llm_risk_assessment,
        }
        
        # Risk approval logic - allow up to 20% per position
        if risk_assessment["position_concentration"] > 20:  # More than 20% in single position
            risk_assessment["approved"] = False
            risk_assessment["rejection_reason"] = f"Position concentration too high: {risk_assessment['position_concentration']:.1f}%"
        
        if proposed_value > self.max_position_size:
            risk_assessment["approved"] = False
            risk_assessment["rejection_reason"] = "Position size exceeds limit"

        # Respect RiskManager aggregated approval if available
        risk_ctx = context.get("risk_assessments", {}) or {}
        approval_status = risk_ctx.get("approval_status")
        if approval_status and str(approval_status).lower() not in ("approved", "approve", "ok"):
            risk_assessment["approved"] = False
            risk_assessment["rejection_reason"] = f"Risk manager status: {approval_status}"
        
        return risk_assessment
    
    async def _make_execution_decision(self, risk_data: Dict[str, Any], context: Dict[str, Any]) -> AgentDecision:
        """Make final execution decision based on risk assessment."""
        
        if not risk_data.get("approved", False):
            decision_data = {
                "action": "reject",
                "reason": risk_data.get("rejection_reason", "Risk assessment failed"),
                "original_strategy": context.get("strategy", {}),
            }
            reasoning = f"Trade rejected: {risk_data.get('rejection_reason', 'Unknown risk')}"
            confidence = 0.9
        else:
            # Extract strategy data from previous stages
            strategy_context = context.get("strategy", {})
            decision_data = {
                "action": strategy_context.get("action", "hold"),
                "asset": strategy_context.get("target_asset"),
                "quantity": strategy_context.get("target_quantity", 0),
                "order_type": "market",  # market, limit, stop
                "price": strategy_context.get("target_price"),
                "risk_metrics": risk_data,
            }
            reasoning = f"Executing {decision_data['action']} order for {decision_data['quantity']} shares of {decision_data['asset']}"
            confidence = strategy_context.get("confidence", 0.5)
        
        return AgentDecision(
            agent_id=self.agent_id,
            timestamp=datetime.now(),
            stage=DecisionStage.EXECUTION,
            decision_data=decision_data,
            confidence=confidence,
            reasoning=reasoning
        )
    
    async def execute_trade(self, decision: AgentDecision) -> Dict[str, Any]:
        """
        Execute the trading decision.
        
        TODO: Integrate with market simulator for actual execution
        """
        if decision.decision_data.get("action") == "reject":
            return {"status": "rejected", "reason": decision.decision_data.get("reason")}
        
        # Simulate trade execution
        trade_result = {
            "trade_id": f"trade_{len(self.recent_orders) + 1}",
            "status": "executed",
            "asset": decision.decision_data.get("asset"),
            "quantity": decision.decision_data.get("quantity"),
            "price": decision.decision_data.get("price", 100.0),  # Mock price
            "timestamp": datetime.now(),
            "fees": 5.0,  # Mock trading fee
        }
        
        self.recent_orders.append(trade_result)
        
        return trade_result
    
    def get_trading_performance(self) -> Dict[str, Any]:
        """Get trading performance metrics."""
        total_trades = len(self.recent_orders)
        total_fees = sum(trade.get("fees", 0) for trade in self.recent_orders)
        
        return {
            "total_trades": total_trades,
            "total_fees": total_fees,
            "active_positions": len(self.active_positions),
            "recent_performance": "TODO: Calculate P&L",
        }
