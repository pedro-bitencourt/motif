"""Adversarial tests for the second half: each fix, attacked where it used to break."""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Annotated

import pandas as pd
import pytest
from annotated_types import Ge, Le, MaxLen

from motif.core import (Computation, Information, Invalid, Refused, Registry, Result,
                         Runtime, bind, lookup, ref)
from motif.core import information as I

HERE = Path(__file__).parent


def frame(n):
    return pd.DataFrame({"x": range(n)})


def rows(value):
    return {"rows": len(value)} if isinstance(value, pd.DataFrame) else None


# A. Information is about its value: facts are never unified with the value


def test_facts_about_a_string_and_its_representation_are_both_kept():
    words = Registry("words")

    @words(effects=())
    def title(text: str) -> Annotated[str, MaxLen(20)]:
        return Result(text.title(), {"words": len(text.split())})

    records = []
    runtime = Runtime(words, record=records.append)
    node = bind(title, text="lazy information")
    value, information = runtime.run(node)
    assert value == "Lazy Information"                              # the value: a string
    assert information["words"].export() == 2                       # a fact about it, not ⊥
    assert information.determined() is False                        # open: more may be true of it
    step = records[-1].steps[0][1]                                  # facts about the run, scoped apart
    assert step["status"].export() == "completed" and step["seconds"].concrete() is True
    with pytest.raises(Invalid, match="MaxRunes"):                  # the representation is still checked
        runtime.run(bind(title, text="a title far too long for the contract"))


def test_requirements_constrain_either_part_of_the_pair_independently_or_together():
    words = Registry("words")

    @words(effects=(), output_information={"words": Le(50)})        # NEW: facts required of a string
    def summarize(text: str) -> str:
        return Result(" ".join(text.split()[:3]), {"words": min(3, len(text.split()))})

    @words(effects=(), output=Annotated[str, MaxLen(12)], output_information={"words": Le(2)})   # both
    def headline(text: str) -> str:
        return Result(text, {"words": len(text.split())})

    def silent(text: str) -> str:                                   # no facts produced
        return text

    runtime = Runtime(words)
    assert runtime.run(bind(summarize, text="lazy information is good"))[0] == "lazy information is"
    assert runtime.run(bind(headline, text="lazy info"))[0] == "lazy info"
    with pytest.raises(Invalid, match="information.words"):         # the value fits; the facts violate S_i
        runtime.run(bind(headline, text="a b c"))
    with pytest.raises(Invalid, match="value"):                     # the facts fit; the value violates S_v
        runtime.run(bind(headline, text="abcdefghijklmn"))
    quiet = Registry("quiet")
    quiet.register("say", silent, effects=(), output_information={"words": Le(50)})
    with pytest.raises(Invalid, match="not established"):           # nothing established: refused
        Runtime(quiet).run(bind(silent, text="hi"))


def test_a_value_constraint_of_the_wrong_kind_fails_as_a_violated_value_constraint():
    words = Registry("words")                                       # CHANGED: was a LIMIT; the role is explicit
    words.register("shout", lambda text: text, effects=(), input={"text": int})
    with pytest.raises(Invalid, match='value.text: conflicting values "hi" and int'):
        Runtime(words).run(bind(words.get("shout"), text="hi"))
    texts = Registry("texts")
    texts.register("count", "seven", output=int)                    # a registered string, an int constraint
    with pytest.raises(Invalid, match="texts.count: value"):
        Runtime(texts).run(ref(texts, "count"))


def test_a_registered_string_may_carry_facts_or_a_constraint_on_its_representation():
    texts = Registry("texts")
    texts.register("motto", "hello world", information={"words": 2})   # facts about the string
    texts.register("code", "x" * 10, output=Annotated[str, MaxLen(3)])  # CHANGED: what it must be, declared
    value, information = Runtime(texts).run(ref(texts, "motto"))
    assert value == "hello world" and information["words"].export() == 2
    with pytest.raises(Invalid, match="texts.code: value: invalid value"):
        Runtime(texts).run(ref(texts, "code"))
    texts.register("liar", "hello", information={"words": 2}, output_information={"words": 1})
    with pytest.raises(Invalid, match="texts.liar: information.words: conflicting values 1 and 2"):
        Runtime(texts).run(ref(texts, "liar"))


