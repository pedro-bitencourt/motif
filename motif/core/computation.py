"""Computation: a computation is a value; bind fills its root; rewrite maps it.

A `Computation` is a function, the arguments bound to it so far, and optional
information about its result (a prediction, never evidence). Identity is
realization: two computations built separately are two executions; one node
used twice is realized once. Nothing here executes, and nothing here knows
about effects, registries or CUE.
"""

import inspect
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field, replace
from types import MappingProxyType
from typing import Any


@dataclass(frozen=True, eq=False)
class Computation:
    """A function, its bound arguments (a read-only copy), information about its result."""

    function: Callable[..., Any]
    arguments: Mapping[str, Any] = field(default_factory=dict)
    information: Any = None  # an Information, or None for "nothing declared"

    def __post_init__(self) -> None:
        if not callable(self.function):
            raise TypeError(f"{self.function!r} is not callable.")
        object.__setattr__(self, "arguments", MappingProxyType(dict(self.arguments)))


def parameters(node: Computation) -> list[inspect.Parameter]:
    """The node's own unbound parameters, in order; a **kwargs holding extras counts as satisfied."""
    declared = inspect.signature(node.function).parameters
    named = {n for n, p in declared.items() if p.kind is not p.VAR_KEYWORD}
    absorbed = bool(set(node.arguments) - named)
    return [p for n, p in declared.items()
            if n not in node.arguments and not (p.kind is p.VAR_KEYWORD and absorbed)]


def bind(target: Any, /, **arguments: Any) -> Computation:
    """Fill free parameters of the root only; a plain callable is lifted. Rebinding is an error."""
    node = target if isinstance(target, Computation) else Computation(target)
    declared = inspect.signature(node.function).parameters
    variadic = any(p.kind is p.VAR_KEYWORD for p in declared.values())
    free = {p.name for p in parameters(node) if p.kind not in (p.VAR_POSITIONAL, p.VAR_KEYWORD)}
    for name in arguments:
        if name in node.arguments:
            raise TypeError(f"{name!r} is not a free parameter (it is already bound).")
        if name not in free and not variadic:
            raise TypeError(f"{name!r} is not a free parameter (no such name).")
    merged = {**node.arguments, **arguments}
    order = [n for n in declared if n in merged] + [n for n in merged if n not in declared]
    return replace(node, arguments={n: merged[n] for n in order})


def rewrite(value: Any, f: Callable[[Any, Any], Any]) -> Any:
    """Map every distinct value bottom-up: `f(original, current)`, where `current` already
    holds rewritten arguments. Sharing survives; parts `f` leaves alone keep their identity."""
    done: dict[int, Any] = {}

    def visit(v: Any) -> Any:
        if id(v) not in done:
            current = v
            if isinstance(v, Computation):
                args = {n: visit(a) for n, a in v.arguments.items()}
                if any(args[n] is not v.arguments[n] for n in args):
                    current = replace(v, arguments=args)
            done[id(v)] = f(v, current)
        return done[id(v)]

    return visit(value)


def dependencies(node: Computation) -> dict[Computation, tuple[Computation, ...]]:
    """Each distinct node reachable from `node` (itself first), mapped to the nodes bound
    directly as its arguments; valid input for graphlib."""
    graph: dict[Computation, tuple[Computation, ...]] = {}
    stack = [node]
    while stack:
        current = stack.pop()
        if current not in graph:
            graph[current] = tuple(v for v in current.arguments.values() if isinstance(v, Computation))
            stack.extend(reversed(graph[current]))
    return graph
