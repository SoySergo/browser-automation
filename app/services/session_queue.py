"""
Session queue for managing browser session creation tasks.
Implements FIFO queue with worker pool for controlled task execution.
"""

import asyncio
from typing import Dict, Optional, Callable, Any
from dataclasses import dataclass
from datetime import datetime
from app.config import settings
from app.utils.logger import log


@dataclass
class QueueTask:
    """Represents a task in the queue"""
    task_id: str
    proxy: Any
    headers: Dict[str, str]
    service_name: str
    created_at: datetime
    started_at: Optional[datetime] = None


class SessionQueue:
    """
    FIFO queue for managing session creation tasks.
    
    Features:
    - Asynchronous FIFO queue (asyncio.Queue)
    - Worker pool for parallel task execution
    - Task tracking and statistics
    - Graceful shutdown support
    """

    def __init__(self, max_size: int = None, workers: int = None):
        """
        Initialize session queue.

        Args:
            max_size: Maximum queue size (default from settings)
            workers: Number of worker coroutines (default from settings)
        """
        self.max_size = max_size or settings.QUEUE_MAX_SIZE
        self.workers_count = workers or settings.QUEUE_WORKERS
        
        # FIFO queue for pending tasks
        self.queue: asyncio.Queue[QueueTask] = asyncio.Queue(maxsize=self.max_size)
        
        # Task tracking
        self.tasks: Dict[str, Dict] = {}  # task_id -> task info
        self.active_tasks: Dict[str, QueueTask] = {}  # Currently processing
        
        # Statistics
        self.completed_count = 0
        self.failed_count = 0
        
        # Worker management
        self.workers: list[asyncio.Task] = []
        self.running = False
        self._lock = asyncio.Lock()
        
        # Callback for task execution
        self.executor_callback: Optional[Callable] = None

    def set_executor(self, callback: Callable):
        """
        Set the callback function for executing tasks.
        
        Args:
            callback: Async function(task_id, proxy, headers, service_name)
        """
        self.executor_callback = callback

    async def start_workers(self):
        """Start worker coroutines"""
        if self.running:
            log.warning("Workers already running")
            return
        
        if not self.executor_callback:
            raise RuntimeError("Executor callback not set. Call set_executor() first.")
        
        self.running = True
        self.workers = [
            asyncio.create_task(self._worker(i))
            for i in range(self.workers_count)
        ]
        log.info(f"Started {self.workers_count} queue workers")

    async def stop_workers(self):
        """Stop worker coroutines gracefully"""
        if not self.running:
            return
        
        log.info("Stopping queue workers...")
        self.running = False
        
        # Wait for all workers to finish
        await asyncio.gather(*self.workers, return_exceptions=True)
        self.workers.clear()
        
        log.info("Queue workers stopped")

    async def add_task(self, task_id: str, proxy: Any, headers: Dict[str, str], service_name: str) -> int:
        """
        Add task to queue.
        
        Args:
            task_id: Unique task identifier
            proxy: Proxy configuration
            headers: HTTP headers
            service_name: Service name (e.g., "idealista")
        
        Returns:
            Position in queue (1-indexed)
        
        Raises:
            asyncio.QueueFull: If queue is at capacity
        """
        task = QueueTask(
            task_id=task_id,
            proxy=proxy,
            headers=headers,
            service_name=service_name,
            created_at=datetime.now()
        )
        
        # Add to tracking
        async with self._lock:
            self.tasks[task_id] = {
                "status": "queued",
                "service": service_name,
                "created_at": task.created_at,
                "message": "Task queued, waiting for execution"
            }
        
        # Add to queue (will raise QueueFull if at capacity)
        await self.queue.put(task)
        
        # Calculate position (queue size)
        position = self.queue.qsize()
        
        log.info(f"Task {task_id} added to queue. Position: {position}/{self.max_size}")
        return position

    async def get_task_info(self, task_id: str) -> Optional[Dict]:
        """
        Get task information.
        
        Args:
            task_id: Task identifier
        
        Returns:
            Task info dict or None if not found
        """
        async with self._lock:
            return self.tasks.get(task_id)

    async def get_queue_position(self, task_id: str) -> Optional[int]:
        """
        Get task position in queue.
        
        Args:
            task_id: Task identifier
        
        Returns:
            Position (1-indexed) or None if not in queue
        """
        # Check if task is in active processing
        if task_id in self.active_tasks:
            return 0  # 0 means "in progress"
        
        # Search in queue (expensive operation, but queue should be small)
        items = list(self.queue._queue)  # Access internal queue
        for i, task in enumerate(items):
            if task.task_id == task_id:
                return i + 1
        
        return None

    def get_stats(self) -> Dict:
        """
        Get queue statistics.
        
        Returns:
            Dict with queue metrics
        """
        return {
            "queue_size": self.queue.qsize(),
            "active_tasks": len(self.active_tasks),
            "completed_tasks": self.completed_count,
            "failed_tasks": self.failed_count,
            "max_queue_size": self.max_size,
            "workers": self.workers_count
        }

    async def _worker(self, worker_id: int):
        """
        Worker coroutine that processes tasks from queue.
        
        Args:
            worker_id: Worker identifier for logging
        """
        log.info(f"Worker {worker_id} started")
        
        while self.running:
            try:
                # Wait for task with timeout to allow shutdown
                try:
                    task = await asyncio.wait_for(self.queue.get(), timeout=1.0)
                except asyncio.TimeoutError:
                    continue
                
                # Mark task as active
                task.started_at = datetime.now()
                async with self._lock:
                    self.active_tasks[task.task_id] = task
                    if task.task_id in self.tasks:
                        self.tasks[task.task_id]["status"] = "in_progress"
                        self.tasks[task.task_id]["message"] = "Executing scenario"
                
                wait_time = (task.started_at - task.created_at).total_seconds()
                log.info(f"Worker {worker_id} processing task {task.task_id} (waited {wait_time:.1f}s)")
                
                # Execute task using callback
                try:
                    await self.executor_callback(
                        task.task_id,
                        task.proxy,
                        task.headers,
                        task.service_name
                    )
                    
                    # Mark as completed
                    async with self._lock:
                        self.completed_count += 1
                        if task.task_id in self.tasks:
                            self.tasks[task.task_id]["status"] = "completed"
                            self.tasks[task.task_id]["message"] = "Session created successfully"
                    
                    log.info(f"Worker {worker_id} completed task {task.task_id}")
                
                except Exception as e:
                    # Mark as failed
                    async with self._lock:
                        self.failed_count += 1
                        if task.task_id in self.tasks:
                            self.tasks[task.task_id]["status"] = "failed"
                            self.tasks[task.task_id]["message"] = str(e)
                    
                    log.error(f"Worker {worker_id} failed task {task.task_id}: {e}")
                
                finally:
                    # Remove from active tasks
                    async with self._lock:
                        self.active_tasks.pop(task.task_id, None)
                    
                    # Mark queue task as done
                    self.queue.task_done()
                
            except Exception as e:
                log.error(f"Worker {worker_id} error: {e}")
        
        log.info(f"Worker {worker_id} stopped")


# Global session queue instance
session_queue = SessionQueue()
