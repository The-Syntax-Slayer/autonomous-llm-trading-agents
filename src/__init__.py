"""
LLM-Powered Autonomous Trading Agents

A simulation framework for evaluating LLM-powered trading agents in synthetic markets.
Updated October 2025 with modern LLM integration and configuration management.
"""

__version__ = "0.2.0"
__author__ = "Your Name"

from .agent_manager import AgentManager
from .market_simulator import MarketSimulator
from .data_services import DataServices
from .portfolio_manager import PortfolioManager
from .communication_hub import CommunicationHub

# New modules (optional imports)
try:
    from .config import get_config, reload_config, AppConfig
    from .llm_client import create_llm_client, LLMClient
    __all__ = [
        "AgentManager",
        "MarketSimulator", 
        "DataServices",
        "PortfolioManager",
        "CommunicationHub",
        "get_config",
        "reload_config",
        "AppConfig",
        "create_llm_client",
        "LLMClient",
    ]
except ImportError:
    # Fallback if pydantic-settings not installed
    __all__ = [
        "AgentManager",
        "MarketSimulator", 
        "DataServices",
        "PortfolioManager",
        "CommunicationHub",
    ]
