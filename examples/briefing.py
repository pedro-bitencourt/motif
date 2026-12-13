"""pedrOS's briefing on Motif's core: independent namespaces, optional parts, a degrade rule.

Shapes follow pedrOS: eleven extension registries assembled as `namespace.name`
(here three), extensions that never import each other, and the briefing, which
composes one section per namespace and degrades instead of vanishing when a
namespace's tables are ahead of the code. Also: a command line derived from the
information alone, and resources supplied by type as a rewrite (an example, not core).
"""

import sqlite3
from typing import Annotated, Literal

from motif.core import Computation, Registry, Runtime, bind, lookup, ref, rewrite
from motif.core.runtime import optionally

ideas = Registry("ideas")
requests = Registry("requests")
projects = Registry("projects")


@ideas(effects={"read"})
def recent(limit: int = 3) -> str:
    return f"{limit} recent ideas"


@requests(effects={"read"})
def open_requests() -> str:
    return "2 open requests"


@projects(effects={"read"})
def activity(days: Annotated[int, "how far back to look, in days"] = 7) -> str:
    return f"activity over {days} days"


for namespace, section in ((ideas, bind(recent)), (requests, bind(open_requests)), (projects, bind(activity))):
    namespace.register("section", section)           # every namespace names its part "section"

pedros = Registry("pedros", bases=(ideas, requests, projects))   # siblings, assembled


@pedros(effects={"read"})
def briefing(ideas: str | None = None, requests: str | None = None, projects: str | None = None) -> str:
    """The morning briefing: whatever sections are available."""
    return "; ".join(part for part in (ideas, requests, projects) if part is not None) or "nothing to report"


def morning() -> Computation:
    """Ideas and requests are optional parts; projects is required."""
    return bind(briefing, ideas=ref(pedros, "ideas.section", optional=True),
                requests=ref(pedros, "requests.section", optional=True),
                projects=ref(pedros, "projects.section"))


def degrade(rule, ahead):
    """pedrOS's guard as a resolve rule: when a run starts, a part whose namespace is ahead of
    the code is dropped if optional (None) and stops the run if required."""
    def resolve(node: Computation):
        name = node.arguments.get("name")
        if isinstance(name, str) and name.partition(".")[0] in ahead():
            if node.function is optionally:
                return None
            raise LookupError(f"{name!r} is required and its namespace is ahead of the code.")
        return rule(node)
    return resolve


def runtime(ahead=lambda: set()) -> Runtime:
    return Runtime(pedros, resolve=degrade(lookup(pedros), ahead),
                   authorize=lambda request: request.effects is not None and request.effects <= {"read"})


# A command line, derived from the information alone (types, choices, defaults, descriptions)


def usage(registry: Registry, name: str) -> list[str]:
    """One line per parameter: `--name TYPE {choices} (default) description`."""
    info = registry.information(name)
    schema = info["input"].schema()
    described = info["input_descriptions"].export() if info["input_descriptions"].concrete() else {}
    lines = []
    for parameter, spec in sorted(schema.get("properties", {}).items()):
        kind = "choice" if "enum" in spec else \
            next((s["type"] for s in [spec, *spec.get("allOf", [])] if "type" in s), "any")
        choices = f" {{{','.join(map(str, spec['enum']))}}}" if "enum" in spec else ""
        field = info["input"][parameter]
        default = f" (default {field.export()})" if not choices and field.concrete() else ""
        text = f" {described[parameter]}" if parameter in described else ""
        lines.append(f"--{parameter} {kind}{choices}{default}{text}")
    return lines


notify = Registry("notify")


@notify(effects={"communicate"})
def tell(to: Annotated[Literal["pedro", "agents"], "who receives it"],
         message: Annotated[str, "the text, one line"], urgent: bool = False) -> str:
    return "sent"


# Resources by type: a rewrite before the run, in the application (never in core)


def supply(c: Computation, **resources: object) -> Computation:
    """Fill each free parameter annotated with a resource's type: `supply(c, connection=conn)`."""
    by_type = {type(r): r for r in resources.values()}

    def fill(_, node):
        if not isinstance(node, Computation):
            return node
        hints = getattr(node.function, "__annotations__", {})
        free = {p: by_type[t] for p, t in hints.items() if t in by_type and p not in node.arguments}
        return bind(node, **free) if free else node
    return rewrite(c, fill)


def count(connection: sqlite3.Connection, table: str) -> int:
    return connection.execute(f"SELECT count(*) FROM {table}").fetchone()[0]
