"""
FastAPI application entry point.
"""

from fastapi import FastAPI
from contextlib import asynccontextmanager
from app.api.routes import router, execute_scenario
from app.services.backend_client import backend_client
from app.services.session_queue import session_queue
from app.utils.logger import log
from app.config import settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan - startup and shutdown events.

    Startup:
    - Log configuration
    - Initialize services
    - Start queue workers

    Shutdown:
    - Stop queue workers
    - Close HTTP clients
    - Cleanup resources
    """
    # Startup
    log.info("=" * 60)
    log.info("Starting Browser Automation Service")
    log.info("=" * 60)
    
    # Mode information
    mode = "DEBUG" if settings.DEBUG_MODE else "PRODUCTION"
    log.info(f"MODE: {mode}")
    log.info(f"  - Debug mode: {settings.DEBUG_MODE}")
    log.info(f"  - Headless browser: {settings.BROWSER_HEADLESS} (always headless)")
    log.info(f"  - Screenshots: {'Enabled' if settings.DEBUG_MODE else 'Disabled'}")
    log.info(f"  - Delays: {'Extended (debug)' if settings.DEBUG_MODE else 'Realistic (prod)'}")
    log.info(f"  - Log level: {settings.LOG_LEVEL}")
    log.info("-" * 60)
    
    # Configuration
    log.info(f"Max concurrent browsers: {settings.MAX_CONCURRENT_BROWSERS}")
    log.info(f"Queue max size: {settings.QUEUE_MAX_SIZE}")
    log.info(f"Queue workers: {settings.QUEUE_WORKERS}")
    log.info(f"Page load timeout: {settings.PAGE_LOAD_TIMEOUT}ms")
    log.info(f"Max retries: {settings.MAX_RETRIES}")
    log.info(f"Backend URL: {settings.BACKEND_BASE_URL}")
    log.info(f"Idealista URL: {settings.IDEALISTA_BASE_URL}")
    log.info("=" * 60)
    
    # Initialize queue and start workers
    session_queue.set_executor(execute_scenario)
    await session_queue.start_workers()
    log.info("Session queue initialized and workers started")

    yield

    # Shutdown
    log.info("Shutting down Browser Automation Service")
    await session_queue.stop_workers()
    await backend_client.close()
    log.info("Shutdown complete")


# Create FastAPI application
app = FastAPI(
    title="Browser Automation Service",
    description="Browser emulation service for creating user sessions using Camoufox",
    version="0.1.0-MVP",
    lifespan=lifespan
)

# Include API routes
app.include_router(router, prefix="/api/v1", tags=["sessions"])


@app.get("/")
async def root():
    """Root endpoint - service info"""
    return {
        "service": "Browser Automation Service",
        "version": "0.1.0-MVP",
        "status": "running",
        "docs": "/docs"
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=True,  # MVP: hot reload for development
        log_level=settings.LOG_LEVEL.lower()
    )
