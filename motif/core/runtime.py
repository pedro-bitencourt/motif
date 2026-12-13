"""The shared imperative shell: realize computations under configured policies.

`run` resolves references, checks what is already known, then follows one
lifecycle for every invocation: realize the arguments, validate all of them,
authorize the actual invocation, execute, acquire information, validate the
output, record. Hooks are ordinary functions called at fixed points; none
replaces a step. Information about each node is kept as required, predicted
and acquired: a prediction never establishes a fact, an undetermined
requirement never passes, and a contradiction is a recorded finding that is
never passed downstream.

Each value travels with information about it, as a pair (v, i). A contract is
S = (S_v, S_i) for each side of an invocation, read from the registration:
`input` and `output` constrain the values (v ∈ γ(S_v), judged strictly on v's
exact representation, ⊤ for a native value: CUE defaults never complete a
Python value, which the function receives as it stands); `input_information` and
`output_information` require information (i ⊨ S_i, judged on established
facts). A registered non-callable is what its lookup outputs, so `output` and
`output_information` are its contract. Roles are always declared, never
inferred from compatibility.

Declared effects are a contract for policy, not a sandbox: Motif sees the
invocations it performs and the callables passed to them, never what a
function does with objects it already holds (a connection, a client, a global).

Resolution is not invocation. A reference becomes what it denotes before
anything runs, and nothing it yields is exempt from authorization: a spliced
registered computation is authorized node by node with its own effects
(whatever its registration as a value declares), and a callable obtained by a
lookup carries its registered effects, or unknown ones, into the invocation
that receives it. A reference names its target literally.

Hooks are trusted application code: `resolve`, `authorize`, `describe`,
`observe`, `record` and a registration's `describe` and `transform`. Motif
does not sandbox them; it guarantees that a failing hook corrupts nothing. A
hook that raises, or returns something that is not information, fails the run
with `HookFailed` naming the hook, before anything further executes; it never
establishes a fact. A policy that raises refuses. A `record` that raises never
masks the run's own outcome: after a failure the original error propagates
with the hook's failure noted; after a success `HookFailed` says the run
completed and its record did not. Hooks receive read-only arguments.
"""

from __future__ import annotations

import graphlib
import inspect
import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Any

from .information import EvaluatorUnavailable, Information, Result, represent
from .computation import Computation, bind, dependencies, rewrite
from .registry import Entry, Registry, effective

# References: a deferred lookup, resolved by a configured rule (library helpers)


def ref(environment: Any, name: str, *, optional: bool = False) -> Computation:
    """A reference: the deferred lookup of `name` in a registry or a mapping. An optional
    reference denotes None when the name is absent; a required one is an error then."""
    if optional:
        return bind(optionally, environment=environment, name=name)
    parameter = next(iter(inspect.signature(environment.get).parameters))
    return bind(environment.get, **{parameter: name})


def optionally(environment: Any, name: str) -> Any:
    """What an optional reference defers: the value of `name`, or None when it is absent."""
    return environment.get(name) if name in environment else None


def lookup(*environments: Any) -> Callable[[Computation], Any]:
    """A resolution rule: a lookup in one of these environments becomes what it denotes, a
    registered computation (spliced: its effects stay visible), a registration (a value with
    its information), a mapping's plain value, or None for an absent optional reference.
    Other lookups stay ordinary computations."""
    def resolve(node: Computation) -> Any:
        for environment in environments:
            optional = node.function is optionally and node.arguments.get("environment") is environment
            if not optional and node.function != environment.get:
                continue
            name = node.arguments["name"] if optional else next(iter(node.arguments.values()))
            if not isinstance(name, str):
                raise TypeError(f"A reference names its target literally, not with {name!r}.")
            if name not in environment:
                if optional:
                    return None
                raise LookupError(f"Unresolved reference {name!r}.")
            found = environment.entry(name) if isinstance(environment, Registry) else environment[name]
            return found.value if isinstance(getattr(found, "value", None), Computation) else found
        return node
    return resolve


# Information transformation (T_f): projection, as ordinary functions over Information


def preserve(info: Information, *fields: str) -> Information:
    """Keep only the named fields: a conservative whitelist."""
    return Information.cue("{for k, v in i if list.Contains(p, k) {(k): v}}", i=info, p=list(fields))


def forget(info: Information, *fields: str) -> Information:
    """Remove the named fields, claiming that everything else survives."""
    return Information.cue("{for k, v in i if !list.Contains(p, k) {(k): v}}", i=info, p=list(fields))