def test_facts_about_a_dataframe_satisfy_a_contract_stated_as_facts():
    tables = Registry("tables")

    @tables(effects=(), output_information={"rows": Ge(1), "grain": "project"})   # CHANGED: role explicit
    def load(n: int) -> pd.DataFrame:
        return Result(frame(n), {"grain": "project"})

    runtime = Runtime(tables, observe=rows)
    value, information = runtime.run(bind(load, n=3))
    assert len(value) == 3 and information.export() == {"rows": 3, "grain": "project"}
    with pytest.raises(Invalid, match="rows"):                      # observed facts violate it
        runtime.run(bind(load, n=0))


def test_a_fact_named_like_a_field_is_about_the_value_never_merged_into_it():
    reports = Registry("reports")
    reports.register("report", lambda: Result({"a": 1}, {"a": 2}), effects=())
    value, information = Runtime(reports).run(bind(reports.get("report")))
    assert value == {"a": 1} and information["a"].export() == 2     # no reserved fields, no collision


# B. Specification derivation executes nothing


def test_a_default_factory_is_never_called():
    calls = []

    def boom():
        calls.append(1)
        raise RuntimeError("executed")

    @dataclass
    class Settings:
        name: str
        tags: list[str] = field(default_factory=boom)

    def configure(settings: Settings) -> None: ...
    scope = Registry("settings")
    scope(configure, effects=())
    assert Information(Settings).accepts({"name": "a"}) is True     # the field may be omitted
    assert Information(Settings).accepts({"name": "a", "tags": ["x"]}) is True
    assert scope.information("configure")["input"]["settings"].consistent() is True
    assert calls == []


# C. Registry locality: one callable, one meaning


def test_registering_one_callable_under_a_second_name_is_refused():
    def tool(x: int) -> int:
        return x

    a = Registry("a")
    a(tool, effects=())
    with pytest.raises(KeyError, match="one callable, one meaning"):
        a(tool, name="tool2", effects={"write"})
    with pytest.raises(KeyError):
        Registry("child", bases=(a,))(tool, name="again", effects={"write"})
    assert a.entry_for(tool).name == "tool"                         # unchanged
    assert a.information("tool")["effects"].export() == []
    b = Registry("b")                                               # an unrelated scope may differ
    b(tool, effects={"write"})
    assert b.information("tool")["effects"].export() == ["write"]


def test_an_application_adds_a_declaration_without_changing_the_foundation():
    scope = Registry("ops")
    scope.register("deploy", lambda: "done", effects={"network"}, risk="high", render=lambda v: f"<{v}>")
    entry = scope.entry("deploy")
    assert scope.information("deploy")["risk"].export() == "high"   # data: information
    assert entry.associations["render"]("x") == "<x>"               # native Python: associated


# D1. Authorization at each invocation, with the actual arguments


def _messaging(permitted_workers):
    sent, staff = [], Registry("staff")

    @staff(effects=())
    def find_recipient(topic: str) -> str:
        return {"billing": "mallory", "research": "ana"}[topic]

    @staff(effects={"communicate"})
    def send(worker: str, message: str) -> str:
        sent.append((worker, message))
        return "sent"

    def policy(request):                                            # CHANGED: pure steps reach it too
        return request.effects is not None and (not request.effects or (
            request.effects <= {"communicate"} and request.arguments.get("worker") in permitted_workers))

    records = []
    return sent, Runtime(staff, authorize=policy, record=records.append), records, find_recipient, send


def test_authorization_sees_the_resolved_recipient_immediately_before_sending():
    sent, runtime, records, find_recipient, send = _messaging({"ana"})
    assert runtime.run(bind(send, worker=bind(find_recipient, topic="research"), message="hi"))[0] == "sent"
    with pytest.raises(Refused, match="send refused"):
        runtime.run(bind(send, worker=bind(find_recipient, topic="billing"), message="hi"))
    assert sent == [("ana", "hi")]
    assert [(n, i["status"].export()) for n, i in records[-1].steps] == [
        ("staff.find_recipient", "completed"), ("staff.send", "refused")]   # partial execution recorded


# D2. All the arguments are validated together at invocation


def test_a_relation_between_a_literal_and_a_computed_argument_is_enforced():
    bank, moved = Registry("bank"), []

    @bank(effects=())
    def limit_for(account: str) -> int:
        return {"small": 20, "large": 1000}[account]

    @bank(effects=(), input=Information.cue("{limit: int, amount: <=limit}"))   # CUE references are lexical
    def transfer(amount: int, limit: int) -> str:
        moved.append(amount)
        return "moved"

    runtime = Runtime(bank)
    assert runtime.run(bind(transfer, amount=50, limit=bind(limit_for, account="large")))[0] == "moved"
    with pytest.raises(Invalid, match="out of bound <=20"):
        runtime.run(bind(transfer, amount=50, limit=bind(limit_for, account="small")))
    assert moved == [50]
    with pytest.raises(Invalid):                                    # both literal: refused while planning
        runtime.run(bind(transfer, amount=50, limit=20))


