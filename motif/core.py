"""The computational core: ordinary functions, composed and inspected.

An `Action` is a callable, the arguments bound to it so far and the effects
it declares. `bind` composes actions (a bound argument may itself be an
action); `children`, `dependencies`, `walk`, `parameters`, `signature` and
`effects` read a composition's structure; `substitute` rewrites it. Nothing
here executes a composition: runtimes do, and they stay in the applications
along with registries, authority and domain meaning.

Invariants (docs/core.md states them all):
- Effects are a frozenset of `Effect`, or None for unknown. Unknown is never
  empty: one unknown part makes a composition unknown.
- Realizations follow identity. One node object is one realization, used
  wherever it appears; equality never merges two nodes.
- A node is anything `computation` maps to an Action. Wrappers register
  `computation` and `rebuild`, and every operation treats them as nodes.
- `bind` fills free parameters only. Binding a name that is already bound is
  an error; a name free in several distinct nodes is ambiguous.
- An ordinary function needs nothing from Motif: it is lifted when bound.

`parameters` and `signature` are provisional (see docs/core.md): a parameter
is identified by its node and its name, and the name alone is ambiguous
across a composition.
"""

import inspect
from collections.abc import Callable, Collection, Iterator, Mapping
from dataclasses import dataclass, field, replace
from enum import StrEnum
from functools import singledispatch
from types import MappingProxyType
from typing import Any

__all__ = [
    "PURE",
    "Action",
    "Descriptor",
    "Effect",
    "Reference",
    "action",
    "assemble",
    "bind",
    "call_arguments",
    "children",
    "computation",
    "dependencies",
    "describe",
    "effects",
    "parameters",
    "rebuild",
    "reference",
    "signature",
    "substitute",
    "template",
    "unresolved",
    "walk",
]

# Effects


class Effect(StrEnum):
    """What a computation may do beyond computing its result. Values are the
    lowercase names, so effects serialize, sort and compare as strings."""

    READ = "read"  # read external state: files, databases, stores
    WRITE = "write"  # change external state
    NETWORK = "network"  # talk to another machine or service
    PROCESS = "process"  # start or signal another process
    INTERACTION = "interaction"  # ask or notify a person
    RANDOM = "random"  # use randomness
    CLOCK = "clock"  # depend on the current time
    MUTATION = "mutation"  # mutate its arguments or shared memory


PURE: frozenset[Effect] = frozenset()
"""Declared free of effects; distinct from None, which means unknown."""

_UNSET: Any = object()

# Actions


@dataclass(frozen=True, eq=False)
class Action[R]:
    """A callable, the arguments bound to it so far, its declared effects.

    The arguments are a read-only copy (shallow: bound values may still be
    mutable); the effects are a frozenset of `Effect`, or None for unknown.
    A declaration is a contract made by the author, not a proof.
    """

    function: Callable[..., R]
    arguments: Mapping[str, Any] = field(default_factory=dict)
    effects: frozenset[Effect] | None = None

    def __post_init__(self) -> None:
        if not callable(self.function):
            raise TypeError(f"{self.function!r} is not callable.")
        object.__setattr__(self, "arguments", MappingProxyType(dict(self.arguments)))
        if self.effects is not None:
            object.__setattr__(
                self, "effects", frozenset(Effect(item) for item in self.effects)
            )

    def __repr__(self) -> str:
        shown = ", ".join(
            f"{name}={_short(value)}" for name, value in self.arguments.items()
        )
        return f"{_name_of(self.function)}({shown})"


def _name_of(value: Any) -> str:
    return getattr(value, "__name__", type(value).__name__)


def _short(value: Any) -> str:
    inner = computation(value)
    if inner is not None:
        return f"<{_name_of(inner.function)}>"
    text = repr(value)
    return text if len(text) <= 40 else text[:37] + "..."


def action[R](
    function: Callable[..., R] | Action[R],
    effects: Collection[Effect] | None = _UNSET,
) -> Action[R]:
    """Lift a callable into an Action, declaring its effects if given (None
    declares them unknown). An Action passes through, re-declared only when
    `effects` is given."""
    if isinstance(function, Action):
        if effects is _UNSET:
            return function
        return replace(function, effects=None if effects is None else frozenset(effects))
    declared = None if effects is _UNSET or effects is None else frozenset(effects)
    return Action(function, effects=declared)


# Nodes: anything that is, or wraps, an Action.


@singledispatch
def computation(value: Any) -> Action[Any] | None:
    """The Action a node computes, or None if the value is not a node."""
    del value
    return None


@computation.register
def _(value: Action) -> Action[Any]:
    return value


@singledispatch
def rebuild(node: Any, computed: Action[Any]) -> Any:
    """The same kind of node around a different Action."""
    del node
    return computed


@singledispatch
def unresolved(value: Any) -> bool:
    """Whether a bound value is a slot the runtime must still resolve into a
    computation (a name looked up later). A pending slot makes `effects`
    unknown. What resolves it, and how, is the application's policy."""
    del value
    return False


