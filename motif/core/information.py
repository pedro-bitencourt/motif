"""Information: an immutable, lazy value backed by native CUE.

An Information is a CUE expression (text) and the named definitions it depends
on: dataclass definitions and `.load()` snapshots. Building and combining
Information only builds text; a question renders one program and asks CUE's
own Go API once, in one long-lived process (`evaluator/`, resolved by
`EVALUATOR`). There is no Python
model of CUE values, CUE never executes Python, and Python that asks no
question needs neither the evaluator nor Go.

`lift` is the one bridge from Python into CUE: a specification (a type, an
annotation, a constraint, a dict or a constant) becomes the information it
states; with `exact`, a concrete value becomes its exact representation.
Native objects have no CUE form and raise `Unrepresentable`; malformed
specifications raise an ordinary TypeError.

Two membership questions exist and are named apart. Strict membership
uses the available representation of v as it stands, without defaults.
Completion, `S.accepts(v)`, is CUE's `cue vet`: defaults may complete v.

`entails` is a lattice question, and ⊥ entails everything: a caller that
treats entailment as evidence checks consistency first (the runtime does).

The evaluator is trusted to answer, never to be present: a missing, crashed,
hung (`TIMEOUT`) or malformed evaluator raises `EvaluatorUnavailable`; a
program CUE cannot build raises ValueError. Neither is ever an answer.
"""

from __future__ import annotations

import dataclasses
import hashlib
import json
import math
import os
import select
import subprocess
import tempfile
import threading
import time
import types
import typing
from collections.abc import Mapping, Sequence
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from typing import Any, Literal

import annotated_types as at

CALLS = [0]  # how many questions CUE has answered: laziness is tested, not claimed


class _Undetermined:
    """The third answer: a question CUE could not decide. It has no truth value."""

    def __bool__(self):
        raise TypeError("UNDETERMINED has no truth value: CUE could not decide this question.")

    def __repr__(self):
        return "UNDETERMINED"


UNDETERMINED = _Undetermined()


class Unrepresentable(TypeError):
    """A native Python object, which no CUE value describes; `value` is that object."""

    def __init__(self, value: Any, reason: str = "has no CUE form; describe it with Information instead") -> None:
        super().__init__(f"{value!r} {reason}.")
        self.value = value


