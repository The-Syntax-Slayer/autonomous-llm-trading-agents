"""
Market Monitor Agent for real-time market surveillance and event detection.

This agent specializes in monitoring market conditions, detecting anomalies,
and providing real-time market intelligence to other agents.
"""

import asyncio
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

from .base_agent import BaseAgent, AgentDecision, DecisionStage


class MarketMonitor(BaseAgent):
    """
    Market monitoring agent focused on real-time market surveillance.
    
    Responsible for:
    - Real-time price monitoring
    - Market anomaly detection
    - News and event monitoring
    - Market condition assessment
    - Alert generation
    """
    
    def __init__(self, agent_id: Optional[str] = None, name: Optional[str] = None, **kwargs):
        """Initialize the market monitor agent."""
        super().__init__(agent_id, name or "MarketMonitor", **kwargs)
        
        # Monitoring configuration
        self.monitored_symbols = ["AAPL", "GOOGL", "MSFT", "TSLA", "AMZN", "SPY", "QQQ"]
        self.price_change_threshold = 0.05  # 5% price change alert
        self.volume_spike_threshold = 2.0   # 2x average volume
        self.volatility_threshold = 0.30    # 30% volatility threshold
        
        # Market data storage
        self.price_history: Dict[str, List[Dict[str, Any]]] = {}
        self.market_events: List[Dict[str, Any]] = []
        self.market_alerts: List[Dict[str, Any]] = []
        self.market_conditions: Dict[str, Any] = {}
    
    async def _gather_information(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Gather real-time market data and information."""
        
        # TODO: Integrate with real market data feeds
        market_data = context.get("market_data", {})
        news_data = context.get("news_data", {})
        economic_calendar = context.get("economic_calendar", {})
        
        info = {
            "current_prices": market_data.get("prices", {}),
            "price_changes": market_data.get("price_changes", {}),
            "volumes": market_data.get("volumes", {}),
            "volatility": market_data.get("volatility", {}),
            "market_indices": {
                "SPY": market_data.get("prices", {}).get("SPY", 450.0),
                "QQQ": market_data.get("prices", {}).get("QQQ", 380.0),
                "VIX": market_data.get("vix", 20.0),
            },
            "recent_news": news_data.get("headlines", []),
            "economic_events": economic_calendar.get("today", []),
            "market_hours": self._get_market_hours(),
            "timestamp": datetime.now(),
        }
        
        # Simulate real-time data updates
        for symbol in self.monitored_symbols:
            if symbol not in info["current_prices"]:
                info["current_prices"][symbol] = 100.0 + hash(symbol) % 200  # Mock price
            if symbol not in info["price_changes"]:
                info["price_changes"][symbol] = (hash(symbol + str(datetime.now().hour)) % 10 - 5) / 100.0  # Mock change
            if symbol not in info["volumes"]:
                info["volumes"][symbol] = 1000000 + hash(symbol) % 5000000  # Mock volume
        
        return info
    
    def _get_market_hours(self) -> Dict[str, Any]:
        """Get current market hours information."""
        now = datetime.now()
        
        # Simplified market hours (NYSE/NASDAQ)
        market_open = now.replace(hour=9, minute=30, second=0, microsecond=0)
        market_close = now.replace(hour=16, minute=0, second=0, microsecond=0)
        
        is_market_hours = market_open <= now <= market_close and now.weekday() < 5
        
        return {
            "is_open": is_market_hours,
            "next_open": market_open + timedelta(days=1) if not is_market_hours else market_open,
            "next_close": market_close if is_market_hours else market_close + timedelta(days=1),
            "session": "regular" if is_market_hours else "closed",
        }
    
    async def _analyze_information(self, info_data: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze market conditions and detect anomalies."""
        
        analysis_prompt = f"""
        Analyze current market conditions:
        
        Market Indices:
        - SPY: {info_data['market_indices']['SPY']}
        - QQQ: {info_data['market_indices']['QQQ']} 
        - VIX: {info_data['market_indices']['VIX']}
        
        Price Changes: {info_data.get('price_changes', {})}
        Market Status: {info_data['market_hours']['session']}
        Recent News: {len(info_data.get('recent_news', []))} headlines
        
        Assess:
        1. Overall market sentiment
        2. Volatility levels
        3. Unusual trading activity
        4. Market regime (trending, ranging, volatile)
        5. Risk-on vs risk-off sentiment
        """
        
        llm_analysis = await self._llm_reasoning(analysis_prompt, context)
        
        # Detect market anomalies
        anomalies = self._detect_anomalies(info_data)
        
        # Assess market conditions
        market_sentiment = self._assess_market_sentiment(info_data)
        volatility_regime = self._assess_volatility_regime(info_data)
        
        analysis = {
            "market_sentiment": market_sentiment,
            "volatility_regime": volatility_regime,
            "market_stress_level": self._calculate_stress_level(info_data),
            "anomalies_detected": anomalies,
            "trading_activity": self._assess_trading_activity(info_data),
            "sector_rotation": self._detect_sector_rotation(info_data),
            "market_regime": self._determine_market_regime(info_data),
            "risk_sentiment": self._assess_risk_sentiment(info_data),
            "llm_analysis": llm_analysis,
        }
        
        return analysis
    
    def _detect_anomalies(self, info_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Detect market anomalies and unusual activity."""
        anomalies = []
        
        price_changes = info_data.get("price_changes", {})
        volumes = info_data.get("volumes", {})
        
        # Detect large price movements
        for symbol, change in price_changes.items():
            if abs(change) > self.price_change_threshold:
                anomalies.append({
                    "type": "large_price_movement",
                    "symbol": symbol,
                    "change": change,
                    "severity": "high" if abs(change) > 0.10 else "medium",
                    "timestamp": datetime.now(),
                })
        
        # Detect volume spikes (simplified)
        avg_volume = sum(volumes.values()) / len(volumes) if volumes else 1000000
        for symbol, volume in volumes.items():
            if volume > avg_volume * self.volume_spike_threshold:
                anomalies.append({
                    "type": "volume_spike",
                    "symbol": symbol,
                    "volume": volume,
                    "multiple": volume / avg_volume,
                    "severity": "medium",
                    "timestamp": datetime.now(),
                })
        
        # Detect high VIX
        vix = info_data.get("market_indices", {}).get("VIX", 20)
        if vix > 30:
            anomalies.append({
                "type": "high_volatility",
                "vix_level": vix,
                "severity": "high" if vix > 40 else "medium",
                "timestamp": datetime.now(),
            })
        
        return anomalies
    
    def _assess_market_sentiment(self, info_data: Dict[str, Any]) -> str:
        """Assess overall market sentiment."""
        price_changes = info_data.get("price_changes", {})
        vix = info_data.get("market_indices", {}).get("VIX", 20)
        
        # Count positive vs negative moves
        positive_moves = sum(1 for change in price_changes.values() if change > 0)
        total_moves = len(price_changes)
        
        positive_ratio = positive_moves / total_moves if total_moves > 0 else 0.5
        
        if positive_ratio > 0.7 and vix < 20:
            return "bullish"
        elif positive_ratio < 0.3 or vix > 30:
            return "bearish"
        else:
            return "neutral"
    
    def _assess_volatility_regime(self, info_data: Dict[str, Any]) -> str:
        """Assess current volatility regime."""
        vix = info_data.get("market_indices", {}).get("VIX", 20)
        
        if vix < 15:
            return "low"
        elif vix > 30:
            return "high"
        else:
            return "medium"
    
    def _calculate_stress_level(self, info_data: Dict[str, Any]) -> float:
        """Calculate market stress level (0-1)."""
        vix = info_data.get("market_indices", {}).get("VIX", 20)
        anomalies = len(self._detect_anomalies(info_data))
        
        # Simple stress calculation
        vix_stress = min(vix / 50.0, 1.0)  # Normalize VIX
        anomaly_stress = min(anomalies / 10.0, 1.0)  # Normalize anomaly count
        
        return (vix_stress + anomaly_stress) / 2.0
    
    def _assess_trading_activity(self, info_data: Dict[str, Any]) -> Dict[str, Any]:
        """Assess trading activity levels."""
        volumes = info_data.get("volumes", {})
        avg_volume = sum(volumes.values()) / len(volumes) if volumes else 1000000
        
        return {
            "activity_level": "high" if avg_volume > 5000000 else "normal",
            "average_volume": avg_volume,
            "volume_trend": "increasing",  # TODO: Calculate actual trend
        }
    
    def _detect_sector_rotation(self, info_data: Dict[str, Any]) -> Dict[str, Any]:
        """Detect sector rotation patterns."""
        # TODO: Implement actual sector rotation detection
        return {
            "rotation_detected": False,
            "trending_sectors": ["technology"],
            "lagging_sectors": ["utilities"],
        }
    
    def _determine_market_regime(self, info_data: Dict[str, Any]) -> str:
        """Determine current market regime."""
        vix = info_data.get("market_indices", {}).get("VIX", 20)
        price_changes = info_data.get("price_changes", {})
        
        # Simple regime detection
        avg_change = sum(abs(change) for change in price_changes.values()) / len(price_changes) if price_changes else 0
        
        if vix > 25 or avg_change > 0.03:
            return "volatile"
        elif avg_change < 0.01:
            return "ranging"
        else:
            return "trending"
    
    def _assess_risk_sentiment(self, info_data: Dict[str, Any]) -> str:
        """Assess risk-on vs risk-off sentiment."""
        vix = info_data.get("market_indices", {}).get("VIX", 20)
        
        # Simplified risk sentiment
        if vix < 18:
            return "risk_on"
        elif vix > 25:
            return "risk_off"
        else:
            return "neutral"
    
    async def _form_strategy(self, analysis_data: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """Form market monitoring strategy and alert recommendations."""
        
        strategy_prompt = f"""
        Based on market analysis:
        Market Sentiment: {analysis_data.get('market_sentiment')}
        Volatility Regime: {analysis_data.get('volatility_regime')}
        Market Stress: {analysis_data.get('market_stress_level', 0):.2f}
        Anomalies: {len(analysis_data.get('anomalies_detected', []))}
        
        Recommend:
        - Monitoring priorities
        - Alert thresholds
        - Risk level adjustments
        - Market timing considerations
        """
        
        llm_strategy = await self._llm_reasoning(strategy_prompt, context)
        
        anomalies = analysis_data.get("anomalies_detected", [])
        stress_level = analysis_data.get("market_stress_level", 0)
        
        strategy = {
            "monitoring_intensity": "high" if stress_level > 0.5 else "normal",
            "alert_priorities": self._determine_alert_priorities(analysis_data),
            "recommended_actions": [],
            "market_outlook": analysis_data.get("market_sentiment", "neutral"),
            "risk_adjustments": [],
            "timing_recommendations": self._generate_timing_recommendations(analysis_data),
            "llm_strategy": llm_strategy,
        }
        
        # Generate specific recommendations
        if stress_level > 0.7:
            strategy["recommended_actions"].append("Increase monitoring frequency")
            strategy["risk_adjustments"].append("Reduce position sizes")
        
        if len(anomalies) > 3:
            strategy["recommended_actions"].append("Alert other agents of unusual activity")
            strategy["monitoring_intensity"] = "high"
        
        return strategy
    
    def _determine_alert_priorities(self, analysis_data: Dict[str, Any]) -> List[str]:
        """Determine monitoring and alert priorities."""
        priorities = ["price_movements", "volume_spikes"]
        
        if analysis_data.get("volatility_regime") == "high":
            priorities.insert(0, "volatility_alerts")
        
        if analysis_data.get("market_stress_level", 0) > 0.5:
            priorities.insert(0, "market_stress")
        
        return priorities
    
    def _generate_timing_recommendations(self, analysis_data: Dict[str, Any]) -> Dict[str, str]:
        """Generate market timing recommendations."""
        market_regime = analysis_data.get("market_regime", "trending")
        sentiment = analysis_data.get("market_sentiment", "neutral")
        
        recommendations = {
            "entry_timing": "neutral",
            "exit_timing": "neutral",
            "position_sizing": "normal",
        }
        
        if sentiment == "bearish" or market_regime == "volatile":
            recommendations["entry_timing"] = "cautious"
            recommendations["position_sizing"] = "reduced"
        elif sentiment == "bullish" and market_regime == "trending":
            recommendations["entry_timing"] = "favorable"
            recommendations["position_sizing"] = "normal"
        
        return recommendations
    
    async def _assess_risk(self, strategy_data: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """Assess risks of monitoring strategy."""
        
        # Market monitoring strategies are generally low risk
        risk_assessment = {
            "strategy_risk": "low",
            "false_positive_risk": "medium",
            "missed_signal_risk": "low",
            "resource_usage": strategy_data.get("monitoring_intensity", "normal"),
            "approval_status": "approved",
        }
        
        return risk_assessment
    
    async def _make_execution_decision(self, risk_data: Dict[str, Any], context: Dict[str, Any]) -> AgentDecision:
        """Generate market monitoring report and alerts."""
        
        analysis_context = context.get("analysis", {})
        strategy_context = context.get("strategy", {})
        
        market_report = {
            "report_type": "market_monitoring",
            "market_conditions": {
                "sentiment": analysis_context.get("market_sentiment", "neutral"),
                "volatility": analysis_context.get("volatility_regime", "medium"),
                "stress_level": analysis_context.get("market_stress_level", 0),
                "regime": analysis_context.get("market_regime", "trending"),
            },
            "anomalies": analysis_context.get("anomalies_detected", []),
            "alerts": self._generate_market_alerts(analysis_context),
            "recommendations": strategy_context.get("recommended_actions", []),
            "monitoring_status": strategy_context.get("monitoring_intensity", "normal"),
            "timing_guidance": strategy_context.get("timing_recommendations", {}),
        }
        
        # Store market events and alerts
        for anomaly in analysis_context.get("anomalies_detected", []):
            self.market_events.append({
                "timestamp": datetime.now(),
                "event": anomaly,
            })
        
        alerts = market_report.get("alerts", [])
        self.market_alerts.extend(alerts)
        
        reasoning = f"Market monitoring completed. Detected {len(analysis_context.get('anomalies_detected', []))} anomalies. "
        reasoning += f"Market sentiment: {analysis_context.get('market_sentiment', 'neutral')}. "
        reasoning += f"Stress level: {analysis_context.get('market_stress_level', 0):.2f}. "
        reasoning += f"Generated {len(alerts)} alerts."
        
        return AgentDecision(
            agent_id=self.agent_id,
            timestamp=datetime.now(),
            stage=DecisionStage.EXECUTION,
            decision_data=market_report,
            confidence=0.80,
            reasoning=reasoning
        )
    
    def _generate_market_alerts(self, analysis_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Generate market alerts based on analysis."""
        alerts = []
        
        stress_level = analysis_data.get("market_stress_level", 0)
        if stress_level > 0.7:
            alerts.append({
                "type": "high_market_stress",
                "severity": "high",
                "message": f"Market stress level elevated: {stress_level:.2f}",
                "timestamp": datetime.now(),
            })
        
        anomalies = analysis_data.get("anomalies_detected", [])
        for anomaly in anomalies:
            if anomaly.get("severity") == "high":
                alerts.append({
                    "type": "market_anomaly",
                    "severity": "high",
                    "message": f"Market anomaly detected: {anomaly.get('type')}",
                    "details": anomaly,
                    "timestamp": datetime.now(),
                })
        
        return alerts
    
    async def monitor_market_conditions(self) -> Dict[str, Any]:
        """Continuously monitor market conditions."""
        context = {
            "market_data": {},  # TODO: Integrate with real market data
            "news_data": {},
            "economic_calendar": {},
        }
        
        decision = await self.process_decision_pipeline(context)
        return decision.decision_data
    
    def get_market_status(self) -> Dict[str, Any]:
        """Get current market status summary."""
        recent_alerts = self.market_alerts[-5:] if self.market_alerts else []
        recent_events = self.market_events[-10:] if self.market_events else []
        
        return {
            "timestamp": datetime.now(),
            "monitoring_symbols": self.monitored_symbols,
            "recent_alerts": len(recent_alerts),
            "recent_events": len(recent_events),
            "alert_details": recent_alerts,
            "market_hours": self._get_market_hours(),
        }
