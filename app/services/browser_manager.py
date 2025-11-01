"""
Browser manager for controlling concurrent browser instances.
"""

import asyncio
from app.config import settings
from app.utils.logger import log


class BrowserManager:
    """
    Manages browser pool using asyncio Semaphore to limit concurrent browsers.
    """

    def __init__(self, max_browsers: int = None):
        """
        Initialize browser manager.

        Args:
            max_browsers: Maximum number of concurrent browsers (default from settings)
        """
        self.max_browsers = max_browsers or settings.MAX_CONCURRENT_BROWSERS
        self.semaphore = asyncio.Semaphore(self.max_browsers)
        self.active_count = 0
        self._lock = asyncio.Lock()

    async def acquire(self):
        """Acquire browser slot (blocks if limit reached)"""
        await self.semaphore.acquire()
        async with self._lock:
            self.active_count += 1
            log.info(f"Browser acquired. Active: {self.active_count}/{self.max_browsers}")

    async def release(self):
        """Release browser slot"""
        async with self._lock:
            self.active_count -= 1
            log.info(f"Browser released. Active: {self.active_count}/{self.max_browsers}")
        self.semaphore.release()

    def get_active_count(self) -> int:
        """Get current number of active browsers"""
        return self.active_count


# Global browser manager instance
browser_manager = BrowserManager()