class Information:
    """Knowledge about a value: schema, instance, constraint and partial document alike."""

    __slots__ = ("expr", "defs")

    def __init__(self, *values: Any, **fields: Any) -> None:
        parts = [lift(v) for v in values] + ([lift(fields)] if fields else [])
        made = _join(parts, "&") if parts else _make("_")
        object.__setattr__(self, "expr", made.expr)
        object.__setattr__(self, "defs", made.defs)

    def __setattr__(self, *_):
        raise AttributeError("Information is immutable.")

    # Construction from native CUE

    @classmethod
    def cue(cls, text: str, **bindings: Any) -> Information:
        """One CUE expression: a scalar, a constraint, a struct in braces, anything; `bindings`
        name the Information (or Python specifications) it refers to."""
        text = text.strip()
        if not bindings:
            return _make(text)
        shared = {k: _shared(lift(v)) for k, v in bindings.items()}
        names = "".join(f"{k}: {v.expr}\n" for k, v in shared.items())  # fields, not lets: Subsume
        return _make(f'{{\n{names}"$": {text}\n}}["$"]', _defs(shared.values()))  # follows them

    @classmethod
    def load(cls, path: str | Path) -> Information:
        """A .cue file or a package directory, with its module and imports, as a struct of its
        fields. The files are read now: the information never changes when they do."""
        path = Path(path).resolve()
        if not path.exists():
            raise FileNotFoundError(f"No CUE file or package at {path}.")
        folder = path if path.is_dir() else path.parent
        module = next((d for d in (folder, *folder.parents) if (d / "cue.mod" / "module.cue").is_file()), None)
        root = module or folder
        found = root.rglob("*.cue") if module else [path] if path.is_file() else folder.glob("*.cue")
        files = tuple(sorted((str(f.relative_to(root)), f.read_text()) for f in found))
        snapshot = _Snapshot(str(folder.relative_to(root)), "." if path.is_dir() else path.name, files)
        name = "L_" + hashlib.sha256(repr(snapshot).encode()).hexdigest()[:16]
        return _make(name, ((name, snapshot),))

    @classmethod
    def any_of(cls, *alternatives: Any) -> Information:
        """Structured alternatives: `Information.any_of({...}, {...})` (dict | dict is Python's merge)."""
        return _join([lift(a) for a in alternatives], "|")

    # The algebra

    def __and__(self, other: Any) -> Information:
        return _join([self, lift(other)], "&")

    def __rand__(self, other: Any) -> Information:
        return _join([lift(other), self], "&")

    def __or__(self, other: Any) -> Information:
        return _join([self, lift(other)], "|")

    def __ror__(self, other: Any) -> Information:
        return _join([lift(other), self], "|")

    def __getitem__(self, path: str | int | tuple) -> Information:
        """Nested access, still Information: `a["population"]`, `a["variables.cost"]`, `a["#Plan"]`."""
        parts = path if isinstance(path, tuple) else (path,) if isinstance(path, int) else tuple(path.split("."))
        expr = f"({self.expr})"
        for p in parts:
            expr += f"[{p}]" if isinstance(p, int) else f".{p}" if p.startswith("#") else f"[{json.dumps(p)}]"
        return _make(expr, self.defs)

    # Questions: each is one request to CUE

    def consistent(self) -> bool:
        """CUE finds no conflict (lattice consistency, not proven satisfiability)."""
        return not self.conflicts()

    def conflicts(self) -> list[str]:
        """CUE's messages, `path: message`, for what makes this inconsistent; empty if nothing does."""
        return _ask("validate", out=self)

    def concrete(self) -> bool:
        """Has a concrete value, defaults applied."""
        return not _ask("concrete", out=self)

    def export(self) -> Any:
        """The concrete value, defaults applied, as JSON; raises if it has none."""
        return _ask("export", out=self)

    def determined(self) -> bool | _Undetermined:
        """Exactly one value, without relying on defaults and closed at every level: an
        observed fact is determined; a satisfied default or an open struct is not."""
        return _ask("determined", out=self)

    def check(self, value: Any) -> list[str]:
        """CUE's messages, `path: message`, for `value` unified with this information; empty
        means accepted. This is completion (`cue vet`): defaults may fill what the value omits."""
        return _ask("concrete", out=self & lift(value))

    def accepts(self, value: Any) -> bool:
        """Completion, named as such: True when `value`, completed by this information's
        defaults, is concrete and consistent. It is not membership. Motif validates by strict
        membership: a value must satisfy its contract
        as it stands, because Python never receives CUE's completion (a function handed `{}`
        does not get the defaults). The two differ exactly where a default fills a gap."""
        return not self.check(value)

    def entails(self, other: Any) -> bool | _Undetermined:
        """self ≤ other, by CUE's subsumption, defaults not taken. True is sound; False may
        under-report for combined builtin validators (CUE's documented incompleteness).
        The native evaluator decides every such question; UNDETERMINED is the contract's
        third answer, never a Boolean in disguise."""
        return _ask("entails", a=self, b=lift(other))

    # Inspection

    def source(self) -> str:
        """The CUE program this information denotes, as `$out`."""
        return _render({"out": self})[0]

    def schema(self) -> dict:
        """JSON Schema for editors only: a relaxation, never the contract."""
        return _ask("schema", out=self)

    def __repr__(self) -> str:
        text = " ".join(self.expr.split())
        return f"Information({text[:120]}{'…' if len(text) > 120 else ''})"


def assess_requirement(
    evidence: Information, requirement: Any,
) -> tuple[Literal["admissible", "unresolved", "conflicting"], tuple[str, ...]]:
    """Ask whether evidence establishes a requirement without using defaults.

    Conflicts carry CUE diagnostics. Compatible evidence that fails to
    establish the requirement stays unresolved. The application owns
    authorization.
    """
    required = lift(requirement)
    problems = tuple((evidence & required).conflicts())
    if problems:
        return "conflicting", problems
    if evidence.entails(required) is True:
        return "admissible", ()
    return "unresolved", ()


@dataclasses.dataclass(frozen=True)
class Result:
    """The one enriched return: a value and the information its execution produced (j_f)."""

    value: Any
    information: Any


@dataclasses.dataclass(frozen=True)
class _Snapshot:
    """CUE files read at load time: the package's directory and argument, relative to its root."""

    directory: str
    argument: str
    files: tuple[tuple[str, str], ...]


