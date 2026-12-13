"""The final pass: each consolidation decision, attacked where it could break."""

from dataclasses import dataclass

import pytest

from motif.core import Information, Refused, Registry, Result, Runtime, bind
from motif.core import information as I
from motif.core.information import CALLS


# Information transformation over several inputs


def _tables():
    scope = Registry("tables")

    @scope(effects=(), transform=lambda i, a: {
        "grain": i["left"]["grain"], "keys": [i["left"]["key"], i["right"]["key"]]})
    def join(left: list, right: list) -> list:
        return [l + r for l, r in zip(left, right)]

    @scope(effects=(), preserves=["grain"])                         # several inputs, no subject
    def vague(left: list, right: list) -> list:
        return left + right

    @scope(effects=(), preserves=["grain"], subject="right")
    def keep_right(left: list, right: list) -> list:
        return right

    scope.register("a", [[1]], information={"grain": "firm", "key": "id"})
    scope.register("b", [[2]], information={"grain": "firm", "key": "firm_id"})
    return scope, join, vague, keep_right


def test_a_join_transforms_information_about_every_input():
    scope, join, _, keep_right = _tables()
    node = bind(join, left=bind(scope.get, name="a"), right=bind(scope.get, name="b"))
    runtime = Runtime(scope)
    before = CALLS[0]
    predicted = runtime.predict(node)[node]
    assert CALLS[0] == before                                        # still no question while planning
    assert predicted.export() == {"grain": "firm", "keys": ["id", "firm_id"]}
    value, information = runtime.run(node)
    assert value == [[1, 2]] and information["keys"].export() == ["id", "firm_id"]
    kept = bind(keep_right, left=bind(scope.get, name="a"), right=bind(scope.get, name="b"))
    assert runtime.run(kept)[1].export() == {"grain": "firm"}      # the declared subject


def test_preserving_with_several_inputs_and_no_subject_is_a_named_finding():
    scope, _, vague, _ = _tables()
    records = []
    node = bind(vague, left=bind(scope.get, name="a"), right=bind(scope.get, name="b"))
    Runtime(scope, record=records.append).run(node)
    assert any("subject= is required" in f for f in records[-1].findings)   # never a guessed subject


def test_unary_functions_need_no_subject():
    scope = Registry("unary")
    scope.register("frame", [1, 2], information={"grain": "row", "rows": 2})
    scope.register("first", lambda data: data[:1], effects=(), preserves=["grain"])
    node = bind(scope.get("first"), data=bind(scope.get, name="frame"))
    assert Runtime(scope).run(node)[1].export() == {"grain": "row"}


def test_result_is_the_only_enriched_return():
    scope = Registry("returns")
    scope.register("pair", lambda: (1, Information(n=1)), effects=())
    scope.register("result", lambda: Result(1, {"n": 1}), effects=())
    value, information = Runtime(scope).run(bind(scope.get("pair")))
    assert isinstance(value, tuple) and information.source() == Information().source()   # never unwrapped
    assert Runtime(scope).run(bind(scope.get("result")))[1]["n"].export() == 1


# The bridge: native objects associate, malformed declarations raise


def test_a_malformed_declaration_raises_and_a_native_one_is_associated():
    scope = Registry("decl")
    scope.register("ok", lambda: 1, effects=(), render=lambda v: str(v), connection=object())
    assert set(scope.entry("ok").associations) == {"render", "connection"}
    with pytest.raises(TypeError, match="input= is malformed"):    # a native object inside information
        scope.register("bad", lambda conn: 1, input={"conn": object()})
    with pytest.raises(TypeError, match="keys are strings"):        # malformed information, not "native"
        scope.register("keys", lambda: 1, input={1: int})
    with pytest.raises(TypeError, match="needs a str or list base"):
        scope.register("bound", lambda: 1, output=I.at.MinLen(2))
    assert "bad" not in scope and "keys" not in scope


def test_exact_representation_and_specification_are_one_bridge():
    assert I.represent({"a": [1, "x", None]}).expr == 'close({"a": [1, "x", null]})'
    assert I.represent(object()) is None and I.represent(int) is None
    assert I.represent(I.at.Ge(1)) is None                           # a constraint is not a value
    assert Information({"a?": int}).accepts({}) is True              # specification: optional field
    assert I.represent({"a?": 1}).expr == 'close({"a?": 1})'         # value: a literal key


# Registry locality under extension


