"""Check available models from Open Router API."""
import asyncio
import httpx
from src.config import AppConfig


async def fetch_models():
    """Fetch and display available Open Router models."""
    config = AppConfig()
    
    async with httpx.AsyncClient(
        base_url="https://openrouter.ai/api/v1",
        headers={
            "Authorization": f"Bearer {config.llm.openrouter_api_key}",
            "HTTP-Referer": "https://github.com/your-repo",
            "X-Title": "LLM Trading Agents"
        },
        timeout=30.0
    ) as client:
        try:
            response = await client.get("/models")
            response.raise_for_status()
            
            models = response.json()
            print("=" * 80)
            print("📋 Available Open Router Models (sorted by cost)")
            print("=" * 80)
            
            # Sort by pricing
            model_list = models.get("data", [])
            model_list.sort(key=lambda x: float(x.get("pricing", {}).get("prompt", "999")))
            
            print("\n🆓 FREE MODELS:")
            free_count = 0
            for model in model_list:
                pricing = model.get("pricing", {})
                prompt_price = float(pricing.get("prompt", "0"))
                if prompt_price == 0:
                    print(f"   • {model['id']}")
                    free_count += 1
                    if free_count >= 5:  # Show first 5 free models
                        break
            
            print("\n💵 CHEAPEST PAID MODELS (< $0.20 per 1M tokens):")
            cheap_count = 0
            for model in model_list:
                pricing = model.get("pricing", {})
                prompt_price = float(pricing.get("prompt", "999"))
                completion_price = float(pricing.get("completion", "999"))
                
                if 0 < prompt_price < 0.20:
                    print(f"   • {model['id']}")
                    print(f"     ${prompt_price}/${completion_price} per 1M tokens")
                    cheap_count += 1
                    if cheap_count >= 10:  # Show top 10 cheap models
                        break
            
            print("\n" + "=" * 80)
            print(f"Total models available: {len(model_list)}")
            print("Full list: https://openrouter.ai/models")
            print("=" * 80)
            
        except Exception as e:
            print(f"❌ Error fetching models: {e}")
            print("\n💡 You can manually check at: https://openrouter.ai/models")


if __name__ == "__main__":
    asyncio.run(fetch_models())
