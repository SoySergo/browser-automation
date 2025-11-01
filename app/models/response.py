"""
API response models.
"""

from pydantic import BaseModel
from typing import Optional


class TaskResponse(BaseModel):
    """Response model for task operations"""
    task_id: str
    status: str  # pending | queued | in_progress | completed | failed
    message: str
    queue_position: Optional[int] = None  # Position in queue (if queued)


class HealthResponse(BaseModel):
    """Response model for health check endpoint"""
    status: str
    active_browsers: int
    max_browsers: int


class QueueStatsResponse(BaseModel):
    """Response model for queue statistics"""
    queue_size: int  # Current number of tasks in queue
    active_tasks: int  # Tasks currently being processed
    completed_tasks: int  # Total completed tasks
    failed_tasks: int  # Total failed tasks
    max_queue_size: int  # Maximum queue capacity
    workers: int  # Number of worker coroutines
