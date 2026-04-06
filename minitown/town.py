"""
Town — the orchestrator core.

This combines Gas Town's Mayor (work assignment), Witness (health monitoring),
and Deacon (patrol loop) into a single simplified coordinator.

Key operations:
- init:   Set up the town directory structure
- sling:  Assign a task to a worker (the core primitive)
- patrol: Check worker health, restart stuck ones, collect results
"""

import time
from pathlib import Path

from minitown.agent import Agent, Role
from minitown.task import Task, Status, create_task
from minitown import tmux, mail, settings


def init_town(town_dir: str, num_workers: int = 2) -> list[Agent]:
    """Initialize a new town with a coordinator and N workers."""
    for sub in ["tasks", "agents", "hooks", "mail", "results"]:
        (Path(town_dir) / sub).mkdir(parents=True, exist_ok=True)

    agents = []

    # Create coordinator
    coord = Agent(name="coordinator", role=Role.COORDINATOR)
    coord.save(town_dir)
    agents.append(coord)

    # Create workers
    for i in range(1, num_workers + 1):
        w = Agent(name=f"worker-{i}", role=Role.WORKER)
        w.save(town_dir)
        agents.append(w)

    return agents


def find_idle_worker(town_dir: str) -> Agent | None:
    """Find a worker with no hook (available for work)."""
    for agent in Agent.list_all(town_dir):
        if agent.role == Role.WORKER and agent.get_hook(town_dir) is None:
            return agent
    return None


def sling(town_dir: str, task_id: str, worker_name: str, work_dir: str):
    """Assign a task to a worker and start them.

    This is the core Gas Town primitive — `gt sling`:
    1. Update task status
    2. Write task ID to worker's hook file
    3. Spawn (or nudge) the worker
    """
    # Update task
    task = Task.load(town_dir, task_id)
    task.status = Status.IN_PROGRESS
    task.assigned_to = worker_name
    task.save(town_dir)

    # Set hook
    worker = Agent.load(town_dir, worker_name)
    worker.set_hook(town_dir, task_id)

    # Spawn or nudge
    if tmux.is_alive(worker):
        tmux.nudge(worker, f"# New work on your hook: {task_id}")
    else:
        prompt = (
            f"You are worker '{worker_name}'. "
            f"Read your hook file at {town_dir}/hooks/{worker_name}.hook — "
            f"it has a task ID. Read the task JSON from {town_dir}/tasks/ "
            f"and execute it. When done, write a result JSON to "
            f"{town_dir}/results/<task-id>.json with status 'done'."
        )
        tmux.spawn_headless(worker, work_dir, prompt)
        worker.save(town_dir)

    # Notify coordinator
    mail.send(town_dir, mail.Message(
        sender="system",
        recipient="coordinator",
        subject=f"Task {task_id} slung to {worker_name}",
        body=f"Task '{task.title}' assigned to {worker_name}",
    ))

    print(f"🚀 Slung {task_id} → {worker_name}")


def patrol(town_dir: str, work_dir: str):
    """Check worker health and handle completions.

    This is Gas Town's Witness + Deacon patrol combined:
    - Check if workers finished (result file exists)
    - Restart dead workers
    - Nudge stuck workers
    """
    results_dir = Path(town_dir) / "results"
    results_dir.mkdir(exist_ok=True)
    c = settings.colors(town_dir)
    r = c["reset"]

    for agent in Agent.list_all(town_dir):
        if agent.role != Role.WORKER:
            continue

        task_id = agent.get_hook(town_dir)
        if not task_id:
            print(f"  {c['muted']}💤 {agent.name}: idle{r}")
            continue

        # Check if result exists (worker finished)
        if (results_dir / f"{task_id}.json").exists():
            print(f"  {c['success']}✅ {agent.name}: completed {task_id}{r}")
            task = Task.load(town_dir, task_id)
            task.status = Status.DONE
            task.closed_at = time.time()
            task.save(town_dir)
            agent.clear_hook(town_dir)
            tmux.kill_session(agent)
            continue

        # Check if session died — respawn (YOLO: hook survives crashes)
        if not tmux.is_alive(agent):
            print(f"  {c['warning']}🔄 {agent.name}: died, respawning for {task_id}{r}")
            prompt = (
                f"You are '{agent.name}'. Your previous session crashed. "
                f"Check your hook at {town_dir}/hooks/{agent.name}.hook "
                f"and continue the work. Write results to "
                f"{town_dir}/results/{task_id}.json when done."
            )
            tmux.spawn_headless(agent, work_dir, prompt)
            agent.save(town_dir)
            continue

        # Session alive — nudge to check mail
        msgs = mail.read_inbox(town_dir, agent.name)
        if msgs:
            tmux.nudge(agent, f"# You have {len(msgs)} mail message(s). Check {town_dir}/mail/{agent.name}/inbox/")
            print(f"  {c['header']}👀 {agent.name}: working on {task_id} (nudged: {len(msgs)} mail){r}")
        else:
            print(f"  {c['header']}👀 {agent.name}: working on {task_id}{r}")


def status(town_dir: str):
    """Print town status — all agents and tasks."""
    c = settings.colors(town_dir)
    r = c["reset"]

    print(f"\n{c['header']}📋 Agents:{r}")
    for agent in Agent.list_all(town_dir):
        hook = agent.get_hook(town_dir)
        alive = tmux.is_alive(agent)
        state = f"{c['success']}🟢 alive{r}" if alive else f"{c['muted']}⚫ no session{r}"
        hook_str = f"→ {hook}" if hook else f"{c['muted']}idle{r}"
        print(f"  {agent.name} ({agent.role.value}) [{state}] {hook_str}")

    print(f"\n{c['header']}📝 Tasks:{r}")
    for task in Task.list_all(town_dir):
        emoji = {"open": "⬜", "in_progress": "🔶", "done": "✅"}
        color = {"open": c["muted"], "in_progress": c["warning"], "done": c["success"]}
        tc = color.get(task.status.value, "")
        print(f"  {emoji.get(task.status.value, '?')} {task.id}: {task.title} [{tc}{task.status.value}{r}]")

    sessions = tmux.list_sessions()
    print(f"\n{c['header']}🖥️  Active tmux sessions: {len(sessions)}{r}")
    for s in sessions:
        print(f"  {s}")
