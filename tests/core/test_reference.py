"""Reference by experiment: a lookup computation (R1) against a one-field class (R2).

R1: `bind(env.get, name=...)` is an ordinary computation; the shell evaluates
lookups in environments it was configured with before anything runs.
R2: `Reference("name")` is a literal marker an app resolves by `rewrite`.
"""

import inspect
from dataclasses import dataclass, replace

import pytest

from motif.core import Computation, Refused, Registry, Runtime, bind, dependencies, lookup, rewrite


@dataclass(frozen=True)
class Reference:                         # R2, for comparison only
    name: str


def resolve_r2(c, *environments):
    """R2's resolver: search environments in order (someone must choose the order)."""
    def find(name):
        for env in environments:
            if name in env:
                return env.get(name)
        raise LookupError(name)

    def step(_, current):
        if isinstance(current, Computation) and any(isinstance(v, Reference) for v in current.arguments.values()):
            return replace(current, arguments={k: find(v.name) if isinstance(v, Reference) else v
                                               for k, v in current.arguments.items()})
        return current
    return rewrite(c, step)


def greet(who: str) -> str:
    return f"hello {who}"


def scope():
    reg = Registry("people")
    reg(greet, effects=())
    reg.register("who", "registry Ana")
    return reg


def test_both_resolve_and_both_are_inspectable():
    reg = scope()
    r1 = bind(greet, who=bind(reg.get, name="who"))
    r2 = bind(greet, who=Reference("who"))
    assert Runtime(reg).run(r1)[0] == "hello registry Ana"
    assert Runtime(reg).run(resolve_r2(r2, reg))[0] == "hello registry Ana"
    # R1: references are nodes of the graph; their environment and name are visible
    refs = [n for n in dependencies(r1) if getattr(n.function, "__self__", None) is reg]
    assert [dict(n.arguments) for n in refs] == [{"name": "who"}]
    # R2: references are argument values
    assert [v for v in r2.arguments.values() if isinstance(v, Reference)] == [Reference("who")]


def test_r1_names_its_environment_r2_needs_an_order():
    reg, session = scope(), {"who": "context Bo"}
    runtime = Runtime(reg, resolve=lookup(reg, session))       # CHANGED: resolution is configured
    assert runtime.run(bind(greet, who=bind(session.get, key="who")))[0] == "hello context Bo"
    assert runtime.run(bind(greet, who=bind(reg.get, name="who")))[0] == "hello registry Ana"
    # R2: the same name in two environments resolves by search order, a silent shadowing rule
    assert Runtime(reg).run(resolve_r2(bind(greet, who=Reference("who")), session, reg))[0] == "hello context Bo"


def test_unresolved_r1_fails_closed_unresolved_r2_flows_into_the_function():
    reg, foreign = scope(), {"who": "stranger"}
    strict = lambda request: request.effects is not None
    r1 = bind(greet, who=bind(foreign.get, key="who"))       # an environment the runtime does not know
    with pytest.raises(Refused):
        Runtime(reg, authorize=strict).run(r1)                # an unknown lookup is an unknown effect
    seen = []
    reg.register("echo", lambda who: seen.append(who) or "ok", effects=())
    Runtime(reg, authorize=strict).run(bind(reg.get("echo"), who=Reference("who")))
    assert seen == [Reference("who")]                         # R2 forgotten: the marker is the argument


def test_the_spelling_cost_of_r1():
    reg = scope()
    assert list(inspect.signature(reg.get).parameters) == ["name"]
    assert list(inspect.signature({}.get).parameters) == ["key", "default"]   # bind(dict.get, key=...)
