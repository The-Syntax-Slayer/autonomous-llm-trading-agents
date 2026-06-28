"""
Example: Using Real LLM Integration with Trading Agents

This script demonstrates how to use OpenAI, Anthropic, or OpenRouter LLMs with the trading agents.
Run this after setting up your API keys in the .env file.

Requirements:
    uv sync --extra llm

Usage:
    # Use OpenAI
    LLM_PROVIDER=openai uv run python examples/llm_example.py
    
    # Use Anthropic
    LLM_PROVIDER=anthropic uv run python examples/llm_example.py
    
    # Use Open Router (access to 100+ models!)
    LLM_PROVIDER=openrouter uv run python examples/llm_example.py
    
    # Use Mock (no API key needed)
    uv run python examples/llm_example.py
"""

import asyncio
from src.llm_client import create_llm_client
from src.agents.trader_agent import TraderAgent
from src.config import get_config
from loguru import logger


async def test_llm_reasoning():
    """Test LLM reasoning with a trading agent."""
    
    # Load configuration from environment
    config = get_config()
    
    logger.info(f"Using LLM provider: {config.llm.provider}")
    
    # Create LLM client based on configuration
    if config.llm.provider == "openai":
        logger.info(f"Initializing OpenAI with model: {config.llm.openai_model}")
        llm_client = create_llm_client(
            provider="openai",
            api_key=config.llm.openai_api_key,
            model=config.llm.openai_model,
            temperature=config.llm.openai_temperature,
            max_tokens=config.llm.openai_max_tokens,
        )
    elif config.llm.provider == "anthropic":
        logger.info(f"Initializing Anthropic with model: {config.llm.anthropic_model}")
        llm_client = create_llm_client(
            provider="anthropic",
            api_key=config.llm.anthropic_api_key,
            model=config.llm.anthropic_model,
            temperature=config.llm.anthropic_temperature,
            max_tokens=config.llm.anthropic_max_tokens,
        )
    else:
        logger.info("Using Mock LLM (no API calls)")
        llm_client = create_llm_client(provider="mock")
    
    # Create trader agent with LLM client
    agent = TraderAgent(
        name="LLM_Powered_Trader",
        llm_client=llm_client
    )
    
    await agent.start()
    
    # Test market context
    context = {
        "market_data": {
            "prices": {
                "AAPL": 180.50,
                "GOOGL": 140.25,
                "MSFT": 420.00,
                "TSLA": 250.75
            },
            "volumes": {
                "AAPL": 2500000,
                "GOOGL": 1800000,
                "MSFT": 3200000,
                "TSLA": 4100000
            },
            "price_changes": {
                "AAPL": 0.025,   # +2.5%
                "GOOGL": -0.015,  # -1.5%
                "MSFT": 0.008,    # +0.8%
                "TSLA": 0.035     # +3.5%
            }
        },
        "portfolio": {
            "positions": {},
            "cash": 1000000.0
        },
        "market_sentiment": "bullish",
        "economic_indicators": {
            "gdp_growth": 2.8,
            "inflation": 3.2,
            "unemployment": 3.9
        }
    }
    
    logger.info("=" * 80)
    logger.info("Running Agent Decision Pipeline with Real LLM")
    logger.info("=" * 80)
    
    # Run the complete decision pipeline
    decision = await agent.process_decision_pipeline(context)
    
    # Display results
    logger.info("\n" + "=" * 80)
    logger.info("AGENT DECISION RESULTS")
    logger.info("=" * 80)
    logger.info(f"Agent: {agent.name}")
    logger.info(f"Decision Stage: {decision.stage.value}")
    logger.info(f"Confidence: {decision.confidence:.1%}")
    logger.info(f"\nReasoning:\n{decision.reasoning}")
    logger.info(f"\nDecision Data:")
    for key, value in decision.decision_data.items():
        logger.info(f"  {key}: {value}")
    
    await agent.stop()
    
    return decision


async def test_direct_llm_generation():
    """Test direct LLM generation without agents."""
    
    config = get_config()
    
    # Create LLM client
    if config.llm.provider == "openai":
        llm = create_llm_client(
            provider="openai",
            api_key=config.llm.openai_api_key,
            model=config.llm.openai_model
        )
    elif config.llm.provider == "anthropic":
        llm = create_llm_client(
            provider="anthropic",
            api_key=config.llm.anthropic_api_key,
            model=config.llm.anthropic_model
        )
    else:
        llm = create_llm_client(provider="mock")
    
    logger.info("\n" + "=" * 80)
    logger.info("Testing Direct LLM Generation")
    logger.info("=" * 80)
    
    # Test simple generation
    prompt = """
    Analyze this market scenario and provide a trading recommendation:
    
    - AAPL is up 2.5% on high volume
    - TSLA is up 3.5% with very high volume
    - Market sentiment is bullish
    - Tech sector is outperforming
    
    What's your trading strategy?
    """
    
    system_prompt = "You are an expert quantitative trader with 20 years of experience."
    
    response = await llm.generate(
        prompt=prompt,
        system_prompt=system_prompt,
        temperature=0.7
    )
    
    logger.info(f"\nPrompt:\n{prompt}")
    logger.info(f"\nLLM Response:\n{response}")
    
    # Test structured output
    if config.llm.provider != "mock":
        logger.info("\n" + "=" * 80)
        logger.info("Testing Structured Output")
        logger.info("=" * 80)
        
        schema = {
            "action": "buy | sell | hold",
            "asset": "string",
            "confidence": "float (0-1)",
            "reasoning": "string"
        }
        
        structured_prompt = """
        Given the market conditions, provide a trading decision in JSON format.
        Include: action (buy/sell/hold), asset symbol, confidence (0-1), and reasoning.
        """
        
        try:
            structured_response = await llm.generate_structured(
                prompt=structured_prompt,
                schema=schema,
                system_prompt=system_prompt
            )
            
            logger.info(f"\nStructured Response:")
            for key, value in structured_response.items():
                logger.info(f"  {key}: {value}")
        except Exception as e:
            logger.warning(f"Structured output test failed: {e}")


async def main():
    """Run all examples."""
    
    logger.info("🤖 LLM Trading Agents - Real LLM Integration Example")
    logger.info("=" * 80)
    
    try:
        # Test 1: Agent with LLM
        await test_llm_reasoning()
        
        # Test 2: Direct LLM generation
        await test_direct_llm_generation()
        
        logger.info("\n" + "=" * 80)
        logger.info("✅ All examples completed successfully!")
        logger.info("=" * 80)
        
    except Exception as e:
        logger.error(f"❌ Example failed: {e}")
        raise


if __name__ == "__main__":
    # Run the async main function
    asyncio.run(main())
