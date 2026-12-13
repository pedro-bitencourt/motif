"""A registered non-executable document: requirements are not evidence."""

import copy

import pytest

from examples import plans as D
from motif.core import Invalid, Registry, Runtime, bind, ref


def test_the_plan_is_consistent_and_its_default_is_not_a_fact():
    plan = D.plans.information("december")["output"]          # CHANGED: the declared constraint on the value
    assert plan.consistent() is True and plan.accepts(D.DECEMBER) is True
    undated = {k: v for k, v in D.DECEMBER.items() if k != "status"}
    completed = plan & undated                                # completion by the constraint, explicitly
    assert completed["status"].export() == "draft"
    assert completed["status"].concrete() is True
    assert completed["status"].determined() is False          # nobody said the plan is a draft
    assert (plan & D.DECEMBER)["status"].determined() is True  # the document says so


def test_membership_is_strict_and_accepts_is_cue_vet():
    plan = D.plans.information("december")["output"]
    undated = {k: v for k, v in D.DECEMBER.items() if k != "status"}
    assert plan.accepts(undated) is True                      # `cue vet`: the default may complete it
    scope = Registry("undated", output=D.Plan)                # NEW: the runtime never completes a value:
    scope.register("plan", undated)                           # v ∈ γ(S_v) is exact-representation entailment
    with pytest.raises(Invalid, match="value.status"):
        Runtime(scope).run(ref(scope, "plan"))


def test_a_milestone_done_without_evidence_is_inconsistent_and_cannot_be_used():
    broken = copy.deepcopy(D.DECEMBER)
    broken["workstreams"][0]["milestones"][1]["completed"] = True     # evidence is still None
    scope = Registry("drafts", output=D.Plan)                     # CHANGED: the role is declared, `output`
    scope.register("broken", broken)
    assert scope.information("broken")["output"].accepts(broken) is False
    with pytest.raises(Invalid, match="drafts.broken: value"):     # CHANGED: a violated value constraint
        Runtime(scope).run(ref(scope, "broken"))


def test_requirements_are_not_evidence():
    requirements = (D.plans.information("december")["output"] & D.DECEMBER)["requirements"]   # CHANGED
    runtime = Runtime(D.checks, authorize=lambda request: True)   # CHANGED: `process` needs a policy
    node = bind(D.run_tests, release="2026.12.1")
    report, _ = runtime.run(node)
    evidence = runtime.history[node].acquired                  # what execution established
    assert report["failed"] == 0
    # The trap: unifying the requirement with evidence makes `recoverable` look settled.
    assert (requirements & evidence).consistent() is True
    assert (requirements & evidence)["recoverable"].determined() is True
    # The right question: does the evidence alone determine it?
    assert evidence["tests_passed"].determined() is True
    assert evidence["recoverable"].determined() is False
    assert evidence.entails(requirements) is False             # it admits recoverable: false
    recovered = evidence & {"recoverable": True}               # after a recovery drill, say
    assert recovered.entails(requirements) is True


def test_the_document_runs_through_the_same_shell():
    value, information = Runtime(D.plans).run(ref(D.plans, "december"))
    assert value is D.DECEMBER
    assert information["output"].accepts(D.DECEMBER) is True   # CHANGED: soundness, for the declared role
    assert (information["output"] & value)["period"].determined() is True
