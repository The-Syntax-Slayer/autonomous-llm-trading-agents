"""
Configuration module for LLM Trading Agents.

Design:
- Single source of truth is a TOML file at `config/settings.toml`.
- Only secrets (e.g., OpenRouter API key) are read from `.env`.
- Environment variables can still override any field when needed.

Implements this with pydantic-settings v2: one top-level BaseSettings (AppConfig)
that loads the TOML via TomlConfigSettingsSource, and nested sub-configs as BaseModel.
"""

from typing import Optional, Literal, List
from pydantic import Field, BaseModel
from pydantic_settings import (
    BaseSettings,
    SettingsConfigDict,
    TomlConfigSettingsSource,
    PydanticBaseSettingsSource,
)


class LLMConfig(BaseModel):
    """LLM API configuration (non-secret values)."""

    # Provider selection
    provider: Literal["openai", "anthropic", "openrouter", "mock"] = "openrouter"

    # OpenAI settings
    openai_model: str = "gpt-4o-mini"
    openai_temperature: float = 0.7
    openai_max_tokens: int = 2000

    # Anthropic settings
    anthropic_model: str = "claude-3-5-sonnet-20241022"
    anthropic_temperature: float = 0.7
    anthropic_max_tokens: int = 2000

    # OpenRouter settings (non-secret)
    openrouter_model: str = "google/gemini-2.5-flash-lite-preview-09-2025"
    openrouter_temperature: float = 0.7
    openrouter_max_tokens: int = 1000
    openrouter_site_url: Optional[str] = (
        "https://github.com/your-org/llm-trading-agents"
    )
    openrouter_app_name: Optional[str] = "LLM Trading Agents"

    # Common settings
    timeout: int = 30
    max_retries: int = 3

    # Back-compat properties used by llm_client.create_llm_client
    @property
    def site_url(self) -> Optional[str]:
        return self.openrouter_site_url

    @property
    def app_name(self) -> Optional[str]:
        return self.openrouter_app_name


class MarketConfig(BaseModel):
    """Market simulation configuration."""

    # Market simulation parameters
    tick_interval: float = 1.0  # seconds
    volatility_base: float = 0.02
    trend_strength: float = 0.001

    # Market data
    trading_hours_start: int = 9  # 9 AM
    trading_hours_end: int = 16  # 4 PM
    timezone: str = "America/New_York"


class PortfolioConfig(BaseModel):
    """Portfolio management configuration."""

    # Initial portfolio settings
    initial_cash: float = 1000000.0

    # Risk management
    max_position_size_pct: float = 0.2  # 20% max per position
    max_total_exposure_pct: float = 0.95  # 95% max invested
    min_cash_reserve_pct: float = 0.02  # 2% cash reserve

    # Trading fees
    default_trading_fee: float = 5.0
    fee_percentage: float = 0.001  # 0.1% per trade


class AgentConfig(BaseModel):
    """Agent configuration."""

    # Agent coordination
    coordination_interval: int = 30  # seconds
    decision_timeout: int = 60  # seconds

    # Agent-specific settings
    trader_risk_tolerance: float = 0.5
    research_update_interval: int = 300  # 5 minutes
    risk_check_interval: int = 60  # 1 minute
    market_monitor_interval: int = 10  # seconds


class SimulationConfig(BaseModel):
    """Overall simulation configuration."""

    # Simulation parameters
    simulation_duration: int = 3600  # 1 hour in seconds
    rounds: int = 5
    trading_symbols: List[str] = ["AAPL", "GOOGL", "MSFT", "TSLA", "AMZN"]
    random_seed: Optional[int] = None
    cooldown_seconds: int = 10  # delay between rounds

    # Logging
    log_level: str = "INFO"
    log_file: Optional[str] = "trading_simulation.log"

    # Data persistence
    save_results: bool = True
    results_dir: str = "simulation_results"


class AppConfig(BaseSettings):
    """Main application configuration combining all sub-configs.

    Loads from (priority order): CLI > kwargs > env > .env > TOML > defaults
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        env_nested_delimiter="__",
        nested_model_default_partial_update=True,
        # Read defaults from settings.toml, then override with settings.local.toml if present
        toml_file=("config/settings.toml", "config/settings.local.toml"),
    )

    # Sub-configurations (nested models)
    llm: LLMConfig = Field(default_factory=LLMConfig)
    market: MarketConfig = Field(default_factory=MarketConfig)
    portfolio: PortfolioConfig = Field(default_factory=PortfolioConfig)
    agent: AgentConfig = Field(default_factory=AgentConfig)
    simulation: SimulationConfig = Field(default_factory=SimulationConfig)

    # Application settings
    app_name: str = "LLM Trading Agents"
    version: str = "0.2.0"
    debug: bool = False

    # Secrets: read from env/.env using nested names (only OpenRouter needed by default)
    LLM__OPENAI_API_KEY: Optional[str] = Field(default=None, description="OpenAI API key")
    LLM__ANTHROPIC_API_KEY: Optional[str] = Field(default=None, description="Anthropic API key")
    LLM__OPENROUTER_API_KEY: Optional[str] = Field(default=None, description="OpenRouter API key")

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls: type[BaseSettings],
        init_settings: PydanticBaseSettingsSource,
        env_settings: PydanticBaseSettingsSource,
        dotenv_settings: PydanticBaseSettingsSource,
        file_secret_settings: PydanticBaseSettingsSource,
    ) -> tuple[PydanticBaseSettingsSource, ...]:
        # Include TOML file after dotenv and before secrets/defaults
        toml_source = TomlConfigSettingsSource(settings_cls)
        return (
            init_settings,
            env_settings,
            dotenv_settings,
            toml_source,
            file_secret_settings,
        )


# Global configuration instance
_config: Optional[AppConfig] = None


def get_config() -> AppConfig:
    """Get or create global configuration instance."""
    global _config
    if _config is None:
        _config = AppConfig()
    return _config


def reload_config() -> AppConfig:
    """Reload configuration from files/env in-place."""
    global _config
    _config = AppConfig()
    return _config
