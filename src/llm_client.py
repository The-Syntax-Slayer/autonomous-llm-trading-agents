"""
LLM Client module for integrating with various LLM providers.

Supports OpenAI and Anthropic APIs with a unified interface.
As of October 2025, uses the latest SDKs and models.
"""

import asyncio
from typing import Any, Dict, List, Optional, Literal, Union
from abc import ABC, abstractmethod

from loguru import logger

try:
    from openai import AsyncOpenAI
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False
    logger.warning("OpenAI SDK not available. Install with: uv add openai")

try:
    from anthropic import AsyncAnthropic
    ANTHROPIC_AVAILABLE = True
except ImportError:
    ANTHROPIC_AVAILABLE = False
    logger.warning("Anthropic SDK not available. Install with: uv add anthropic")

try:
    import httpx
    HTTPX_AVAILABLE = True
except ImportError:
    HTTPX_AVAILABLE = False
    logger.warning("httpx not available. Install with: uv add httpx")


class LLMClient(ABC):
    """Base class for LLM clients."""
    
    @abstractmethod
    async def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 2000,
        **kwargs
    ) -> str:
        """Generate a response from the LLM."""
        pass
    
    @abstractmethod
    async def generate_structured(
        self,
        prompt: str,
        schema: Dict[str, Any],
        system_prompt: Optional[str] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """Generate a structured response from the LLM."""
        pass


class OpenAIClient(LLMClient):
    """OpenAI API client using the latest SDK (v1.x)."""
    
    def __init__(
        self,
        api_key: str,
        model: str = "gpt-4o-mini",
        temperature: float = 0.7,
        max_tokens: int = 2000,
        timeout: int = 30,
    ):
        if not OPENAI_AVAILABLE:
            raise ImportError("OpenAI SDK not installed. Run: uv sync --extra llm")
        
        self.client = AsyncOpenAI(
            api_key=api_key,
            timeout=timeout,
        )
        self.model = model
        self.temperature = temperature
        self.max_tokens = max_tokens
        
        logger.info(f"Initialized OpenAI client with model: {model}")
    
    async def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> str:
        """Generate a response using OpenAI's chat completion API."""
        try:
            messages = []
            if system_prompt:
                messages.append({"role": "system", "content": system_prompt})
            messages.append({"role": "user", "content": prompt})
            
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature or self.temperature,
                max_tokens=max_tokens or self.max_tokens,
                **kwargs
            )
            
            return response.choices[0].message.content
            
        except Exception as e:
            logger.error(f"OpenAI API error: {e}")
            raise
    
    async def generate_structured(
        self,
        prompt: str,
        schema: Dict[str, Any],
        system_prompt: Optional[str] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """Generate structured output using OpenAI's structured outputs feature."""
        try:
            messages = []
            if system_prompt:
                messages.append({"role": "system", "content": system_prompt})
            messages.append({"role": "user", "content": prompt})
            
            # Use response_format for structured outputs (Oct 2025 feature)
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                response_format={"type": "json_object"},
                temperature=self.temperature,
                max_tokens=self.max_tokens,
                **kwargs
            )
            
            import json
            return json.loads(response.choices[0].message.content)
            
        except Exception as e:
            logger.error(f"OpenAI structured output error: {e}")
            raise


