"""
Pluggable LLM Provider Interface for the Evidence-Based AI Pandemic Advisor.
Supports:
- OpenAI / OpenAI-compatible endpoints (reusing existing OPENAI_API_KEY integration)
- Google Gemini backend REST integration (when GEMINI_API_KEY is configured)
- Local deterministic retrieval-grounded EOC synthesis fallback (when no LLM API key is set)

Security note: All LLM API keys MUST remain strictly in backend environment variables.
Never expose LLM credentials in frontend code or API responses.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
import json
import logging
import os
from typing import Optional
import urllib.error
import urllib.request

logger = logging.getLogger("AdvisorLLMProvider")


ADVISOR_SYSTEM_PROMPT = (
    "You are an evidence-based public health intelligence assistant for the Global Pandemic Intelligence System. "
    "Rules you MUST obey strictly:\n"
    "1. Answer ONLY using facts, metrics, dates, and URLs present in the retrieved database context.\n"
    "2. Cite supporting data source names, observation/collection dates, and URLs whenever provided.\n"
    "3. Clearly separate ACTUAL OBSERVATIONS from ML FORECASTS/PREDICTIONS.\n"
    "4. If requested data is missing or unavailable, explicitly state what is missing—NEVER invent statistics.\n"
    "5. Include a clear notice that this output is decision-support intelligence and NOT a medical diagnosis tool."
)


@dataclass
class LLMGenerationResult:
    text: str
    provider_name: str
    model_name: str
    used_external_llm: bool
    fallback_reason: Optional[str] = None


class BaseLLMProvider(ABC):
    """Abstract interface for backend AI Pandemic Advisor text synthesis providers."""

    provider_name: str = "base"

    @abstractmethod
    def is_configured(self) -> bool:
        """Returns True if required backend credentials/configuration are available."""

    @abstractmethod
    def generate(
        self,
        *,
        user_query: str,
        grounded_context: str,
        system_prompt: str = ADVISOR_SYSTEM_PROMPT,
        temperature: float = 0.1,
    ) -> LLMGenerationResult:
        """Synthesizes an evidence-grounded response strictly from `grounded_context`."""


class OpenAICompatibleProvider(BaseLLMProvider):
    """
    Reuses existing OPENAI_API_KEY configuration while supporting custom base URLs
    (OpenAI, Azure OpenAI-compatible gateways, local vLLM/Ollama OpenAI endpoints).
    """

    provider_name = "openai"

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: Optional[str] = None,
        base_url: Optional[str] = None,
        timeout: float = 15.0,
    ):
        self.api_key = api_key if api_key is not None else os.getenv("OPENAI_API_KEY")
        self.model = model or os.getenv("LLM_MODEL") or os.getenv("OPENAI_MODEL") or "gpt-4o-mini"
        self.base_url = (base_url or os.getenv("OPENAI_BASE_URL") or "https://api.openai.com/v1").rstrip("/")
        self.timeout = timeout

    def is_configured(self) -> bool:
        return bool(self.api_key and self.api_key.strip())

    def generate(
        self,
        *,
        user_query: str,
        grounded_context: str,
        system_prompt: str = ADVISOR_SYSTEM_PROMPT,
        temperature: float = 0.1,
    ) -> LLMGenerationResult:
        if not self.is_configured():
            raise RuntimeError("OPENAI_API_KEY is not configured in backend environment.")

        prompt = (
            f"User Inquiry: {user_query}\n\n"
            f"Verified Database Evidence Context:\n{grounded_context}\n\n"
            f"Compose a concise, structured, source-cited intelligence response:"
        )

        # Prefer official OpenAI SDK if installed, otherwise call HTTPS Chat Completions cleanly
        try:
            from openai import OpenAI

            client = OpenAI(api_key=self.api_key, base_url=self.base_url, timeout=self.timeout)
            resp = client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": prompt},
                ],
                temperature=temperature,
            )
            content = resp.choices[0].message.content or ""
            return LLMGenerationResult(
                text=content.strip(),
                provider_name=self.provider_name,
                model_name=self.model,
                used_external_llm=True,
            )
        except ImportError:
            payload = {
                "model": self.model,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": prompt},
                ],
                "temperature": temperature,
            }
            req = urllib.request.Request(
                f"{self.base_url}/chat/completions",
                data=json.dumps(payload).encode("utf-8"),
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {self.api_key}",
                },
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            content = data["choices"][0]["message"]["content"]
            return LLMGenerationResult(
                text=content.strip(),
                provider_name=self.provider_name,
                model_name=self.model,
                used_external_llm=True,
            )


class GeminiBackendProvider(BaseLLMProvider):
    """Backend-only Google Gemini API provider via HTTPS (never exposed to browser clients)."""

    provider_name = "gemini"

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: Optional[str] = None,
        timeout: float = 15.0,
    ):
        self.api_key = api_key if api_key is not None else os.getenv("GEMINI_API_KEY")
        self.model = model or os.getenv("LLM_MODEL") or "gemini-2.0-flash"
        self.timeout = timeout

    def is_configured(self) -> bool:
        return bool(self.api_key and self.api_key.strip())

    def generate(
        self,
        *,
        user_query: str,
        grounded_context: str,
        system_prompt: str = ADVISOR_SYSTEM_PROMPT,
        temperature: float = 0.1,
    ) -> LLMGenerationResult:
        if not self.is_configured():
            raise RuntimeError("GEMINI_API_KEY is not configured in backend environment.")

        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent"
        payload = {
            "systemInstruction": {"parts": [{"text": system_prompt}]},
            "contents": [
                {
                    "role": "user",
                    "parts": [
                        {
                            "text": (
                                f"User Inquiry: {user_query}\n\n"
                                f"Verified Database Evidence Context:\n{grounded_context}"
                            )
                        }
                    ],
                }
            ],
            "generationConfig": {"temperature": temperature},
        }
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "x-goog-api-key": self.api_key,
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        text = data["candidates"][0]["content"]["parts"][0]["text"]
        return LLMGenerationResult(
            text=text.strip(),
            provider_name=self.provider_name,
            model_name=self.model,
            used_external_llm=True,
        )


class LocalDeterministicProvider(BaseLLMProvider):
    """Zero-secret deterministic retrieval-grounded synthesizer always available in offline or keyless environments."""

    provider_name = "local_grounded_engine"

    def is_configured(self) -> bool:
        return True

    def generate(
        self,
        *,
        user_query: str,
        grounded_context: str,
        system_prompt: str = ADVISOR_SYSTEM_PROMPT,
        temperature: float = 0.1,
    ) -> LLMGenerationResult:
        return LLMGenerationResult(
            text=grounded_context,
            provider_name=self.provider_name,
            model_name="deterministic-rag-v2",
            used_external_llm=False,
        )


def get_configured_llm_provider() -> BaseLLMProvider:
    """
    Resolves the active LLM provider from backend environment variables only.
    Order: explicit `LLM_PROVIDER` -> `OPENAI_API_KEY` -> `GEMINI_API_KEY` -> `LocalDeterministicProvider`.
    """
    preferred = (os.getenv("LLM_PROVIDER") or "").strip().lower()
    if preferred == "openai":
        p = OpenAICompatibleProvider()
        if p.is_configured():
            return p
    elif preferred == "gemini":
        g = GeminiBackendProvider()
        if g.is_configured():
            return g
    elif preferred == "local":
        return LocalDeterministicProvider()

    openai_p = OpenAICompatibleProvider()
    if openai_p.is_configured():
        return openai_p

    gemini_p = GeminiBackendProvider()
    if gemini_p.is_configured():
        return gemini_p

    return LocalDeterministicProvider()
