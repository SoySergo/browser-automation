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

    # Debug Configuration
    DEBUG_MODE: bool = False  # Debug mode enables screenshots and extended delays
    
    # Browser Configuration
    MAX_CONCURRENT_BROWSERS: int = 4
    PAGE_LOAD_TIMEOUT: int = 30000  # milliseconds
    MAX_RETRIES: int = 3
    BROWSER_HEADLESS: bool = True  # Always headless (background mode)
    
    # Queue Configuration
    QUEUE_MAX_SIZE: int = 500  # Maximum tasks in queue
    QUEUE_WORKERS: int = 4  # Number of worker coroutines (should match MAX_CONCURRENT_BROWSERS)
    
    # Screenshot Configuration (Debug mode only)
    SCREENSHOTS_DIR: str = "files/debug/screenshots"
    
    # Timing Configuration (seconds)
    # Production mode - realistic user delays
    DELAY_BETWEEN_ACTIONS: float = 1.5  # Delay between major actions (prod)
    DELAY_AFTER_NAVIGATION: float = 2.0  # After page navigation (prod)
    DELAY_AFTER_TYPING: float = 1.0  # After typing text (prod)
    DELAY_AFTER_CLICK: float = 1.5  # After clicking element (prod)
    DELAY_ON_PROPERTY_LIST: float = 3.0  # Viewing property list (prod)
    DELAY_ON_PROPERTY_PAGE: float = 5.0  # Viewing property details (prod)
    
    # Debug mode - extended delays for observation
    DEBUG_DELAY_BETWEEN_ACTIONS: float = 5.0  # Delay between major actions (debug)
    DEBUG_DELAY_AFTER_NAVIGATION: float = 5.0  # After page navigation (debug)
    DEBUG_DELAY_AFTER_TYPING: float = 2.5  # After typing text (debug)
    DEBUG_DELAY_AFTER_CLICK: float = 4.0  # After clicking element (debug)
    DEBUG_DELAY_ON_PROPERTY_LIST: float = 10.0  # Viewing property list (debug)
    DEBUG_DELAY_ON_PROPERTY_PAGE: float = 10.0  # Viewing property details (debug)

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
    LOG_LEVEL: str = "INFO"  # Production: INFO, Debug: DEBUG

    class Config:
        env_file = ".env"
        case_sensitive = True


# Global settings instance
settings = Settings()

# Note: BROWSER_HEADLESS is always True (headless mode)
# Debug mode only affects screenshots and delays, not browser visibility

# Set log level based on DEBUG_MODE
# Production mode (DEBUG_MODE=False): INFO level (minimal logging)
# Debug mode (DEBUG_MODE=True): DEBUG level (detailed logging)
if settings.DEBUG_MODE:
    settings.LOG_LEVEL = "DEBUG"
else:
    settings.LOG_LEVEL = "INFO"