# Building expressions


def _make(expr: str, defs: tuple = ()) -> Information:
    new = object.__new__(Information)
    object.__setattr__(new, "expr", expr)
    object.__setattr__(new, "defs", tuple(defs))
    return new


def _defs(parts) -> tuple:
    """The union of the parts' definitions; one name never denotes two definitions."""
    merged: dict[str, Any] = {}
    for p in parts:
        for name, d in p.defs:
            if merged.setdefault(name, d) != d:
                raise ValueError(f"Two different definitions are named {name}.")
    return tuple(sorted(merged.items()))


def _shared(x: Information) -> Information:
    """`x` named once per program, by a digest of its expression and everything it depends on."""
    name = "$v" + hashlib.sha256(repr((x.expr, x.defs)).encode()).hexdigest()[:16]
    return _make(name, _defs([x, _make(name, ((name, f"{name}: {x.expr}"),))]))


def _join(parts: list[Information], op: str) -> Information:
    if len(parts) == 1:
        return parts[0]
    return _make(f" {op} ".join(f"({p.expr})" for p in parts), _defs(parts))


# The bridge from Python: one function


_SCALARS = {str: "string", int: "int", float: "number", bool: "bool", type(None): "null",
            object: "_", Any: "_", list: "[..._]", tuple: "[..._]", dict: "{...}"}
_BOUNDS = {at.Ge: ">=", at.Gt: ">", at.Le: "<=", at.Lt: "<"}


def lift(v: Any, *, exact: bool = False, base: Any = None, stack: tuple = (),
         partial: bool = False) -> Information:
    """Python → Information. A specification (value, type, annotation, constraint, dict of
    them) states information; `exact` asks for a concrete value's exact representation
    (structs closed, keys literal) and refuses anything else. A native object raises
    `Unrepresentable`; a malformed specification raises TypeError."""
    if isinstance(v, Information) and not exact:
        return v
    if isinstance(v, float) and not math.isfinite(v):
        if partial:
            return _make("number")
        if exact:
            raise Unrepresentable(v, "is not finite")
        raise TypeError("Information can state only finite numeric literals.")
    if v is None or isinstance(v, bool | int | float | str):
        return _make(json.dumps(v))

    def member(value: Any) -> Information:
        if partial:
            return represent(value, partial=True) or Information()
        return lift(value, exact=exact, stack=stack)

    if isinstance(v, Mapping):
        if not all(isinstance(k, str) for k in v):
            raise Unrepresentable(v, "has keys that are not strings") if exact else \
                TypeError("Information keys are strings.")
        parts = {k: member(x) for k, x in v.items()}
        labels = [json.dumps(k[:-1]) + k[-1] if not exact and k[-1:] in ("?", "!") and len(k) > 1
                  else json.dumps(k) for k in parts]
        body = "{" + ", ".join(f"{label}: {x.expr}" for label, x in zip(labels, parts.values())) + "}"
        return _make(f"close({body})" if exact else body, _defs(parts.values()))
    if isinstance(v, set | frozenset):
        return lift(sorted(v), exact=exact, stack=stack, partial=partial)
    if isinstance(v, list | tuple):
        xs = [member(x) for x in v]
        return _make("[" + ", ".join(x.expr for x in xs) + "]", _defs(xs))
    if type(v) in _BOUNDS and not exact:
        bound = next(getattr(v, a) for a in ("ge", "gt", "le", "lt") if hasattr(v, a))
        return _make(f"{_BOUNDS[type(v)]}{json.dumps(bound)}")
    if isinstance(v, at.MinLen | at.MaxLen) and not exact:
        n, side = (v.min_length, "Min") if isinstance(v, at.MinLen) else (v.max_length, "Max")
        if base is str:
            return _make(f"strings.{side}Runes({n})")
        if base in (list, tuple) or typing.get_origin(base) in (list, tuple, Sequence):
            return _make(f"list.{side}Items({n})")
        raise TypeError(f"{v!r} needs a str or list base (use Annotated[str, {v!r}]).")
    if isinstance(v, at.BaseMetadata):
        raise Unrepresentable(v, "is a constraint, not a value") if exact else \
            TypeError(f"{v!r} is a constraint with no CUE form; state it with Information.cue.")
    if dataclasses.is_dataclass(v) and not isinstance(v, type):
        fields = {f.name: getattr(v, f.name) for f in dataclasses.fields(v)}
        if exact:
            return lift(fields, exact=True, partial=partial)
        return _dataclass(type(v), stack) & lift(fields, stack=stack)
    if exact:
        raise Unrepresentable(v, "is not a concrete JSON-like value")
    if isinstance(v, type) and dataclasses.is_dataclass(v):
        return _dataclass(v, stack)
    if v in _SCALARS:
        return _make(_SCALARS[v])
    origin, args = typing.get_origin(v), typing.get_args(v)
    if origin is typing.Annotated:
        constraints = [lift(m, base=args[0], stack=stack) for m in args[1:] if not isinstance(m, str)]
        return _join([lift(args[0], stack=stack), *constraints], "&")
    if origin in (typing.Union, types.UnionType):
        return _join([lift(a, stack=stack) for a in args], "|")
    if origin is typing.Literal:
        return _join([lift(a, exact=True) for a in args], "|")
    if origin in (list, Sequence) or (origin is tuple and len(args) == 2 and args[1] is Ellipsis):
        item = lift(args[0], stack=stack)
        return _make(f"[...{item.expr}]", item.defs)
    if origin is tuple:
        return lift(list(args), stack=stack)
    if origin in (dict, Mapping):
        item = lift(args[1], stack=stack)
        return _make(f"{{[string]: {item.expr}}}", item.defs)
    if origin is typing.NotRequired or origin is typing.Required:
        return lift(args[0], stack=stack)
    if isinstance(v, typing.ForwardRef):
        raise TypeError(f"Unresolved forward reference {v!r}.")
    if callable(v):
        raise Unrepresentable(v, "is executable: CUE never executes Python; register it instead")
    raise Unrepresentable(v)