def test_a_base_cannot_later_shadow_a_name_a_derived_registry_already_has():
    base = Registry("base")
    derived = Registry("derived", bases=(base,))
    sibling = Registry("sibling", bases=(base,))
    derived.register("x", 1)
    sibling.register("x", 2)                                         # unrelated scopes may differ
    with pytest.raises(KeyError, match="lineage"):
        base.register("x", 3)                                        # would silently change both
    grand = Registry("grand", bases=(derived,))
    with pytest.raises(KeyError, match="lineage"):
        grand.register("x", 4)

    def tool(): return 1
    grand(tool, effects=())
    with pytest.raises(KeyError, match="one callable, one meaning"):
        base(tool, name="again", effects={"write"})                  # nor a callable, from below
    assert derived.get("x") == 1 and sibling.get("x") == 2


# Authorization: the policy decides every invocation; callables are effects


def test_a_configured_policy_decides_pure_invocations_too():
    scope, seen = Registry("p"), []
    scope.register("pure", lambda: 1, effects=())
    assert Runtime(scope).run(bind(scope.get("pure")))[0] == 1      # the default rule runs pure steps
    with pytest.raises(Refused):
        Runtime(scope, authorize=lambda r: seen.append(r) or False).run(bind(scope.get("pure")))
    assert seen[0].effects == frozenset() and seen[0].target == "p.pure"
    plain = bind(lambda: 2)
    with pytest.raises(Refused):                                     # unregistered: the policy decides too
        Runtime(scope, authorize=lambda r: r.effects is not None).run(plain)
    assert Runtime(scope).run(plain)[0] == 2                         # no policy: plain Python runs


def test_callable_arguments_are_unknown_unless_accounted_for():
    scope = Registry("calls")

    @scope(effects={"write"}, accounts_for=["sink"])
    def store(sink, value: int) -> str:
        sink(value)
        return "stored"

    @scope(effects=())
    def apply(f, value: int):
        return f(value)

    runtime = Runtime(scope)
    kept = []
    assert runtime.effects(bind(store, sink=kept.append, value=1)) == {"write"}   # accounted for
    assert runtime.effects(bind(apply, f=kept.append, value=1)) is None            # unknown
    assert runtime.effects(bind(apply, f=[kept.append], value=1)) is None          # inside a container
    assert runtime.effects(bind(apply, f=store, value=1)) == {"write"}             # registered: its own


# The evaluator: snapshots, identity, expressions


def test_load_snapshots_the_file_contents(tmp_path):
    file = tmp_path / "limits.cue"
    file.write_text("limit: 10\n")
    before = Information.load(file)
    file.write_text("limit: 20\n")
    after = Information.load(file)
    assert before["limit"].export() == 10 and after["limit"].export() == 20   # immutable: meaning fixed
    assert before.expr != after.expr                                           # identity is the contents
    file.unlink()
    assert before["limit"].export() == 10                                      # the disk is never asked
    assert Information.cue("[a, b]", a=before["limit"], b=after["limit"]).export() == [10, 20]


def _point(kind):
    @dataclass
    class Point:
        x: kind
    return Point


def test_identity_includes_dependencies():
    A, B = _point(int), _point(str)                                  # same module, same qualname
    both = Information(a=A, b=B)
    assert both.accepts({"a": {"x": 1}, "b": {"x": "s"}}) is True
    assert both.accepts({"a": {"x": "s"}, "b": {"x": "s"}}) is False
    same_expr = [I._make("D", (("D", "D: 1"),)), I._make("D", (("D", "D: 2"),))]
    assert I._shared(same_expr[0]).expr != I._shared(same_expr[1]).expr   # the digest covers definitions
    with pytest.raises(ValueError, match="Two different definitions"):     # and a clash is loud
        same_expr[0] & same_expr[1]
    assert Information.cue("[p, q]", p=same_expr[0], q=Information(2)).export() == [1, 2]


def test_cue_takes_any_expression_without_wrapping():
    assert Information.cue(">=0").expr == ">=0"
    assert Information.cue('"a" | "b"').accepts("a") is True
    assert Information.cue("[1, 2]").export() == [1, 2]
    assert Information.cue("{a: 1}").export() == {"a": 1}
    assert Information.cue("n + 1", n=2).export() == 3


def test_entailment_ignores_open_fields_cue_cannot_resubsume():
    rich = Information.cue("{w: list.MinItems(1), x: 1}")
    assert rich.entails(rich) is False                               # CUE: MinItems is not reflexive
    assert rich.entails({"x": 1}) is True                            # but b's own fields decide


def test_history_is_read_only_and_per_run():
    scope = Registry("h")
    scope.register("one", lambda: 1, effects=())
    runtime, node = Runtime(scope), bind(scope.get("one"))
    runtime.run(node)
    with pytest.raises(TypeError):
        runtime.history[node] = None
    first = runtime.history
    runtime.run(bind(scope.get("one")))
    assert node in first and node not in runtime.history            # each run publishes its own
