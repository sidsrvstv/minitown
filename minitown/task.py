"""
Task tracking — simplified Beads.

In Gas Town, "Beads" are git-backed JSON issues: the atomic unit of work.
Each bead has an ID, title, status, assignee, etc. stored as JSON tracked in git.

Our simplified version: one JSON file per task in a tasks/ directory.
"""

import json
import os
import time
from dataclasses import dataclass, field, asdict
from enum import Enum
from pathlib import Path
from typing import Optional


class Status(str, Enum):
    OPEN = "open"
    IN_PROGRESS = "in_progress"
    DONE = "done"


@dataclass
class Task:
    id: str
    title: str
    description: str
    status: Status = Status.OPEN
    assigned_to: Optional[str] = None
    created_at: float = field(default_factory=time.time)
    closed_at: Optional[float] = None

    def save(self, town_dir: str):
        tasks_dir = Path(town_dir) / "tasks"
        tasks_dir.mkdir(parents=True, exist_ok=True)
        (tasks_dir / f"{self.id}.json").write_text(
            json.dumps(asdict(self), indent=2)
        )

    @staticmethod
    def load(town_dir: str, task_id: str) -> "Task":
        data = json.loads(
            (Path(town_dir) / "tasks" / f"{task_id}.json").read_text()
        )
        data["status"] = Status(data["status"])
        return Task(**data)

    @staticmethod
    def list_all(town_dir: str) -> list["Task"]:
        tasks_dir = Path(town_dir) / "tasks"
        if not tasks_dir.exists():
            return []
        tasks = []
        for f in sorted(tasks_dir.glob("*.json")):
            try:
                tasks.append(Task.load(town_dir, f.stem))
            except Exception:
                pass
        return tasks


def create_task(town_dir: str, title: str, description: str) -> Task:
    task = Task(
        id=f"mt-{int(time.time() * 1000)}",
        title=title,
        description=description,
    )
    task.save(town_dir)
    return task