def represent(value: Any, *, partial: bool = False) -> Information | None:
    """Describe a Python value, or return None when it has no CUE representation.

    Partial representation preserves container shape with unknown native
    members and describes non-finite floats by type alone.
    """
    try:
        return lift(value, exact=True, partial=partial)
    except Unrepresentable:
        return None


def _dataclass(cls: type, stack: tuple) -> Information:
    """A dataclass as a closed CUE definition; recursion refers to the definition by name,
    a digest of the class's identity and fields. A default_factory is never called:
    deriving information executes nothing, so such a field is optional."""
    hints = typing.get_type_hints(cls, include_extras=True)
    fields = dataclasses.fields(cls)
    identity = (cls.__module__, cls.__qualname__, [(f.name, repr(hints[f.name]), repr(f.default)) for f in fields])
    name = f"#{cls.__name__}_{hashlib.sha256(repr(identity).encode()).hexdigest()[:12]}"
    if cls in stack:
        return _make(name)
    lines, xs = [], []
    for f in fields:
        x = lift(hints[f.name], stack=stack + (cls,))
        xs.append(x)
        label, expr = json.dumps(f.name), x.expr
        if f.default_factory is not dataclasses.MISSING:
            label += "?"
        elif f.default is not dataclasses.MISSING and (default := represent(f.default)) is not None:
            expr = f"*{default.expr} | ({x.expr})"
        lines.append(f"{label}: {expr}")
    text = f"{name}: close({{\n" + "\n".join(lines) + "\n})"
    return _make(name, _defs(xs + [_make(name, ((name, text),))]))


# Asking CUE


def _ask(op: str, **fields: Information) -> Any:
    CALLS[0] += 1
    return evaluator(op, *_render(fields))


def _render(fields: Mapping[str, Information]) -> tuple[str, dict]:
    defs = dict(_defs(fields.values()))
    text = "\n".join(d for d in defs.values() if isinstance(d, str))
    body = "\n".join(f"${k}: {v.expr}" for k, v in fields.items())  # `$` keeps clear of bound names
    loads = {n: {"directory": s.directory, "argument": s.argument, "files": dict(s.files)}
             for n, s in defs.items() if isinstance(s, _Snapshot)}
    return f"{text}\n{body}\n", loads


def _evaluator_path() -> Path:
    """MOTIF_CUE_EVALUATOR, else the cache keyed by Motif's version, so an upgrade never
    talks to an old protocol. `python -m motif evaluator check` fills the cache."""
    if "MOTIF_CUE_EVALUATOR" in os.environ:
        return Path(os.environ["MOTIF_CUE_EVALUATOR"])
    try:
        release = version("motif")
    except PackageNotFoundError:   # a source tree that was never installed
        release = "0+unknown"
    return Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "motif" / release / "motif-cue"


