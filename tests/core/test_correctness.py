"""The bounded correctness checks of request 19, each attacked where it could break."""

import stat
import threading
from typing import Annotated

import pytest
from annotated_types import Ge

from motif.core import Information, Invalid, Refused, Registry, Result, Runtime, bind, ref
from motif.core import information as I
from motif.core.runtime import HookFailed

# (a) Inconsistent evidence never establishes anything


def _needs_rows():
    scope = Registry("science")

    @scope(effects=(), input_information={"data": {"rows": Ge(30)}})
    def estimate(data: list) -> int:
        return len(data)

    return scope, estimate


def test_contradictory_observed_facts_are_refused_not_entailed():
    scope, estimate = _needs_rows()
    assert Information.cue("{rows: 1} & {rows: 50}").entails({"rows": Ge(30)}) is True   # ⊥ ≤ anything
    contradictory = Runtime(scope, observe=lambda v: Information(rows=10) & {"rows": 50})
    with pytest.raises(Invalid, match="conflicting values 50 and 10"):   # a literal: refused up front
        contradictory.run(bind(estimate, data=[0] * 40))

    @scope(effects=(), input_information={"data": {"rows": Ge(30)}})
    def defaulted(data: list = [0] * 40) -> int:                      # noqa: B006, a default: no pre-check
        return len(data)

    with pytest.raises(Invalid, match="contradictory, so it establishes nothing"):
        contradictory.run(bind(defaulted))


def test_contradictory_produced_information_is_a_finding_and_establishes_nothing():
    scope, estimate = _needs_rows()

    @scope(effects=())
    def load() -> list:
        return Result([0] * 5, Information(rows=5) & {"rows": 40})   # ⊥ from combining evidence

    records = []
    with pytest.raises(Invalid, match="not established"):
        Runtime(scope, record=records.append).run(bind(estimate, data=bind(load)))
    assert any("contradictory information" in f for f in records[-1].findings)


def test_contradiction_between_describers_drops_both_and_records_it():
    scope = Registry("described")
    scope.register("make", lambda: [1], effects=(), describe=lambda v, a: {"rows": 1})
    records = []
    _, info = Runtime(scope, describe=lambda n, v, a: {"rows": 2}, record=records.append).run(
        bind(scope.get("make")))
    assert info.source() == Information().source()                    # neither "fact" survives
    assert any("contradictory" in f for f in records[-1].findings)


def test_a_registered_value_whose_facts_contradict_is_refused_before_anything_runs():
    scope, estimate = _needs_rows()
    scope.register("frame", [0] * 40, information={"rows": 40})
    with pytest.raises(Invalid, match="contradictory"):
        Runtime(scope, observe=lambda v: {"rows": len(v) + 1}).run(bind(estimate, data=ref(scope, "frame")))


# (b) Resolving a reference never escalates authority


def _tools():
    scope, written = Registry("tools"), []

    @scope(effects={"write"})
    def write(text: str) -> str:
        written.append(text)
        return "written"

    @scope(effects=(), accounts_for=["f"])
    def apply(f, text: str) -> str:                                   # claims f is covered
        return f(text)

    return scope, write, apply, written


def test_accounts_for_cannot_launder_a_registered_callables_effects():
    scope, write, apply, written = _tools()
    runtime = Runtime(scope)
    for f in (write, ref(scope, "write")):                            # direct, and through a reference
        assert runtime.effects(bind(apply, f=f, text="x")) == {"write"}
        with pytest.raises(Refused, match="write"):
            runtime.run(bind(apply, f=f, text="x"))
    assert written == []
    assert runtime.effects(bind(apply, f=str.upper, text="x")) == frozenset()   # unregistered: covered


def test_a_registered_computation_is_authorized_with_its_own_effects():
    scope, write, _, written = _tools()
    scope.register("job", bind(write, text="x"), effects=())          # its registration claims purity
    seen = []
    runtime = Runtime(scope, authorize=lambda r: seen.append((r.target, r.effects)) or r.effects == frozenset())
    with pytest.raises(Refused):
        runtime.run(ref(scope, "job"))
    assert seen == [("tools.write", frozenset({"write"}))] and written == []
    assert runtime.effects(ref(scope, "job")) == {"write"}


def test_a_lookup_into_another_environment_is_an_invocation_the_policy_sees():
    scope, write, apply, written = _tools()
    hidden = Registry("hidden")

    @hidden(effects={"write"})
    def erase(text: str) -> str:
        written.append("erased")
        return "erased"

    seen = []

    def policy(r):
        seen.append((r.target, r.effects))
        return r.effects is not None

    with pytest.raises(Refused):                                      # not resolved: an unregistered get
        Runtime(Registry("other"), authorize=policy).run(
            bind(lambda f: f("x"), f=bind(hidden.get, name="erase")))
    assert seen[0] == ("get", None) and written == []
    seen.clear()
    scope.register("call", lambda f, text: f(text), effects=())
    with pytest.raises(Refused):                                      # resolved: a foreign callable is unknown
        Runtime(scope, resolve=lambda n: erase if n.function == hidden.get else n, authorize=policy).run(
            bind(scope.get("call"), f=bind(hidden.get, name="erase"), text="x"))
    assert seen == [("tools.call", None)] and written == []