_DECLARED = """{
if f.preserves != _|_ {for k, v in a[*f.subject | s] if list.Contains(f.preserves, k) {(k): v}}
if f.forgets != _|_ {for k, v in a[*f.subject | s] if !list.Contains(f.forgets, k) {(k): v}}
}"""
_AMBIGUOUS = "subject= is required to preserve or forget with several inputs"


def transformed(entry: Entry | None, inputs: Mapping[str, Information], arguments: Mapping) -> Information | None:
    """T_f(i_1..i_n), lazily in CUE. `preserves` and `forgets` act on one subject: the declared
    `subject`, or the only input of a unary function (otherwise CUE reports the field
    `_AMBIGUOUS` undefined). `transform(i, a)` receives information about every input, keyed
    by parameter. Motif never assumes survival."""
    if entry is None or not inputs:
        return None
    info, every = effective(entry), Information(inputs)
    sole = next(iter(inputs)) if len(inputs) == 1 else _AMBIGUOUS
    parts = [Information.cue(_DECLARED, a=Information.cue("close(x)", x=every), f=info, s=sole)]
    if "transform" in entry.associations:
        parts.append(_hook(f"{entry.qualified} transform", entry.associations["transform"], every,
                           MappingProxyType(dict(arguments))))
    return Information(*parts)


def contract(info: Information, side: str) -> Information:
    """S = (S_v, S_i) for `side`, "input" or "output": what the values must be, and what must be
    known about them; each part is ⊤ where nothing is declared."""
    def part(key: str) -> Information:
        return (info & {key: Information()})[key]
    return Information(value=part(side), information=part(f"{side}_information"))


# What a policy sees, what is known, what is recorded


@dataclass(frozen=True)
class Request:
    """What an authorization policy sees, immediately before one invocation."""

    target: str
    effects: frozenset | None    # declared, joined with callable arguments'; None: unknown
    arguments: Mapping           # the complete, actual arguments


@dataclass
class Knowledge:
    """Information about one node, kept apart by kind."""

    required: Information | None = None    # S = (S_v, S_i) the node requires of its arguments
    predicted: Information | None = None   # before execution: never establishes a fact
    acquired: Information | None = None    # established by execution, never contradictory


@dataclass
class Record:
    """What happened, including refusals, failures and partial execution."""

    target: str
    effects: frozenset | None = None   # the plan's
    arguments: tuple = ()
    outcome: str = "started"           # completed | refused | invalid | failed
    error: str = ""
    steps: list = field(default_factory=list)      # (name, Information about that invocation)
    findings: list = field(default_factory=list)   # contradictions


class Refused(PermissionError):
    pass


class Invalid(ValueError):
    pass


class HookFailed(RuntimeError):
    """A trusted hook raised or returned something that is not information."""


# The runtime


