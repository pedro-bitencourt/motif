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
| Now | Components, specifications and contracts (CUE), the universal editor |
| Next | A shared functional UI runtime: `update(state, event) → (state, commands)` |
| Later | Context, registration and representation resolution |
| Later still | Composition of computations and explicit effects |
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
