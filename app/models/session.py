"""
Session and Proxy data models matching Go backend structures.
"""

from pydantic import BaseModel, Field
from typing import Optional, Dict
from datetime import datetime
from enum import Enum


class SessionType(str, Enum):
    """Session type enumeration"""
    IPS_SESSION = "ips_session"
    RESIDENTIAL_SESSION = "residential_session"
    NONE = "none"


class ProxyType(str, Enum):
    """Proxy type enumeration"""
    IPS = "ips"
    RESIDENTIAL = "residential"


class Platform(str, Enum):
    """Platform enumeration"""
    IDEALISTA = "idealista"
    # Future: FACEBOOK, etc.


class Status(str, Enum):
    """Status enumeration"""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELED = "canceled"
    CAPTCHA = "captcha"


class Proxy(BaseModel):
    """Proxy configuration model"""
    id: Optional[int] = None
    type: ProxyType
    ip: str
    port: int = Field(ge=1, le=65535)
    user_name: Optional[str] = None
    password: Optional[str] = None
    is_active: bool = True
    expired: Optional[datetime] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    def to_url(self) -> str:
        """Convert proxy to URL format for Camoufox"""
        if self.user_name and self.password:
            return f"http://{self.user_name}:{self.password}@{self.ip}:{self.port}"
        return f"http://{self.ip}:{self.port}"

    def to_dict(self) -> Dict[str, str]:
        """Convert proxy to dict format for Camoufox"""
        proxy_dict = {
            'server': f"http://{self.ip}:{self.port}"
        }
        if self.user_name:
            proxy_dict['username'] = self.user_name
        if self.password:
            proxy_dict['password'] = self.password
        return proxy_dict


class Session(BaseModel):
    """Session model matching Go backend structure"""
    id: Optional[int] = None
    session_type: SessionType
    platform: Platform
    proxy: Proxy
    headers: Dict[str, str]
    cookies: Dict[str, str]
    status: Status = Status.PENDING
    is_active: bool = True
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