class Runtime:
    """Realizes computations: configured by ordinary functions, never bypassed by them.

    Authorization is policy-agnostic. With `authorize`, the policy decides every invocation
    `run` performs, pure and unregistered ones included. Without it, a fixed default rule
    applies: unregistered (plain Python) and declared-pure invocations run, and any other
    registered invocation is refused. Python called outside `run` needs nothing at all.

    `history` is the knowledge of the last completed or failed run, by the caller's nodes,
    published read-only when it ends; everything a run computes lives in that run alone."""

    def __init__(self, registry: Registry, *, resolve: Callable[[Computation], Any] | None = None,
                 authorize: Callable[[Request], Any] | None = None,
                 describe: Callable[[str, Any, Mapping], Any] | None = None,
                 observe: Callable[[Any], Any] | None = None,
                 record: Callable[[Record], None] | None = None) -> None:
        self.registry, self.rule = registry, lookup(registry) if resolve is None else resolve
        self.authorize, self.describe, self.record = authorize, describe, record
        self.observe = observe
        self.history: Mapping[Computation, Knowledge] = MappingProxyType({})

    # Planning: resolution, effects, prediction (no execution, no CUE)

    def resolve(self, c: Any, origin: dict | None = None) -> Any:
        """Replace every reference by what it denotes; `origin` maps resolved nodes back."""
        origin = {} if origin is None else origin

        def step(original, current):
            found = _hook("resolve", self.rule, current, wrap=False) if isinstance(current, Computation) else current
            if found is not current and isinstance(found, Computation):
                found = self.resolve(found, origin)
            origin.setdefault(id(found), original)
            return found

        return rewrite(c, step)

    def effects(self, c: Any) -> frozenset | None:
        """The plan's effects: a union over distinct nodes; unknown wins; a Computation hidden
        in a container makes them unknown. Callables computed during the run are seen only by
        the authorization of the invocation that receives them."""
        total: set = set()
        plan = self.resolve(c)
        for node in dependencies(plan) if isinstance(plan, Computation) else ():
            literals = {k: _value(v) for k, v in node.arguments.items() if not isinstance(v, Computation)}
            declared = self._effects(node, literals)
            if declared is None or any(_hides(v) for v in node.arguments.values()):
                return None
            total |= declared
        return frozenset(total)

    def predict(self, c: Any) -> dict[Computation, Information]:
        """T_f folded over the graph before execution: information, never evidence."""
        origin: dict = {}
        plan = self.resolve(c if isinstance(c, Computation) else bind(c), origin)
        return {origin.get(id(n), n): i or Information() for n, i in self._predictions(plan).items()}

    def _predictions(self, plan: Computation) -> dict[Computation, Information | None]:
        known: dict[Computation, Information | None] = {}
        for node in _order(plan):
            entry = self.registry.entry_for(node.function)
            known[node] = _all([node.information, transformed(entry, self._inputs(node, known), _sources(node))])
        return known

    # The lifecycle

    def run(self, c: Any) -> tuple[Any, Information]:
        c = c if isinstance(c, Computation) else bind(c)
        record = Record(self._name(c), arguments=tuple(c.arguments))
        origin: dict = {}
        known: dict[Computation, Knowledge] = {}
        node, failure = None, None
        try:
            plan = self.resolve(c, origin)
            record.effects = self.effects(plan)
            self._check(plan)                                   # what is known before anything runs
            if not isinstance(plan, Computation):               # a reference to a registered value
                record.outcome = "completed"
                return _value(plan), self._facts(plan, known) or Information()
            predicted = self._predictions(plan)
            values: dict[int, Any] = {}
            for node in _order(plan):
                arguments = self._realize(node, values)
                inputs = self._inputs(node, known)
                self._validate(node, arguments, inputs)
                self._authorize(node, arguments)
                started = time.perf_counter()
                raw = _call(node.function, arguments)
                value, returned = (raw.value, raw.information) if isinstance(raw, Result) else (raw, None)
                known[node] = self._acquire(node, value, returned, arguments, inputs, predicted[node], record)
                self._validate_output(node, value, known[node])
                record.steps.append((self._name(node), Information(
                    status="completed", seconds=round(time.perf_counter() - started, 6))))
                values[id(node)] = value
            record.outcome = "completed"
            return values[id(plan)], known[plan].acquired or Information()
        except Exception as error:
            failure = error
            record.outcome = "refused" if isinstance(error, Refused) else "invalid" if isinstance(error, Invalid) \
                else "failed"
            record.error = str(error) if record.outcome != "failed" else f"{type(error).__name__}: {error}"
            if node is not None:
                record.steps.append((self._name(node), Information(status=record.outcome)))
            raise
        finally:
            self.history = MappingProxyType({origin.get(id(n), n): k for n, k in known.items()})
            if self.record is not None:
                self._record(record, failure)

    def _record(self, record: Record, failure: Exception | None) -> None:
        """The record hook, which never masks the run's own outcome."""
        try:
            self.record(record)
        except Exception as error:
            message = f"the record hook raised {type(error).__name__}: {error} (the run {record.outcome})"
            if failure is not None:
                failure.add_note(message)               # the original error still propagates
                return
            raise HookFailed(message) from error

    def _check(self, plan: Any) -> None:
        """Before anything runs: each registered value's information is consistent and, for a
        non-callable, the pair satisfies its `output` contract; each node's literal arguments
        are compatible with its input contract (a partial check)."""
        nodes = list(dependencies(plan)) if isinstance(plan, Computation) else []
        for e in [plan] + [a for n in nodes for a in n.arguments.values()]:
            if isinstance(e, Entry):
                facts = self._facts(e, {})
                problems = facts.conflicts()
                if problems:
                    raise Invalid(f"{e.qualified}: its information is contradictory: " + "; ".join(problems))
                if not callable(e.value):
                    _judge(contract(effective(e), "output"), _represent(e.value), facts, e.qualified)
        for node in nodes:
            entry = self.registry.entry_for(node.function)
            literals = {k: v for k, v in node.arguments.items() if not isinstance(v, Computation)}
            if entry is not None and literals:
                evidence = Information(value={k: _represent(_value(v)) for k, v in literals.items()},
                                       information={k: self._facts(v, {}) or Information() for k, v in literals.items()})
                problems = (contract(effective(entry), "input") & evidence).conflicts()
                if problems:
                    raise Invalid(f"{entry.qualified}: " + "; ".join(problems))

    def _realize(self, node: Computation, values: Mapping) -> dict:
        """The complete, actual arguments: realized dependencies, registered values, defaults."""
        return {k: values[id(v)] if isinstance(v, Computation) else _value(v) for k, v in _sources(node).items()}

    def _inputs(self, node: Computation, known: Mapping) -> dict[str, Information]:
        """Information about each argument (defaults included), established or predicted."""
        return {k: self._facts(v, known) or Information() for k, v in _sources(node).items()}

    def _validate(self, node: Computation, arguments: Mapping, inputs: Mapping) -> None:
        """All the arguments together against S = (S_v, S_i), relations included."""
        entry = self.registry.entry_for(node.function)
        if entry is not None:
            values = Information.cue("close(v)", v={k: _represent(v) for k, v in arguments.items()})
            _judge(contract(effective(entry), "input"), values, inputs, entry.qualified)

    def _authorize(self, node: Computation, arguments: Mapping) -> None:
        name, registered = self._name(node), self.registry.entry_for(node.function) is not None
        effects = self._effects(node, arguments)
        if self.authorize is None:                           # the default rule
            if not registered or effects == frozenset():
                return
            raise Refused(f"{name} refused: {'unknown effects' if effects is None else sorted(effects)} "
                          "and no policy")
        try:
            decision = self.authorize(Request(name, effects, MappingProxyType(dict(arguments))))
        except Exception as error:                           # a policy that fails refuses
            raise Refused(f"{name} refused: the policy raised {type(error).__name__}: {error}") from error
        if not (decision is True or getattr(decision, "permitted", None) is True):
            raise Refused(f"{name} refused: {getattr(decision, 'reason', decision)}")

    def _acquire(self, node, value, returned, arguments, inputs, predicted, record) -> Knowledge:
        """i_y = T_f(i_1..i_n) ∧ j_f, from established inputs only; contradictions become findings."""
        entry = self.registry.entry_for(node.function)
        name = self._name(node)
        frozen = MappingProxyType(dict(arguments))
        produced = _all([None if returned is None else Information(returned),
                         None if entry is None or "describe" not in entry.associations
                         else _hook(f"{name} describe", entry.associations["describe"], value, frozen),
                         None if self.describe is None else _hook("describe", self.describe, name, value, frozen),
                         self._observe(value)])
        derived = transformed(entry, inputs, arguments)
        acquired = _settle(name, produced, derived, predicted, record.findings)
        return Knowledge(None if entry is None else contract(effective(entry), "input"), predicted, acquired)

    def _validate_output(self, node: Computation, value: Any, knowledge: Knowledge) -> None:
        entry = self.registry.entry_for(node.function)
        if entry is not None:
            _judge(contract(effective(entry), "output"), _represent(value), knowledge.acquired or Information(),
                   f"{entry.qualified} output")

    # What is known about an argument, its effects, its name

    def _facts(self, source: Any, known: Mapping) -> Information | None:
        """Information about a value, never the value itself: acquired (or predicted, when
        planning) for a node, registered and observed for a registration, observed otherwise."""
        if isinstance(source, Computation):
            found = known.get(source)
            return found.acquired if isinstance(found, Knowledge) else found
        if isinstance(source, Entry):
            return _all([effective(source), self._observe(source.value)])
        return self._observe(source)

    def _observe(self, value: Any) -> Information | None:
        return None if self.observe is None else _hook("observe", self.observe, value)

    def _effects(self, node: Computation, values: Mapping) -> frozenset | None:
        """The invocation's effects: its declared effects, joined with those of the callables
        among its argument values. A registered callable always brings its declared effects
        (a registration cannot launder another's); any other callable makes them unknown,
        unless the registration declares that its own effects account for that parameter
        (`accounts_for=[...]`)."""
        effects = self._declared(node.function, "effects")
        loose = [k for k, v in values.items() if _holds_callable(v)]
        if effects is None or not loose:
            return effects
        accounted = self._declared(node.function, "accounts_for") or frozenset()
        for k in loose:
            registered = callable(values[k]) and self.registry.entry_for(values[k]) is not None
            if k in accounted and not registered:
                continue
            inner = self._declared(values[k], "effects") if registered else None
            if inner is None:
                return None
            effects |= inner
        return effects

    def _declared(self, function: Any, key: str) -> frozenset | None:
        """A registration's declared set `key`; None when unregistered, undeclared or contradictory."""
        entry = self.registry.entry_for(function)
        try:
            return None if entry is None else frozenset(effective(entry)[key].export())
        except ValueError:
            return None

    def _name(self, node: Computation) -> str:
        entry = self.registry.entry_for(node.function)
        return entry.qualified if entry else getattr(node.function, "__name__", repr(node.function))


