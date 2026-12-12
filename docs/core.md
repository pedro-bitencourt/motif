# `motif.core`

`motif.core` is the small computational core that Fieldbook and pedrOS
share. You write ordinary functions; the core composes them, reads the
structure of a composition, and describes values. It is one module of
standard-library Python (3.12 or later) and stays within 600 lines, which CI
checks. It never executes a composition. Runtimes, registries, authority and
domain meaning stay in the applications.

```python
from motif.core import PURE, Effect, action, bind, effects, signature

rows = bind(action(load_rows, {Effect.READ}))           # load_rows(path)
design = bind(estimate, data=bind(clean, data=rows))   # plain functions
effects(design)    # None: clean and estimate declare nothing, so unknown
signature(design)  # (*, bandwidth: float = 50.0, path: str)
bind(design, path="rows.csv")  # fills load_rows's path; nothing runs
```

## Surface

The whole public surface fits in one table.

| Name | What it is |
| --- | --- |
| `Effect`, `PURE` | The eight effects, a `StrEnum` with lowercase values; `PURE` is the empty set |
| `Action(function, arguments={}, effects=None)` | A callable, its bound arguments, its declared effects |
| `action(f, effects)` | Lift a callable; an `Action` passes through, re-declared only if `effects` is given |
| `bind(node, **values)` | Fill free parameters anywhere in a composition |
| `template(**parts)`, `assemble` | A pure action assembling named parts into a dict; `assemble` is its function |
| `substitute(node, {old: new})` | Replace values or nodes by identity |
| `children(node)` | Direct child nodes, by argument name |
| `dependencies(node)` | The graph: each distinct reachable node → its children |
| `walk(node)` | `(path, node)` for every occurrence, pre-order |
| `parameters(node)` | *Provisional.* One node's free parameters, a list |
| `signature(node)` | *Provisional.* The composition as one function, an `inspect.Signature` |
| `effects(node)` | The union of declared effects, or None |
| `call_arguments(f, values)` | `(args, kwargs)` for calling `f` with values by name |
| `computation`, `rebuild`, `unresolved` | Generic functions an application extends for its own node and slot types |
| `Reference(namespace, name, version=None)`, `reference` | A stable identity, and the generic that finds one |
| `Descriptor(title, description, tags)`, `describe` | What a value is, and the generic that says it |

## Invariants

Every invariant below is tested in `python/tests/test_core.py`.

| Concern | Invariant |
| --- | --- |
| Progressive use | A plain function needs no decorator, base class or Motif type. `bind` lifts it with unknown effects, and the function itself is never changed |
| Effects | An action's effects are a `frozenset[Effect]`, or `None` for unknown. Unknown is never empty: one unknown node makes a composition's `effects` `None`. A declaration is the author's contract, not a proof |
| Effect values | `Effect.READ == "read"`; members serialize, sort and compare as their lowercase values; `.name` is the uppercase name |
| Arguments | An action's arguments are a read-only copy, shallow. Actions are immutable; every operation returns new nodes |
| Identity | Realization follows identity. One node object used twice is one realization; two equal objects are two. Actions compare and hash by identity. `substitute` matches by identity |
| Nodes | A node is any value for which `computation` returns an Action. A wrapper registers `computation` and `rebuild`, and every operation treats it as a node and rebuilds the same wrapper |
| Children | Only nodes bound directly as arguments are children. Values, functions passed as data, unresolved slots and containers of actions are not |
| Graph | `dependencies` includes the root, keys each distinct node once in pre-order, and maps a leaf to `()`; it is valid input to `graphlib.TopologicalSorter` |
| `bind` | Each name fills the one distinct node where it is free, however deep. A name free in several distinct nodes is ambiguous (`TypeError`). A name free nowhere is an error, unless the root accepts `**kwargs` and has not bound it, in which case it becomes a new part. **Binding a bound name is always an error.** Nothing executes; unchanged parts keep their identity, and sharing survives |
| `parameters` | The node's own unbound parameters in signature order. Variadics are listed, except a `**kwargs` already holding bound arguments. Nested nodes are not looked into, and it never raises for ambiguity |
| `signature` | The free, non-variadic parameters of every distinct node, keyword-only: exactly what `bind` accepts by name. A name free in several nodes is never merged. If all have defaults it is omitted, and otherwise the call raises `TypeError` |
| Slots | `unresolved(value)` marks a bound value the runtime must still resolve, such as a name looked up later. Such a value makes `effects` unknown. Resolving it is substitution, and policy |
| `template` | Pure. Its parts may be values or nodes, and a part shared by identity is realized once |
| `call_arguments` | Positional-only parameters go positionally. Names the signature lacks go to its `**kwargs`, or raise |
| `Reference` | Equality and hashing include `version`. `str` writes `ns.name` or `ns.name@version`. `parse` splits at the first `.` and at `@` |
| `describe` | The default says what a value is in Python's own terms. The title is a callable's name, otherwise its type's. The description is the first docstring paragraph with whitespace collapsed, and an instance takes its class's docstring. Python's built-in types and generated dataclass signatures give no description. Display forms, such as humanized titles, belong to the caller |
| Extension | `describe`, `reference`, `computation`, `rebuild` and `unresolved` are `singledispatch` generics. Registrations are process-global, so register what a value *is*, never how to show it |
| Execution | The core never calls a composed function. Evaluating each distinct node once in dependency order is about ten lines over `dependencies` and `call_arguments`, and the tests do exactly that |

## `parameters` and `signature` are provisional

A parameter's identity is its slot: the node and the name together. A name
alone can be ambiguous. The same `data` in two nodes needs two values, and
two names (`db`, `connection`) can mean one contextual value. Applications
fill context differently: pedrOS fills every node's parameters by type at
run time, and Fieldbook binds `workspace`, `runtime` and `home` by name in
every node first. The core therefore offers only the two questions it can
answer without policy, "what does this node still take" and "what can a
caller supply to the whole by name". The names and shapes may change when
one application needs the other's context rule.
