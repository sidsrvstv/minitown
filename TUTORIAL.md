# MiniTown Tutorial: Understanding Agent Orchestration

This tutorial teaches you the core ideas behind Gas Town — a multi-agent
orchestrator — by building and using MiniTown, a simplified Python version
powered by kiro-cli.

By the end you'll understand: Beads (work tracking), YOLO (propulsion),
Hooks (assignment), Slinging (dispatch), Patrols (health), Mail (messaging),
and how they all fit together.

---

## Chapter 1: The Problem — Why Orchestrate?

Imagine you're using kiro-cli to work on a project. One instance is great.
Two is better. But what happens at five? Ten?

- Who's working on what?
- What if one crashes mid-task?
- How do they communicate?
- How do you track what's done?

Gas Town answers all of these. MiniTown teaches you how.

**The key insight**: Agents are unreliable (they crash, fill context, hallucinate),
but if you make the *work* durable and the *assignment* persistent, you can just
keep throwing agents at it until it's done. Gas Town calls this
**Nondeterministic Idempotence** — the path is unpredictable, but the outcome
is guaranteed.

---

## Chapter 2: Beads — The Atomic Unit of Work

> Gas Town equivalent: `bd create`, `bd show`, `bd list`

In Gas Town, every piece of work is a "Bead" — a JSON record tracked in git.
Our version is a Task: a JSON file in a `tasks/` directory.

### Try it

```bash
cd /Volumes/workplace/minitown

# Initialize the town
python3 mt.py init

# Create some tasks
python3 mt.py task "Fix login bug" "The login form crashes when email contains a + character"
python3 mt.py task "Add dark mode" "Add a dark/light theme toggle to the settings page"
python3 mt.py task "Write API docs" "Document all REST endpoints in docs/api.md"
```

### What just happened

```bash
ls ~/minitown/tasks/
# mt-1775413200000.json  mt-1775413200001.json  mt-1775413200002.json
```

Each task is a standalone JSON file:

```bash
cat ~/minitown/tasks/mt-*.json | head -20
```

```json
{
  "id": "mt-1775413200000",
  "title": "Fix login bug",
  "description": "The login form crashes when email contains a + character",
  "status": "open",
  "assigned_to": null,
  "created_at": 1775413200.0,
  "closed_at": null
}
```

### Why files instead of a database?

Gas Town stores beads in git-tracked JSONL files (later migrated to Dolt, a
git-for-data SQL database). The key property is **durability through git** —
every state change is a commit, so you can always see who did what and when.

Our simplified version uses plain JSON files. Same idea, less infrastructure.

### The concept

```
┌─────────────────────────────────────┐
│  Bead (Gas Town) / Task (MiniTown)  │
│                                     │
│  • Has an ID                        │
│  • Has a status (open → wip → done) │
│  • Lives on disk as JSON            │
│  • Survives crashes                 │
│  • Is the atomic unit of work       │
└─────────────────────────────────────┘
```

**Code to study**: `minitown/task.py` — the entire Task model is ~60 lines.

---

## Chapter 3: Agents and Identity — Persistent Workers

> Gas Town equivalent: Agent Beads, Role Beads, `gt agents`

In Gas Town, an agent is NOT a session. Sessions are ephemeral cattle that
come and go. The *agent* is a persistent identity — a name, a role, and a
track record — that lives in a Bead.

### Try it

```bash
python3 mt.py status
```

```
📋 Agents:
  coordinator (coordinator) [⚫ no session] idle
  worker-1 (worker) [⚫ no session] idle
  worker-2 (worker) [⚫ no session] idle
```

Notice: agents exist even though no sessions are running. That's the point.

### Look at the identity files

```bash
cat ~/minitown/agents/worker-1.json
```

```json
{
  "name": "worker-1",
  "role": "worker",
  "session": null
}
```

The `session` field is null — no tmux session is running. But the agent
*exists*. When we spawn a kiro-cli session for it, the session is just
a temporary vehicle for this persistent identity.

