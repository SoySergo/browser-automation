"""
API request models.
"""

from pydantic import BaseModel, Field
from typing import Dict, Optional
from app.models.session import Proxy


class CreateSessionRequest(BaseModel):
    """
    Request model for creating a new session.
    
    Headers are optional - Camoufox automatically generates unique, realistic headers
    for each session including User-Agent, Accept-Language, fingerprints, etc.
    Only pass headers if you need to add specific custom headers (e.g., Sec-GPC).
    """
    proxy: Proxy
    headers: Optional[Dict[str, str]] = Field(default_factory=dict)
    service_name: str  # "idealista", "facebook", etc.


class CaptchaData(BaseModel):
    """Captcha data model for sending to backend"""
    url: str
    html: str
    headers: Dict[str, str]
    cookies: Dict[str, str]
    proxy: Proxy