# Small private helpers


def _judge(required: Information, value: Information, facts: Information | Mapping, what: str) -> None:
    """(v, i) satisfies S = (S_v, S_i) only when the evidence entails it: v's representation
    and the established facts. Otherwise S is violated (CUE says where, under `value.` or
    `information.`) or not established, and both refuse. Contradictory evidence (observed
    facts that disagree, a ⊥ from combining what is known) refuses explicitly: it would
    entail any requirement. The parts are asked apart: neither's undecided subsumption can
    mask the other's."""
    evidence = Information(value=value, information=facts)
    contradictions = evidence.conflicts()                 # ⊥ entails everything: never evidence
    if contradictions:
        raise Invalid(f"{what}: the evidence is contradictory, so it establishes nothing: "
                      + "; ".join(contradictions))
    if all(evidence[part].entails(required[part]) is True for part in ("value", "information")):
        return
    problems = (required & evidence).conflicts()
    raise Invalid(f"{what}: " + ("; ".join(problems) if problems else "not established by what is known"))


def _settle(name: str, produced, derived, predicted, findings: list) -> Information | None:
    """The acquired information: what execution produced, then the declared T_f of the
    inputs, each kept only if consistent; a prediction is compared, never merged."""
    if not any(p is not None for p in (produced, derived, predicted)):
        return None
    if _all([produced, derived, predicted]).consistent():
        return _all([produced, derived])
    acquired = Information()
    for part, finding in ((produced, "execution produced contradictory information"),
                          (derived, "its declared transformation contradicts what execution established")):
        if part is not None and (acquired & part).consistent():
            acquired = acquired & part
        elif part is not None:
            why = part.conflicts()                       # the part alone: CUE's own reason, if any
            findings.append(f"{name}: {finding}" + (f" ({'; '.join(why)})" if why else ""))
    if predicted is not None and not (acquired & predicted).consistent():
        findings.append(f"{name}: the realized information contradicts the prediction")
    return acquired