### Gas Town's role hierarchy

```
Gas Town Roles          MiniTown Equivalent
─────────────────       ───────────────────
Mayor (coordinator)  →  coordinator
Polecat (worker)     →  worker
Witness (monitor)    →  patrol loop in town.py
Deacon (daemon)      →  `mt.py up` command
Refinery (merger)    →  (not implemented — future exercise)
Crew (human-directed)→  (use interactive spawn)
Dogs (helpers)       →  (not implemented)
```

**Code to study**: `minitown/agent.py` — Agent identity, hook read/write.

---

## Chapter 4: YOLO and Hooks — The Propulsion Engine

> Gas Town equivalent: Hooks, YOLO, `gt hook`

This is the most important concept in Gas Town.

**YOLO** = Gas Town Universal Propulsion Principle:
> "If there is work on your hook, YOU MUST RUN IT."

A **hook** is a file containing a task ID. Every agent has one hook file.
When an agent starts up, it checks its hook. If there's a task ID there,
it reads the task and starts working. No questions asked.

### Why is this genius?

Because hooks survive crashes.

```
Session 1 starts → reads hook → starts working → CRASH
Session 2 starts → reads hook → same task is still there → continues working
```

The work assignment (hook) is on disk. The session is just a temporary
process. Kill it, restart it, doesn't matter — the hook persists.

### See it in action

```bash
# Manually set a hook (this is what `sling` does internally)
echo "mt-1775413200000" > ~/minitown/hooks/worker-1.hook

# Check it
cat ~/minitown/hooks/worker-1.hook
# mt-1775413200000

# Now check status — worker-1 is "hooked"
python3 mt.py status
```

```
📋 Agents:
  coordinator (coordinator) [⚫ no session] idle
  worker-1 (worker) [⚫ no session] → mt-1775413200000
  worker-2 (worker) [⚫ no session] idle
```

Worker-1 has work assigned, but no session running. The next patrol will
notice this and spawn a session for it.

```bash
# Clean up for the next chapter
rm ~/minitown/hooks/worker-1.hook
```

### The concept

```
┌──────────┐     hook file      ┌──────────┐
│  Agent   │ ──────────────── → │   Task   │
│ worker-1 │  "mt-123" on disk  │  mt-123  │
└──────────┘                    └──────────┘
      │
      │  session (ephemeral)
      ▼
┌──────────────────────────┐
│  kiro-cli in tmux        │
│  (can crash, restart,    │
│   compact — doesn't      │
│   matter, hook persists) │
└──────────────────────────┘
```

**Code to study**: `agent.py` → `get_hook()`, `set_hook()`, `clear_hook()`
— three methods, ~15 lines total. That's the entire propulsion engine.

---

## Chapter 5: Slinging — Assigning Work

> Gas Town equivalent: `gt sling`

"Slinging" is Gas Town's term for assigning work to an agent. It's the
core operation — everything else is infrastructure to support it.

`gt sling` does three things:
1. Updates the task status to "in progress"
2. Writes the task ID to the worker's hook file
3. Spawns (or nudges) the worker

### Try it

First, check what tasks are available:

```bash
python3 mt.py status
```

Pick a task ID from the output, then sling it:

```bash
# Sling to a specific worker
python3 mt.py sling mt-1775413200000 worker-1

# Or let MiniTown pick an idle worker
python3 mt.py sling mt-1775413200001
```

### What just happened

1. The task JSON was updated: `status: "in_progress"`, `assigned_to: "worker-1"`
2. A hook file was created: `~/minitown/hooks/worker-1.hook` containing the task ID
3. A tmux session `mt-worker-1` was spawned running kiro-cli in headless mode
4. A mail message was sent to the coordinator

```bash
# Verify the hook
cat ~/minitown/hooks/worker-1.hook

# See the tmux session
tmux list-sessions | grep mt-

# Peek at what kiro-cli is doing
tmux attach -t mt-worker-1
# (Ctrl-B D to detach)

# Check status
python3 mt.py status
```

