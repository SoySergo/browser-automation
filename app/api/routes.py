"""
FastAPI routes for browser automation service.
"""

from fastapi import APIRouter, BackgroundTasks, HTTPException
from app.models.request import CreateSessionRequest
from app.models.response import TaskResponse, HealthResponse
from app.scenarios.idealista import IdealistaScenario
from app.services.browser_manager import browser_manager
from app.utils.logger import log
import uuid

router = APIRouter()

# In-memory task tracking (MVP - no database)
tasks = {}


@router.post("/session/create", response_model=TaskResponse)
async def create_session(request: CreateSessionRequest, background_tasks: BackgroundTasks):
    """
    Create new session for specified service.

    - Validates request
    - Launches browser in background
    - Returns task ID for tracking

    Args:
        request: CreateSessionRequest with proxy, headers, service_name

    Returns:
        TaskResponse with task_id and status

    Raises:
        HTTPException: If service is not supported
    """
    task_id = str(uuid.uuid4())

    # Validate service name
    if request.service_name.lower() != "idealista":
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported service: {request.service_name}. Supported: idealista"
        )

    # Add to tasks
    tasks[task_id] = {"status": "pending", "service": request.service_name}

    # Execute scenario in background
    background_tasks.add_task(
        execute_scenario,
        task_id,
        request.proxy,
        request.headers,
        request.service_name
    )

    log.info(f"Task created: {task_id} for {request.service_name}")

    return TaskResponse(
        task_id=task_id,
        status="pending",
        message=f"Session creation started for {request.service_name}"
    )


@router.get("/task/{task_id}", response_model=TaskResponse)
async def get_task_status(task_id: str):
    """
    Get task status by ID.

    Args:
        task_id: Task UUID

    Returns:
        TaskResponse with current status

    Raises:
        HTTPException: If task not found
    """
    if task_id not in tasks:
        raise HTTPException(status_code=404, detail="Task not found")

    task = tasks[task_id]
    return TaskResponse(
        task_id=task_id,
        status=task["status"],
        message=task.get("message", "")
    )


@router.get("/health", response_model=HealthResponse)
async def health_check():
    """
    Health check endpoint.

    Returns:
        HealthResponse with service status and browser stats
    """
    return HealthResponse(
        status="ok",
        active_browsers=browser_manager.get_active_count(),
        max_browsers=browser_manager.max_browsers
    )


async def execute_scenario(task_id: str, proxy, headers, service_name):
    """
    Background task to execute scenario.

    Args:
        task_id: Task UUID
        proxy: Proxy configuration
        headers: HTTP headers
        service_name: Service name (e.g., "idealista")
    """
    await browser_manager.acquire()

    try:
        tasks[task_id]["status"] = "in_progress"
        log.info(f"Executing task {task_id} for {service_name}")

        if service_name.lower() == "idealista":
            scenario = IdealistaScenario(proxy, headers)
            session = await scenario.execute()

            tasks[task_id]["status"] = "completed"
            tasks[task_id]["message"] = "Session created successfully"
            log.info(f"Task {task_id} completed")
        else:
            raise ValueError(f"Unsupported service: {service_name}")

    except Exception as e:
        tasks[task_id]["status"] = "failed"
        tasks[task_id]["message"] = str(e)
        log.error(f"Task {task_id} failed: {e}")

    finally:
        await browser_manager.release()
