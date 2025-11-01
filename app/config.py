"""
Application configuration using pydantic-settings.
"""

from pydantic_settings import BaseSettings
from typing import List


class Settings(BaseSettings):
    """Application settings loaded from environment variables"""

    # Server Configuration
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # Browser Configuration
    MAX_CONCURRENT_BROWSERS: int = 4
    PAGE_LOAD_TIMEOUT: int = 30000  # milliseconds
    MAX_RETRIES: int = 3
    BROWSER_HEADLESS: bool = False  # MVP: visible for debugging

    # Backend Configuration
    BACKEND_BASE_URL: str = "http://localhost:8010"

    # Idealista Configuration
    IDEALISTA_BASE_URL: str = "https://www.idealista.com"
    SPANISH_CITIES: List[str] = [
        "Madrid", "Barcelona", "Valencia", "Sevilla", "Zaragoza",
        "Málaga", "Murcia", "Palma", "Las Palmas", "Bilbao",
        "Alicante", "Córdoba", "Valladolid", "Vigo", "Gijón"
    ]

    # Logging Configuration
    LOG_LEVEL: str = "DEBUG"

    class Config:
        env_file = ".env"
        case_sensitive = True


# Global settings instance
settings = Settings()
