"""
Retry decorator for handling failures with exponential backoff.
"""

import asyncio
from functools import wraps
from typing import Callable
from app.utils.logger import log
from app.config import settings


def retry_on_failure(max_retries: int = None, delay: float = 1.0):
    """
    Decorator to retry async functions on failure with exponential backoff.

    Args:
        max_retries: Maximum number of retries (default from settings)
        delay: Initial delay between retries in seconds

    Usage:
        @retry_on_failure(max_retries=3, delay=1.0)
        async def my_function():
            ...
    """
    if max_retries is None:
        max_retries = settings.MAX_RETRIES

    def decorator(func: Callable):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            last_exception = None

            for attempt in range(max_retries):
                try:
                    return await func(*args, **kwargs)
                except Exception as e:
                    last_exception = e
                    log.warning(
                        f"{func.__name__} attempt {attempt + 1}/{max_retries} failed: {e}"
                    )

                    if attempt < max_retries - 1:
                        # Exponential backoff
                        sleep_time = delay * (attempt + 1)
                        log.debug(f"Retrying in {sleep_time} seconds...")
                        await asyncio.sleep(sleep_time)

            log.error(f"{func.__name__} failed after {max_retries} attempts")
            raise last_exception

        return wrapper
    return decorator