def _value(v: Any) -> Any:
    return v.value if isinstance(v, Entry) else v


def _represent(value: Any) -> Information:
    """Evidence about a value itself: its exact representation, or ⊤ for a native value."""
    return represent(value) or Information()


def _sources(node: Computation) -> dict:
    """The node's arguments, with the function's defaults for those it leaves unbound."""
    try:
        defaults = {n: p.default for n, p in inspect.signature(node.function).parameters.items()
                    if p.default is not p.empty}
    except ValueError:
        defaults = {}
    return {**defaults, **node.arguments}


def _all(parts) -> Information | None:
    parts = [p for p in parts if p is not None]
    return Information(*parts) if parts else None


def _hook(name: str, function: Callable, *arguments: Any, wrap: bool = True) -> Any:
    """Call a trusted hook; its failure, or an answer that is not information, is HookFailed."""
    try:
        answer = function(*arguments)
        return answer if not wrap or answer is None else Information(answer)
    except (Refused, Invalid, HookFailed, LookupError, EvaluatorUnavailable):   # answers, not failures
        raise
    except Exception as error:
        raise HookFailed(f"the {name} hook raised {type(error).__name__}: {error}") from error


def _hides(value: Any) -> bool:
    if isinstance(value, Mapping):
        value = list(value.values())
    return isinstance(value, list | tuple | set | frozenset) and any(
        isinstance(v, Computation) or _hides(v) for v in value)


def _holds_callable(value: Any) -> bool:
    if callable(value):
        return True
    if isinstance(value, Mapping):
        value = list(value.values())
    return isinstance(value, list | tuple | set | frozenset) and any(_holds_callable(v) for v in value)


def _order(c: Computation) -> list[Computation]:
    return list(graphlib.TopologicalSorter(dependencies(c)).static_order())


def _call(function: Callable, arguments: Mapping) -> Any:
    try:
        params = inspect.signature(function).parameters
    except ValueError:
        return function(**arguments)
    positional = [arguments[n] for n, p in params.items() if p.kind is p.POSITIONAL_ONLY and n in arguments]
    keywords = {n: v for n, v in arguments.items() if n not in params or params[n].kind is not params[n].POSITIONAL_ONLY}
    return function(*positional, **keywords)
