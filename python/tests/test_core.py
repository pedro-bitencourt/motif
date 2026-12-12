"""motif.core: the shared computational core, and both apps' semantics on it."""
import graphlib
import inspect
import json
import sqlite3
import typing
from dataclasses import dataclass, replace
from pathlib import Path

import pytest

from motif import core
from motif.core import (
    PURE,
    Action,
    Descriptor,
    Effect,
    Reference,
    action,
    assemble,
    bind,
    call_arguments,
    children,
    computation,
    dependencies,
    describe,
    effects,
    parameters,
    rebuild,
    reference,
    signature,
    substitute,
    template,
    unresolved,
    walk,
)

CORE = Path(core.__file__)


def clean(data: list, drop_missing: bool = True) -> list:
    """Drop missing values.

    Longer text that is not part of the description."""
    return [x for x in data if x is not None] if drop_missing else data


def estimate(data: list, bandwidth: float = 50.0) -> float:
    return len(data) * bandwidth


def merge(left: list, right: list) -> list:
    return left + right


def evaluate(node, seen=None):
    """A complete runtime from public mechanisms only: each distinct node once."""
    seen = {} if seen is None else seen
    order = graphlib.TopologicalSorter(dependencies(node)).static_order()
    for current in order:
        if id(current) not in seen:
            computed = computation(current)
            values = {n: seen[id(v)] if computation(v) is not None else v
                      for n, v in computed.arguments.items()}
            args, kwargs = call_arguments(computed.function, values)
            seen[id(current)] = computed.function(*args, **kwargs)
    return seen[id(node)]


# The guardrails


def test_core_fits_its_line_budget():
    assert len(CORE.read_text().splitlines()) <= 600


def test_core_imports_only_the_standard_library():
    imported = {line.split()[1].split(".")[0] for line in CORE.read_text().splitlines()
                if line.startswith(("import ", "from "))}
    assert imported <= {"inspect", "collections", "dataclasses", "enum", "functools", "types", "typing"}


def test_a_plain_function_registers_and_runs_with_nothing_motif_specific():
    def add(left: int, right: int) -> int:
        """Add two numbers."""
        return left + right

    registry = {Reference("example", "add"): add}  # registering is a dict entry
    found = registry[Reference.parse("example.add")]
    assert found is add  # unchanged: no decorator, no wrapper, no Motif type
    assert describe(found) == Descriptor("add", "Add two numbers.")
    assert [p.name for p in parameters(action(found))] == ["left", "right"]
    assert effects(action(found)) is None  # nothing declared means unknown
    assert evaluate(bind(found, left=2, right=3)) == 5
    assert add(2, 3) == 5


# Effect and Action


def test_effects_are_lowercase_strings_and_names_are_unchanged():
    assert [e.value for e in Effect] == [
        "read", "write", "network", "process", "interaction", "random", "clock", "mutation"]
    assert Effect.READ == "read" and Effect["READ"] is Effect.READ and Effect.READ.name == "READ"
    assert json.dumps(sorted({Effect.WRITE, Effect.READ})) == '["read", "write"]'
    assert Effect("write") is Effect.WRITE


def test_action_enforces_its_invariants():
    arguments = {"data": [1]}
    lifted = Action(clean, arguments, effects=["read"])
    arguments["data"] = [2]
    assert lifted.arguments == {"data": [1]}  # a copy
    with pytest.raises(TypeError):
        lifted.arguments["data"] = 3  # read-only
    assert lifted.effects == frozenset({Effect.READ})
    assert Action(clean).effects is None
    with pytest.raises(TypeError, match="not callable"):
        Action(3)
    with pytest.raises(ValueError):
        Action(clean, effects={"teleport"})


def test_actions_are_compared_by_identity_and_shown_by_name():
    a, b = action(clean), action(clean)
    assert a != b and a == a and len({a, b}) == 2
    assert repr(bind(merge, left=bind(clean), right=[1])) == "merge(left=<clean>, right=[1])"


