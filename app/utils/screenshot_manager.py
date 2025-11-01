"""
Screenshot manager for debug mode.
Handles automatic screenshot capture before/after actions with numbering.
"""

import os
from pathlib import Path
from typing import Optional
from datetime import datetime
from app.config import settings
from app.utils.logger import log


class ScreenshotManager:
    """
    Manages screenshot capture for debug mode.
    Creates iteration folders and names files with action numbering.
    
    File naming pattern: {action_num:02d}_{stage}_{action_name}.png
    Example: 01_before_select_city.png, 01_after_select_city.png
    """
    
    def __init__(self):
        """Initialize screenshot manager"""
        self.enabled = settings.DEBUG_MODE
        self.base_dir = Path(settings.SCREENSHOTS_DIR)
        self.iteration_dir: Optional[Path] = None
        self.action_counter = 0
        
    def initialize_iteration(self, iteration_id: Optional[str] = None) -> Optional[Path]:
        """
        Create a new iteration directory for screenshots.
        
        Args:
            iteration_id: Optional custom iteration identifier. If None, uses timestamp.
            
        Returns:
            Path to iteration directory or None if disabled
        """
        if not self.enabled:
            return None
            
        try:
            # Create base directory if it doesn't exist
            self.base_dir.mkdir(parents=True, exist_ok=True)
            
            # Find next available iteration number
            if iteration_id is None:
                iteration_num = 1
                while (self.base_dir / f"iteration_{iteration_num:03d}").exists():
                    iteration_num += 1
                iteration_id = f"iteration_{iteration_num:03d}"
            
            # Create iteration directory
            self.iteration_dir = self.base_dir / iteration_id
            self.iteration_dir.mkdir(parents=True, exist_ok=True)
            
            # Reset action counter for new iteration
            self.action_counter = 0
            
            log.info(f"Initialized screenshot directory: {self.iteration_dir}")
            return self.iteration_dir
            
        except Exception as e:
            log.error(f"Failed to initialize screenshot directory: {e}")
            self.enabled = False
            return None
    
    def get_next_action_number(self) -> int:
        """
        Get next action number and increment counter.
        
        Returns:
            Current action number
        """
        self.action_counter += 1
        return self.action_counter
    
    def get_screenshot_path(self, action_name: str, stage: str, action_num: Optional[int] = None) -> Optional[Path]:
        """
        Generate screenshot path for an action.
        
        Args:
            action_name: Name of the action (e.g., "select_city", "click_button")
            stage: Stage of action ("before" or "after")
            action_num: Optional action number (if None, uses counter)
            
        Returns:
            Path for screenshot file or None if disabled
        """
        if not self.enabled or self.iteration_dir is None:
            return None
        
        # Use provided action number or current counter
        if action_num is None:
            action_num = self.action_counter
        
        # Sanitize action name (replace spaces with underscores, remove special chars)
        safe_action_name = action_name.replace(" ", "_").replace("-", "_")
        safe_action_name = "".join(c for c in safe_action_name if c.isalnum() or c == "_")
        
        # Format: {action_num:02d}_{stage}_{action_name}.png
        filename = f"{action_num:02d}_{stage}_{safe_action_name}.png"
        
        return self.iteration_dir / filename
    
    async def capture_before_action(self, page, action_name: str, action_num: Optional[int] = None) -> Optional[Path]:
        """
        Capture screenshot before an action.
        
        Args:
            page: Playwright page object
            action_name: Name of the action
            action_num: Optional action number
            
        Returns:
            Path to saved screenshot or None
        """
        if not self.enabled:
            return None
        
        try:
            screenshot_path = self.get_screenshot_path(action_name, "before", action_num)
            if screenshot_path is None:
                return None
            
            await page.screenshot(path=str(screenshot_path), full_page=True)
            log.debug(f"Screenshot captured: {screenshot_path.name}")
            return screenshot_path
            
        except Exception as e:
            log.warning(f"Failed to capture before screenshot for '{action_name}': {e}")
            return None
    
    async def capture_after_action(self, page, action_name: str, action_num: Optional[int] = None) -> Optional[Path]:
        """
        Capture screenshot after an action.
        
        Args:
            page: Playwright page object
            action_name: Name of the action
            action_num: Optional action number
            
        Returns:
            Path to saved screenshot or None
        """
        if not self.enabled:
            return None
        
        try:
            screenshot_path = self.get_screenshot_path(action_name, "after", action_num)
            if screenshot_path is None:
                return None
            
            await page.screenshot(path=str(screenshot_path), full_page=True)
            log.debug(f"Screenshot captured: {screenshot_path.name}")
            return screenshot_path
            
        except Exception as e:
            log.warning(f"Failed to capture after screenshot for '{action_name}': {e}")
            return None
    
    def cleanup(self):
        """Reset manager state"""
        self.iteration_dir = None
        self.action_counter = 0


# Global screenshot manager instance
screenshot_manager = ScreenshotManager()
