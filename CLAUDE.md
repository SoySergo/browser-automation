# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

- Отвечать пользоателю на русском

## Project Overview

Browser Automation Service for creating authenticated web sessions using Camoufox (anti-detection Firefox browser). The service automates user interactions on web platforms (currently Idealista) to generate session cookies/headers, with captcha detection and handling.

**Technology Stack:** FastAPI, Camoufox (Playwright-based), httpx, Pydantic

**MVP Status:** No database (in-memory task storage), no Redis queues, basic captcha heuristics, no API auth.

**Язык**:

- Код: Русские комментарии, логи и документация
- Swagger: Русские описания API
- Имена переменных: Английский
- Git commits: Русский

## Development Commands

### Setup

```bash
# Create and activate virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Download Camoufox browser (required before first run)
python3 -m camoufox fetch

# Configure environment
cp .env.example .env
```

### Running

```bash
# Start service (development with hot reload)
python -m app.main

# OR with uvicorn directly
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Testing

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=app tests/

# Run specific test file
pytest tests/test_specific.py

# Run specific test
pytest tests/test_specific.py::test_function_name
```

## Architecture

### Core Components

**Browser Management:**

- `BrowserManager` ([app/services/browser_manager.py](app/services/browser_manager.py)) - Semaphore-based concurrent browser limiter using asyncio. Global instance `browser_manager` controls MAX_CONCURRENT_BROWSERS slots.
- `BrowserService` ([app/services/browser_service.py](app/services/browser_service.py)) - Camoufox wrapper handling launch, navigation, cookie/header extraction.

**Scenario System:**

- `BaseScenario` ([app/scenarios/base.py](app/scenarios/base.py)) - Abstract base requiring `execute()` method implementation. All scenarios inherit from this.
- `IdealistaScenario` ([app/scenarios/idealista.py](app/scenarios/idealista.py)) - Implements full user simulation: navigate, search random Spanish city, open first property listing. Captcha checks at each step.

**Captcha Handling:**

- `CaptchaDetector` ([app/utils/captcha_detector.py](app/utils/captcha_detector.py)) - Heuristic-based detection using selector patterns and text indicators. Checks for iframe[src*="captcha"], reCAPTCHA elements, and text like "verify you are human".

**Backend Integration:**

- `BackendClient` ([app/services/backend_client.py](app/services/backend_client.py)) - HTTP client for sending completed sessions to Go backend.
  - No captcha: POST to `/session` (cookies + headers)
  - Captcha detected: POST to `/session/solve-captcha` (cookies + headers + HTML + URL)

### Request Flow

1. POST `/api/v1/session/create` → generates task_id, adds to in-memory `tasks` dict
2. Background task acquires browser slot from BrowserManager semaphore
3. Scenario executes: launch browser → navigate → interact → detect captcha
4. Extract cookies/headers → send to backend
5. Release browser slot
6. Client polls GET `/api/v1/task/{task_id}` for status

### Data Models

Located in [app/models/](app/models/):

- `Session` - Matches Go backend struct: session_type, platform, proxy, headers, cookies, status
- `Proxy` - ProxyType enum (ips/residential), connection details, `to_dict()` method for Camoufox format
- `CreateSessionRequest` / `TaskResponse` - API request/response schemas

### Configuration

All settings in [app/config.py](app/config.py) loaded from `.env`:

- `MAX_CONCURRENT_BROWSERS` (default: 4) - Critical for preventing resource exhaustion
- `PAGE_LOAD_TIMEOUT` (default: 30000ms) - Playwright navigation timeout
- `MAX_RETRIES` (default: 3) - Used by retry decorator
- `BROWSER_HEADLESS` (default: false) - Set true for production
- `BACKEND_BASE_URL` - Go backend endpoint
- `SPANISH_CITIES` - List of cities for Idealista random selection

## Adding New Scenarios

1. Create `app/scenarios/new_service.py`:

```python
from app.scenarios.base import BaseScenario
from app.models.session import Session, Platform, SessionType, Status
from app.services.browser_service import BrowserService
from app.utils.captcha_detector import captcha_detector

class NewServiceScenario(BaseScenario):
    async def execute(self) -> Session:
        self.browser_service = BrowserService()
        await self.browser_service.launch(self.proxy, self.headers)

        # Your automation logic
        page = self.browser_service.page
        await page.goto("https://example.com")

        # Check for captcha
        if await captcha_detector.detect(page):
            # Handle captcha case
            pass

        # Extract and return session
        cookies = await self.browser_service.get_cookies()
        headers = await self.browser_service.get_headers()

        await self.cleanup()

        return Session(
            session_type=SessionType.IPS_SESSION,
            platform=Platform.NEWSERVICE,  # Add to enum first
            proxy=self.proxy,
            headers=headers,
            cookies=cookies,
            status=Status.COMPLETED
        )
```

2. Add platform to `Platform` enum in [app/models/session.py](app/models/session.py)
3. Register in [app/api/routes.py](app/api/routes.py) `create_session()` and `execute_scenario()`

## Important Patterns

**Proxy Format:**

- Camoufox requires dict format: `{'server': 'http://ip:port', 'username': 'user', 'password': 'pass'}`
- Use `proxy.to_dict()` method, never construct manually

**Async Context:**

- All browser operations are async
- Use `await` for Playwright page methods
- Background tasks run in FastAPI's thread pool

**Error Handling:**

- Browser slots MUST be released in finally blocks (see [app/api/routes.py:138](app/api/routes.py#L138))
- Captcha detection failures "fail open" (return False to continue)

**Logging:**

- Loguru logger imported as `log` from [app/utils/logger.py](app/utils/logger.py)
- Use structured logging: `log.info(f"Task {task_id} completed")`

## Go Backend Integration

Backend expects Session model structure:

- `session_type`: "ips_session" | "residential_session"
- `platform`: "idealista"
- `proxy`: Full proxy object with id, type, ip, port, credentials
- `headers`: Dict[str, str]
- `cookies`: Dict[str, str]
- `status`: "completed" | "captcha" | "failed"

Captcha endpoint additionally requires:

- `html`: Full page HTML
- `url`: Current page URL