class AnthropicClient(LLMClient):
    """Anthropic Claude API client using the latest SDK."""
    
    def __init__(
        self,
        api_key: str,
        model: str = "claude-3-5-sonnet-20241022",
        temperature: float = 0.7,
        max_tokens: int = 2000,
        timeout: int = 30,
    ):
        if not ANTHROPIC_AVAILABLE:
            raise ImportError("Anthropic SDK not installed. Run: uv sync --extra llm")
        
        self.client = AsyncAnthropic(
            api_key=api_key,
            timeout=timeout,
        )
        self.model = model
        self.temperature = temperature
        self.max_tokens = max_tokens
        
        logger.info(f"Initialized Anthropic client with model: {model}")
    
    async def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> str:
        """Generate a response using Anthropic's messages API."""
        try:
            response = await self.client.messages.create(
                model=self.model,
                system=system_prompt or "You are a helpful AI assistant for trading analysis.",
                messages=[{"role": "user", "content": prompt}],
                temperature=temperature or self.temperature,
                max_tokens=max_tokens or self.max_tokens,
                **kwargs
            )
            
            return response.content[0].text
            
        except Exception as e:
            logger.error(f"Anthropic API error: {e}")
            raise
    
    async def generate_structured(
        self,
        prompt: str,
        schema: Dict[str, Any],
        system_prompt: Optional[str] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """Generate structured output by prompting for JSON."""
        try:
            # Anthropic doesn't have native structured outputs yet (Oct 2025)
            # Use prompt engineering to request JSON format
            json_prompt = f"{prompt}\n\nPlease respond with valid JSON matching this schema:\n{schema}"
            
            response = await self.generate(
                json_prompt,
                system_prompt=system_prompt,
                **kwargs
            )
            
            import json
            # Extract JSON from response
            # Handle potential markdown code blocks
            response = response.strip()
            if response.startswith("```json"):
                response = response[7:]
            if response.startswith("```"):
                response = response[3:]
            if response.endswith("```"):
                response = response[:-3]
            
            return json.loads(response.strip())
            
        except Exception as e:
            logger.error(f"Anthropic structured output error: {e}")
            raise


class OpenRouterClient(LLMClient):
    """
    Open Router API client.
    
    Open Router provides access to multiple LLM providers through a unified API.
    Supports Claude, GPT-4, Llama, and many other models.
    """
    
    def __init__(
        self,
        api_key: str,
        model: str = "google/gemini-2.5-flash-lite-preview-09-2025",
        temperature: float = 0.7,
        max_tokens: int = 1000,
        timeout: int = 30,
        site_url: Optional[str] = None,
        app_name: Optional[str] = None,
    ):
        if not HTTPX_AVAILABLE:
            raise ImportError("httpx not installed. Run: uv sync")
        
        self.api_key = api_key
        self.model = model
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.base_url = "https://openrouter.ai/api/v1"
        self.site_url = site_url or "https://github.com/your-org/llm-trading-agents"
        self.app_name = app_name or "LLM Trading Agents"
        
        self.client = httpx.AsyncClient(
            base_url=self.base_url,
            headers={
                "Authorization": f"Bearer {api_key}",
                **({"HTTP-Referer": self.site_url} if self.site_url else {}),
                **({"X-Title": self.app_name} if self.app_name else {}),
            },
            timeout=timeout,
        )
        
        logger.info(f"Initialized Open Router client with model: {model}")
    
    async def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> str:
        """Generate a response using Open Router's API."""
        try:
            messages = []
            if system_prompt:
                messages.append({"role": "system", "content": system_prompt})
            messages.append({"role": "user", "content": prompt})
            
            payload = {
                "model": self.model,
                "messages": messages,
                "temperature": temperature or self.temperature,
                "max_tokens": max_tokens or self.max_tokens,
                **kwargs
            }
            
            response = await self.client.post(
                "/chat/completions", 
                json=payload,
                timeout=30.0  # Add explicit timeout
            )
            
            # Check for errors
            if response.status_code != 200:
                error_text = response.text
                logger.error(f"Open Router API error {response.status_code}: {error_text}")
                raise Exception(f"API returned {response.status_code}: {error_text}")
            
            data = response.json()
            return data["choices"][0]["message"]["content"]
            
        except Exception as e:
            logger.error(f"Open Router API error: {e}")
            raise
    
    async def generate_structured(
        self,
        prompt: str,
        schema: Dict[str, Any],
        system_prompt: Optional[str] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """Generate structured output by prompting for JSON."""
        try:
            # Open Router doesn't have native structured outputs yet
            # Use prompt engineering to request JSON format
            json_prompt = f"{prompt}\n\nPlease respond with valid JSON matching this schema:\n{schema}"
            
            response = await self.generate(
                json_prompt,
                system_prompt=system_prompt,
                **kwargs
            )
            
            import json
            # Extract JSON from response
            response = response.strip()
            if response.startswith("```json"):
                response = response[7:]
            if response.startswith("```"):
                response = response[3:]
            if response.endswith("```"):
                response = response[:-3]
            
            return json.loads(response.strip())
            
        except Exception as e:
            logger.error(f"Open Router structured output error: {e}")
            raise
    
    async def __aenter__(self):
        """Async context manager entry."""
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        await self.client.aclose()


class MockLLMClient(LLMClient):
    """Mock LLM client for testing and development."""
    
    def __init__(self):
        logger.info("Initialized Mock LLM client")
    
    async def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 2000,
        **kwargs
    ) -> str:
        """Generate a mock response."""
        await asyncio.sleep(0.1)  # Simulate API latency
        return f"Mock LLM response for prompt: {prompt[:50]}..."
    
    async def generate_structured(
        self,
        prompt: str,
        schema: Dict[str, Any],
        system_prompt: Optional[str] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """Generate a mock structured response."""
        await asyncio.sleep(0.1)  # Simulate API latency
        return {
            "mock": True,
            "prompt_preview": prompt[:50],
            "schema": schema,
        }


def create_llm_client(
    config_or_provider: Union[Any, Literal["openai", "anthropic", "openrouter", "mock"]] = "mock",
    api_key: Optional[str] = None,
    model: Optional[str] = None,
    **kwargs
) -> LLMClient:
    """
    Factory function to create an LLM client.
    
    Args:
        config_or_provider: Either an LLMConfig object or provider string ("openai", "anthropic", "openrouter", or "mock")
        api_key: API key for the provider (ignored if config object provided)
        model: Model name (ignored if config object provided)
        **kwargs: Additional provider-specific arguments
        
    Returns:
        Configured LLM client instance
    """
    # Accept AppConfig (has .llm) or plain LLM config (has .provider), else provider string
    if hasattr(config_or_provider, "llm"):
        app_cfg = config_or_provider
        cfg = app_cfg.llm
        provider = cfg.provider
        if provider == "openai":
            api_key = getattr(app_cfg, "LLM__OPENAI_API_KEY", api_key)
            model = cfg.openai_model
            kwargs.update({
                "temperature": cfg.openai_temperature,
                "max_tokens": cfg.openai_max_tokens,
            })
        elif provider == "anthropic":
            api_key = getattr(app_cfg, "LLM__ANTHROPIC_API_KEY", api_key)
            model = cfg.anthropic_model
            kwargs.update({
                "temperature": cfg.anthropic_temperature,
                "max_tokens": cfg.anthropic_max_tokens,
            })
        elif provider == "openrouter":
            api_key = getattr(app_cfg, "LLM__OPENROUTER_API_KEY", api_key)
            model = cfg.openrouter_model
            kwargs.update({
                "temperature": cfg.openrouter_temperature,
                "max_tokens": cfg.openrouter_max_tokens,
                "site_url": getattr(cfg, "site_url", None),
                "app_name": getattr(cfg, "app_name", None),
            })
    elif hasattr(config_or_provider, 'provider'):
        # Plain LLMConfig (legacy) with potential embedded api keys
        config = config_or_provider
        provider = config.provider
        if provider == "openai":
            api_key = getattr(config, "openai_api_key", api_key)
            model = getattr(config, "openai_model", model)
            kwargs.update({
                "temperature": getattr(config, "openai_temperature", kwargs.get("temperature", 0.7)),
                "max_tokens": getattr(config, "openai_max_tokens", kwargs.get("max_tokens", 2000)),
            })
        elif provider == "anthropic":
            api_key = getattr(config, "anthropic_api_key", api_key)
            model = getattr(config, "anthropic_model", model)
            kwargs.update({
                "temperature": getattr(config, "anthropic_temperature", kwargs.get("temperature", 0.7)),
                "max_tokens": getattr(config, "anthropic_max_tokens", kwargs.get("max_tokens", 2000)),
            })
        elif provider == "openrouter":
            api_key = getattr(config, "openrouter_api_key", api_key)
            model = getattr(config, "openrouter_model", model)
            kwargs.update({
                "temperature": getattr(config, "openrouter_temperature", kwargs.get("temperature", 0.7)),
                "max_tokens": getattr(config, "openrouter_max_tokens", kwargs.get("max_tokens", 1000)),
                "site_url": getattr(config, "site_url", None),
                "app_name": getattr(config, "app_name", None),
            })
    else:
        # It's a plain provider string
        provider = config_or_provider
    
    if provider == "openai":
        if not api_key:
            raise ValueError("OpenAI API key required")
        return OpenAIClient(
            api_key=api_key,
            model=model or "gpt-4o-mini",
            **kwargs
        )
    
    elif provider == "anthropic":
        if not api_key:
            raise ValueError("Anthropic API key required")
        return AnthropicClient(
            api_key=api_key,
            model=model or "claude-3-5-sonnet-20241022",
            **kwargs
        )
    
    elif provider == "openrouter":
        if not api_key:
            logger.warning("OpenRouter provider selected but no API key found. Falling back to MockLLMClient.")
            return MockLLMClient()
        return OpenRouterClient(
            api_key=api_key,
            model=model or "google/gemini-2.5-flash-lite-preview-09-2025",
            **kwargs
        )
    
    elif provider == "mock":
        return MockLLMClient()
    
    else:
        raise ValueError(f"Unknown provider: {provider}")