EVALUATOR = _evaluator_path()
TIMEOUT = float(os.environ.get("MOTIF_CUE_TIMEOUT", "30"))   # seconds for one answer
_process: list[subprocess.Popen] = []
_lock = threading.Lock()
_ANSWERS = {"validate": list, "concrete": list, "determined": bool, "entails": bool,
            "export": object, "schema": dict}


class EvaluatorUnavailable(RuntimeError):
    """The evaluator is missing, crashed, did not answer in time, or answered malformed
    output. No question is ever answered by its failure; the next question starts afresh."""


def evaluator(op: str, program: str, loads: dict) -> Any:
    """CUE's Go API in one long-lived process, one JSON line each way. Exchanges are
    serialized. Any failure of the exchange (an interruption included) kills the process,
    so an answer is never read for another question, and the next question starts a fresh
    one. A program CUE cannot build raises ValueError; an evaluator failure raises
    EvaluatorUnavailable; neither is ever an answer."""
    with _lock:
        try:
            if not _process or _process[0].poll() is not None:
                _start()
            process = _process[0]
            process.stdin.write((json.dumps({"op": op, "program": program, "loads": loads}) + "\n").encode())
            process.stdin.flush()
            reply = _reply(process, op)
        except BaseException as error:
            stopped = _stop()
            if isinstance(error, BrokenPipeError | ConnectionError):
                raise EvaluatorUnavailable(f"The Motif CUE evaluator exited{stopped}.") from None
            raise
    if "error" in reply:
        raise ValueError(reply["error"])
    return reply["answer"]


def _start() -> None:
    try:
        said = tempfile.TemporaryFile()                  # read only to explain a failure
        _process[:] = [subprocess.Popen([EVALUATOR], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=said)]
        _process[0].said = said
    except OSError as error:   # missing, not executable, not a program
        raise EvaluatorUnavailable(f"The Motif CUE evaluator cannot start at {EVALUATOR} ({error.strerror}): "
                                   "run `python -m motif evaluator check` (downloads it, or builds it with Go).") from None


def _reply(process: subprocess.Popen, op: str) -> dict:
    """One line within TIMEOUT, parsed and checked against the shape `op` answers."""
    line, deadline = b"", time.monotonic() + TIMEOUT
    while not line.endswith(b"\n"):
        remaining = deadline - time.monotonic()
        if remaining <= 0 or not select.select([process.stdout], [], [], remaining)[0]:
            raise EvaluatorUnavailable(f"The Motif CUE evaluator did not answer within {TIMEOUT:g} s; it was "
                                       "stopped and the next question starts a fresh one (MOTIF_CUE_TIMEOUT).")
        chunk = os.read(process.stdout.fileno(), 1 << 16)
        if not chunk:
            raise EvaluatorUnavailable(f"The Motif CUE evaluator exited{_stop()}; the next question starts a "
                                       "fresh one, or rebuild it with `python -m motif evaluator build`.")
        line += chunk
    try:
        reply = json.loads(line)
    except ValueError:
        reply = None
    if isinstance(reply, dict) and isinstance(reply.get("error"), str) and reply["error"]:
        return {"error": reply["error"]}
    shape = _ANSWERS.get(op, object)
    if not (isinstance(reply, dict) and "answer" in reply and isinstance(reply["answer"], shape)):
        raise EvaluatorUnavailable(f"The Motif CUE evaluator answered {op} with malformed output "
                                   f"{line[:200]!r}; it was stopped.")
    if shape is list and not all(isinstance(m, str) for m in reply["answer"]):
        raise EvaluatorUnavailable(f"The Motif CUE evaluator answered {op} with malformed messages; it was stopped.")
    return {"answer": reply["answer"]}


def _stop() -> str:
    """Kill the process, if any; returns what it said on stderr, for the error message."""
    if not _process:
        return ""
    process = _process.pop()
    process.kill()
    process.wait()
    process.said.seek(0)
    said = process.said.read()[-400:].decode(errors="replace").strip()
    process.said.close()
    return f" (status {process.returncode}{': ' + said if said else ''})"
