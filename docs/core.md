# Core

[Writing with Motif](writing-with-motif.md) walks through resolution using
these contracts in a runnable corridor review.

`motif.core` composes ordinary Python functions, says what is known about
the values they take and produce, registers both, and runs compositions
under the application's policies. Four modules hold it, each with one
responsibility, and a Go evaluator answers every question about CUE.

| Module | Responsibility |
| --- | --- |
| `computation.py` | `Computation`, `bind`, `rewrite`, `dependencies`: a function applied to arguments, possibly other computations; no execution |
| `information.py` | `Information`, `UNDETERMINED`, `Result`: an immutable, lazy CUE value describing what is known; questions go to the evaluator |
| `evaluator/` | `motif-cue`, CUE's own Go API in one long-lived process, one JSON line each way |
| `registry.py` | `Registry`, `Entry`: names associated with values and their information, derived from signatures and declared |
| `runtime.py` | `Runtime`, `ref`, `lookup`, `preserve`, `forget`, `Request`, `Record`, `Refused`, `Invalid`: realize computations under configured policies |

The model is the pair (value, information). A contract is S = (S_v, S_i) on
each side of an invocation, and the role of each part is declared, never
inferred. Plain Python that asks no question needs neither Go nor the
evaluator.

## The surface

The table lists the names exported from `motif.core`.

| Name | Signature or members |
| --- | --- |
| `Computation`, `bind`, `rewrite`, `dependencies` | `bind(f, **arguments)` builds a node; `rewrite` maps a tree; `dependencies` lists each node's inputs |
| `Information` | `Information(*values, **fields)`, `.cue(expression, **bindings)`, `.load(file or package)` (a snapshot of the files), `.any_of`, `&`, `\|`, `a["path"]`; questions `consistent`, `conflicts`, `concrete`, `export`, `determined`, `check`, `accepts`, `entails`; `source`, `schema` |
| `UNDETERMINED` | the third answer, whose `bool()` raises |
| `assess_requirement` | `assess_requirement(evidence, requirement)` returns `(status, conflicts)`. Consistent evidence that entails the requirement is `admissible`. Failed unification is `conflicting` and carries CUE diagnostics. Otherwise the requirement is `unresolved`. |
| `Result` | `Result(value, information)`: the only enriched return |
| `Registry` | `Registry(name, *, information, bases, directory, **conventions)`; `register`, or `@registry(...)` as a decorator, `get`, `entry`, `entry_for`, `information(name)` |
| `Runtime` | `Runtime(registry, *, resolve, authorize, describe, observe, record)`; `run`, `predict`, `effects`, `resolve`; `history`, read-only |
| `ref`, `lookup` | `ref(env, name, optional=False)` names a registered value; `lookup(*envs)` resolves references before anything runs |
| `preserve`, `forget` | keep or drop fields of information through a transformation |
| `Request`, `Record`, `Refused`, `Invalid` | what a policy sees, what a run records, and the two refusals |

## Declarations

Eight declarations are read by the runtime; every other declaration is the
application's own information.

| Declaration | Constrains | Judged as |
| --- | --- | --- |
| `input`, `output` | the values (S_v); for a registered non-callable, `output` constrains the value itself | the representation of the value must entail S_v |
| `input_information`, `output_information` | the information (S_i) | `facts ≤ S_i`, on established facts only |
| `subject`, `preserves`, `forgets` | how information flows through the function (`T_f`) | lazily in CUE; `transform=` is the Python form, given information about every input |
| `effects`, `accounts_for` | authorization | read by the policy for each invocation |

`Annotated[T, "…"]` strings become `input_descriptions` and
`output_description`; annotated constraints (`Ge`, `MaxLen`, from
`annotated_types`) become information.

## The rules

These rules are what the runtime guarantees; each is tested in `tests/core/`.

| Rule | Meaning |
| --- | --- |
| Membership is strict | A value satisfies `S_v` as it stands: CUE defaults never complete a Python value. `accepts` keeps `cue vet`'s completion and is documented as such |
| Evidence must be consistent | ⊥ entails everything, so contradictory evidence is refused, never acquired |
| The policy sees every invocation | With `authorize`, it decides every invocation `run` performs, pure and unregistered ones included; without it, unregistered and declared-pure invocations run and other registered ones are refused |
| Callable arguments carry effects | A registered callable brings its declared effects; any other callable makes the effects unknown unless `accounts_for` lists the parameter |
| Resolution is not invocation | A reference names its target literally and becomes what it denotes before anything runs; nothing it yields escapes authorization |
| Hooks are trusted, failures contained | A hook that raises or returns non-information fails the run with `HookFailed`; a raising policy refuses; `record` never masks the outcome |
| No implicit overrides | Effective information is signature ∧ scope ∧ declared ∧ discovered; a conflict is ⊥, refused when used. A name or callable is registered once across a registry's lineage; siblings stay independent |
| The evaluator answers or fails | Missing, crashed, hung (`MOTIF_CUE_TIMEOUT`, 30 s) or malformed, it raises `EvaluatorUnavailable` and the next question starts afresh. A failure is never an answer |

Declared effects are a contract for policy, not a sandbox: Motif never sees
what a function does with objects it already holds.

Value validation preserves container shape and known members. A native
member leaves its value unconstrained. A non-finite float establishes
only `number`, so it can satisfy an unbounded float contract. Numeric
bounds or literals still require evidence. Python receives the original
objects and floats.

## The evaluator

`information.EVALUATOR` is `MOTIF_CUE_EVALUATOR` when set, else
`~/.cache/motif/<version>/motif-cue` (under `XDG_CACHE_HOME` when set), so
an upgrade never talks to an old protocol. Three commands manage it.

| Command | Does |
| --- | --- |
| `python -m motif evaluator path` | prints where core looks |
| `python -m motif evaluator check` | if missing, downloads this version's release asset (darwin-arm64, linux-amd64), else builds it with Go; then asks a trivial question |
| `python -m motif evaluator build` | builds the packaged Go source into that path (Go required) |

## Limits

The limits below are known and stated, not bugs.

| Limit | Cause |
| --- | --- |
| A document relying on a CUE default must state the field | strict membership |
| `entails` may answer False where True holds (builtin validators) | CUE's incompleteness; True is sound, False only refuses |
| A callable computed during a run is not in plan-level `effects()` | it does not exist before the run; the invocation's authorization sees it |
| Classes passed as arguments count as callables | Python's `callable`; declare `accounts_for` |
| `history` reflects the last run to finish, under concurrent runs | it is published when each run ends |
| Questions are not cached | deferred until a real pipeline needs it |

`examples/fieldbook.py`, `examples/pedros.py`, `examples/briefing.py` and
`examples/plans.py` show the core as the two applications would use it.
