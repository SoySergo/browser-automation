"""
FastAPI routes for browser automation service.
"""

from fastapi import APIRouter, HTTPException
from app.models.request import CreateSessionRequest
from app.models.response import TaskResponse, HealthResponse, QueueStatsResponse
from app.scenarios.idealista import IdealistaScenario
from app.services.browser_manager import browser_manager
from app.services.session_queue import session_queue
from app.utils.logger import log
from pydantic import BaseModel
import uuid
import asyncio

router = APIRouter()


class MockSessionRequest(BaseModel):
    """Mock request for testing queue without real browser"""
    delay: float = 2.0  # Delay in seconds to simulate work
    should_fail: bool = False  # Whether to simulate failure


@router.post("/session/create", response_model=TaskResponse)
async def create_session(request: CreateSessionRequest):
    """
    Create new session for specified service.

    - Validates request
    - Adds task to FIFO queue
    - Returns task ID and queue position for tracking

    Args:
        request: CreateSessionRequest with proxy, headers, service_name

    Returns:
        TaskResponse with task_id, status, and queue_position

    Raises:
        HTTPException: If service is not supported or queue is full
    """
    task_id = str(uuid.uuid4())

    # Validate service name
    if request.service_name.lower() != "idealista":
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported service: {request.service_name}. Supported: idealista"
        )

    # Add to queue
    try:
        position = await session_queue.add_task(
            task_id,
            request.proxy,
            request.headers,
            request.service_name
        )
    except asyncio.QueueFull:
        log.warning(f"Queue full, rejecting task for {request.service_name}")
        raise HTTPException(
            status_code=429,
            detail=f"Queue is full ({session_queue.max_size} tasks). Please try again later."
        )

    log.info(f"Task created: {task_id} for {request.service_name}, queue position: {position}")

    return TaskResponse(
        task_id=task_id,
        status="queued",
        message=f"Session creation queued for {request.service_name}",
        queue_position=position
    )


@router.get("/task/{task_id}", response_model=TaskResponse)
async def get_task_status(task_id: str):
    """
    Get task status by ID.

    Args:
        task_id: Task UUID

    Returns:
        TaskResponse with current status and queue position (if queued)

    Raises:
        HTTPException: If task not found
    """
    task = await session_queue.get_task_info(task_id)
    
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    # Get queue position if task is queued
    queue_position = None
    if task["status"] == "queued":
        queue_position = await session_queue.get_queue_position(task_id)
    elif task["status"] == "in_progress":
        queue_position = 0  # 0 means "in progress"

    return TaskResponse(
        task_id=task_id,
        status=task["status"],
        message=task.get("message", ""),
        queue_position=queue_position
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


@router.get("/queue/stats", response_model=QueueStatsResponse)
async def get_queue_stats():
    """
    Get queue statistics.

    Returns:
        QueueStatsResponse with queue metrics
    """
    stats = session_queue.get_stats()
    return QueueStatsResponse(**stats)


@router.post("/test/mock-session", response_model=TaskResponse)
async def create_mock_session(request: MockSessionRequest):
    """
    Create a mock session for testing queue behavior without real browser.
    
    This endpoint simulates session creation with configurable delay and failure.
    Used for testing queue FIFO order, overflow, and worker pool behavior.

    Args:
        request: MockSessionRequest with delay and should_fail flags

    Returns:
        TaskResponse with task_id, status, and queue_position

    Raises:
        HTTPException: If queue is full
    """
    task_id = str(uuid.uuid4())

    # Create mock proxy and headers
    mock_proxy = type('obj', (object,), {
        'ip': '127.0.0.1',
        'port': 8080,
        'username': 'mock',
        'password': 'mock'
    })()
    
    mock_headers = {"User-Agent": "Mock"}

    # Add to queue with special "mock" service name
    try:
        position = await session_queue.add_task(
            task_id,
            mock_proxy,
            mock_headers,
            f"mock:{request.delay}:{request.should_fail}"  # Encode params in service name
        )
    except asyncio.QueueFull:
        log.warning(f"Queue full, rejecting mock task")
        raise HTTPException(
            status_code=429,
            detail=f"Queue is full ({session_queue.max_size} tasks). Please try again later."
        )

    log.info(f"Mock task created: {task_id}, delay={request.delay}s, fail={request.should_fail}, position={position}")

    return TaskResponse(
        task_id=task_id,
        status="queued",
        message=f"Mock session queued (delay={request.delay}s)",
        queue_position=position
    )


async def execute_scenario(task_id: str, proxy, headers, service_name):
    """
    Execute scenario for a task (called by queue workers).

    Args:
        task_id: Task UUID
        proxy: Proxy configuration
        headers: HTTP headers
        service_name: Service name (e.g., "idealista" or "mock:delay:should_fail")
    """
    # Check if this is a mock task
    if service_name.startswith("mock:"):
        # Parse mock parameters
        parts = service_name.split(":")
        delay = float(parts[1]) if len(parts) > 1 else 2.0
        should_fail = parts[2] == "True" if len(parts) > 2 else False
        
        log.info(f"Executing MOCK task {task_id} (delay={delay}s, fail={should_fail})")
        
        # Simulate work with delay (no browser manager needed for mock)
        await asyncio.sleep(delay)
        
        if should_fail:
            raise ValueError(f"Mock task {task_id} configured to fail")
        
        log.info(f"Mock task {task_id} completed successfully")
        return
    
    # Real scenario execution
    await browser_manager.acquire()

    try:
        log.info(f"Executing task {task_id} for {service_name}")

        if service_name.lower() == "idealista":
            scenario = IdealistaScenario(proxy, headers)
            session = await scenario.execute()
            log.info(f"Task {task_id} completed")
        else:
            raise ValueError(f"Unsupported service: {service_name}")

    except Exception as e:
        log.error(f"Task {task_id} failed: {e}")
        raise  # Re-raise to let queue handle failure

    finally:
        await browser_manager.release()
