"""
Idealista scenario implementation.
Simulates user behavior to create a session for Idealista.

Логика из docs/tasks/task/task.md:
1. Открыть страницу https://www.idealista.com/ с хедерами
2. Найти input #campoBus
3. Вписать "Barcel", выбрать первое
4. Подождать проверки капчи
5. Найти кнопку #showAllLink
6. Нажать и подождать загрузки списка
7. Найти первый объект из списка
8. Кликнуть на него
9. Подождать 5 секунд
10. Сохранить финальные хедеры/куки в сессию
11. Отправить сессию
"""

import random
import asyncio
import json
import os
from pathlib import Path
from typing import Dict, Optional
from app.scenarios.base import BaseScenario
from app.services.browser_service import BrowserService
from app.services.backend_client import backend_client
from app.models.session import Session, SessionType, Platform, Status, Proxy
from app.models.request import CaptchaData
from app.utils.captcha_detector import captcha_detector
from app.utils.retries import retry_on_failure
from app.utils.logger import log
from app.config import settings
from app.scenarios.idealista_selectors import (
    SEARCH_INPUT_SELECTOR,
    SHOW_ALL_LINK_SELECTOR,
    FIRST_PROPERTY_LINK_SELECTOR,
    FIRST_PROPERTY_TITLE_LINK,
    FIRST_PROPERTY_IMG_LINK,
    FIRST_PROPERTY_HREF_PATTERN,
    PROPERTY_PAGE_INDICATOR,
    COOKIE_ACCEPT_BUTTON,
    COOKIE_BANNER
)



