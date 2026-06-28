"""
Coordinator Agent: aggregates signals from other agents and proposes a final trade slate.

This agent reads research_recommendations and risk_assessments from context, applies
simple consensus rules and outputs a consolidated proposal for the Trader.
"""

from datetime import datetime
from typing import Any, Dict, List, Optional

from .base_agent import BaseAgent, AgentDecision, DecisionStage


class CoordinatorAgent(BaseAgent):
    """Coordinator that turns team inputs into an execution proposal."""

    def __init__(self, agent_id: Optional[str] = None, name: Optional[str] = None, **kwargs):
        super().__init__(agent_id, name or "CoordinatorAgent", **kwargs)
        # Simple knobs
        self.require_risk_approval: bool = True
        self.max_proposals: int = 3

    async def _gather_information(self, context: Dict[str, Any]) -> Dict[str, Any]:
        # Coordinator relies on upstream context; pass-through for transparency
        return {
            "research": context.get("research_recommendations", {}),
            "risk": context.get("risk_assessments", {}),
            "market_data": context.get("market_data", {}),
            "portfolio": context.get("portfolio", {}),
        }

    async def _analyze_information(self, info_data: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        research = info_data.get("research", {})
        risk = info_data.get("risk", {})
        market_data = info_data.get("market_data", {})
        prices = market_data.get("prices", {})

        # Build candidate set from research buy list
        buy_list: List[str] = list(research.get("recommendations", {}).get("buy", []))
        ratings = research.get("stock_ratings", {}) or {}
        candidates = [s for s in buy_list if s in prices]

        # Remove symbols risk suggests reducing
        try:
            adjustments = risk.get("position_adjustments", {}) or {}
            candidates = [s for s in candidates if not (
                isinstance(adjustments.get(s), dict) and adjustments.get(s, {}).get("action") == "reduce"
            )]
        except Exception:
            pass

        # Rank by blended momentum + confidence
        price_changes = market_data.get("price_changes", {})
        def score(sym: str) -> float:
            mom = price_changes.get(sym, 0.0)
            conf = float((ratings.get(sym, {}) or {}).get("confidence", 0.0) or 0.0)
            return mom + 0.05 * conf

        ranked = sorted(candidates, key=score, reverse=True)
        return {
            "ranked_candidates": ranked,
            "ratings": ratings,
            "prices": prices,
        }

    async def _form_strategy(self, analysis_data: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        ranked = analysis_data.get("ranked_candidates", [])
        ratings = analysis_data.get("ratings", {})
        prices = analysis_data.get("prices", {})

        proposals: List[Dict[str, Any]] = []
        for sym in ranked[: self.max_proposals]:
            proposals.append({
                "symbol": sym,
                "side": "buy",
                "confidence": float((ratings.get(sym, {}) or {}).get("confidence", 0.0) or 0.0),
                "price": prices.get(sym),
            })

        return {"proposals": proposals}

    async def _assess_risk(self, strategy_data: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        risk = context.get("risk_assessments", {})
        approval = str(risk.get("approval_status", "approved")).lower()
        approved = (approval in ("approved", "approve", "ok")) or not self.require_risk_approval
        return {
            "approved": approved,
            "approval_status": approval,
        }

    async def _make_execution_decision(self, risk_data: Dict[str, Any], context: Dict[str, Any]) -> AgentDecision:
        strategy_context = context.get("strategy", {})
        decision_data = {
            "proposal_type": "coordinated_trade_slate",
            "approved": risk_data.get("approved", True),
            "proposals": strategy_context.get("proposals", []),
        }

        reasoning = "Compiled team proposals; " + ("approved" if decision_data["approved"] else "pending/blocked")
        return AgentDecision(
            agent_id=self.agent_id,
            timestamp=datetime.now(),
            stage=DecisionStage.EXECUTION,
            decision_data=decision_data,
            confidence=0.8,
            reasoning=reasoning,
        )
