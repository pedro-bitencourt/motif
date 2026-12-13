"""pedrOS: contextual resolution, authority (effects plus policy), audit including failures."""

import pytest

from examples import pedros as P
from motif.core import Invalid, Refused, bind

WRITE = ("read", "clock", "write", "communicate")


@pytest.fixture(autouse=True)
def clean():
    P.OUTBOX.clear()
    P.AUDIT.clear()


def test_default_policy_refuses_before_anything_runs_and_the_refusal_is_audited():
    session = P.context()
    with pytest.raises(Refused, match="capture refused: effects not permitted: write"):   # CHANGED: at the
                                                                      # invocation, before capture runs
        P.runtime(session).run(P.capture_and_tell(session, "Lazy information"))
    assert P.OUTBOX == []
    assert session["connection"].execute(
        "SELECT name FROM sqlite_master WHERE name = 'ideas'").fetchall() == []     # capture never ran
    assert P.AUDIT == [{"action": "pedros.send", "effects": ["clock", "communicate", "write"],
                        "arguments": ["to", "message"], "outcome": "refused"}]


def test_permitted_run_resolves_context_and_audits_names_not_values():
    session = P.context()
    value, information = P.runtime(session, WRITE).run(P.capture_and_tell(session, "Lazy information"))
    assert value == "sent" and information.export() == {}      # CHANGED: about the value, never the value
    assert P.OUTBOX == [("pedro", "Captured 'Lazy information' in motif.")]
    assert P.AUDIT[-1] == {"action": "pedros.send", "effects": ["clock", "communicate", "write"],
                           "arguments": ["to", "message"], "outcome": "completed"}
    session["current_project"] = "fieldbook"                    # same composition, other context
    P.runtime(session, WRITE).run(P.capture_and_tell(session, "Codebook drift"))
    assert P.OUTBOX[-1] == ("pedro", "Captured 'Codebook drift' in fieldbook.")


def test_literal_arguments_are_validated_before_execution():
    session = P.context()
    bad = bind(P.send, to="nobody", message=bind(P.summary, idea=bind(
        P.capture, connection=bind(session.get, key="connection"), title="x")))
    with pytest.raises(Invalid, match="to"):
        P.runtime(session, WRITE).run(bad)
    assert session["connection"].execute(
        "SELECT name FROM sqlite_master WHERE name = 'ideas'").fetchall() == []     # nothing ran
    assert P.AUDIT[-1]["outcome"] == "invalid"


def test_a_discovered_cue_file_refines_the_contract_without_touching_the_function():
    information = P.builtins.information("send")
    assert information["input"]["message"].accepts("short") is True
    assert information["input"]["message"].accepts("x" * 300) is False
    assert information["effects"].export() == ["communicate"]
    with pytest.raises(Invalid, match="MaxRunes"):
        P.runtime(P.context(), WRITE).run(bind(P.send, to="pedro", message="x" * 300))


def test_failures_are_recorded():
    session = P.context()
    session["connection"].close()
    with pytest.raises(Exception, match="closed"):
        P.runtime(session, WRITE).run(P.capture_and_tell(session, "Lost"))
    assert P.AUDIT[-1]["outcome"] == "failed" and P.OUTBOX == []


def test_unknown_effects_need_explicit_permission():
    session = P.context()
    shout = bind(lambda text: text.upper(), text="hi")         # unregistered: effects unknown
    c = bind(P.send, to="pedro", message=shout)
    with pytest.raises(Refused, match="unknown"):
        P.runtime(session, WRITE).run(c)
    assert P.AUDIT[-1]["effects"] is None
    assert P.runtime(session, WRITE + ("unknown",)).run(c)[0] == "sent"


def test_an_unresolvable_reference_fails_before_anything_runs():
    session = P.context()
    del session["current_project"]
    with pytest.raises(LookupError, match="current_project"):
        P.runtime(session, WRITE).run(P.capture_and_tell(session, "Orphan"))
    assert P.OUTBOX == []
