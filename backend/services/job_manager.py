"""Simple job manager with SSE progress for long-running tasks."""
from __future__ import annotations

import asyncio
import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Optional


class JobStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass
class Job:
    id: str
    status: JobStatus = JobStatus.PENDING
    progress: float = 0.0
    message: str = ""
    result: Optional[Any] = None
    error: Optional[str] = None
    _events: list = field(default_factory=list)

    def update(self, progress: float, message: str = ""):
        self.progress = progress
        self.message = message
        self._events.append({"progress": progress, "message": message})

    def complete(self, result: Any):
        self.status = JobStatus.COMPLETED
        self.progress = 1.0
        self.result = result
        self._events.append({"progress": 1.0, "message": "Complete", "done": True})

    def fail(self, error: str):
        self.status = JobStatus.FAILED
        self.error = error
        self._events.append({"progress": self.progress, "message": error, "error": True})


class JobManager:
    def __init__(self):
        self._jobs: dict[str, Job] = {}

    def create_job(self) -> Job:
        job_id = str(uuid.uuid4())[:8]
        job = Job(id=job_id)
        self._jobs[job_id] = job
        return job

    def get_job(self, job_id: str) -> Optional[Job]:
        return self._jobs.get(job_id)

    async def run_in_background(self, job: Job, func, *args, **kwargs):
        job.status = JobStatus.RUNNING
        try:
            result = await asyncio.get_event_loop().run_in_executor(
                None, lambda: func(*args, progress_cb=job.update, **kwargs)
            )
            job.complete(result)
        except Exception as e:
            job.fail(str(e))


job_manager = JobManager()
