"""
API response models.
"""

from pydantic import BaseModel
from typing import Optional


class TaskResponse(BaseModel):
    """Response model for task operations"""
    task_id: str
    status: str  # pending | in_progress | completed | failed
    message: str


class HealthResponse(BaseModel):
    """Response model for health check endpoint"""
    status: str
    active_browsers: int
    max_browsers: int
