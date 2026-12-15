"""Information as a value: lazy, Python values joining the algebra, honest answers."""

from dataclasses import dataclass
from pathlib import Path
from typing import Annotated, Literal

import pytest
from annotated_types import Ge, Lt, MinLen

from motif.core import UNDETERMINED, Information, assess_requirement
from motif.core.information import CALLS

HERE = Path(__file__).parent


def test_construction_and_combination_launch_no_cue_until_asked():
    before = CALLS[0]
    Person = Information(name=str, age=int)
    Adult = Person & {"age": Ge(18)}
    Child = Person & {"age": Lt(18)}
    population = (Adult | Child)["age"] & Information.cue(">=0") & Information.load(HERE / "people.cue")["#Person"]["age"]
    assert CALLS[0] == before                              # nothing has run
    assert population.consistent() is True
    assert CALLS[0] == before + 1                          # one question, one process


def test_python_values_types_and_constraints_join_directly():
    Person = Information(name=str, age=int)
    Adult, Child = Person & {"age": Ge(18)}, Person & {"age": Lt(18)}
    assert Adult.accepts({"name": "Ana", "age": 30}) and not Adult.accepts({"name": "Ana", "age": 3})
    assert (Adult & Child).consistent() is False           # CUE sees the bounds cannot meet
    assert (Adult | Child).accepts({"name": "Bo", "age": 3})
    assert Adult.entails(Person) is True and Adult.entails(Child) is False
    assert Person.entails(Adult) is False                  # CHANGED: native Subsume decides (was UNDETERMINED)
    named = Information(name=Annotated[str, MinLen(1)], kind=Literal["a", "b"])
    assert named.check({"name": "", "kind": "c"})          # both violations reported by CUE


def test_requirement_assessment_checks_evidence_without_taking_defaults():
    requirement = {"rows": Ge(30)}
    assert assess_requirement(Information(rows=40, title=str), requirement) == ("admissible", ())
    assert assess_requirement(Information(rows=int), requirement) == ("unresolved", ())
    assert assess_requirement(Information.cue("{rows: *40 | int}"), requirement) == ("unresolved", ())
    status, conflicts = assess_requirement(Information(rows=20), requirement)
    assert status == "conflicting" and conflicts[0].startswith("rows:")


def test_contradictory_evidence_is_conflicting_even_with_no_requirement():
    evidence = Information(rows=20) & {"rows": 40}
    status, conflicts = assess_requirement(evidence, Information())
    assert status == "conflicting"
    assert conflicts == tuple(evidence.conflicts())


def test_structured_alternatives_both_spellings():
    base = Information(title=str, completed=bool, evidence=str | None)
    piped = base & (Information(completed=False) | Information(completed=True, evidence=str))
    listed = base & Information.any_of({"completed": False}, {"completed": True, "evidence": str})
    for milestone in (piped, listed):
        assert milestone.accepts({"title": "t", "completed": True, "evidence": "release 1.0"})
        assert milestone.accepts({"title": "t", "completed": False, "evidence": None})
        assert not milestone.accepts({"title": "t", "completed": True, "evidence": None})
    assert ({"completed": False} | {"completed": True}) == {"completed": True}   # the dict-merge trap


@dataclass
class Tree:
    value: int
    children: list["Tree"]
    label: str = "leaf"


def test_dataclasses_and_recursive_types():
    T = Information(Tree)
    assert T.accepts({"value": 1, "children": [{"value": 2, "children": []}]})
    assert not T.accepts({"value": 1, "children": [{"value": "x", "children": []}]})
    assert not T.accepts({"value": 1, "children": [], "colour": "red"})        # dataclasses are closed
    partial = T & {"value": 1, "children": []}
    assert partial["label"].concrete() is True
    assert partial["label"].determined() is False                              # a default, not a fact
    assert Information(Tree(1, []))["label"].determined() is True              # an instance holds a value


def test_native_cue_is_first_class_and_paths_stay_information():
    spec = Information.load(HERE / "people.cue")
    assert spec["#Person"].accepts({"name": "Ana", "age": 30})
    priority = Information.cue('{priority: "high" | "normal"}') & {"owner": str}
    assert priority["priority"].accepts("high") and not priority["priority"].accepts("low")
    narrowed = Information.cue('"\\(p) (restricted)"', p=Information("all firms"))
    assert narrowed.export() == "all firms (restricted)"


def test_determined_distinguishes_observed_facts_from_defaults():
    configured = Information.cue('{status: *"draft" | "final"}') & {"pages": 12}
    assert configured["status"].concrete() is True
    assert configured["status"].determined() is False
    assert configured["pages"].determined() is True
    assert (configured & {"status": "final"})["status"].determined() is True


def test_undetermined_cannot_become_a_boolean():
    with pytest.raises(TypeError):
        if UNDETERMINED:
            pass


def test_schema_is_derived_for_editors():
    schema = Information(Tree).schema()
    assert "$defs" in schema and schema["$ref"].startswith("#/$defs/Tree")
