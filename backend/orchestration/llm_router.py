import asyncio
import time
import google.generativeai as genai
from backend.config import settings
import structlog

logger = structlog.get_logger()

genai.configure(api_key=settings.GOOGLE_API_KEY)

MODELS = {
    "gemini-flash": {
        "provider": "gemini",
        "model": "gemini-1.5-flash",
        "cost_per_1k_input": 0.000075,
    },
    "gemini-pro": {
        "provider": "gemini",
        "model": "gemini-1.5-pro",
        "cost_per_1k_input": 0.0035,
    },
    "claude-sonnet": {
        "provider": "anthropic",
        "model": "claude-sonnet-4-6",
        "cost_per_1k_input": 0.003,
    },
}


class LLMRouter:
    """
    Model-agnostic router — swap LLMs without changing pipeline code.
    Auto-downgrades to flash for short contexts (25-35% cost reduction).
    """

    async def generate(
        self,
        prompt: str,
        model_key: str = "gemini-flash",
        max_tokens: int = 1000,
        context_length: int = 0,
    ) -> dict:
        # Smart routing — downgrade for short contexts
        if context_length < 2000 and model_key == "gemini-pro":
            model_key = "gemini-flash"
            logger.info("Downgraded to flash", reason="short_context")

        model_config = MODELS[model_key]
        start = time.perf_counter()

        try:
            if model_config["provider"] == "gemini":
                result = await self._call_gemini(prompt, model_config["model"])
            elif model_config["provider"] == "anthropic":
                result = await self._call_anthropic(prompt, max_tokens)
            else:
                raise ValueError(f"Unknown provider: {model_config['provider']}")

            result["latency_ms"] = round((time.perf_counter() - start) * 1000)
            result["model_key"] = model_key
            return result

        except Exception as e:
            logger.error("Primary LLM failed, falling back",
                         model=model_key, error=str(e))
            result = await self._call_gemini(prompt, "gemini-1.5-flash")
            result["latency_ms"] = round((time.perf_counter() - start) * 1000)
            result["model_key"] = "gemini-flash"
            return result

    async def _call_gemini(self, prompt: str, model_name: str) -> dict:
        model = genai.GenerativeModel(model_name)
        response = await asyncio.to_thread(model.generate_content, prompt)
        return {
            "text": response.text,
            "input_tokens": response.usage_metadata.prompt_token_count,
            "output_tokens": response.usage_metadata.candidates_token_count,
            "provider": "gemini",
            "model": model_name,
        }

    async def _call_anthropic(self, prompt: str, max_tokens: int) -> dict:
        import anthropic
        client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)
        response = await asyncio.to_thread(
            client.messages.create,
            model="claude-sonnet-4-6",
            max_tokens=max_tokens,
            messages=[{"role": "user", "content": prompt}],
        )
        return {
            "text": response.content[0].text,
            "input_tokens": response.usage.input_tokens,
            "output_tokens": response.usage.output_tokens,
            "provider": "anthropic",
            "model": "claude-sonnet-4-6",
        }
