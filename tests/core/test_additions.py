"""Three small additions answering pedrOS's questions (request 19, part 2)."""

import sqlite3
from typing import Annotated, Literal

import pytest

from examples import briefing as B
from motif.core import Information, Registry, Runtime, bind, lookup, ref
from motif.core.information import CALLS

# 1. Optional references, and a rule that drops a part at run time


def test_an_optional_reference_denotes_none_when_absent():
    scope = Registry("s")
    scope.register("here", 1)
    session = {"project": "motif"}
    runtime = Runtime(scope, resolve=lookup(scope, session))
    pair = bind(lambda a, b, c: (a, b, c), a=ref(scope, "here", optional=True),
                b=ref(scope, "gone", optional=True), c=ref(session, "user", optional=True))
    assert runtime.run(pair)[0] == (1, None, None)
    with pytest.raises(LookupError, match="Unresolved reference 'gone'"):
        runtime.run(bind(lambda a: a, a=ref(scope, "gone")))         # a required one still stops
    unresolved = Runtime(Registry("other"))                           # no rule knows it: it runs as Python
    assert unresolved.run(bind(lambda a: a, a=ref(session, "user", optional=True)))[0] is None


def test_an_optional_reference_to_an_ambiguous_name_is_an_error_not_absence():
    left, right = Registry("left"), Registry("right")
    left.register("x", 1)
    right.register("x", 2)
    both = Registry("both", bases=(left, right))
    with pytest.raises(LookupError, match="ambiguous"):
        Runtime(both).run(bind(lambda a: a, a=ref(both, "x", optional=True)))


def test_the_briefing_degrades_instead_of_vanishing():
    assert B.runtime().run(B.morning())[0] == "3 recent ideas; 2 open requests; activity over 7 days"
    ahead = {"ideas"}
    runtime = B.runtime(lambda: ahead)
    assert runtime.run(B.morning())[0] == "2 open requests; activity over 7 days"
    assert runtime.effects(B.morning()) == {"read"}                   # the dropped part's effects are gone
    ahead.add("projects")                                             # checked when each run starts
    with pytest.raises(LookupError, match="required"):
        runtime.run(B.morning())


# 2. Annotated descriptions reach the derived information


def test_parameter_descriptions_are_carried_and_overridable():
    info = B.notify.information("tell")
    assert info["input_descriptions"].export() == {"to": "who receives it", "message": "the text, one line"}
    assert info["input"]["to"].accepts("pedro") is True and info["input"]["to"].accepts("x") is False
    scope = Registry("d")

    @scope(effects=(), input_descriptions={"n": "a better description"})
    def f(n: Annotated[int, "how many", "at most ten"]) -> Annotated[str, "a summary"]:
        return str(n)

    info = scope.information("f")
    assert info["input_descriptions"]["n"].export() == "a better description"   # declared wins, no ⊥
    assert info["output_description"].export() == "a summary"
    plain = Registry("p")
    plain.register("g", lambda n: n, effects=())
    assert plain.information("g")["input_descriptions"].concrete() is False      # nothing invented


def test_a_command_line_is_derived_from_the_information_alone():
    before = CALLS[0]
    B.notify.information("tell")                                      # deriving asks nothing
    assert CALLS[0] == before
    assert B.usage(B.notify, "tell") == [
        "--message string the text, one line",
        "--to choice {pedro,agents} who receives it",
        "--urgent boolean (default False)"]
    assert B.usage(B.projects, "activity") == ["--days integer (default 7) how far back to look, in days"]


# 3. Sibling registries: bases=(...), namespace.name, no shadowing, siblings independent


def _siblings():
    a, b = Registry("a"), Registry("b")

    def fa(): return "a"
    def fb(): return "b"

    a.register("tool", fa, effects=())
    b.register("tool", fb, effects={"write"})                         # siblings may reuse a name
    a.register("only", 1)
    return a, b, fa, fb


def test_qualified_names_reach_each_base_and_unqualified_ones_resolve_when_unique():
    a, b, fa, fb = _siblings()
    both = Registry("both", bases=(a, b))
    assert both.get("a.tool") is fa and both.get("b.tool") is fb
    assert both.get("only") == 1 and both.get("a.only") == 1
    with pytest.raises(LookupError, match="ambiguous.*a.tool, b.tool"):
        both.get("tool")
    assert "tool" in both and "b.tool" in both and "c.tool" not in both and "b.only" not in both
    assert sorted(both) == ["a.only", "a.tool", "b.tool"]
    assert both.entry_for(fb).qualified == "b.tool"                   # effects come from the right base
    assert Runtime(both).effects(bind(fb)) == {"write"}
    assert both.information("b.tool")["name"].export() == "b.tool"


def test_siblings_never_see_each_other():
    a, b, *_ = _siblings()
    both = Registry("both", bases=(a, b))  # noqa: F841, alive: derived registries are held weakly
    assert "b.tool" not in a and "only" not in b
    with pytest.raises(LookupError):
        a.get("b.tool")
    b.register("only", 2)                                             # a sibling may still reuse a name
    assert a.get("only") == 1 and b.get("only") == 2


def test_no_shadowing_across_all_bases():
    a, b, *_ = _siblings()
    both = Registry("both", bases=(a, b))
    for name in ("tool", "only"):
        with pytest.raises(KeyError, match="no shadowing"):
            both.register(name, 3)                                    # the assembly cannot shadow a base
    both.register("own", 3)
    with pytest.raises(KeyError, match="no shadowing"):
        b.register("own", 4)                                          # nor a base the assembly, later
    with pytest.raises(ValueError, match="no dot"):
        both.register("a.tool", 5)                                    # nor fake a qualified name


def test_a_callable_has_one_meaning_across_assembled_siblings():
    a, b, fa, _ = _siblings()
    other = Registry("other")
    other.register("same", fa, effects={"write"})                     # unassembled, siblings may differ
    with pytest.raises(KeyError, match="one callable, one meaning"):
        Registry("all", bases=(a, other))                             # assembled, its effects would be ambiguous
    both = Registry("both", bases=(a, b))  # noqa: F841, alive: derived registries are held weakly

    def later(): return 0

    a.register("later", later, effects=())
    with pytest.raises(KeyError, match="one callable, one meaning"):
        b.register("later", later, effects={"write"})                 # through the assembly


def test_registry_names_are_unique_among_bases_and_a_diamond_is_one_base():
    core = Registry("pedros")
    core.register("send", lambda: "sent", effects={"communicate"})
    left, right = Registry("left", bases=(core,)), Registry("right", bases=(core,))
    top = Registry("top", bases=(left, right))
    assert top.get("send")() == "sent" and top.get("pedros.send")() == "sent"   # one entry, not ambiguous
    with pytest.raises(ValueError, match="Two registries named 'left'"):
        Registry("bad", bases=(left, Registry("left")))
    with pytest.raises(ValueError, match="no dot"):
        Registry("a.b")


def test_resources_by_type_are_a_rewrite_in_the_application_not_core():
    connection = sqlite3.connect(":memory:")
    connection.execute("CREATE TABLE t (x)")
    plan = B.supply(bind(B.count, table="t"), connection=connection)
    assert plan.arguments["connection"] is connection
    assert Runtime(Registry("r")).run(plan)[0] == 0


def test_the_literal_choices_reach_the_schema():
    scope = Registry("lit")
    scope.register("pick", lambda kind: kind, effects=(), input={"kind": Literal["a", "b"]})
    assert scope.information("pick")["input"].schema()["properties"]["kind"]["enum"] == ["a", "b"]
    assert Information(Literal["a", "b"]).accepts("c") is False