class IdealistaScenario(BaseScenario):
    """
    Idealista scenario: Navigate homepage -> Search city -> Open property.
    Handles captcha detection at each step.
    
    Headers are generated automatically by Camoufox for each session.
    """

    def __init__(self, proxy: Proxy, headers: Optional[Dict[str, str]] = None):
        super().__init__(proxy, headers)
        self.base_url = settings.IDEALISTA_BASE_URL

    async def execute(self) -> Session:
        """
        Execute Idealista scenario согласно task.md.

        Flow:
        1. Открыть страницу https://www.idealista.com/
        2. Принять cookies (если баннер есть)
        3. Найти input #campoBus и ввести "Barcel"
        4. Выбрать первое из выпадающего списка
        5. Проверить капчу
        6. Найти и нажать на кнопку #showAllLink
        7. Дождаться загрузки списка объектов (10 секунд)
        8. Найти и кликнуть на первый объект
        9. Подождать 10 секунд
        10. Сохранить финальные cookies и headers в файл
        11. Отправить сессию в backend

        Returns:
            Completed Session object

        Raises:
            Exception if scenario fails
        """
        log.info("Starting Idealista scenario (task.md implementation) [TEST MODE: extended delays]")

        try:
            # Initialize browser
            self.browser_service = BrowserService(self.proxy, self.headers)
            await self.browser_service.launch()

            # Step 1: Navigate to homepage
            if not await self._navigate_to_homepage():
                raise Exception("Failed to load homepage")

            # Step 1.5: Accept cookies if banner appears
            await self._accept_cookies()

            # Delay between actions (test mode)
            log.debug("Test mode: waiting 5 seconds between actions")
            await asyncio.sleep(5)

            # Step 2: Search for Barcelona (вводим "Barcel" и выбираем первое)
            if not await self._search_barcelona():
                raise Exception("Failed to search for Barcelona")

            # Delay between actions (test mode)
            log.debug("Test mode: waiting 5 seconds between actions")
            await asyncio.sleep(5)

            # Step 3: Click "Ver las X viviendas" button
            if not await self._click_show_all_link():
                raise Exception("Failed to click show all link")

            # Wait 10 seconds on property list page (test mode)
            log.info("Test mode: waiting 10 seconds on property list page")
            await asyncio.sleep(10)

            # Step 4: Open first property from list
            if not await self._open_first_property():
                raise Exception("Failed to open first property")

            # Wait 10 seconds on property page (test mode)
            log.info("Test mode: waiting 10 seconds on property page")
            await asyncio.sleep(10)

            # Step 5: Save cookies and headers to file
            await self._save_request_data()

            # Step 6: Create session and send to backend
            session = await self._create_session()
            await backend_client.send_session(session)

            log.info("Idealista scenario completed successfully")
            return session

        except Exception as e:
            log.error(f"Idealista scenario failed: {e}")
            raise
        finally:
            await self.cleanup()

    @retry_on_failure(max_retries=3)
    async def _navigate_to_homepage(self) -> bool:
        """
        Navigate to Idealista homepage and check for captcha.

        Returns:
            True if successful, False if captcha detected

        Raises:
            Exception if navigation fails after retries
        """
        log.info(f"Navigating to homepage: {self.base_url}")

        if not await self.browser_service.navigate(self.base_url):
            return False

        # Test mode: increased wait time
        log.debug("Test mode: waiting 5 seconds for page to settle")
        await asyncio.sleep(5)

        # Check for captcha
        if await captcha_detector.detect(self.browser_service.page):
            await self._handle_captcha()
            return False

        return True

    async def _accept_cookies(self):
        """
        Accept cookies banner if it appears.
        Idealista shows cookie consent (Didomi) that blocks interactions.
        """
        log.info("Checking for cookie consent banner")
        
        try:
            page = self.browser_service.page
            
            # Wait for cookie banner to appear (max 3 seconds)
            try:
                cookie_button = await page.wait_for_selector(
                    COOKIE_ACCEPT_BUTTON, 
                    timeout=3000,
                    state='visible'
                )
                
                if cookie_button:
                    log.info("Cookie consent banner found, accepting...")
                    await cookie_button.click()
                    
                    # Wait for banner to disappear
                    await asyncio.sleep(1)
                    
                    log.info("Cookie consent accepted successfully")
                else:
                    log.debug("No cookie banner found")
                    
            except Exception as e:
                log.debug(f"Cookie banner not found or already accepted: {e}")
                
        except Exception as e:
            log.warning(f"Error handling cookie consent: {e}")
            # Don't fail the scenario if cookie handling fails

    async def _search_barcelona(self) -> bool:
        """
        Ввести "Barcel" в поле поиска и выбрать первое из выпадающего списка.
        Согласно task.md: найти input #campoBus, вписать "Barcel", выбрать первое.

        Returns:
            True if successful, False if captcha detected or search failed
        """
        log.info("Searching for Barcelona (entering 'Barcel')")

        try:
            page = self.browser_service.page

            # Найти поле поиска #campoBus
            log.debug(f"Waiting for search input: {SEARCH_INPUT_SELECTOR}")
            search_input = await page.wait_for_selector(SEARCH_INPUT_SELECTOR, timeout=10000)

            if not search_input:
                log.error("Search input field not found")
                return False

            # Кликнуть на поле для активации
            await search_input.click()
            # Test mode: increased delay
            await asyncio.sleep(1)

            # Ввести "Barcel" с задержкой между символами (имитация человека)
            log.debug("Typing 'Barcel' into search field")
            # Test mode: increased typing delay
            await search_input.type("Barcel", delay=200)

            # Подождать появления выпадающего списка
            # Test mode: increased wait
            await asyncio.sleep(2.5)

            # Нажать стрелку вниз чтобы выбрать первое из списка, затем Enter
            log.debug("Selecting first option from dropdown")
            await page.keyboard.press('ArrowDown')
            # Test mode: increased delay
            await asyncio.sleep(0.5)
            await page.keyboard.press('Enter')

            # Подождать загрузки страницы с результатами
            # Test mode: increased wait
            await asyncio.sleep(4)

            # Check for captcha
            if await captcha_detector.detect(page):
                await self._handle_captcha()
                return False

            log.info("Barcelona search completed successfully")
            return True

        except Exception as e:
            log.error(f"Barcelona search failed: {e}")
            return False

    async def _click_show_all_link(self) -> bool:
        """
        Найти и нажать на кнопку "Ver las X viviendas" (#showAllLink).
        Согласно task.md: найти кнопку #showAllLink, нажать и подождать загрузки списка.

        Returns:
            True if successful, False if captcha detected or failed
        """
        log.info("Clicking 'Ver las X viviendas' button")

        try:
            page = self.browser_service.page

            # Найти кнопку #showAllLink
            log.debug(f"Waiting for show all link: {SHOW_ALL_LINK_SELECTOR}")
            show_all_link = await page.wait_for_selector(SHOW_ALL_LINK_SELECTOR, timeout=10000)

            if not show_all_link:
                log.error("Show all link button not found")
                return False

            # Кликнуть на кнопку
            log.debug("Clicking show all link")
            await show_all_link.click()

            # Подождать загрузки списка объектов
            log.debug("Waiting for property list to load")
            await page.wait_for_load_state('domcontentloaded')
            # Test mode: increased wait
            await asyncio.sleep(4)

            # Check for captcha
            if await captcha_detector.detect(page):
                await self._handle_captcha()
                return False

            log.info("Show all link clicked successfully, property list loaded")
            return True

        except Exception as e:
            log.error(f"Failed to click show all link: {e}")
            return False

    async def _open_first_property(self) -> bool:
        """
        Найти и кликнуть на первый объект недвижимости из списка.
        ВАЖНО: Кликаем именно на ссылку объекта, а не на агента!
        Согласно task.md: найти первый объект, кликнуть на него.

        Returns:
            True if successful, False if captcha detected or open failed
        """
        log.info("Opening first property from list")

        try:
            page = self.browser_service.page

            # Попробуем несколько селекторов, чтобы найти именно ссылку на объект
            selectors_to_try = [
                FIRST_PROPERTY_HREF_PATTERN,  # a[href*="/inmueble/"] - самый надежный
                FIRST_PROPERTY_TITLE_LINK,     # ссылка в блоке с информацией
                FIRST_PROPERTY_IMG_LINK,       # ссылка на изображении
                FIRST_PROPERTY_LINK_SELECTOR,  # a.item-link
            ]

            first_property = None
            used_selector = None

            for selector in selectors_to_try:
                log.debug(f"Trying selector: {selector}")
                try:
                    first_property = await page.wait_for_selector(selector, timeout=3000)
                    if first_property:
                        # Проверяем что это действительно ссылка на объект, а не на агента
                        href = await first_property.get_attribute('href')
                        if href and '/inmueble/' in href:
                            used_selector = selector
                            log.debug(f"Found property link with selector: {selector}")
                            break
                        else:
                            log.debug(f"Link found but not a property: {href}")
                            first_property = None
                except Exception as e:
                    log.debug(f"Selector {selector} failed: {e}")
                    continue

            if not first_property:
                log.error("First property link not found with any selector")
                return False

            # Получить URL для логов
            href = await first_property.get_attribute('href')
            log.info(f"Opening property URL: {href}")

            # Кликнуть на ссылку
            await first_property.click()

            # Подождать загрузки страницы объекта
            log.debug("Waiting for property page to load")
            await page.wait_for_load_state('domcontentloaded')

            # Проверяем что мы на странице объекта (URL должен содержать /inmueble/)
            current_url = page.url
            if '/inmueble/' not in current_url:
                log.error(f"Opened wrong page (not property page): {current_url}")
                return False

            # Попытаться дождаться индикатора страницы объекта
            try:
                await page.wait_for_selector(PROPERTY_PAGE_INDICATOR, timeout=5000)
                log.debug("Property page indicator found")
            except Exception:
                log.warning(f"Property page indicator {PROPERTY_PAGE_INDICATOR} not found, but URL is correct")

            # Check for captcha
            if await captcha_detector.detect(page):
                await self._handle_captcha()
                return False

            log.info("First property opened successfully")
            return True

        except Exception as e:
            log.error(f"Failed to open first property: {e}")
            return False

    async def _handle_captcha(self):
        """
        Handle captcha detection by sending data to backend.
        Does NOT wait for captcha solution - just sends and finishes.
        """
        log.warning("Captcha detected, sending to backend")

        url = await self.browser_service.get_url()
        html = await self.browser_service.get_html()
        cookies = await self.browser_service.get_cookies()
        headers = await self.browser_service.get_headers()

        captcha_data = CaptchaData(
            url=url,
            html=html,
            headers=headers,
            cookies=cookies,
            proxy=self.proxy
        )

        await backend_client.send_captcha(captcha_data)
        log.info("Captcha data sent to backend")

    async def _save_request_data(self):
        """
        Save cookies and headers to files/request_data_{increment}.json.
        Finds next available increment number automatically.
        """
        log.info("Saving request data (cookies and headers) to file")

        try:
            # Get current cookies and headers
            cookies = await self.browser_service.get_cookies()
            headers = await self.browser_service.get_headers()
            current_url = await self.browser_service.get_url()

            # Create files directory if it doesn't exist
            files_dir = Path("files")
            files_dir.mkdir(exist_ok=True)

            # Find next available increment number
            increment = 1
            while (files_dir / f"request_data_{increment}.json").exists():
                increment += 1

            # Prepare data to save
            request_data = {
                "url": current_url,
                "cookies": cookies,
                "headers": headers,
                "proxy": {
                    "type": self.proxy.type,
                    "ip": self.proxy.ip,
                    "port": self.proxy.port,
                    "user_name": self.proxy.user_name
                }
            }

            # Save to file
            file_path = files_dir / f"request_data_{increment}.json"
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(request_data, f, indent=2, ensure_ascii=False)

            log.info(f"Request data saved to {file_path}")
            log.debug(f"Saved {len(cookies)} cookies and {len(headers)} headers")

        except Exception as e:
            log.error(f"Failed to save request data: {e}")
            # Don't raise - this is not critical for scenario execution

    async def _create_session(self) -> Session:
        """
        Create session object from current browser state.

        Returns:
            Session object with cookies and headers
        """
        cookies = await self.browser_service.get_cookies()
        headers = await self.browser_service.get_headers()

        # Determine session type based on proxy type
        if self.proxy.type == "ips":
            session_type = SessionType.IPS_SESSION
        elif self.proxy.type == "residential":
            session_type = SessionType.RESIDENTIAL_SESSION
        else:
            session_type = SessionType.NONE

        session = Session(
            session_type=session_type,
            platform=Platform.IDEALISTA,
            proxy=self.proxy,
            headers=headers,
            cookies=cookies,
            status=Status.COMPLETED
        )

        log.debug(f"Session created: {len(cookies)} cookies, {len(headers)} headers")
        return session
