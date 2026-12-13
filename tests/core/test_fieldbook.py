"""Fieldbook: requirements, codebook information, provenance and pre-execution propagation."""

import pandas as pd
import pytest
from annotated_types import Ge

from examples import fieldbook as fb
from motif.core import Information, Invalid, Registry, Runtime, bind, ref
from motif.core.information import CALLS

REQUIREMENT = {"grain": "project", "rows": Ge(30)}


def test_information_propagates_before_execution_without_running_cue():
    projects, operating, narrow, effect = fb.pipeline()
    before = CALLS[0]
    predicted = fb.runtime.predict(effect)
    assert CALLS[0] == before                                         # propagation is lazy
    assert predicted[effect]["population"].export() == \
        "US utility-scale solar projects, 2010-2024; operating projects"
    assert predicted[effect]["population"].determined() is True       # known before anything runs
    assert set(predicted[narrow]["variables"].export()) == {"project_id", "treated", "cost"}
    assert predicted[narrow]["variables"]["cost"]["unit"].export() == "USD/kW"
    assert predicted[narrow]["rows"].determined() is False            # restrict forgot the row count
    assert predicted[narrow].entails({"grain": "project"}) is True    # part of the requirement holds
    assert predicted[narrow].entails(REQUIREMENT) is False            # CHANGED (was UNDETERMINED): native
                                                                      # Subsume: the prediction admits fewer rows


def test_run_decides_the_requirement_and_accumulates_provenance():
    projects, operating, narrow, effect = fb.pipeline()
    value, information = fb.runtime.run(effect)
    assert value == {"estimate": 7.0, "se": 0.3203}
    facts = information.export()
    assert facts["n"] == 80 and facts["converged"] is True            # acquired from the enriched return
    assert facts["estimand"] == "difference in mean cost by treated"
    assert sorted(facts["provenance"]) == ["fieldbook.estimate", "fieldbook.restrict", "fieldbook.select"]
    assert facts["provenance"]["fieldbook.restrict"]["inputs"]["data"] == \
        fb._fingerprint(fb.sources.get("projects"))                   # CHANGED: the registered value is an
                                                                      # argument with its information, not a node
    restricted = fb.runtime.history[operating]
    assert restricted.predicted["rows"].determined() is False         # kinds stay distinct: forgotten
    assert restricted.acquired["rows"].export() == 80                 # then observed
    selected = fb.runtime.history[narrow]                             # CHANGED: predicted is the prediction;
    assert selected.predicted["rows"].determined() is False           # T_f of established input is acquired
    assert selected.acquired["rows"].export() == 80                   # select preserves the established count
    assert selected.acquired.entails(REQUIREMENT) is True             # evidence, after execution
    assert fb.runtime.history[effect].required["information"]["data"].entails(REQUIREMENT) is True   # CHANGED


def test_a_violated_requirement_refuses_at_invocation_with_realized_evidence():
    projects = ref(fb.data, "projects")
    few = bind(fb.restrict, data=projects, condition="project_id < 12", description="the first projects")
    effect = bind(fb.estimate, data=few, outcome="cost", treatment="treated")
    assert fb.runtime.predict(effect)[few].entails(REQUIREMENT) is False   # CHANGED: native Subsume
    with pytest.raises(Invalid, match="rows"):
        fb.runtime.run(effect)
    assert fb.runtime.history[few].acquired["rows"].export() == 12


def test_shared_node_is_realized_once():
    records = []
    runtime = Runtime(fb.data, describe=fb.provenance, observe=fb.observe, record=records.append)
    projects, operating, narrow, effect = fb.pipeline()
    by_capacity = bind(fb.estimate, data=narrow, outcome="cost", treatment="treated")
    both = bind(lambda first, second: [first, second], first=effect, second=by_capacity)
    value, _ = runtime.run(both)
    names = [name for name, _ in records[-1].steps]
    assert names.count("fieldbook.restrict") == 1 and names.count("fieldbook.estimate") == 2


def _filters():
    scope = Registry("filters")
    keep = lambda data: data.dropna()

    def strong(data: pd.DataFrame) -> pd.DataFrame:
        return keep(data)

    def weak(data: pd.DataFrame) -> pd.DataFrame:
        return keep(data)

    def wrong(data: pd.DataFrame) -> pd.DataFrame:
        return data.iloc[:10]

    scope(strong, effects=(), forgets=["rows"])                        # claims everything else survives
    scope(weak, effects=(), preserves=["population", "grain"])         # claims only these survive
    scope(wrong, effects=(), forgets=[])                               # claims the row count survives
    # CHANGED: effects declared; a managed invocation with unknown effects needs a policy
    scope.register("frame", pd.DataFrame({"x": range(40)}),
                   information=fb.codebook(fb.CODEBOOK) & {"rows": 40})
    return scope, strong, weak, wrong


def test_forgets_claims_more_than_preserves_and_a_false_claim_is_caught():
    scope, strong, weak, wrong = _filters()
    runtime = Runtime(scope, observe=fb.observe)
    frame = ref(scope, "frame")
    s, w = bind(strong, data=frame), bind(weak, data=frame)
    predicted = runtime.predict(bind(lambda a, b: None, a=s, b=w))
    assert predicted[s].entails(predicted[w]) is True                  # forgets is the stronger claim
    assert predicted[w].entails(predicted[s]) is not True              # preserves knows less
    assert predicted[s]["key"].determined() is True
    assert predicted[w]["key"].determined() is False
    records = []
    Runtime(scope, observe=fb.observe, record=records.append).run(bind(wrong, data=frame))
    assert records[-1].findings == [                                   # CHANGED: both claims named
        "filters.wrong: its declared transformation contradicts what execution established",
        "filters.wrong: the realized information contradicts the prediction"]


def test_codebook_is_registered_information_and_its_type_is_a_schema():
    assert fb.data.information("codebook").consistent() is True
    schema = Information(fb.Codebook)
    assert schema.accepts({"population": "p", "grain": "project", "key": "id",
                           "variables": [{"name": "id", "definition": "the id"}]})
    assert not schema.accepts({"population": "p", "grain": "project", "key": "id",
                               "variables": [{"name": "id"}]})          # a variable needs a definition
