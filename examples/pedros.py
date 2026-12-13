"""pedrOS on Motif's core: capture an idea in the current project, then tell Pedro.

Shapes follow pedrOS: `extensions/ideas/capture.py` (capture, write + clock,
a runtime-supplied sqlite connection), `authority.py` (settings-style
permitted effects, unknown needs explicit permission) and the runtime's
audit of consequential runs (argument names only, outcome).
"""

import sqlite3
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Annotated, Literal

from annotated_types import MinLen

from motif.core import Registry, Runtime, bind, lookup, ref

OUTBOX: list[tuple[str, str]] = []
AUDIT: list[dict] = []
CONSEQUENTIAL = {"write", "process", "network", "interaction", "communicate"}

builtins = Registry("pedros")
ideas = Registry("ideas", bases=(builtins,))          # an extension's scope, layered, no shadowing


@builtins(effects={"communicate"})                # an open label: no enum to extend
def send(to: Literal["pedro", "agents"], message: str) -> str:
    """Send a short message (send.cue beside this file bounds its length)."""
    OUTBOX.append((to, message))
    return "sent"


@builtins(effects=())
def summary(idea: dict) -> str:
    return f"Captured '{idea['title']}' in {idea['project'] or 'no project'}."


@ideas(effects={"write", "clock"}, accounts_for=["connection"])   # its effects cover the connection
def capture(connection: sqlite3.Connection, title: Annotated[str, MinLen(1)],
            description: str = "", project: str = "") -> dict:
    """Capture an idea, question or observation."""
    connection.execute("CREATE TABLE IF NOT EXISTS ideas (title, description, project, captured_at)")
    at = datetime.now(UTC).isoformat(timespec="seconds")
    connection.execute("INSERT INTO ideas VALUES (?, ?, ?, ?)", (title, description, project, at))
    return {"title": title, "description": description, "project": project, "captured_at": at}


# Policy and audit: the application's, as ordinary functions


@dataclass(frozen=True)
class Decision:
    permitted: bool
    reason: str


def authority(settings: dict):
    allowed = set(settings.get("permitted_effects", ["read", "clock", "random"]))

    def decide(request) -> Decision:
        if request.effects is None:
            return Decision("unknown" in allowed, "its effects are unknown")
        refused = sorted(request.effects - allowed)
        return Decision(not refused, f"effects not permitted: {', '.join(refused)}" if refused else "permitted")
    return decide


def audit(record) -> None:
    if record.effects is None or record.effects & CONSEQUENTIAL:
        AUDIT.append({"action": record.target, "effects": None if record.effects is None else sorted(record.effects),
                      "arguments": list(record.arguments), "outcome": record.outcome})


def context() -> dict:
    """What the session knows: a plain dict is a valid context."""
    return {"current_project": "motif", "connection": sqlite3.connect(":memory:")}


def capture_and_tell(session: dict, title: str):
    here = ref(session, "current_project")                           # contextual resolution
    idea = bind(capture, connection=ref(session, "connection"), title=title, project=here)
    return bind(send, to="pedro", message=bind(summary, idea=idea))


def runtime(session: dict, permitted=("read", "clock", "random")) -> Runtime:
    return Runtime(ideas, resolve=lookup(ideas, session),
                   authorize=authority({"permitted_effects": list(permitted)}), record=audit)
