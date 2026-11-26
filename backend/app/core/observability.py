import logging
from typing import Any
from app.core.config import settings

logger = logging.getLogger(__name__)

def get_langfuse_callback() -> Any | None:
    """
    Returns a Langfuse callback handler if API keys are configured,
    otherwise returns None without breaking agent execution.
    """
    if settings.LANGFUSE_PUBLIC_KEY and settings.LANGFUSE_SECRET_KEY:
        try:
            from langfuse.callback import CallbackHandler
            return CallbackHandler(
                public_key=settings.LANGFUSE_PUBLIC_KEY,
                secret_key=settings.LANGFUSE_SECRET_KEY,
                host=settings.LANGFUSE_HOST,
            )
        except Exception as e:
            logger.warning(f"Failed to initialize Langfuse callback handler: {e}")
            return None
    return None