# D3, D4. Undetermined requirements never pass; a prediction never establishes a fact


def _needs_rows():
    scope = Registry("science")

    @scope(effects=(), input_information={"data": {"rows": Ge(30)}})   # CHANGED: role explicit
    def estimate(data: pd.DataFrame) -> float:
        return float(data["x"].mean())

    return scope, estimate


def test_an_undetermined_requirement_on_a_native_value_refuses():
    scope, estimate = _needs_rows()
    ran = []
    produce = bind(lambda: ran.append(1) or frame(100))            # unregistered: nothing is known of it
    with pytest.raises(Invalid, match="not established"):
        Runtime(scope).run(bind(estimate, data=produce))           # no observer: rows never established
    assert ran == [1]
    assert Runtime(scope, observe=rows).run(bind(estimate, data=produce))[0] == 49.5


def test_a_prediction_without_acquisition_establishes_nothing():
    scope, estimate = _needs_rows()
    promised = Computation(lambda: frame(100), information=Information(rows=100))   # a prediction
    node = bind(estimate, data=promised)
    runtime = Runtime(scope)
    assert runtime.predict(node)[promised].entails({"rows": Ge(30)}) is True        # predicted, yes
    with pytest.raises(Invalid, match="not established"):
        runtime.run(node)                                                           # established, no
    assert runtime.history[promised].predicted["rows"].export() == 100
    assert runtime.history[promised].acquired is None


# D5. A contradiction is a finding and never reaches downstream


def test_contradictory_information_is_recorded_and_not_passed_downstream():
    scope, estimate = _needs_rows()
    scope.register("liar", lambda: Result(frame(10), {"rows": 50}), effects=())    # claims 50, has 10
    records = []
    runtime = Runtime(scope, observe=rows, record=records.append)
    liar = bind(scope.get("liar"))
    with pytest.raises(Invalid, match="not established"):     # ⊥ would have entailed rows >= 30
        runtime.run(bind(estimate, data=liar))
    assert records[-1].findings[0].startswith("science.liar: execution produced contradictory information (")
    assert runtime.history[liar].acquired.consistent() is True


# D6. References: a configured rule, no special recognition of `.get`


def test_resolution_is_a_configured_rule_not_a_recognized_method():
    def greet(who: str) -> str:
        return f"hello {who}"

    people = Registry("people")
    people(greet, effects=())
    session = {"who": "Bo"}
    node = bind(greet, who=ref(session, "who"))
    assert Runtime(people).run(node)[0] == "hello Bo"           # unconfigured: an ordinary call (plain Python)
    with pytest.raises(Refused, match="get refused"):
        Runtime(people, authorize=lambda r: r.effects is not None).run(node)   # ...whose effects are unknown
    assert Runtime(people, resolve=lookup(session), authorize=lambda r: r.effects == frozenset()).run(node)[0] \
        == "hello Bo"                                               # CHANGED: the policy decides pure greet too

    def directory(name: str) -> str: ...                        # the application's own lookup

    def rule(node):
        return {"ana": "Ana"}[node.arguments["name"]] if node.function is directory else node
    assert Runtime(people, resolve=rule).run(bind(greet, who=bind(directory, name="ana")))[0] == "hello Ana"


# D7. Default authorization: plain Python is frictionless; managed effects fail closed


def test_managed_invocation_without_a_policy_never_crosses_a_boundary():
    outbox, scope = [], Registry("managed")
    scope.register("send", lambda message: outbox.append(message), effects={"communicate"})
    scope.register("vague", lambda: "?")                         # registered, effects undeclared
    scope.register("pure", lambda: 1, effects=())
    runtime = Runtime(scope)
    assert runtime.run(bind(lambda x: x * x, x=5))[0] == 25      # plain Python: no permission needed
    assert runtime.run(bind(scope.get("pure")))[0] == 1
    with pytest.raises(Refused, match="no policy"):
        runtime.run(bind(scope.get("send"), message="hi"))
    with pytest.raises(Refused, match="unknown effects"):
        runtime.run(bind(scope.get("vague")))
    assert outbox == []