def test_a_reference_names_its_target_literally():
    scope, *_ = _tools()
    with pytest.raises(HookFailed, match="literally"):
        Runtime(scope).run(bind(scope.get, name=bind(lambda: "write")))


# (c) Trusted hooks: a failing hook corrupts nothing


def _counted():
    scope, ran = Registry("hooks"), []

    @scope(effects=())
    def step(x: int) -> int:
        ran.append(x)
        return x + 1

    return scope, step, ran


def _boom(*_):
    raise RuntimeError("boom")


@pytest.mark.parametrize("hook", ["describe", "observe", "resolve"])
def test_a_raising_hook_fails_the_run_by_name(hook):
    scope, step, ran = _counted()
    records = []
    runtime = Runtime(scope, record=records.append, **{hook: _boom})
    with pytest.raises(HookFailed, match=f"the {hook} hook raised RuntimeError: boom"):
        runtime.run(bind(step, x=bind(step, x=1)))
    assert records[-1].outcome == "failed"
    assert len(ran) <= 1                                              # nothing after the failing hook


def test_a_hook_returning_non_information_fails_and_establishes_nothing():
    scope, step, ran = _counted()
    with pytest.raises(HookFailed, match="describe hook raised"):
        Runtime(scope, describe=lambda n, v, a: object()).run(bind(step, x=1))
    scope.register("t", lambda data: data, effects=(), transform=_boom)
    with pytest.raises(HookFailed, match="hooks.t transform hook raised"):
        Runtime(scope).run(bind(scope.get("t"), data=bind(step, x=1)))


def test_hooks_receive_read_only_arguments():
    scope, step, _ = _counted()
    with pytest.raises(HookFailed, match="mappingproxy"):
        Runtime(scope, describe=lambda n, v, a: a.__setitem__("x", 99)).run(bind(step, x=1))


def test_a_raising_policy_refuses():
    scope, step, ran = _counted()
    with pytest.raises(Refused, match="policy raised RuntimeError"):
        Runtime(scope, authorize=_boom).run(bind(step, x=1))
    assert ran == []


def test_a_raising_record_never_masks_the_outcome():
    scope, step, ran = _counted()
    with pytest.raises(HookFailed, match=r"record hook raised .*the run completed"):
        Runtime(scope, record=_boom).run(bind(step, x=1))            # success: said, not hidden
    with pytest.raises(Refused) as refused:                           # failure: the original wins
        Runtime(scope, record=_boom, authorize=lambda r: False).run(bind(step, x=1))
    assert any("record hook raised" in n for n in refused.value.__notes__)
    runtime = Runtime(scope, record=_boom)
    with pytest.raises(HookFailed):
        runtime.run(bind(step, x=5))
    assert runtime.history                                            # published before the hook


# (d) Strict membership for validation; completion is `accepts`, named apart


def test_validation_is_strict_while_accepts_completes():
    scope = Registry("config")
    contract = Information.cue('{mode: *"fast" | "slow", level: int}')

    @scope(effects=(), input={"settings": contract})
    def configure(settings: dict) -> str:
        return settings.get("mode", "unset")

    assert contract.accepts({"level": 1}) is True                     # completion fills `mode`
    assert I.lift({"level": 1}, exact=True).entails(contract) is False    # membership: as it stands
    with pytest.raises(Invalid, match="settings"):
        Runtime(scope).run(bind(configure, settings={"level": 1}))   # the function would see "unset"
    assert Runtime(scope).run(bind(configure, settings={"mode": "slow", "level": 1}))[0] == "slow"


def test_strict_membership_admits_what_an_open_contract_leaves_open():
    scope = Registry("open")
    scope.register("v", {"a": 1, "extra": True}, output=Information.cue("{a: int, ...}"))
    assert Runtime(scope).run(ref(scope, "v"))[0] == {"a": 1, "extra": True}
    scope.register("w", {"a": 1, "extra": True}, output=Information.cue("close({a: int})"))
    with pytest.raises(Invalid):
        Runtime(scope).run(ref(scope, "w"))


@pytest.mark.parametrize("value", [float("nan"), float("inf"), float("-inf")])
def test_nonfinite_floats_keep_their_type_without_proving_a_bound(value: float):
    scope: Registry = Registry("floats")

    @scope(effects=())
    def identity(number: float) -> float:
        return number

    @scope(effects=())
    def bounded(number: Annotated[float, Ge(0)]) -> float:
        return number

    runtime: Runtime = Runtime(scope)
    assert runtime.run(bind(identity, number=value))[0] is value
    with pytest.raises(Invalid):
        runtime.run(bind(bounded, number=value))
    with pytest.raises(TypeError, match="finite"):
        Information(value)


