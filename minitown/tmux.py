"""
Tmux session management — the UI layer.

In Gas Town, tmux IS the UI. Each agent gets its own tmux session.
Communication happens via `tmux send-keys` (that's literally what `gt nudge` does).

For our orchestrator:
- Headless workers: `kiro-cli chat --no-interactive --trust-all-tools --agent worker "prompt"`
- Interactive crew:  `kiro-cli chat --agent worker --trust-all-tools`
- Nudging:           `tmux send-keys -t <session> "message" Enter`
"""

import subprocess
import shlex
from minitown.agent import Agent


def _run(cmd: list[str], check=True) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, text=True, check=check)


def spawn_headless(agent: Agent, work_dir: str, prompt: str) -> str:
    """Spawn a kiro-cli session in headless mode inside tmux.

    This is how Gas Town launches polecats — ephemeral workers that
    execute a single task and exit.
    """
    session = f"mt-{agent.name}"
    agent.session = session

    kiro_cmd = (
        f"cd {shlex.quote(work_dir)} && "
        f"kiro-cli chat --agent {agent.role.value} "
        f"--trust-all-tools --no-interactive {shlex.quote(prompt)}"
    )
    _run(["tmux", "new-session", "-d", "-s", session, "bash", "-c", kiro_cmd])
    return session


def spawn_interactive(agent: Agent, work_dir: str) -> str:
    """Spawn an interactive kiro-cli session in tmux.

    This is how Gas Town launches Crew members — long-lived agents
    you talk to directly.
    """
    session = f"mt-{agent.name}"
    agent.session = session

    kiro_cmd = (
        f"cd {shlex.quote(work_dir)} && "
        f"kiro-cli chat --agent {agent.role.value} --trust-all-tools"
    )
    _run(["tmux", "new-session", "-d", "-s", session, "bash", "-c", kiro_cmd])
    return session


def nudge(agent: Agent, message: str):
    """Send text to an agent's tmux session.

    This is `gt nudge` — the agent sees it as if a human typed it.
    Gas Town uses this to wake agents up and trigger YOLO.
    """
    if not agent.session:
        raise RuntimeError(f"Agent {agent.name} has no session")
    _run(["tmux", "send-keys", "-t", agent.session, message, "Enter"])


def is_alive(agent: Agent) -> bool:
    """Check if an agent's tmux session still exists."""
    if not agent.session:
        return False
    result = _run(["tmux", "has-session", "-t", agent.session], check=False)
    return result.returncode == 0


def kill_session(agent: Agent):
    """Destroy an agent's tmux session."""
    if agent.session:
        _run(["tmux", "kill-session", "-t", agent.session], check=False)
        agent.session = None


def list_sessions() -> list[str]:
    """Return active minitown tmux sessions."""
    result = _run(
        ["tmux", "list-sessions", "-F", "#{session_name}"], check=False
    )
    if result.returncode != 0:
        return []
    return [s for s in result.stdout.strip().split("\n") if s.startswith("mt-")]