# Structure


def children(node: Any) -> dict[str, Any]:
    """The nodes bound directly as arguments, by parameter name. Values,
    plain functions passed as values, and unresolved slots are not children;
    neither are nodes inside a container (a list of actions is one value)."""
    return {
        name: value
        for name, value in _computed(node).arguments.items()
        if computation(value) is not None
    }


def walk(node: Any) -> Iterator[tuple[tuple[str, ...], Any]]:
    """`(path, node)` for every occurrence, depth first, root first. The path
    is the argument names from the root; a shared node appears once per
    occurrence."""
    stack: list[tuple[tuple[str, ...], Any]] = [((), node)]
    while stack:
        path, current = stack.pop()
        yield path, current
        stack.extend(
            (path + (name,), child)
            for name, child in reversed(list(children(current).items()))
        )


def dependencies(node: Any) -> dict[Any, tuple[Any, ...]]:
    """The whole graph: each distinct node reachable from `node` (itself
    included), mapped to its children in argument order. A leaf maps to ().
    Ready for `graphlib.TopologicalSorter`."""
    graph: dict[Any, tuple[Any, ...]] = {}
    for _, current in walk(node):
        if current not in graph:
            graph[current] = tuple(children(current).values())
    return graph


def _computed(node: Any) -> Action[Any]:
    computed = computation(node)
    if computed is None:
        raise TypeError(f"{type(node).__name__} is not an action or a node.")
    return computed


def parameters(node: Any) -> list[inspect.Parameter]:
    """Provisional. The free parameters of this one node: those of its
    function not yet bound, in signature order. Nested nodes are not looked
    into. Variadic parameters are listed, except a `**kwargs` that already
    holds bound arguments (as in a template), which is satisfied."""
    computed = _computed(node)
    declared = inspect.signature(computed.function).parameters
    named = {n for n, p in declared.items() if p.kind is not p.VAR_KEYWORD}
    absorbed = bool(set(computed.arguments) - named)
    return [
        parameter
        for name, parameter in declared.items()
        if name not in computed.arguments
        and not (parameter.kind is parameter.VAR_KEYWORD and absorbed)
    ]


def _free(node: Any) -> list[inspect.Parameter]:
    return [
        p
        for p in parameters(node)
        if p.kind not in (p.VAR_POSITIONAL, p.VAR_KEYWORD)
    ]


def _positions(node: Any) -> dict[str, list[tuple[Any, inspect.Parameter]]]:
    """Free parameter name -> the distinct nodes where it is free."""
    positions: dict[str, list[tuple[Any, inspect.Parameter]]] = {}
    for current in dependencies(node):
        for parameter in _free(current):
            positions.setdefault(parameter.name, []).append((current, parameter))
    return positions


def _ambiguous(name: str, places: int) -> TypeError:
    return TypeError(
        f"Parameter {name!r} is unbound in {places} places; "
        "bind or substitute the inner actions to disambiguate."
    )


def signature(node: Any) -> inspect.Signature:
    """Provisional. The composition seen as one function: the free,
    non-variadic parameters of every distinct node, keyword-only, which is
    what `bind` accepts by name. A name free in several distinct nodes is
    never merged: if every place has a default, each keeps its own and the
    name is left out; otherwise the signature is ambiguous (TypeError)."""
    collected: list[inspect.Parameter] = []
    for name, places in _positions(node).items():
        if len(places) > 1:
            if all(p.default is not p.empty for _, p in places):
                continue
            raise _ambiguous(name, len(places))
        collected.append(places[0][1].replace(kind=inspect.Parameter.KEYWORD_ONLY))
    return inspect.Signature(collected)


def effects(node: Any) -> frozenset[Effect] | None:
    """Declared effects of a composition: the union over its distinct nodes;
    None if any node's effects are unknown or it holds an unresolved slot."""
    total: set[Effect] = set()
    for current in dependencies(node):
        computed = _computed(current)
        if computed.effects is None or any(
            unresolved(value) for value in computed.arguments.values()
        ):
            return None
        total |= computed.effects
    return frozenset(total)


# Composition


def substitute(node: Any, replacements: Mapping[Any, Any]) -> Any:
    """Replace values or nodes, matched by identity, anywhere in a
    composition. Shared nodes stay shared; parts that do not change keep
    their identity, so their realizations are unaffected."""
    by_identity = {id(old): new for old, new in replacements.items()}
    rebuilt: dict[int, Any] = {}

    def visit(value: Any) -> Any:
        if id(value) in by_identity:
            return by_identity[id(value)]
        computed = computation(value)
        if computed is None:
            return value
        if id(value) not in rebuilt:
            arguments = {n: visit(a) for n, a in computed.arguments.items()}
            changed = any(arguments[n] is not computed.arguments[n] for n in arguments)
            rebuilt[id(value)] = (
                rebuild(value, replace(computed, arguments=arguments))
                if changed
                else value
            )
        return rebuilt[id(value)]

    return visit(node)