def test_action_lifts_and_passes_actions_through():
    pure = action(clean, PURE)
    assert pure.effects == PURE and action(pure) is pure
    assert action(pure, {Effect.READ}).effects == {Effect.READ}
    assert action(pure, None).effects is None
    assert action(clean, effects=None).effects is None
    assert action(clean).effects is None


# Structure


def test_children_are_direct_and_dependencies_are_the_graph():
    inner = bind(clean, data=[1, None])
    outer = bind(estimate, data=inner)
    top = template(a=outer, b=[bind(clean)], c=clean)  # a list and a function are values
    assert children(top) == {"a": outer}
    assert children(outer) == {"data": inner}
    assert dependencies(top) == {top: (outer,), outer: (inner,), inner: ()}
    assert list(graphlib.TopologicalSorter(dependencies(top)).static_order()) == [inner, outer, top]


def test_walk_is_preorder_once_per_occurrence_and_dependencies_once_per_node():
    shared = bind(clean, data=[1])
    whole = template(a=shared, b=bind(estimate, data=shared))
    paths = [path for path, _ in walk(whole)]
    assert paths == [(), ("a",), ("b",), ("b", "data")]
    assert len(dependencies(whole)) == 3
    assert dependencies(whole)[whole] == (shared, whole.arguments["b"])


def test_effects_are_a_union_and_unknown_wins():
    reader = action(clean, {Effect.READ})
    writer = action(estimate, {Effect.WRITE})
    assert effects(template(a=bind(reader, data=[1]), b=bind(writer, data=[2]))) == {Effect.READ, Effect.WRITE}
    assert effects(template()) == PURE
    assert effects(template(a=bind(clean, data=[1]))) is None


# Parameters (provisional)


def test_parameters_are_one_nodes_free_parameters_in_order():
    def variadic(a, b=1, *rest, c, **options): ...

    assert [str(p) for p in parameters(action(variadic))] == ["a", "b=1", "*rest", "c", "**options"]
    assert [p.name for p in parameters(bind(variadic, a=1, extra=2))] == ["b", "rest", "c"]
    assert parameters(bind(estimate, data=bind(clean))) == [inspect.signature(estimate).parameters["bandwidth"]]
    assert parameters(template(a=1)) == []


def test_signature_is_the_composition_as_one_function():
    design = bind(estimate, data=bind(clean))
    assert str(signature(design)) == "(*, bandwidth: float = 50.0, data: list, drop_missing: bool = True)"
    assert isinstance(signature(design), inspect.Signature)
    assert evaluate(bind(design, data=[1.0, None, 3.0])) == 100.0


def test_a_name_free_in_two_nodes_is_never_merged():
    combined = bind(merge, left=bind(clean), right=bind(clean))
    assert parameters(combined) == []
    with pytest.raises(TypeError, match="unbound in 2 places"):
        signature(combined)
    with pytest.raises(TypeError, match="unbound in 2 places"):
        bind(combined, data=[1])
    left = combined.arguments["left"]
    resolved = substitute(combined, {left: bind(left, data=[1])})
    assert str(signature(resolved)) == "(*, data: list)"  # drop_missing: defaulted in both, left out
    assert evaluate(bind(resolved, data=[2, None])) == [1, 2]


# pedrOS: context (connections, settings) filled per node by type


def unread(connection: sqlite3.Connection, limit: int = 10) -> list:
    return connection.execute("select ? limit ?", (1, limit)).fetchall()


def waiting(connection: sqlite3.Connection, configuration: dict) -> list:
    return [configuration["who"]]


