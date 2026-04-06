# MiniTown 🏙️

A lightweight agent orchestrator inspired by [Gas Town](https://github.com/steveyegge/gastown), powered by [kiro-cli](https://kiro.dev).

## Quick Start

```bash
# Initialize town with 2 workers
python mt.py init

# Create a task
python mt.py task "Add error handling" "Add try/except to all HTTP handlers in server.py"

# Assign it to a worker (spawns kiro-cli in tmux)
python mt.py sling mt-1711849200000

# Watch progress
python mt.py status
python mt.py patrol

# Run continuous patrol (like Gas Town's Deacon)
python mt.py up
```

## Setup

1. Install kiro-cli and tmux
2. Copy agent configs to your project:
   ```bash
   mkdir -p <your-project>/.kiro/agents
   cp minitown/agents/*.md <your-project>/.kiro/agents/
   ```
3. Run `python mt.py init`

## Architecture

```
~/minitown/           # Town directory (state)
├── agents/           # Agent identity JSON files
├── tasks/            # Task JSON files (simplified "Beads")
├── hooks/            # One file per agent = current assignment
├── results/          # Completion markers
└── mail/             # Inter-agent messages

<your-project>/       # Where work happens
└── .kiro/agents/     # kiro-cli agent configs
    ├── worker.md
    └── coordinator.md
```

## How It Maps to Gas Town

| MiniTown | Gas Town | What it does |
|----------|----------|-------------|
| `task.py` | Beads (`bd`) | Atomic work unit, JSON on disk |
| `agent.hook` | Hook (pinned bead) | "Your current assignment" |
| `mt.py sling` | `gt sling` | Assign work to a worker |
| `tmux.nudge()` | `gt nudge` | `tmux send-keys` to wake agent |
| `mt.py patrol` | Witness/Deacon patrol | Health check loop |
| `mail.py` | `gt mail` | Persistent inter-agent messages |
| `mt.py up` | Deacon daemon | Continuous patrol loop |

## Concepts

- **YOLO**: If there's work on your hook, you run it. Period.
- **Hooks**: A file containing a task ID. Survives crashes.
- **Sling**: Assign work = write task ID to hook + spawn/nudge agent.
- **Patrol**: Check workers, restart dead ones, collect results.