### The kiro-cli command that runs

Under the hood, `sling` runs this in tmux:

```bash
kiro-cli chat --agent worker --trust-all-tools --no-interactive \
  "You are worker 'worker-1'. Read your hook file at ~/minitown/hooks/worker-1.hook..."
```

Key flags:
- `--agent worker` → uses `.kiro/agents/worker.md` for role-specific prompting
- `--trust-all-tools` → no approval prompts (agents work autonomously)
- `--no-interactive` → headless mode, runs the task and exits

### Sling vs. Nudge

| Operation | What it does | Gas Town | MiniTown |
|-----------|-------------|----------|----------|
| **Sling** | Assign work + start worker | `gt sling` | `mt.py sling` |
| **Nudge** | Poke a running worker | `gt nudge` | `tmux send-keys` |

If the worker already has a live session, sling will nudge it instead of
spawning a new one. This is how Gas Town handles the case where you want
to redirect a worker to new work.

**Code to study**: `town.py` → `sling()` — ~30 lines that tie everything together.

---

## Chapter 6: Tmux — The UI Layer

> Gas Town equivalent: tmux sessions, `gt nudge`, `gt start`

Gas Town uses tmux as its primary UI. Each agent gets its own tmux session.
There's no web UI, no Electron app — just terminal multiplexing.

### Why tmux?

- Each agent runs in isolation (separate session)
- You can peek at any agent's work (`tmux attach`)
- You can send text to any agent (`tmux send-keys` = `gt nudge`)
- Sessions survive terminal disconnects
- It's scriptable and composable

### Essential tmux for MiniTown

```bash
# List all MiniTown sessions
tmux list-sessions | grep mt-

# Attach to a worker (watch it work)
tmux attach -t mt-worker-1

# Detach without killing it
# Press: Ctrl-B then D

# Peek at output without attaching
tmux capture-pane -t mt-worker-1 -p | tail -20

# Send a message to a running agent (this is "gt nudge")
tmux send-keys -t mt-worker-1 "Check your hook for new work" Enter

# Kill a session
tmux kill-session -t mt-worker-1
```

### Two types of workers

```bash
# HEADLESS (Polecat-style): runs task and exits
# Used by: mt.py sling
kiro-cli chat --agent worker --trust-all-tools --no-interactive "do the task"

# INTERACTIVE (Crew-style): you talk to it directly
# Used by: manual tmux session
kiro-cli chat --agent worker --trust-all-tools
```

In Gas Town, Polecats are headless (swarmed, ephemeral) and Crew are
interactive (long-lived, human-directed). MiniTown supports both patterns.

**Code to study**: `tmux.py` — `spawn_headless()`, `spawn_interactive()`,
`nudge()`, `is_alive()`. The whole file is ~80 lines.

---

## Chapter 7: Patrols — Keeping the Engine Running

> Gas Town equivalent: Witness patrol, Deacon patrol, `gt patrol`

Agents crash. Context windows fill up. kiro-cli exits. Things go wrong.

The **patrol** is a loop that checks on all workers and fixes problems:

1. **Completed?** → Result file exists → mark task done, clear hook, kill session
2. **Dead?** → Session gone but hook still set → respawn the worker
3. **Alive?** → Session running, hook set → log it, maybe nudge

### Try it

```bash
# Run a single patrol check
python3 mt.py patrol
```

```
🔍 Patrol check:
  👀 worker-1: working on mt-1775413200000
  💤 worker-2: idle
```

### Run continuous patrol (Deacon mode)

```bash
# Check every 30 seconds
python3 mt.py up

# Or customize the interval
python3 mt.py up --interval 10
```

```
🏭 MiniTown patrol running every 30s (Ctrl+C to stop)

--- Patrol @ 11:15:00 ---
  👀 worker-1: working on mt-1775413200000
  💤 worker-2: idle

--- Patrol @ 11:15:30 ---
  ✅ worker-1: completed mt-1775413200000
  💤 worker-2: idle
```

