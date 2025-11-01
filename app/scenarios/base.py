"""
Base scenario abstract class for all service scenarios.
"""

from abc import ABC, abstractmethod
from app.services.browser_service import BrowserService
from app.models.session import Session, Proxy
from typing import Dict, Optional


class BaseScenario(ABC):
    """
    Abstract base class for all service scenarios.
    Defines the interface that all scenarios must implement.
    """

    def __init__(self, proxy: Proxy, headers: Optional[Dict[str, str]] = None):
        """
        Initialize scenario.

        Args:
            proxy: Proxy configuration
            headers: Optional HTTP headers (Camoufox generates most headers automatically)
        """
        self.proxy = proxy
        self.headers = headers or {}
        self.browser_service: Optional[BrowserService] = None

    @abstractmethod
    async def execute(self) -> Session:
        """
        Execute the scenario and return a completed session.

        Returns:
            Session object with cookies and headers

        Raises:
            Exception if scenario fails
        """
        pass

    async def cleanup(self):
        """Cleanup resources (close browser, etc.)"""
        if self.browser_service:
            await self.browser_service.close()
