"""Quick test script for LLM configuration."""
import asyncio
from src.config import AppConfig
from src.llm_client import create_llm_client


async def test_llm():
    """Test LLM connection and configuration."""
    config = AppConfig()
    
    print("=" * 60)
    print("🔧 Configuration Check")
    print("=" * 60)
    print(f"   Provider: {config.llm.provider}")
    print(f"   Model: {config.llm.openrouter_model}")
    print(f"   API Key: sk-or-v1-...{config.llm.openrouter_api_key[-8:]}")
    print(f"   Timeout: {config.llm.timeout}s")
    print()
    
    client = create_llm_client(
        provider=config.llm.provider,
        api_key=config.llm.openrouter_api_key,
        model=config.llm.openrouter_model
    )
    print(f"✅ LLM Client created: {type(client).__name__}")
    print()
    
    print("=" * 60)
    print("🧪 Testing API Call (this may take 10-30 seconds)...")
    print("=" * 60)
    
    try:
        # Set a reasonable timeout
        response = await asyncio.wait_for(
            client.generate("Say 'Hello from trading bot!' in exactly 5 words."),
            timeout=config.llm.timeout
        )
        print(f"✅ LLM Response:\n   {response}\n")
        print("=" * 60)
        print("✅ SUCCESS: All tests passed!")
        print("=" * 60)
        
    except asyncio.TimeoutError:
        print(f"❌ TIMEOUT: API call took longer than {config.llm.timeout} seconds")
        print("\n💡 Suggestions:")
        print("   1. The free model may be overloaded - try a paid model")
        print("   2. Check your network connection")
        print("   3. Try: LLM_OPENROUTER_MODEL=google/gemini-flash-1.5")
        
    except Exception as e:
        print(f"❌ ERROR: {type(e).__name__}: {e}")
        print("\n💡 Check:")
        print("   1. API key is valid")
        print("   2. You have credits on openrouter.ai")
        print("   3. Model name is correct")


if __name__ == "__main__":
    asyncio.run(test_llm())