### Gas Town's patrol hierarchy

Gas Town has a chain of watchers watching watchers:

```
Daemon (cron-like timer)
  └→ pings Boot (the Dog)
       └→ checks on Deacon
            └→ checks on Witness (per rig)
                 └→ checks on Polecats
                 └→ checks on Refinery
```

MiniTown collapses this into a single patrol loop. But the principle is
the same: **something must always be watching the workers**.

### What happens when a worker dies

```bash
# Simulate a crash: kill a worker's tmux session
tmux kill-session -t mt-worker-1

# The hook is still there!
cat ~/minitown/hooks/worker-1.hook
# mt-1775413200000

# Next patrol will notice and respawn
python3 mt.py patrol
```

```
🔍 Patrol check:
  🔄 worker-1: died, respawning for mt-1775413200000
```

This is YOLO in action — the hook survived the crash, so the patrol
just spawns a new session and the work continues.

**Code to study**: `town.py` → `patrol()` — the three-way branch
(completed / dead / alive) is the entire health check logic.

---

## Chapter 8: Mail — Agent Communication

> Gas Town equivalent: `gt mail send`, `gt mail inbox`

Agents need to communicate asynchronously. Gas Town has a full mail system
backed by Beads. Our version uses JSON files in inbox directories.

### How mail works

```python
from minitown import mail

# Send a message
mail.send("~/minitown", mail.Message(
    sender="worker-1",
    recipient="coordinator",
    subject="Task complete",
    body="Fixed the login bug. See commit abc123.",
))

# Read inbox
messages = mail.read_inbox("~/minitown", "coordinator")
for m in messages:
    print(f"From {m.sender}: {m.subject}")
```

### Mail vs. Nudge

| | Mail | Nudge |
|---|---|---|
| **Persistence** | Survives restarts | Gone instantly |
| **Mechanism** | JSON file on disk | `tmux send-keys` |
| **Use case** | "Here's detailed info" | "Wake up and check your hook" |
| **Gas Town** | `gt mail send` | `gt nudge` |

In Gas Town, the typical pattern is: send mail with the payload, then
nudge to wake the recipient. Mail carries the information; nudge carries
the interrupt.

**Code to study**: `mail.py` — `send()`, `read_inbox()`. ~40 lines total.

---

## Chapter 9: Putting It All Together

Here's the full lifecycle of a piece of work in MiniTown:

```
 You (Overseer)
  │
  │  "Fix the login bug"
  ▼
 mt.py task ──────────────→ tasks/mt-123.json (status: open)
  │
  │  "Assign it"
  ▼
 mt.py sling mt-123 ──────→ hooks/worker-1.hook = "mt-123"
  │                          tasks/mt-123.json (status: in_progress)
  │                          tmux session mt-worker-1 spawned
  ▼
 kiro-cli (in tmux) ──────→ reads hook → reads task → does the work
  │                          writes results/mt-123.json
  │
  │  (meanwhile, every 30s)
  ▼
 mt.py patrol ────────────→ sees results/mt-123.json exists
                             tasks/mt-123.json (status: done)
                             hooks/worker-1.hook deleted
                             tmux session killed
                             worker-1 is idle again
```

### The full demo

```bash
# 1. Start fresh
python3 mt.py init --workers 3

# 2. Create a batch of work
python3 mt.py task "Fix login" "Fix the + character bug in email validation"
python3 mt.py task "Add tests" "Add unit tests for the auth module"
python3 mt.py task "Update docs" "Update API docs for the new endpoints"

# 3. Sling them all (auto-assigns to idle workers)
python3 mt.py sling mt-<id1>
python3 mt.py sling mt-<id2>
python3 mt.py sling mt-<id3>

# 4. Watch the swarm
python3 mt.py status

# 5. Start the patrol daemon
python3 mt.py up --interval 15

# 6. Peek at individual workers
tmux attach -t mt-worker-1   # Ctrl-B D to detach

# 7. When done, shut it all down
python3 mt.py down
```