def test_pedros_fills_context_by_type_in_every_node_and_callers_reach_the_root():
    brief = template(unread=bind(unread), waiting=bind(waiting))
    with pytest.raises(TypeError, match="'connection' is unbound in 2 places"):
        signature(brief)  # the by-name question, asked before context: ambiguous
    resources = {sqlite3.Connection: sqlite3.connect(":memory:"), dict: {"who": "ada"}}

    def run(node, done):
        if id(node) not in done:
            computed = computation(node)
            values = {n: run(v, done) if computation(v) is not None else v for n, v in computed.arguments.items()}
            hints = typing.get_type_hints(computed.function)
            values |= {p.name: resources[hints[p.name]] for p in parameters(node) if hints.get(p.name) in resources}
            args, kwargs = call_arguments(computed.function, values)
            done[id(node)] = computed.function(*args, **kwargs)
        return done[id(node)]

    assert run(brief, {}) == {"unread": [(1,)], "waiting": ["ada"]}


def test_pedros_capabilities_are_unresolved_slots_that_make_effects_unknown():
    @dataclass(frozen=True)
    class Slot:
        name: str

    unresolved.register(Slot, lambda value: True)
    named = Action(merge, {"left": Slot("ideas.capture"), "right": []}, PURE)
    assert effects(named) is None and children(named) == {}
    resolved = substitute(named, {named.arguments["left"]: bind(action(clean, PURE), data=[1])})
    assert effects(resolved) == PURE and evaluate(resolved) == [1]


# Fieldbook: context filled by name, then the composition's signature


def test_fieldbook_fills_context_by_name_then_asks_for_the_signature():
    brief = template(unread=bind(unread), waiting=bind(waiting))
    context = {"connection": sqlite3.connect(":memory:"), "configuration": {"who": "ada"}}
    filled = substitute(brief, {
        node: bind(node, **{p.name: context[p.name] for p in parameters(node) if p.name in context})
        for node in dependencies(brief) if node is not brief})
    assert str(signature(filled)) == "(*, limit: int = 10)"
    assert evaluate(bind(filled, limit=1))["waiting"] == ["ada"]


def test_two_names_for_one_contextual_value_are_two_parameters():
    def a(db: sqlite3.Connection): ...
    def b(connection: sqlite3.Connection): ...

    assert list(signature(template(x=bind(a), y=bind(b))).parameters) == ["db", "connection"]


# bind


def test_bind_fills_free_parameters_wherever_they_are():
    inner = bind(clean)
    design = bind(estimate, data=inner)
    bound = bind(design, data=[1, None], bandwidth=2.0)
    assert bound.arguments["bandwidth"] == 2.0
    assert bound.arguments["data"].arguments["data"] == [1, None]
    assert design.arguments["data"] is inner and inner.arguments == {}  # nothing mutated
    assert evaluate(bound) == 2.0


def test_rebinding_a_bound_argument_is_an_error():
    once = bind(clean, data=[1])
    with pytest.raises(TypeError, match="not a free parameter .it is already bound"):
        bind(once, data=[2])
    with pytest.raises(TypeError, match="not a free parameter .no such name"):
        bind(clean, dat=[2])
    parts = template(a=1)
    assert bind(parts, b=2).arguments == {"a": 1, "b": 2}  # **kwargs takes a new part
    with pytest.raises(TypeError, match="already bound"):
        bind(parts, a=3)


def test_bind_lifts_plain_callables_and_refuses_values():
    lifted = bind(clean, data=[1])
    assert isinstance(lifted, Action) and lifted.effects is None
    with pytest.raises(TypeError, match="associate"):
        bind(3, x=1)


def test_bind_keeps_unchanged_parts_and_sharing():
    shared = bind(clean)
    left = bind(estimate, data=shared)
    whole = template(a=left, b=bind(merge, left=shared, right=[0]))
    assert "data" in signature(whole).parameters  # one shared node: one slot, not two
    bound = bind(whole, data=[1])
    assert bound.arguments["a"].arguments["data"] is bound.arguments["b"].arguments["left"]
    assert evaluate(bound) == {"a": 50.0, "b": [1, 0]}


