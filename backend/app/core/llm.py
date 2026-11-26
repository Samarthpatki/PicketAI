import asyncio
from enum import Enum
import logging
from typing import Any, Type
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import BaseMessage
from pydantic import BaseModel
from app.core.config import settings
from app.core.observability import get_langfuse_callback

logger = logging.getLogger("picketai.llm")

DEPRECATED_MODEL_MAP = {
    "gemini-2.5-flash": "gemini-3.8-flash",
    "gemini-2.5-pro": "gemini-3.8-pro",
    "gemini-1.5-flash": "gemini-3.8-flash",
    "gemini-1.5-pro": "gemini-3.8-pro",
}


class ModelTier(str, Enum):
    ROUTER = "router"         # Fast SLM: Intent classification, schema extraction, tool routing
    REASONING = "reasoning"   # Heavy LLM: Complex analysis, resume customization, cold outreach drafting


def get_llm(
    tier: ModelTier = ModelTier.ROUTER,
    temperature: float = 0.0,
    streaming: bool = False,
) -> BaseChatModel:
    """
    Model Factory providing model-agnostic, tiered LLM instances.
    Automatically attaches observability tracing callbacks (Langfuse) if configured.
    Auto-maps deprecated model names to current supported versions.
    """
    provider = settings.DEFAULT_LLM_PROVIDER.lower()
    model_name = (
        settings.SLM_MODEL_NAME if tier == ModelTier.ROUTER else settings.HEAVY_LLM_MODEL_NAME
    )

    if model_name in DEPRECATED_MODEL_MAP:
        mapped = DEPRECATED_MODEL_MAP[model_name]
        logger.warning(f"[LLM] Model '{model_name}' is deprecated; auto-routing to '{mapped}'")
        model_name = mapped

    callbacks = []
    langfuse_handler = get_langfuse_callback()
    if langfuse_handler:
        callbacks.append(langfuse_handler)

    if provider in ("google", "gemini"):
        api_key = settings.get_effective_gemini_key()
        if not api_key:
            raise ValueError(
                "Gemini API Key is missing. Please add GOOGLE_API_KEY or GEMINI_API_KEY in your backend/.env file to activate AI capabilities."
            )
        from langchain_google_genai import ChatGoogleGenerativeAI
        return ChatGoogleGenerativeAI(
            model=model_name,
            temperature=temperature,
            streaming=streaming,
            api_key=api_key,
            max_retries=1,
            callbacks=callbacks,
        )

    elif provider == "openai":
        api_key = settings.get_effective_openai_key()
        if not api_key:
            raise ValueError(
                "OpenAI API Key is missing. Please add OPENAI_API_KEY in your backend/.env file to activate AI capabilities."
            )
        from langchain_openai import ChatOpenAI
        return ChatOpenAI(
            model=model_name,
            temperature=temperature,
            streaming=streaming,
            api_key=api_key,
            callbacks=callbacks,
        )

    else:
        raise ValueError(
            f"Unsupported LLM provider '{provider}'. Supported providers: 'google', 'openai'."
        )


async def invoke_with_retry_and_fallback(
    messages: list[BaseMessage],
    primary_tier: ModelTier = ModelTier.REASONING,
    temperature: float = 0.1,
    structured_schema: Type[BaseModel] | None = None,
    max_retries: int = 3,
) -> Any:
    """
    Executes an LLM call with exponential backoff on transient rate-limit/503 errors
    and automatic fallback from REASONING -> ROUTER tier on 404/NOT_FOUND or unavailability.
    """
    tiers_to_try = [primary_tier]
    if primary_tier == ModelTier.REASONING:
        tiers_to_try.append(ModelTier.ROUTER)

    last_error: Exception | None = None

    for tier in tiers_to_try:
        llm = get_llm(tier=tier, temperature=temperature)
        runnable = llm.with_structured_output(structured_schema) if structured_schema else llm
        delay = 1.0

        for attempt in range(1, max_retries + 1):
            try:
                logger.info(f"[LLM] Invoking tier={tier.value} (attempt {attempt}/{max_retries})")
                return await runnable.ainvoke(messages)
            except Exception as e:
                last_error = e
                err_msg = str(e).lower()
                if "api key" in err_msg or "api_key" in err_msg or "401" in err_msg or "403" in err_msg:
                    raise e

                # Do not sleep/retry on daily quota exhaustion (fail fast to fallback)
                if "resource_exhausted" in err_msg or "perday" in err_msg or "free_tier" in err_msg:
                    logger.warning(f"[LLM {tier.value}] Daily quota exhausted; failing fast to fallback.")
                    break

                is_transient = any(
                    token in err_msg for token in ("503", "unavailable", "timeout")
                )
                logger.warning(f"[LLM {tier.value}] Attempt {attempt}/{max_retries} failed: {e}")
                if is_transient and attempt < max_retries:
                    await asyncio.sleep(delay)
                    delay *= 2
                else:
                    break

    raise last_error or RuntimeError("All LLM tiers and retries failed.")