def bind(target: Any, /, **arguments: Any) -> Any:
    """Specialize a computation by filling free parameters; nothing executes.

    Each name fills the one distinct node where it is free, however deep.
    A name free in several nodes is ambiguous (TypeError). A name free
    nowhere is an error, unless the root accepts `**kwargs` and has not
    bound it yet, in which case it becomes a new part of the root. Binding a
    name already bound is always an error. A plain callable is lifted first,
    with unknown effects. Unchanged parts keep their identity."""
    if computation(target) is None:
        if not callable(target):
            raise TypeError(
                f"Only a function or an action can be bound, not "
                f"{type(target).__name__}; to relate values, use "
                "associate(subject, role, instrument)"
            )
        target = action(target)
    positions = _positions(target)
    computed = _computed(target)
    own: dict[str, Any] = {}
    nested: dict[Any, dict[str, Any]] = {}
    for name, value in arguments.items():
        places = positions.get(name, [])
        if len(places) > 1:
            raise _ambiguous(name, len(places))
        if places and places[0][0] is not target:
            nested.setdefault(places[0][0], {})[name] = value
        elif places or (name not in computed.arguments and _accepts_any_keyword(target)):
            own[name] = value
        else:
            reason = "it is already bound" if name in computed.arguments else "no such name"
            raise TypeError(f"{name!r} is not a free parameter ({reason}).")
    result = rebuild(target, replace(computed, arguments={**computed.arguments, **own}))
    if not nested:
        return result
    return substitute(
        result, {place: bind(place, **values) for place, values in nested.items()}
    )


def _accepts_any_keyword(node: Any) -> bool:
    declared = inspect.signature(_computed(node).function).parameters.values()
    return any(p.kind is p.VAR_KEYWORD for p in declared)


def assemble(**parts: Any) -> dict[str, Any]:
    """The function a template computes: its parts, as one dict."""
    return parts


def template(**parts: Any) -> Action[dict[str, Any]]:
    """Assemble named parts (values or nodes) into one dict, never
    formatting; pure. A part shared by identity is realized once."""
    return Action(assemble, parts, effects=PURE)


# Calling


def call_arguments(
    function: Callable[..., Any], values: Mapping[str, Any]
) -> tuple[tuple[Any, ...], dict[str, Any]]:
    """Positional and keyword arguments for calling `function` with values
    given by name. Positional-only parameters (as in `len`) are placed
    positionally; names the signature lacks go to its `**kwargs`."""
    declared = inspect.signature(function)
    ordered = {n: values[n] for n in declared.parameters if n in values}
    extra = {n: v for n, v in values.items() if n not in ordered}
    if extra:
        variadic = next(
            (n for n, p in declared.parameters.items() if p.kind is p.VAR_KEYWORD),
            None,
        )
        if variadic is None:
            raise TypeError(f"{_name_of(function)} takes no {sorted(extra)}.")
        ordered[variadic] = extra
    bound = inspect.BoundArguments(declared, ordered)
    return bound.args, bound.kwargs


# Identity and description


@dataclass(frozen=True)
class Reference:
    """A stable identity: a namespace, a name and optionally a version.
    Equality includes the version; compare `(namespace, name)` to ask
    "the same thing, any version"."""

    namespace: str
    name: str
    version: str | None = None

    def __str__(self) -> str:
        base = f"{self.namespace}.{self.name}"
        return base if self.version is None else f"{base}@{self.version}"

    @classmethod
    def parse(cls, text: str) -> "Reference":
        """`namespace.name` or `namespace.name@version`, as `str` writes it.
        The namespace ends at the first `.`; the version starts at `@`."""
        named, _, version = text.partition("@")
        namespace, name = named.split(".", 1)
        return cls(namespace, name, version or None)


@dataclass(frozen=True)
class Descriptor:
    """What a value is, for people and agents."""

    title: str
    description: str = ""
    tags: tuple[str, ...] = ()


@singledispatch
def reference(value: Any) -> Reference | None:
    """The stable identity of a value, or None when it has none."""
    del value
    return None


@reference.register
def _(value: Reference) -> Reference:
    return value


_PYTHON_TYPES: tuple[type, ...] = (
    type(None), bool, int, float, complex, str, bytes, list, dict, tuple, set, frozenset,
)


@singledispatch
def describe(value: Any) -> Descriptor:
    """What a value is, from what Python already knows. The title is the
    name as Python spells it: a callable's own, otherwise its type's. The
    description is the first paragraph of the docstring (an instance's
    class's), whitespace collapsed. A built-in type's docstring describes
    Python, not the value, and a dataclass's generated signature says
    nothing, so both are left out. Display forms belong to the caller."""
    named: Any = value if callable(value) else type(value)
    title = _name_of(value) if callable(value) else type(value).__name__
    documentation = inspect.getdoc(named) or ""
    if named in _PYTHON_TYPES or documentation.startswith(f"{title}("):
        documentation = ""
    return Descriptor(title, " ".join(documentation.split("\n\n")[0].split()))


@describe.register
def _(value: Descriptor) -> Descriptor:
    return value