def test_positional_only_names_can_be_bound_and_called():
    sized = bind(len, obj=[1, 2, 3])
    assert call_arguments(len, sized.arguments) == (([1, 2, 3],), {})
    assert evaluate(sized) == 3


def test_call_arguments_send_unknown_names_to_kwargs_or_refuse():
    def keywords(a, **rest): return a, rest

    assert call_arguments(keywords, {"a": 1, "b": 2}) == ((1,), {"b": 2})
    with pytest.raises(TypeError, match="takes no"):
        call_arguments(clean, {"data": [], "extra": 1})


# substitute, template, wrappers


def test_substitute_is_by_identity_and_preserves_sharing():
    shared = bind(clean, data=[1])
    whole = template(a=shared, b=shared, c=[1])
    assert substitute(whole, {}) is whole
    replaced = substitute(whole, {shared: bind(clean, data=[2])})
    assert replaced.arguments["a"] is replaced.arguments["b"]
    assert evaluate(replaced) == {"a": [2], "b": [2], "c": [1]}
    assert substitute(whole, {replace(shared): 0}) is whole  # equal is not the same


def test_template_is_pure_and_realizes_a_shared_part_once():
    calls = []

    def count() -> int:
        calls.append(1)
        return len(calls)

    once = action(count, PURE)
    assert evaluate(template(a=once, b=once, c="x")) == {"a": 1, "b": 1, "c": "x"}
    assert computation(template()).function is assemble and effects(template()) == PURE


def test_wrappers_register_as_nodes_and_every_operation_follows():
    @dataclass(frozen=True, eq=False)
    class Annotated:
        action: Action
        note: str

    computation.register(Annotated, lambda value: value.action)
    rebuild.register(Annotated, lambda node, computed: replace(node, action=computed))
    wrapped = Annotated(action(clean, PURE), "cleans")
    bound = bind(wrapped, data=[1, None])
    assert isinstance(bound, Annotated) and bound.note == "cleans"
    whole = bind(estimate, data=bound)
    assert children(whole) == {"data": bound} and effects(bound) == PURE
    assert evaluate(whole) == 50.0


# Identity and description


def test_reference_equality_includes_the_version_and_round_trips():
    assert Reference("a", "b") == Reference("a", "b", None)
    assert Reference("a", "b", "v1") != Reference("a", "b")
    assert str(Reference("a", "b")) == "a.b" and str(Reference("a", "b", "v1")) == "a.b@v1"
    assert Reference.parse("transmission.works@snapshot_33") == Reference("transmission", "works", "snapshot_33")
    assert Reference.parse("a.b.c") == Reference("a", "b.c")
    assert reference(Reference("a", "b")) == Reference("a", "b") and reference(3) is None


class ConditionalIndependence:
    """Y is independent of D given X.

    More detail."""


@dataclass
class Session:
    host: str


def test_describe_says_what_a_value_is_in_pythons_own_names():
    def latest_verdicts():
        """Latest verdicts,
        wrapped over two lines."""

    assert describe(clean) == Descriptor("clean", "Drop missing values.")
    assert describe(latest_verdicts) == Descriptor("latest_verdicts", "Latest verdicts, wrapped over two lines.")
    assert describe(len).title == "len"
    assert describe(ConditionalIndependence) == Descriptor("ConditionalIndependence", "Y is independent of D given X.")
    assert describe(ConditionalIndependence()) == Descriptor("ConditionalIndependence", "Y is independent of D given X.")
    assert describe(Session("codex")) == Descriptor("Session")  # the generated signature says nothing
    assert describe(3) == Descriptor("int") and describe(None) == Descriptor("NoneType")
    assert describe(Descriptor("One")) == Descriptor("One")


def test_describe_is_extended_by_registration_not_inheritance():
    @dataclass(frozen=True)
    class Visit:
        place: str

    describe.register(Visit, lambda value: Descriptor(value.place, "a visit"))
    assert describe(Visit("Lisbon")) == Descriptor("Lisbon", "a visit")
