"""
Simple test to verify debug/prod mode configuration and timing.
Run this to check if the implementation works correctly.
"""

import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app.config import settings
from app.utils.screenshot_manager import screenshot_manager


def test_config():
    """Test configuration loading"""
    print("=" * 60)
    print("CONFIGURATION TEST")
    print("=" * 60)
    
    print(f"\nDEBUG_MODE: {settings.DEBUG_MODE}")
    print(f"BROWSER_HEADLESS: {settings.BROWSER_HEADLESS}")
    print(f"SCREENSHOTS_DIR: {settings.SCREENSHOTS_DIR}")
    
    print("\n--- Production Timings ---")
    print(f"DELAY_BETWEEN_ACTIONS: {settings.DELAY_BETWEEN_ACTIONS}s")
    print(f"DELAY_AFTER_NAVIGATION: {settings.DELAY_AFTER_NAVIGATION}s")
    print(f"DELAY_AFTER_TYPING: {settings.DELAY_AFTER_TYPING}s")
    print(f"DELAY_AFTER_CLICK: {settings.DELAY_AFTER_CLICK}s")
    print(f"DELAY_ON_PROPERTY_LIST: {settings.DELAY_ON_PROPERTY_LIST}s")
    print(f"DELAY_ON_PROPERTY_PAGE: {settings.DELAY_ON_PROPERTY_PAGE}s")
    
    print("\n--- Debug Timings ---")
    print(f"DEBUG_DELAY_BETWEEN_ACTIONS: {settings.DEBUG_DELAY_BETWEEN_ACTIONS}s")
    print(f"DEBUG_DELAY_AFTER_NAVIGATION: {settings.DEBUG_DELAY_AFTER_NAVIGATION}s")
    print(f"DEBUG_DELAY_AFTER_TYPING: {settings.DEBUG_DELAY_AFTER_TYPING}s")
    print(f"DEBUG_DELAY_AFTER_CLICK: {settings.DEBUG_DELAY_AFTER_CLICK}s")
    print(f"DEBUG_DELAY_ON_PROPERTY_LIST: {settings.DEBUG_DELAY_ON_PROPERTY_LIST}s")
    print(f"DEBUG_DELAY_ON_PROPERTY_PAGE: {settings.DEBUG_DELAY_ON_PROPERTY_PAGE}s")
    
    print("\n✓ Configuration test passed!")


def test_screenshot_manager():
    """Test screenshot manager initialization"""
    print("\n" + "=" * 60)
    print("SCREENSHOT MANAGER TEST")
    print("=" * 60)
    
    print(f"\nScreenshot Manager Enabled: {screenshot_manager.enabled}")
    print(f"Base Directory: {screenshot_manager.base_dir}")
    
    if screenshot_manager.enabled:
        iteration_dir = screenshot_manager.initialize_iteration()
        print(f"Initialized Iteration Directory: {iteration_dir}")
        
        # Test path generation
        action_num = screenshot_manager.get_next_action_number()
        path_before = screenshot_manager.get_screenshot_path("test_action", "before", action_num)
        path_after = screenshot_manager.get_screenshot_path("test_action", "after", action_num)
        
        print(f"\nExample screenshot paths:")
        print(f"  Before: {path_before}")
        print(f"  After: {path_after}")
        
        screenshot_manager.cleanup()
        print("\n✓ Screenshot manager test passed!")
    else:
        print("\n⚠ Screenshot manager disabled (DEBUG_MODE=False)")
        print("✓ Screenshot manager test passed (disabled mode)!")


def main():
    """Run all tests"""
    try:
        test_config()
        test_screenshot_manager()
        
        print("\n" + "=" * 60)
        print("ALL TESTS PASSED!")
        print("=" * 60)
        
        if settings.DEBUG_MODE:
            print("\n🔍 DEBUG MODE ACTIVE")
            print("   - Browser will be visible")
            print("   - Extended delays enabled")
            print("   - Screenshots will be saved")
        else:
            print("\n🚀 PRODUCTION MODE ACTIVE")
            print("   - Browser will be headless")
            print("   - Realistic delays enabled")
            print("   - No screenshots")
        
    except Exception as e:
        print(f"\n❌ TEST FAILED: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
