# Vision

Motif provides the general machinery, Fieldbook the science and pedrOS the
personal environment. Motif may progressively become the
domain-independent foundation of both applications, but only by
extracting what actual use proves reusable. This is a direction, not a
plan: each stage is a question to test, not a requirement.

The stages are ordered by how well each is understood. None of them
commits to the next.

| Stage | Extraction |
| --- | --- |
| Done (0.7.0) | The core (computation, information, registry and runtime, with policy hooks), the CUE library, the React components and the universal editor |
| Now | Adoption: Fieldbook and pedrOS each pin the core and switch on their own evidence, recovery preserved |
| Next | Presentation: a small vocabulary with recursive spatial composition, shared identity across representations and progressive resolution through the core ([presentation.md](presentation.md)) |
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

## Principles

Each addition follows these principles.

| Principle | Meaning |
| --- | --- |
| AI-compatible, not AI-dependent | Everything works without a model. Plain-English requirements are carried as data; any assessment of them, by a person or an agent, is attached as data |
| Specifies and presents; does not speculate | Motif reports what CUE evaluated. What it could not evaluate is reported as not evaluated, never guessed |
| Integration over implementation | CUE validates and renders, RJSF generates forms, Mantine draws. Motif connects them and writes no parser, template language or constraint engine |
| Symmetry encouraged, never compulsory | Documents may share shapes and presentation policy; nothing forces them to |
| No mandatory object model | There is no class to inherit. Specifications, templates and ordinary objects stay independently usable values |

Every addition also satisfies three rules: it has a concrete consumer (the
extracting change switches an app to it and deletes the app's copy); it
names no Fieldbook or pedrOS concept; and it reduces maintenance or
conceptual complexity somewhere.
