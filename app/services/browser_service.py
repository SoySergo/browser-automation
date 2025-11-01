"""
Browser service wrapping Camoufox async API.
"""

from camoufox.async_api import AsyncCamoufox
from typing import Dict, Optional
from pathlib import Path
from app.models.session import Proxy
from app.config import settings
from app.utils.logger import log


class BrowserService:
    """
    Service for managing Camoufox browser operations.
    Handles browser launch, navigation, data extraction.
    
    Camoufox automatically generates unique headers for each session.
    """

    def __init__(self, proxy: Proxy, headers: Optional[Dict[str, str]] = None):
        """
        Initialize browser service.

        Args:
            proxy: Proxy configuration
            headers: Optional custom HTTP headers (Camoufox generates most automatically)
        """
        self.proxy = proxy
        self.headers = headers or {}
        self.browser: Optional[AsyncCamoufox] = None
        self.page = None

    async def launch(self):
        """
        Launch Camoufox browser with proxy and automatic headers generation.

        Camoufox автоматически генерирует:
        - Реалистичный User-Agent
        - Accept headers
        - Locale и timezone на основе proxy IP (geoip=True)
        - Canvas, WebGL, Audio fingerprints

        Мы добавляем только кастомные заголовки если они переданы.
        """
        log.debug(f"Launching browser with proxy: {self.proxy.ip}:{self.proxy.port}")

        # Launch Camoufox with anti-detection features
        self.browser = await AsyncCamoufox(
            proxy=self.proxy.to_dict(),
            geoip=True,  # Auto timezone/locale based on proxy IP
            headless=settings.BROWSER_HEADLESS,
            # Camoufox автоматически генерирует User-Agent и другие headers
            # Дополнительные опции: humanize=True для имитации человеческого поведения
        ).__aenter__()

        # Create new page
        self.page = await self.browser.new_page()

        # Set extra HTTP headers только если они специфичны
        # Camoufox уже установил базовые headers
        # Добавляем только дополнительные, например Sec-GPC
        extra_headers = {}
        if "Sec-GPC" in self.headers:
            extra_headers["Sec-GPC"] = self.headers["Sec-GPC"]

        if extra_headers:
            await self.page.set_extra_http_headers(extra_headers)
            log.debug(f"Set extra headers: {extra_headers}")

        # Set default timeout
        self.page.set_default_timeout(settings.PAGE_LOAD_TIMEOUT)

        log.info("Browser launched successfully with auto-generated headers")

    async def navigate(self, url: str, wait_until: str = 'domcontentloaded') -> bool:
        """
        Navigate to URL with timeout.

        Args:
            url: URL to navigate to
            wait_until: When to consider navigation succeeded

        Returns:
            True if navigation successful, False otherwise
        """
        try:
            log.debug(f"Navigating to: {url}")
            await self.page.goto(url, wait_until=wait_until)
            log.debug(f"Successfully loaded: {url}")
            return True
        except Exception as e:
            log.error(f"Navigation failed for {url}: {e}")
            return False

    async def get_cookies(self) -> Dict[str, str]:
        """
        Extract cookies from browser context.

        Returns:
            Dictionary of cookies {name: value}
        """
        context = self.page.context
        cookies = await context.cookies()
        return {cookie['name']: cookie['value'] for cookie in cookies}

    async def get_headers(self) -> Dict[str, str]:
        """
        Get current headers from the browser.

        Camoufox automatically generates realistic headers including User-Agent.
        This method extracts actual headers being sent by the browser.

        Returns:
            Dictionary of headers from current browser state
        """
        try:
            # Получаем headers из последнего запроса
            # Используем JavaScript для извлечения navigator данных
            user_agent = await self.page.evaluate("navigator.userAgent")
            language = await self.page.evaluate("navigator.language")

            # Получаем URL для Referer
            current_url = self.page.url

            # Формируем финальный набор headers
            # Camoufox уже установил реалистичные заголовки, добавляем динамические
            final_headers = {
                "User-Agent": user_agent,
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                "Accept-Language": f"{language},en-US;q=0.5,en;q=0.3",
                "Accept-Encoding": "gzip, deflate, br, zstd",
                "Referer": current_url,
                "Connection": "keep-alive",
                "Upgrade-Insecure-Requests": "1",
                "Sec-Fetch-Dest": "document",
                "Sec-Fetch-Mode": "navigate",
                "Sec-Fetch-Site": "same-origin",
                "Sec-Fetch-User": "?1",
                "Priority": "u=0, i",
            }

            # Добавляем дополнительные заголовки из начальной конфигурации, если они есть
            if "Sec-GPC" in self.headers:
                final_headers["Sec-GPC"] = self.headers["Sec-GPC"]

            log.debug(f"Extracted headers with User-Agent: {user_agent[:50]}...")
            return final_headers

        except Exception as e:
            log.warning(f"Failed to extract dynamic headers: {e}, returning initial headers")
            return self.headers.copy()

    async def get_html(self) -> str:
        """
        Get current page HTML content.

        Returns:
            HTML content as string
        """
        return await self.page.content()

    async def get_url(self) -> str:
        """
        Get current page URL.

        Returns:
            Current URL
        """
        return self.page.url
    
    async def take_screenshot(self, filepath: Path, full_page: bool = True) -> bool:
        """
        Take a screenshot of the current page.
        
        Args:
            filepath: Path where to save the screenshot
            full_page: Whether to capture full page or just viewport
            
        Returns:
            True if screenshot was taken successfully, False otherwise
        """
        try:
            await self.page.screenshot(path=str(filepath), full_page=full_page)
            log.debug(f"Screenshot saved to: {filepath}")
            return True
        except Exception as e:
            log.warning(f"Failed to take screenshot: {e}")
            return False

    async def close(self):
        """Close browser and cleanup resources"""
        log.debug("Closing browser")
        if self.page:
            await self.page.close()
        if self.browser:
            await self.browser.__aexit__(None, None, None)
        log.info("Browser closed")