---

## Chapter 10: What Gas Town Adds Beyond MiniTown

MiniTown covers the fundamentals. Here's what the real Gas Town adds
and why each piece matters:

### Molecules & Formulas (Workflow Chains)
Tasks chained with dependencies: step 1 → step 2 → step 3. If the agent
crashes at step 2, it resumes at step 2, not step 1. Gas Town defines
these in TOML "Formulas" that get "cooked" into executable chains.

*Exercise*: Add a `depends_on` field to Task. In patrol, only sling a
task when all its dependencies are done.

### Convoys (Work Orders)
A convoy groups related tasks: "Feature X requires tasks A, B, C."
The convoy tracks overall progress and notifies you when everything lands.

*Exercise*: Add a `convoy.py` with a Convoy dataclass that has a list
of task IDs. Add `mt.py convoy create/status` commands.

### Refinery (Merge Queue)
When 5 workers all push branches, someone has to merge them. The Refinery
is a dedicated agent that processes merge requests one at a time, handling
conflicts intelligently.

*Exercise*: Add a `merge_queue.py` that tracks branches. Workers push to
`worker-1-branch`, and a refinery agent merges them to main sequentially.

### Wisps (Ephemeral Work)
Patrol orchestration creates tons of throwaway beads. Wisps are beads
that exist in memory but don't get committed to git — reducing noise.

*Exercise*: Add a `ephemeral=True` flag to Task that skips the `save()`.

### Seance (Talking to Dead Sessions)
When a worker crashes and restarts, it can query its predecessor via
kiro-cli's `--resume` flag to recover context.

*Exercise*: Store the kiro-cli session ID in the agent JSON. On respawn,
pass the previous session ID so the new instance can resume.

### Exponential Backoff
Patrols run frequently when work is active, slowly when idle. This
prevents burning CPU/tokens when nothing's happening.

*Exercise*: Track consecutive idle patrols. Double the sleep interval
each time (up to a max). Reset to base interval when work appears.

---

## Quick Reference

### Commands

| Command | Gas Town | What it does |
|---------|----------|-------------|
| `mt.py init` | `gt init` | Create town structure + agents |
| `mt.py task` | `bd create` | Create a work item |
| `mt.py sling` | `gt sling` | Assign work → set hook → spawn agent |
| `mt.py patrol` | Witness/Deacon patrol | Check health, restart dead workers |
| `mt.py status` | `gt status` | Show all agents and tasks |
| `mt.py up` | Deacon daemon | Run patrol in a loop |
| `mt.py down` | `gt down` | Kill all tmux sessions |

### Concepts

| Concept | Gas Town term | One-liner |
|---------|--------------|-----------|
| Work item | Bead | JSON file on disk with ID + status |
| Agent | Agent Bead | Persistent identity, ephemeral sessions |
| Assignment | Hook | File containing task ID, survives crashes |
| Propulsion | YOLO | "If hooked, run it. No questions." |
| Dispatch | Sling | Write hook + spawn/nudge worker |
| Health check | Patrol | Loop: check workers, restart dead ones |
| Message | Mail | JSON in inbox dir, async communication |
| Wake-up | Nudge | `tmux send-keys` to poke an agent |
| Workflow | Molecule | Chain of tasks with dependencies |
| Work order | Convoy | Group of tasks tracked as a unit |
| Merger | Refinery | Agent that merges branches sequentially |

### File Layout

```
~/minitown/                    # Town state (persistent)
├── agents/*.json              # Who exists (identity)
├── tasks/*.json               # What needs doing (work)
├── hooks/*.hook               # Who's doing what (assignment)
├── results/*.json             # What's done (completion)
└── mail/<agent>/inbox/*.json  # Messages (communication)

<project>/.kiro/agents/        # How agents behave (prompting)
├── worker.md                  # Worker role instructions
└── coordinator.md             # Coordinator role instructions
```
