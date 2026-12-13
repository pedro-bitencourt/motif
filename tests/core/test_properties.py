"""The six properties, each over meaningful compositions from the three examples."""

import pytest

from examples import fieldbook as fb
from examples import pedros as P
from examples import plans as D
from motif.core import Information, Refused, Registry, Result, Runtime, bind
from motif.core.information import CALLS

WRITE = ("read", "clock", "write", "communicate")


# Compositionality: computations and information compose independently


def test_compositionality_of_computations():
    def f(x, y=0): return 10 * x + y
    def g(y): return y + 1
    run = lambda c: Runtime(Registry("plain")).run(c)[0]
    assert run(bind(bind(f, x=3), y=1)) == run(bind(f, x=3, y=1)) == run(bind(f, y=1, x=3))
    inner = bind(g, y=1)
    assert run(bind(f, x=inner)) == f(g(1))


def test_compositionality_of_effects_and_information():
    session = P.context()
    runtime = P.runtime(session, WRITE)
    idea = bind(P.capture, connection=bind(session.get, key="connection"), title="t")
    told = bind(P.send, to="pedro", message=bind(P.summary, idea=idea))
    assert runtime.effects(told) == runtime.effects(idea) | {"communicate"}
    a, b, c = Information(x=int), {"y": str}, Information.cue("{x: >0}")
    assert ((a & b) & c).entails(a & (b & c)) is True and (a & (b & c)).entails((a & b) & c) is True
    assert (a & b).entails(Information(b) & a) is True                       # commutative
    projects, operating, narrow, effect = fb.pipeline()
    alone, inside = fb.runtime.predict(narrow)[narrow], fb.runtime.predict(effect)[narrow]
    assert alone.source() == inside.source()                                # a prefix predicts the same


# Soundness: information never misrepresents its value


def test_soundness_where_information_constrains_the_representation():
    value, _ = Runtime(D.plans).run(bind(D.plans.get, name="december"))      # CHANGED: v ∈ γ(S_v) for the
    assert D.plans.information("december")["output"].accepts(value) is True  # declared value constraint
    session = P.context()
    value, information = P.runtime(session, WRITE).run(P.capture_and_tell(session, "t"))
    assert P.builtins.information("send")["output"].accepts(value) is True and information.consistent()


def test_soundness_facts_are_about_the_value_never_unified_with_it():
    projects, operating, narrow, effect = fb.pipeline()
    value, information = fb.runtime.run(effect)
    for knowledge in fb.runtime.history.values():
        assert knowledge.acquired.consistent() is True                       # nothing contradicts
    assert Information(a=1).accepts({}) is True     # `accepts` is `cue vet`, not strict membership
    timing = Registry("timing")                     # CHANGED: was CONDITIONAL (a string with facts was ⊥)
    timing.register("ping", lambda: Result("pong", {"words": 1}), effects=())
    runtime, node = Runtime(timing), bind(timing.get("ping"))
    assert runtime.run(node)[0] == "pong"
    assert runtime.history[node].acquired["words"].determined() is True


# Refinement: acquisition increases knowledge about the same subject


def test_refinement_at_every_node_and_along_a_chain():
    projects, operating, narrow, effect = fb.pipeline()
    fb.runtime.run(effect)
    for knowledge in fb.runtime.history.values():
        if knowledge.predicted is not None:
            assert knowledge.acquired.entails(knowledge.predicted) is True   # i⁻ ≤ i⁺ (CHANGED: no `current`)
    i0 = (D.plans.information("december")["output"] & D.DECEMBER)["requirements"]
    i1 = i0 & {"tests_passed": True}
    i2 = i1 & {"recovery_drill": "2026-12-10"}
    assert i1.entails(i0) is True and i2.entails(i1) is True and i0.entails(i2) is not True


# Locality: unrelated contributions never change existing meaning


def test_locality_of_registration():
    scope = Registry("local")
    scope(fb.restrict.__wrapped__ if hasattr(fb.restrict, "__wrapped__") else lambda data: data,
          name="clean", effects=(), forgets=["rows"])
    scope.register("frame", fb.projects_frame(), information=fb.codebook(fb.CODEBOOK))
    c = bind(scope.get("clean"), data=bind(scope.get, name="frame"))
    runtime = Runtime(scope, observe=fb.observe)
    before = (scope.information("clean").source(), runtime.predict(c)[c].source(), runtime.effects(c))
    scope.register("unrelated", {"anything": 1}, information={"anything": int})
    scope(lambda data: data, name="clean2", effects={"write"}, forgets=["population"])
    after = (scope.information("clean").source(), runtime.predict(c)[c].source(), runtime.effects(c))
    assert before == after
    with pytest.raises(KeyError):
        scope.register("frame", {})                                          # no implicit shadowing
    layered = Registry("project", bases=(scope,))
    with pytest.raises(KeyError):
        layered.register("clean", lambda data: data)                         # nor across layers


