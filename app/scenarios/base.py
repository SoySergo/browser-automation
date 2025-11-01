"""
Base scenario abstract class for all service scenarios.
"""

import asyncio
from abc import ABC, abstractmethod
from typing import Dict, Optional
from app.services.browser_service import BrowserService
from app.models.session import Session, Proxy
from app.config import settings
from app.utils.screenshot_manager import screenshot_manager
from app.utils.logger import log


class BaseScenario(ABC):
    """
    Abstract base class for all service scenarios.
    Defines the interface that all scenarios must implement.
    Provides timing and screenshot utilities for clean architecture.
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
        self._action_counter = 0
        self._debug_mode = settings.DEBUG_MODE
        
        # Initialize screenshot manager for this scenario run
        if self._debug_mode:
            screenshot_manager.initialize_iteration()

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
    
    def _get_delay(self, delay_type: str) -> float:
        """
        Get appropriate delay based on debug mode.
        
        Args:
            delay_type: Type of delay (e.g., "BETWEEN_ACTIONS", "AFTER_NAVIGATION")
            
        Returns:
            Delay in seconds
        """
        if self._debug_mode:
            attr_name = f"DEBUG_DELAY_{delay_type}"
        else:
            attr_name = f"DELAY_{delay_type}"
        
        return getattr(settings, attr_name, 1.0)
    
    async def _wait(self, delay_type: str, custom_delay: Optional[float] = None):
        """
        Wait for configured delay time based on mode (debug/prod).
        
        Args:
            delay_type: Type of delay (e.g., "BETWEEN_ACTIONS", "AFTER_CLICK")
            custom_delay: Optional custom delay in seconds (overrides config)
        """
        delay = custom_delay if custom_delay is not None else self._get_delay(delay_type)
        
        mode = "DEBUG" if self._debug_mode else "PROD"
        log.debug(f"{mode} mode: waiting {delay}s ({delay_type})")
        
        await asyncio.sleep(delay)
    
    async def _execute_action(self, action_name: str, action_func, *args, **kwargs):
        """
        Execute an action with screenshots before/after (in debug mode).
        
        This method follows clean architecture principles by encapsulating
        the screenshot and action execution logic in the base class.
        
        Args:
            action_name: Human-readable action name for screenshots
            action_func: Async function to execute
            *args, **kwargs: Arguments to pass to action_func
            
        Returns:
            Result from action_func
        """
        # Get next action number
        self._action_counter += 1
        action_num = self._action_counter
        
        # Take screenshot before action (debug mode only)
        if self._debug_mode and self.browser_service and self.browser_service.page:
            await screenshot_manager.capture_before_action(
                self.browser_service.page, 
                action_name, 
                action_num
            )
        
        # Execute the action
        log.info(f"Executing action #{action_num:02d}: {action_name}")
        result = await action_func(*args, **kwargs)
        
        # Take screenshot after action (debug mode only)
        if self._debug_mode and self.browser_service and self.browser_service.page:
            await screenshot_manager.capture_after_action(
                self.browser_service.page, 
                action_name, 
                action_num
            )
        
        return result

    async def cleanup(self):
        """Cleanup resources (close browser, etc.)"""
        if self.browser_service:
            await self.browser_service.close()
        
        # Cleanup screenshot manager
        if self._debug_mode:
            screenshot_manager.cleanup()
