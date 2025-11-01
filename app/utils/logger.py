"""
Logging configuration using loguru.
"""

from loguru import logger
import sys
from app.config import settings


def setup_logger():
    """
    Setup logger with colored console output for debugging.
    Future: Add file handler for production.
    """
    # Remove default handler
    logger.remove()

    # Add console handler with custom format
    logger.add(
        sys.stdout,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
        level=settings.LOG_LEVEL,
        colorize=True
    )

    # Future: Add file handler for production
    # logger.add(
    #     "logs/browser_service_{time}.log",
    #     rotation="500 MB",
    #     level="INFO",
    #     format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}"
    # )

    return logger


# Global logger instance
log = setup_logger()
