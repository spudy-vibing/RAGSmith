"""LLM service for text generation."""

from typing import Optional

import anthropic
import httpx
import openai

from app.config import get_settings

settings = get_settings()

# Ollama models
OLLAMA_MODELS = {
    "llama3.2", "llama3.1", "llama3", "llama2",
    "mistral", "mixtral", "codellama",
    "qwen2.5", "qwen2", "qwen",
    "phi3", "phi",
    "gemma2", "gemma",
}


class LLMService:
    """Service for LLM text generation."""

    def __init__(self):
        self.openai_client = openai.AsyncOpenAI(api_key=settings.openai_api_key)
        self.anthropic_client = anthropic.AsyncAnthropic(
            api_key=settings.anthropic_api_key
        ) if settings.anthropic_api_key else None
        self.ollama_base_url = settings.ollama_base_url
        self._http_client = None

    @property
    def http_client(self):
        if self._http_client is None:
            self._http_client = httpx.AsyncClient(timeout=120.0)
        return self._http_client

    def _is_ollama_model(self, model: str) -> bool:
        """Check if model should use Ollama."""
        base_model = model.split(":")[0]
        return base_model in OLLAMA_MODELS or settings.llm_provider == "ollama"

    async def generate(
        self,
        prompt: str,
        model: Optional[str] = None,
        temperature: float = 0.1,
        max_tokens: int = 500,
        system_prompt: Optional[str] = None,
    ) -> dict:
        """
        Generate text using LLM.

        Args:
            prompt: User prompt
            model: Model to use (defaults to settings based on provider)
            temperature: Sampling temperature
            max_tokens: Maximum tokens to generate
            system_prompt: Optional system prompt

        Returns:
            Dict with 'content' and 'usage' keys
        """
        # Default model based on provider
        if model is None:
            if settings.llm_provider == "ollama":
                model = settings.ollama_chat_model
            elif settings.llm_provider == "anthropic":
                model = settings.anthropic_model
            else:
                model = settings.openai_chat_model

        if model.startswith("claude"):
            return await self._generate_anthropic(
                prompt, model, temperature, max_tokens, system_prompt
            )
        elif self._is_ollama_model(model):
            return await self._generate_ollama(
                prompt, model, temperature, max_tokens, system_prompt
            )
        else:
            return await self._generate_openai(
                prompt, model, temperature, max_tokens, system_prompt
            )

    async def _generate_ollama(
        self,
        prompt: str,
        model: str,
        temperature: float,
        max_tokens: int,
        system_prompt: Optional[str],
    ) -> dict:
        """Generate using Ollama API."""
        messages = []

        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})

        messages.append({"role": "user", "content": prompt})

        response = await self.http_client.post(
            f"{self.ollama_base_url}/api/chat",
            json={
                "model": model,
                "messages": messages,
                "stream": False,
                "options": {
                    "temperature": temperature,
                    "num_predict": max_tokens,
                },
            },
        )
        response.raise_for_status()
        data = response.json()

        # Estimate token counts (Ollama doesn't always return exact counts)
        content = data.get("message", {}).get("content", "")
        eval_count = data.get("eval_count", len(content.split()) * 1.3)
        prompt_eval_count = data.get("prompt_eval_count", len(prompt.split()) * 1.3)

        return {
            "content": content,
            "usage": {
                "input": int(prompt_eval_count),
                "output": int(eval_count),
                "total": int(prompt_eval_count + eval_count),
            },
        }

    async def _generate_openai(
        self,
        prompt: str,
        model: str,
        temperature: float,
        max_tokens: int,
        system_prompt: Optional[str],
    ) -> dict:
        """Generate using OpenAI API."""
        messages = []

        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})

        messages.append({"role": "user", "content": prompt})

        response = await self.openai_client.chat.completions.create(
            model=model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
        )

        return {
            "content": response.choices[0].message.content,
            "usage": {
                "input": response.usage.prompt_tokens,
                "output": response.usage.completion_tokens,
                "total": response.usage.total_tokens,
            },
        }

    async def _generate_anthropic(
        self,
        prompt: str,
        model: str,
        temperature: float,
        max_tokens: int,
        system_prompt: Optional[str],
    ) -> dict:
        """Generate using Anthropic API."""
        if not self.anthropic_client:
            raise ValueError("Anthropic API key not configured")

        response = await self.anthropic_client.messages.create(
            model=model,
            max_tokens=max_tokens,
            system=system_prompt or "",
            messages=[{"role": "user", "content": prompt}],
        )

        return {
            "content": response.content[0].text,
            "usage": {
                "input": response.usage.input_tokens,
                "output": response.usage.output_tokens,
                "total": response.usage.input_tokens + response.usage.output_tokens,
            },
        }
