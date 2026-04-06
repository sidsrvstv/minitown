"""
Inter-agent messaging — simplified Gas Town mail.

In Gas Town, agents communicate via persistent mail (Beads-backed)
and real-time nudges (tmux send-keys). Mail persists across restarts;
nudges are ephemeral.

Our version: JSON files in mail/<agent>/inbox/.
"""

import json
import time
from dataclasses import dataclass, asdict
from pathlib import Path


@dataclass
class Message:
    sender: str
    recipient: str
    subject: str
    body: str
    sent_at: float = 0.0

    def __post_init__(self):
        if not self.sent_at:
            self.sent_at = time.time()


def send(town_dir: str, msg: Message):
    inbox = Path(town_dir) / "mail" / msg.recipient / "inbox"
    inbox.mkdir(parents=True, exist_ok=True)
    fname = f"{int(msg.sent_at * 1000)}.json"
    (inbox / fname).write_text(json.dumps(asdict(msg), indent=2))


def read_inbox(town_dir: str, agent_name: str) -> list[Message]:
    inbox = Path(town_dir) / "mail" / agent_name / "inbox"
    if not inbox.exists():
        return []
    msgs = []
    for f in sorted(inbox.glob("*.json")):
        data = json.loads(f.read_text())
        msgs.append(Message(**data))
    return msgs


def clear_inbox(town_dir: str, agent_name: str):
    inbox = Path(town_dir) / "mail" / agent_name / "inbox"
    if inbox.exists():
        for f in inbox.glob("*.json"):
            f.unlink()
