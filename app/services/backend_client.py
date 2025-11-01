"""
Backend HTTP client for sending sessions and captcha data.
"""

import httpx
from app.config import settings
from app.utils.logger import log
from app.models.session import Session
from app.models.request import CaptchaData


class BackendClient:
    """
    HTTP client for communicating with backend service.
    Sends completed sessions and captcha data.
    """

    def __init__(self):
        """Initialize HTTP client"""
        self.base_url = settings.BACKEND_BASE_URL
        self.client = httpx.AsyncClient(timeout=30.0)

    async def send_session(self, session: Session) -> bool:
        """
        Send completed session to backend.

        Args:
            session: Session object to send

        Returns:
            True if successful, False otherwise
        """
        try:
            log.debug(f"Sending session to backend: {self.base_url}/session")
            response = await self.client.post(
                f"{self.base_url}/session",
                json=session.model_dump(mode='json', exclude_none=True)
            )
            response.raise_for_status()
            log.info(f"Session sent successfully: {response.status_code}")
            return True
        except Exception as e:
            log.error(f"Failed to send session: {e}")
            return False

    async def send_captcha(self, captcha_data: CaptchaData) -> bool:
        """
        Send captcha data to backend for solving.

        Args:
            captcha_data: Captcha data object

        Returns:
            True if successful, False otherwise
        """
        try:
            log.debug(f"Sending captcha to backend: {self.base_url}/session/solve-captcha")
            response = await self.client.post(
                f"{self.base_url}/session/solve-captcha",
                json=captcha_data.model_dump(mode='json')
            )
            response.raise_for_status()
            log.info(f"Captcha data sent successfully: {response.status_code}")
            return True
        except Exception as e:
            log.error(f"Failed to send captcha: {e}")
            return False

    async def close(self):
        """Close HTTP client"""
        await self.client.aclose()


# Global backend client instance
backend_client = BackendClient()
