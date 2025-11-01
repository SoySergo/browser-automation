"""
Captcha detection utilities using simple heuristics.
Specialized for DataDome detection (used by Idealista).
"""

from typing import Any
from app.utils.logger import log


class CaptchaDetector:
    """
    Detects captcha presence on a page using heuristics.
    
    PRIMARY FOCUS: DataDome captcha detection (used by Idealista)
    
    DataDome indicators:
    - iframe with src containing "geo.captcha-delivery.com"
    - div with id "captcha-box" or "datadome"
    - Script tags loading from datadome.co
    - Specific DataDome challenge page patterns
    """

    # DataDome specific selectors (PRIMARY)
    DATADOME_SELECTORS = [
        'iframe[src*="geo.captcha-delivery.com"]',
        'iframe[src*="datadome"]',
        '#captcha-box',
        'div[id*="datadome"]',
        'div[class*="datadome"]',
        '.datadome-captcha',
    ]

    # Other common captcha selectors (SECONDARY)
    CAPTCHA_SELECTORS = [
        'iframe[src*="recaptcha"]:visible',
        'iframe[src*="hcaptcha"]:visible',
        '#g-recaptcha',
        '.g-recaptcha',
        'div.h-captcha',
    ]

    # DataDome specific text indicators
    DATADOME_TEXT_INDICATORS = [
        'security check',
        'verifying you are human',
        'unusual activity',
        'captcha-delivery',
        'protected by datadome',
    ]

    # Text indicators that MUST appear in visible body text (not scripts/meta)
    # More specific to avoid false positives
    CAPTCHA_TEXT_INDICATORS = [
        'verify you are human',
        'not a robot',
        'complete the captcha',
        'security check required',
        'unusual traffic detected',
        'automated requests blocked',
    ]

    @staticmethod
    async def detect(page: Any) -> bool:
        """
        Detect if captcha is present on the page.
        Prioritizes DataDome detection, then falls back to generic captcha detection.

        Args:
            page: Playwright page object

        Returns:
            True if captcha detected, False otherwise
        """
        try:
            # PRIORITY 1: Check for DataDome captcha (most common on Idealista)
            for selector in CaptchaDetector.DATADOME_SELECTORS:
                try:
                    element = await page.query_selector(selector)
                    if element:
                        # Check if element is visible
                        is_visible = await element.is_visible()
                        if is_visible:
                            log.warning(f"DataDome captcha detected via selector: {selector}")
                            return True
                except Exception:
                    continue

            # PRIORITY 2: Check for other captcha iframes
            for selector in CaptchaDetector.CAPTCHA_SELECTORS:
                try:
                    element = await page.query_selector(selector)
                    if element:
                        # Check if element is visible
                        is_visible = await element.is_visible()
                        if is_visible:
                            log.warning(f"Captcha detected via visible selector: {selector}")
                            return True
                except Exception:
                    continue

            # PRIORITY 3: Check for DataDome in page URL
            try:
                current_url = page.url
                if 'geo.captcha-delivery.com' in current_url or 'datadome' in current_url:
                    log.warning(f"DataDome captcha detected via URL: {current_url}")
                    return True
            except Exception:
                pass

            # PRIORITY 4: Check VISIBLE body text for DataDome indicators
            try:
                visible_text = await page.evaluate("""
                    () => {
                        return document.body ? document.body.innerText : '';
                    }
                """)
                visible_text_lower = visible_text.lower()

                # First check DataDome specific text
                for indicator in CaptchaDetector.DATADOME_TEXT_INDICATORS:
                    if indicator in visible_text_lower:
                        log.warning(f"DataDome captcha detected via visible text: {indicator}")
                        return True

                # Then check generic captcha text
                for indicator in CaptchaDetector.CAPTCHA_TEXT_INDICATORS:
                    if indicator in visible_text_lower:
                        log.warning(f"Captcha detected via visible text: {indicator}")
                        return True
            except Exception:
                pass

            # PRIORITY 5: Check for DataDome challenge page title
            try:
                title = await page.title()
                if title and ('security check' in title.lower() or 'captcha' in title.lower()):
                    log.warning(f"Captcha detected via page title: {title}")
                    return True
            except Exception:
                pass

            return False

        except Exception as e:
            log.error(f"Error detecting captcha: {e}")
            # In case of error, assume no captcha (fail open)
            return False


# Global captcha detector instance
captcha_detector = CaptchaDetector()
