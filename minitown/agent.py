"""
Agent identity and hooks — the YOLO engine.

In Gas Town, every agent is a persistent identity (a "Bead") with:
- A name and role
- A "hook" — a pointer to their current work assignment
- A tmux session (ephemeral — sessions come and go, identity persists)

YOLO (You Only Launch Once):
  "If there is work on your hook, YOU MUST RUN IT."

This is the entire propulsion system. Dead simple, but it means
work survives crashes — just restart the agent and it picks up
where it left off by reading its hook.
"""

import json
from dataclasses import dataclass, asdict
from enum import Enum
from pathlib import Path
from typing import Optional


class Role(str, Enum):
    COORDINATOR = "coordinator"
    WORKER = "worker"


@dataclass
class Agent:
    name: str
    role: Role
    session: Optional[str] = None  # tmux session name

    def hook_path(self, town_dir: str) -> Path:
        return Path(town_dir) / "hooks" / f"{self.name}.hook"

    def get_hook(self, town_dir: str) -> Optional[str]:
        """Read the task ID on this agent's hook, or None if idle."""
        p = self.hook_path(town_dir)
        return p.read_text().strip() if p.exists() else None

    def set_hook(self, town_dir: str, task_id: str):
        """Put a task on the agent's hook. This is 'gt sling'."""
        p = self.hook_path(town_dir)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(task_id)

    def clear_hook(self, town_dir: str):
        """Remove work from the hook."""
        p = self.hook_path(town_dir)
        if p.exists():
            p.unlink()

    def save(self, town_dir: str):
        agents_dir = Path(town_dir) / "agents"
        agents_dir.mkdir(parents=True, exist_ok=True)
        (agents_dir / f"{self.name}.json").write_text(
            json.dumps(asdict(self), indent=2)
        )

    @staticmethod
    def load(town_dir: str, name: str) -> "Agent":
        data = json.loads(
            (Path(town_dir) / "agents" / f"{name}.json").read_text()
        )
        data["role"] = Role(data["role"])
        return Agent(**data)

    @staticmethod
    def list_all(town_dir: str) -> list["Agent"]:
        agents_dir = Path(town_dir) / "agents"
        if not agents_dir.exists():
            return []
        agents = []
        for f in sorted(agents_dir.glob("*.json")):
            try:
                agents.append(Agent.load(town_dir, f.stem))
            except Exception:
                pass
        return agents
