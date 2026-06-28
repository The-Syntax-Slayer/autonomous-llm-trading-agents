"""
Risk Manager agent for portfolio risk assessment and management.

This agent specializes in monitoring and managing investment risks including
market risk, liquidity risk, correlation risk, and concentration risk.
"""

import asyncio
from datetime import datetime
from typing import Any, Dict, List, Optional

from .base_agent import BaseAgent, AgentDecision, DecisionStage


class RiskManager(BaseAgent):
    """
    Risk management agent focused on portfolio risk assessment and control.
    
    Responsible for:
    - Portfolio risk monitoring
    - Position size limits
    - Stress testing
    - Risk reporting
    - Emergency risk controls
    """
    
    def __init__(self, agent_id: Optional[str] = None, name: Optional[str] = None, **kwargs):
        """Initialize the risk manager agent."""
        super().__init__(agent_id, name or "RiskManager", **kwargs)
        
        # Risk management parameters
        self.max_portfolio_risk = 0.20  # 20% max portfolio volatility
        self.max_position_weight = 0.10  # 10% max single position
        self.max_sector_weight = 0.30   # 30% max sector concentration
        self.var_confidence = 0.95      # 95% VaR confidence level
        
        # Risk monitoring data
        self.risk_alerts: List[Dict[str, Any]] = []
        self.risk_reports: List[Dict[str, Any]] = []
        self.position_limits: Dict[str, float] = {}
    
    async def _gather_information(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Gather portfolio and market data for risk assessment."""
        
        portfolio_data = context.get("portfolio", {})
        market_data = context.get("market_data", {})
        
        info = {
            "portfolio_positions": portfolio_data.get("positions", {}),
            "portfolio_value": portfolio_data.get("total_value", 0),
            "cash_position": portfolio_data.get("cash", 0),
            "market_prices": market_data.get("prices", {}),
            "market_volatility": market_data.get("volatility", {}),
            "correlations": market_data.get("correlations", {}),
            "sector_exposures": self._calculate_sector_exposures(portfolio_data),
            "recent_trades": context.get("recent_trades", []),
        }
        
        return info
    
    def _calculate_sector_exposures(self, portfolio_data: Dict[str, Any]) -> Dict[str, float]:
        """Calculate portfolio exposure by sector."""
        # TODO: Implement actual sector mapping
        positions = portfolio_data.get("positions", {})
        total_value = portfolio_data.get("total_value", 1)
        
        # Mock sector mapping
        sector_map = {
            "AAPL": "technology",
            "GOOGL": "technology", 
            "MSFT": "technology",
            "TSLA": "automotive",
            "AMZN": "consumer",
        }
        
        sector_exposures = {}
        for symbol, position in positions.items():
            sector = sector_map.get(symbol, "other")
            position_value = position.get("value", 0)
            weight = position_value / total_value
            sector_exposures[sector] = sector_exposures.get(sector, 0) + weight
        
        return sector_exposures
    
    async def _analyze_information(self, info_data: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze portfolio risk metrics and exposures."""
        
        risk_analysis_prompt = f"""
        Analyze the portfolio risk profile:
        
        Portfolio Value: ${info_data.get('portfolio_value', 0):,.2f}
        Cash Position: ${info_data.get('cash_position', 0):,.2f}
        
        Sector Exposures: {info_data.get('sector_exposures', {})}
        Market Volatility: {info_data.get('market_volatility', {})}
        
        Assess:
        1. Portfolio concentration risks
        2. Market risk exposure
        3. Liquidity risks
        4. Correlation risks
        5. Stress test scenarios
        """
        
        llm_analysis = await self._llm_reasoning(risk_analysis_prompt, context)
        
        # Calculate risk metrics
        portfolio_positions = info_data.get("portfolio_positions", {})
        portfolio_value = info_data.get("portfolio_value", 1)
        
        analysis = {
            "portfolio_volatility": self._calculate_portfolio_volatility(portfolio_positions, info_data),
            "value_at_risk": self._calculate_var(portfolio_positions, info_data),
            "position_concentrations": self._calculate_position_weights(portfolio_positions, portfolio_value),
            "sector_concentrations": info_data.get("sector_exposures", {}),
            "liquidity_score": self._assess_liquidity(portfolio_positions, info_data),
            "correlation_risks": self._assess_correlation_risk(portfolio_positions, info_data),
            "stress_test_results": self._run_stress_tests(portfolio_positions, info_data),
            "risk_alerts": self._generate_risk_alerts(portfolio_positions, info_data),
            "llm_analysis": llm_analysis,
        }
        
        return analysis
    
    def _calculate_portfolio_volatility(self, positions: Dict[str, Any], info_data: Dict[str, Any]) -> float:
        """Calculate portfolio volatility estimate."""
        # Simplified volatility calculation
        # TODO: Implement proper covariance matrix calculation
        
        volatilities = info_data.get("market_volatility", {})
        weights = self._calculate_position_weights(positions, info_data.get("portfolio_value", 1))
        
        # Simple weighted average (ignoring correlations for now)
        portfolio_vol = sum(
            weights.get(symbol, 0) * volatilities.get(symbol, 0.20)
            for symbol in positions.keys()
        )
        
        return portfolio_vol
    
    def _calculate_var(self, positions: Dict[str, Any], info_data: Dict[str, Any]) -> float:
        """Calculate Value at Risk (VaR)."""
        portfolio_value = info_data.get("portfolio_value", 0)
        portfolio_vol = self._calculate_portfolio_volatility(positions, info_data)
        
        # 95% VaR assuming normal distribution
        z_score = 1.645  # 95% confidence
        var = portfolio_value * portfolio_vol * z_score
        
        return var
    
    def _calculate_position_weights(self, positions: Dict[str, Any], portfolio_value: float) -> Dict[str, float]:
        """Calculate position weights as percentage of portfolio."""
        if portfolio_value == 0:
            return {}
        
        weights = {}
        for symbol, position in positions.items():
            position_value = position.get("value", 0)
            weights[symbol] = position_value / portfolio_value
        
        return weights
    
    def _assess_liquidity(self, positions: Dict[str, Any], info_data: Dict[str, Any]) -> float:
        """Assess portfolio liquidity score (0-1)."""
        # TODO: Implement based on actual trading volumes and market cap
        # For now, return mock score
        return 0.8
    
    def _assess_correlation_risk(self, positions: Dict[str, Any], info_data: Dict[str, Any]) -> Dict[str, Any]:
        """Assess correlation risks between positions."""
        correlations = info_data.get("correlations", {})
        
        # TODO: Implement proper correlation risk analysis
        return {
            "average_correlation": 0.6,  # Mock value
            "max_correlation": 0.85,
            "correlation_clusters": ["tech_cluster"],
        }
    
    def _run_stress_tests(self, positions: Dict[str, Any], info_data: Dict[str, Any]) -> Dict[str, Any]:
        """Run stress test scenarios."""
        portfolio_value = info_data.get("portfolio_value", 0)
        
        # Define stress scenarios
        scenarios = {
            "market_crash": -0.30,      # 30% market decline
            "sector_rotation": -0.15,   # 15% tech decline
            "interest_rate_shock": -0.10, # 10% rate-sensitive decline
            "liquidity_crisis": -0.20,  # 20% liquidity-driven decline
        }
        
        stress_results = {}
        for scenario, shock in scenarios.items():
            estimated_loss = portfolio_value * abs(shock)
            stress_results[scenario] = {
                "estimated_loss": estimated_loss,
                "portfolio_impact": shock,
                "probability": "low",  # TODO: Estimate scenario probabilities
            }
        
        return stress_results
    
    def _generate_risk_alerts(self, positions: Dict[str, Any], info_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Generate risk alerts based on thresholds."""
        alerts = []
        
        # Check position concentration
        position_weights = self._calculate_position_weights(positions, info_data.get("portfolio_value", 1))
        for symbol, weight in position_weights.items():
            if weight > self.max_position_weight:
                alerts.append({
                    "type": "position_concentration",
                    "severity": "high",
                    "message": f"Position {symbol} exceeds {self.max_position_weight:.1%} limit: {weight:.1%}",
                    "symbol": symbol,
                    "current_weight": weight,
                    "limit": self.max_position_weight,
                })
        
        # Check sector concentration
        sector_exposures = info_data.get("sector_exposures", {})
        for sector, weight in sector_exposures.items():
            if weight > self.max_sector_weight:
                alerts.append({
                    "type": "sector_concentration",
                    "severity": "medium",
                    "message": f"Sector {sector} exceeds {self.max_sector_weight:.1%} limit: {weight:.1%}",
                    "sector": sector,
                    "current_weight": weight,
                    "limit": self.max_sector_weight,
                })
        
        # Check portfolio volatility
        portfolio_vol = self._calculate_portfolio_volatility(positions, info_data)
        if portfolio_vol > self.max_portfolio_risk:
            alerts.append({
                "type": "portfolio_volatility",
                "severity": "high",
                "message": f"Portfolio volatility {portfolio_vol:.1%} exceeds {self.max_portfolio_risk:.1%} limit",
                "current_volatility": portfolio_vol,
                "limit": self.max_portfolio_risk,
            })
        
        return alerts
    
    async def _form_strategy(self, analysis_data: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """Form risk management strategy and recommendations."""
        
        strategy_prompt = f"""
        Based on the risk analysis:
        Portfolio Volatility: {analysis_data.get('portfolio_volatility', 0):.1%}
        Value at Risk: ${analysis_data.get('value_at_risk', 0):,.2f}
        Risk Alerts: {len(analysis_data.get('risk_alerts', []))} alerts
        
        Recommend risk management actions:
        - Position adjustments
        - Hedging strategies
        - Portfolio rebalancing
        - Risk limit adjustments
        """
        
        llm_strategy = await self._llm_reasoning(strategy_prompt, context)
        
        risk_alerts = analysis_data.get("risk_alerts", [])
        
        strategy = {
            "risk_actions": [],
            "position_adjustments": {},
            "hedging_recommendations": [],
            "rebalancing_needed": len(risk_alerts) > 0,
            "emergency_measures": [],
            "risk_budget_utilization": analysis_data.get("portfolio_volatility", 0) / self.max_portfolio_risk,
            "llm_strategy": llm_strategy,
        }
        
        # Generate specific recommendations based on alerts
        for alert in risk_alerts:
            if alert["type"] == "position_concentration":
                strategy["position_adjustments"][alert["symbol"]] = {
                    "action": "reduce",
                    "target_weight": self.max_position_weight * 0.8,  # 80% of limit
                    "reason": "Position concentration risk",
                }
                strategy["risk_actions"].append(f"Reduce {alert['symbol']} position")
            
            elif alert["type"] == "portfolio_volatility":
                strategy["risk_actions"].append("Reduce overall portfolio risk")
                strategy["emergency_measures"].append("Consider defensive hedging")
        
        return strategy
    
    async def _assess_risk(self, strategy_data: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """Assess the risk management strategy itself."""
        
        # Risk management strategies should generally be approved unless extreme
        risk_assessment = {
            "strategy_risk": "low",
            "implementation_complexity": "medium",
            "expected_effectiveness": "high",
            "potential_drawbacks": [
                "Reduced upside potential",
                "Transaction costs",
                "Market timing risk"
            ],
            "approval_status": "approved",
            "priority_level": "high" if strategy_data.get("emergency_measures") else "medium",
        }
        
        return risk_assessment
    
    async def _make_execution_decision(self, risk_data: Dict[str, Any], context: Dict[str, Any]) -> AgentDecision:
        """Make risk management execution decisions."""
        
        analysis_context = context.get("analysis", {})
        strategy_context = context.get("strategy", {})
        
        risk_report = {
            "report_type": "risk_assessment",
            "portfolio_risk_level": "medium",  # Based on analysis
            "risk_metrics": {
                "portfolio_volatility": analysis_context.get("portfolio_volatility", 0),
                "value_at_risk": analysis_context.get("value_at_risk", 0),
                "liquidity_score": analysis_context.get("liquidity_score", 0),
            },
            "risk_alerts": analysis_context.get("risk_alerts", []),
            "recommended_actions": strategy_context.get("risk_actions", []),
            "position_adjustments": strategy_context.get("position_adjustments", {}),
            "emergency_measures": strategy_context.get("emergency_measures", []),
            "approval_status": risk_data.get("approval_status", "approved"),
        }
        
        # Store risk report
        self.risk_reports.append({
            "timestamp": datetime.now(),
            "report": risk_report,
        })
        
        # Store alerts
        self.risk_alerts.extend(analysis_context.get("risk_alerts", []))
        
        reasoning = f"Risk assessment completed. Found {len(analysis_context.get('risk_alerts', []))} alerts. "
        reasoning += f"Portfolio volatility: {analysis_context.get('portfolio_volatility', 0):.1%}. "
        reasoning += f"Recommended {len(strategy_context.get('risk_actions', []))} risk management actions."
        
        return AgentDecision(
            agent_id=self.agent_id,
            timestamp=datetime.now(),
            stage=DecisionStage.EXECUTION,
            decision_data=risk_report,
            confidence=0.85,
            reasoning=reasoning
        )
    
    async def monitor_portfolio_risk(self, portfolio_data: Dict[str, Any]) -> Dict[str, Any]:
        """Continuously monitor portfolio risk."""
        context = {
            "portfolio": portfolio_data,
            "market_data": {},  # TODO: Integrate with market data
        }
        
        decision = await self.process_decision_pipeline(context)
        return decision.decision_data
    
    def get_risk_dashboard(self) -> Dict[str, Any]:
        """Get current risk dashboard data."""
        if not self.risk_reports:
            return {"message": "No risk reports available"}
        
        latest_report = self.risk_reports[-1]["report"]
        active_alerts = [alert for alert in self.risk_alerts if alert.get("severity") in ["high", "medium"]]
        
        return {
            "timestamp": self.risk_reports[-1]["timestamp"],
            "portfolio_risk_level": latest_report.get("portfolio_risk_level"),
            "active_alerts": len(active_alerts),
            "risk_metrics": latest_report.get("risk_metrics"),
            "recent_alerts": active_alerts[-5:],  # Last 5 alerts
        }
