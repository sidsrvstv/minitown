#!/usr/bin/env python3
"""
MiniTown CLI — a lightweight agent orchestrator inspired by Gas Town.

Usage:
    mt.py init [--workers N]          Initialize town
    mt.py task <title> <description>  Create a task
    mt.py sling <task-id> [worker]    Assign task to worker
    mt.py patrol                      Check worker health
    mt.py status                      Show town status
    mt.py up [--interval N]           Run patrol loop (like Deacon)
    mt.py down                        Kill all sessions
    mt.py settings theme [dark|light] Toggle or set dark/light theme
    mt.py settings show               Show current settings
"""

import argparse
import os
import sys
import time

from minitown import town, tmux, settings
from minitown.task import create_task
from minitown.agent import Agent

TOWN_DIR = os.environ.get("MINITOWN_DIR", os.path.expanduser("~/minitown"))
WORK_DIR = os.getcwd()


def cmd_init(args):
    agents = town.init_town(TOWN_DIR, args.workers)
    print(f"🏙️  Town initialized at {TOWN_DIR}")
    for a in agents:
        print(f"  {a.role.value}: {a.name}")
    print(f"\nNext: create kiro-cli agent configs:")
    print(f"  mkdir -p {WORK_DIR}/.kiro/agents")
    print(f"  # Copy worker.md and coordinator.md there")


def cmd_task(args):
    t = create_task(TOWN_DIR, args.title, args.description)
    print(f"📝 Created {t.id}: {t.title}")


def cmd_sling(args):
    worker_name = args.worker
    if not worker_name:
        worker = town.find_idle_worker(TOWN_DIR)
        if not worker:
            print("❌ No idle workers available")
            sys.exit(1)
        worker_name = worker.name
    town.sling(TOWN_DIR, args.task_id, worker_name, WORK_DIR)


def cmd_patrol(args):
    print("🔍 Patrol check:")
    town.patrol(TOWN_DIR, WORK_DIR)


def cmd_status(args):
    town.status(TOWN_DIR)


def cmd_up(args):
    print(f"🏭 MiniTown patrol running every {args.interval}s (Ctrl+C to stop)")
    try:
        while True:
            print(f"\n--- Patrol @ {time.strftime('%H:%M:%S')} ---")
            town.patrol(TOWN_DIR, WORK_DIR)
            time.sleep(args.interval)
    except KeyboardInterrupt:
        print("\n👋 Patrol stopped")


def cmd_down(args):
    sessions = tmux.list_sessions()
    for s in sessions:
        agent = Agent(name=s.removeprefix("mt-"), role="worker")
        agent.session = s
        tmux.kill_session(agent)
        print(f"  💀 Killed {s}")
    print(f"Killed {len(sessions)} sessions")


def cmd_settings(args):
    if args.action == "theme":
        if args.value:
            theme = settings.Theme(args.value)
            settings.set_theme(TOWN_DIR, theme)
            print(f"🎨 Theme set to {theme.value}")
        else:
            new = settings.toggle_theme(TOWN_DIR)
            print(f"🎨 Theme toggled to {new.value}")
    elif args.action == "show":
        s = settings.load(TOWN_DIR)
        print("⚙️  Settings:")
        for k, v in s.items():
            print(f"  {k}: {v}")


def main():
    parser = argparse.ArgumentParser(description="MiniTown agent orchestrator")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("init", help="Initialize town")
    p.add_argument("--workers", type=int, default=2)
    p.set_defaults(func=cmd_init)

    p = sub.add_parser("task", help="Create a task")
    p.add_argument("title")
    p.add_argument("description")
    p.set_defaults(func=cmd_task)

    p = sub.add_parser("sling", help="Assign task to worker")
    p.add_argument("task_id")
    p.add_argument("worker", nargs="?")
    p.set_defaults(func=cmd_sling)

    p = sub.add_parser("patrol", help="Check worker health")
    p.set_defaults(func=cmd_patrol)

    p = sub.add_parser("status", help="Show town status")
    p.set_defaults(func=cmd_status)

    p = sub.add_parser("up", help="Run patrol loop")
    p.add_argument("--interval", type=int, default=30)
    p.set_defaults(func=cmd_up)

    p = sub.add_parser("down", help="Kill all sessions")
    p.set_defaults(func=cmd_down)

    p = sub.add_parser("settings", help="View or change settings")
    p.add_argument("action", choices=["theme", "show"], help="Setting to change or 'show' all")
    p.add_argument("value", nargs="?", help="Value to set (e.g., 'dark' or 'light')")
    p.set_defaults(func=cmd_settings)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