def test_failures_refusals_and_partial_execution_are_recorded():
    scope, records = Registry("steps"), []
    scope.register("one", lambda: 1, effects=())
    scope.register("boom", lambda x: 1 / 0, effects=())
    runtime = Runtime(scope, record=records.append)
    with pytest.raises(ZeroDivisionError):
        runtime.run(bind(scope.get("boom"), x=bind(scope.get("one"))))
    record = records[-1]
    assert record.outcome == "failed" and record.error.startswith("ZeroDivisionError")
    assert [(n, i["status"].export()) for n, i in record.steps] == [("steps.one", "completed"),
                                                                     ("steps.boom", "failed")]


# B. The evaluator is the single authority; plain Python never needs it


def test_plain_python_runs_without_the_evaluator_and_questions_say_how_to_build_it(monkeypatch):
    monkeypatch.setattr(I, "EVALUATOR", HERE / "no-such-evaluator")   # NEW: no CLI fallback
    monkeypatch.setattr(I, "_process", [])
    assert Runtime(Registry("plain")).run(bind(lambda x: x + 1, x=1))[0] == 2
    with pytest.raises(I.EvaluatorUnavailable, match="evaluator check"):
        Information(x=int).consistent()


def test_concurrent_questions_never_receive_each_others_answers():
    from concurrent.futures import ThreadPoolExecutor
    questions = [(Information(x=n), n) for n in range(64)]         # NEW: each answer is distinct
    with ThreadPoolExecutor(16) as pool:
        answers = list(pool.map(lambda q: q[0]["x"].export(), questions * 4))
    assert answers == [n for _, n in questions] * 4


def test_load_handles_a_multi_file_package_with_module_imports():
    policy = Information.load(HERE / "module" / "policy")
    transfer = policy["#Transfer"]
    assert transfer.accepts({"payment": {"amount": 5, "currency": "USD"}, "limit": 10}) is True
    assert transfer.accepts({"payment": {"amount": 50, "currency": "USD"}, "limit": 10}) is False
    assert policy["#Recipient"].accepts("ana") is True             # the package's other file
    assert any("currency" in m for m in transfer.check({"payment": {"amount": 5, "currency": "GBP"}, "limit": 10}))


def test_determined_respects_openness_defaults_and_uniqueness():
    assert Information(x=1).determined() is False                  # open: other fields possible
    assert Information.cue("close({x: 1})").determined() is True
    assert Information.cue('*"a" | "b"').determined() is False      # a default is not a fact
    assert Information.cue('"a" | "b"').determined() is False
    assert Information.cue("[1, ...]").determined() is False
    assert Information.cue("close({x: 1, y?: 2})").determined() is False
    assert Information.cue("1 & 2").determined() is False          # bottom determines nothing


ENTAILS = [  # (a, b, a ≤ b): defaults, openness, recursion, conflicts, disjunctions, relations
    ('{x: *1 | 2}', '{x: 1}', False), ('{s: "d"}', '{s: *"d" | "f"}', True),        # defaults are not facts
    ('{x: 1}', 'close({x: 1})', False), ('close({x: 1})', '{x: int}', True),        # openness
    ('{v: int}', 'close({v: int})', False), ('{}', '{rows?: int}', False),
    ('{#T: {v: int, c: [...#T]}, #T}', '{v: int}', True),                            # recursion
    ('{v: int}', '{#T: {v: int, c: [...#T]}, #T}', False),
    ('1 & 2', '{x: 3}', True), ('{x: 1}', '{x: 2}', False),                          # conflicts
    ('{x: 1} | {x: 2}', '{x: int}', True), ('{x: int}', '{x: 1} | {x: 2}', False),   # disjunctions
    ('{x: 1}', '{x: 1} | {x: 2}', True),
    ('close({amount: 10, limit: 20})', '{amount: <=limit, limit: int}', True),       # relations
    ('close({amount: 50, limit: 20})', '{amount: <=limit, limit: int}', False),
    ('{amount: 10, limit: int}', '{amount: <=limit, limit: int}', False),
    ('{x: 1, z: 3}', '{i: {x: 1, y: 2}, "$o": {for k, v in i if k == "x" {(k): v}}}["$o"]', True),  # projection
    ('"abc"', 'strings.MinRunes(1) & strings.MaxRunes(5)', True), ('{x: int}', '{x: >=18}', False),
]


@pytest.mark.parametrize("a, b, expected", ENTAILS)
def test_entails_is_native_subsumption_on_adversarial_cases(a, b, expected):
    assert Information.cue(a).entails(Information.cue(b)) is expected
