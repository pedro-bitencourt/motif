# Long-term direction

Motif provides the general machinery, Fieldbook the science and pedrOS the
personal environment. Motif may progressively become the
domain-independent foundation of both applications, but only by
extracting what actual use proves reusable. This is a direction, not a
plan: whether the applications' computational cores can share machinery
is a question to test, not a requirement.

The stages are ordered by how well each is understood. None of them
commits to the next.

| Stage | Extraction |
| --- | --- |
| Now | Components, specifications and contracts (CUE), the universal editor, and the computational core (`motif.core`: composition and declared effects) |
| Next | A shared functional UI runtime: `update(state, event) → (state, commands)` |
| Later | Context, registration and representation resolution |
| Later still | Executing compositions: runtimes, results, authority mechanisms |
| If justified | Generic persistence and structured results |

Every stage must meet four conditions:
- it simplifies both consumers on its own;
- it preserves their domain invariants;
- it keeps adoption progressive, so each part of Motif is usable without the rest;
- it adds less complexity to Motif than it removes elsewhere.

The boundary is mechanism versus policy, and the table shows how it
splits. A mechanism can belong to Motif; a policy stays in the
application.

| Mechanism (possibly Motif) | Policy (the application) |
| --- | --- |
| Compose operations | Which operations exist |
| Describe effects | Which effects an agent may perform |
| Resolve a reference | What identity means in the domain |
| Evaluate a contract | What counts as acceptable |
| Propagate dependencies | What a dependency means |
| Register functionality | What belongs in the environment |

Three small mechanisms do the work, and none of them needs an object
hierarchy:
- CUE composes requirements;
- functional composition composes computations;
- a pure update function composes interactions.

## Functionality from composition

The capability Motif aims at is deriving functionality from composed
definitions, so it is not implemented separately for each concept.
Combine definitions in CUE (`#AuditableMeasurement: #Measurement &
#Verifiable`, `#AgentTask: #Task & #Delegated & #Verifiable`), and
whatever integrations are registered derive from the result. The table
shows what each kind of information can unlock.

| Information supplied | Functionality it can unlock |
| --- | --- |
| Structure | A structured editor |
| Constraints | Validation |
| Template | Rendering and universal editing |
| References | Navigation and inspection |
| Declared operations | Interactive controls |
| Requirements | Instructions for external agents, carried as data |
| Composition | The functionality of every part combined |

Motif knows nothing of what a measurement or a task means. It
understands structure, composition, constraints and the mechanisms
registered to act on them.

**The principle protected above all others:** more structure brings more
functionality, but missing structure never prevents ordinary use. An
ordinary Python function never needs rewriting to become a "Motif
function", and a plain document stays a plain document until a
specification, template or contract is worth adding.