def test_native_leaves_preserve_container_shape_and_other_values():
    scope: Registry = Registry("containers")
    native: object = object()

    @scope(effects=())
    def assemble(items: tuple[object, int]) -> dict[str, object]:
        return {"native": items[0], "count": items[1], "missing": float("nan")}

    @scope(effects=(), input={"values": {"native": str, "count": int}})
    def needs_string(values: dict) -> dict:
        return values

    runtime: Runtime = Runtime(scope)
    result: dict = runtime.run(bind(assemble, items=(native, 2)))[0]
    assert result["native"] is native
    assert result["count"] == 2
    with pytest.raises(Invalid):
        runtime.run(bind(assemble, items=(native, "two")))
    with pytest.raises(Invalid):
        runtime.run(bind(needs_string, values=result))


# (e) Evaluator failures: clear errors, never an answer, restart, timeout


@pytest.fixture
def fake_evaluator(tmp_path, monkeypatch):
    """Point the evaluator at a script; the real one starts fresh afterwards."""
    def install(body: str | None, timeout: float = 30):
        path = tmp_path / "motif-cue"
        if body is not None:
            path.write_text("#!/bin/sh\n" + body + "\n")
            path.chmod(path.stat().st_mode | stat.S_IXUSR)
        I._stop()
        monkeypatch.setattr(I, "EVALUATOR", path)
        monkeypatch.setattr(I, "TIMEOUT", timeout)
        return path
    yield install
    I._stop()


ANSWERS = {
    "crash": ('read l; echo "fatal: out of memory" 1>&2; exit 3', "exited.*status 3.*out of memory"),
    "silent exit": ("exit 0", "exited"),
    "garbage": ("read l; echo 'not json'", "malformed output"),
    "wrong shape": ("read l; echo '{\"answer\": null}'", "malformed output"),
    "wrong messages": ("read l; echo '{\"answer\": [1]}'", "malformed messages"),
    "no newline": ("read l; printf '{\"answer\": []}'; sleep 10", "did not answer within"),
    "hang": ("read l; sleep 10", "did not answer within 2 s"),
}


@pytest.mark.parametrize("case", list(ANSWERS))
def test_evaluator_failures_are_clear_and_never_answers(case, fake_evaluator):
    body, message = ANSWERS[case]
    fake_evaluator(body, timeout=2)   # a fresh script can take a moment to start (macOS scans it)
    with pytest.raises(I.EvaluatorUnavailable, match=message):
        Information(a=1).consistent()                                 # "[]" would have meant consistent
    assert not I._process                                             # stopped, not left half-read


def test_a_missing_or_unrunnable_evaluator_says_how_to_build_it(fake_evaluator, tmp_path):
    fake_evaluator(None)
    with pytest.raises(I.EvaluatorUnavailable, match="cannot start.*evaluator check"):
        Information(a=1).consistent()
    (tmp_path / "motif-cue").write_text("not a program")             # present, not executable
    with pytest.raises(I.EvaluatorUnavailable, match="cannot start"):
        Information(a=1).consistent()


def test_an_evaluator_failure_fails_the_run_and_executes_nothing(fake_evaluator):
    scope, ran = Registry("e"), []

    @scope(effects=(), input={"n": int})
    def step(n: int) -> int:
        ran.append(n)
        return n

    fake_evaluator("read l; exit 1")
    records = []
    with pytest.raises(I.EvaluatorUnavailable):
        Runtime(scope, record=records.append).run(bind(step, n=1))
    assert ran == [] and records[-1].outcome == "failed"


def test_the_next_question_restarts_the_real_evaluator(fake_evaluator, monkeypatch):
    real = I.EVALUATOR
    fake_evaluator("read l; exit 1")
    with pytest.raises(I.EvaluatorUnavailable):
        Information(a=1).consistent()
    monkeypatch.setattr(I, "EVALUATOR", real)
    assert Information(a=1).consistent() is True                      # a fresh process answers
    first = I._process[0]
    with pytest.raises(ValueError):                                   # a program error is no failure
        Information.cue("{a: }").consistent()
    assert I._process and I._process[0] is first                      # ... and keeps the process


def test_a_timed_out_exchange_releases_the_lock_for_every_waiting_thread(fake_evaluator):
    fake_evaluator("read l; sleep 10", timeout=1)
    failures = []

    def ask():
        try:
            Information(a=1).consistent()
        except I.EvaluatorUnavailable:
            failures.append(1)

    threads = [threading.Thread(target=ask) for _ in range(3)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(15)
    assert len(failures) == 3 and not any(t.is_alive() for t in threads)