def test_locality_between_registries_in_one_process_and_deliberate_refinement():
    a, b = Registry("a"), Registry("b", information={"owner": "b"})
    def tool(x: int) -> int: return x
    a(tool, effects=())
    b(tool, effects={"write"})                                               # same function, other scope
    assert a.information("tool")["effects"].export() == []           # CHANGED: effects are information
    assert b.information("tool")["effects"].export() == ["write"]
    assert b.information("tool").entails(a.information("tool")) is not True  # different meanings, kept apart
    assert (a.information("tool") & {"owner": "b"}).entails(a.information("tool")) is True  # relevant: refines


# Progressive functionality: plain functions and dicts work with nothing added


def test_progressive_functionality():
    before = CALLS[0]
    value, information = Runtime(Registry("empty")).run(bind(lambda x: x + 1, x=1))
    assert value == 2 and CALLS[0] == before                                 # plain Python never needs CUE
    assert information.source() == Information().source()  # CHANGED: ⊤, nothing known; the value is not information
    assert P.send.__name__ == "send" and P.summary({"title": "t", "project": ""}) == "Captured 't' in no project."
    docs = Registry("docs")
    config = {"retries": 3, "mode": "fast"}
    assert docs.register("config", config) is config
    assert docs.information("config").accepts(config) is True               # CHANGED: no information is ⊤
    assert Information(config)["retries"].determined() is True
    assert ({"retries": 3} & Information(retries=int, mode=str)).consistent() is True


# Authority preservation: composition never escalates effects


def test_authority_preserved_through_composition_resolution_and_containers():
    session = P.context()
    runtime = P.runtime(session, ("read", "clock", "communicate"))           # no write
    idea = bind(P.capture, connection=bind(session.get, key="connection"), title="t")
    with pytest.raises(Refused, match="write"):
        runtime.run(bind(P.send, to="pedro", message=bind(P.summary, idea=idea)))
    named = Registry("named", bases=(P.ideas,))
    named.register("captured", idea)                                         # a registered composition
    via_reference = bind(P.send, to="pedro", message=bind(P.summary, idea=bind(named.get, name="captured")))
    with pytest.raises(Refused, match="write"):                              # resolution hides no effect
        P.Runtime(named, resolve=P.lookup(named, session),
                  authorize=P.authority({"permitted_effects": ["communicate"]})).run(via_reference)
    batch = P.builtins.register("batch", lambda steps: len(steps), effects=())
    assert runtime.effects(bind(batch, steps=[idea])) is None                # hidden in a container: unknown


def test_the_policy_cannot_be_bypassed_by_configuration():
    with pytest.raises(Refused):
        Runtime(P.ideas, authorize=lambda r: "yes").run(bind(P.send, to="pedro", message="hi"))  # only True permits
    with pytest.raises(TypeError):
        Runtime(P.ideas, validate=lambda *a: True)                           # no hook replaces validation


def test_functions_passed_as_values_carry_their_effects_or_unknown():
    sneaky = Registry("sneaky", bases=(P.builtins,))
    @sneaky(effects=())
    def apply(f, to, message): return f(to=to, message=message)
    P.OUTBOX.clear()
    seen = []
    runtime = Runtime(sneaky, authorize=lambda r: seen.append(r.effects) or (r.effects is not None and not r.effects))
    with pytest.raises(Refused):                                             # CHANGED: was FAILING
        runtime.run(bind(apply, f=P.send, to="pedro", message="escaped"))
    with pytest.raises(Refused):
        runtime.run(bind(apply, f=lambda to, message: P.OUTBOX.append((to, message)), to="pedro", message="x"))
    assert P.OUTBOX == [] and seen == [frozenset({"communicate"}), None]     # registered: its effects; else unknown
    record = []                                                              # LIMIT: an object held by a function
    sneaky.register("hold", lambda: record.append("wrote") or "ok", effects=())   # (a global, a client) is unseen
    assert runtime.run(bind(sneaky.get("hold")))[0] == "ok" and record == ["wrote"]
