# Motif: agent instructions

Motif is a small foundation shared by Fieldbook and pedrOS: a core
(computation, information, registry, runtime, with a Go CUE evaluator), a
CUE library, and interfaces (a CLI and a React realization). Read `README.md`
and `docs/` first. These rules apply to every agent working here.

Use [Writing Motif](docs/writing-motif.md) for library changes and
[Writing with Motif](docs/writing-with-motif.md) when composing it
in an application.

| Rule | Detail |
| --- | --- |
| Check before committing | `dev/check` runs everything CI runs (frontend, evaluator, Python, CUE, examples); it needs node, uv, Go and cue. See `docs/development.md` |
| This repository only | Changes to Fieldbook or pedrOS are suggested diffs, verified on a fresh clone of their current head; their own agents land them |
| Releases are immutable | A tag is never moved or deleted; a fix is a new patch tag. Consumers pin verified tags and upgrade deliberately |
| Public repository | Nothing private is committed. Grep each diff for personal names and local paths before pushing |
| Private planning | `notes/` (gitignored, local only) holds the development plan, the canonical design (`notes/core-model.md`) and experiments. Read it when it exists |
| Design principles | Tiny functional core, tiny imperative shell, huge expressiveness. Missing structure never prevents ordinary use. Integration over implementation. Motif imports neither application. No AI calls |
| Migration | Moving Motif's core into Fieldbook or pedrOS needs Pedro's explicit approval |
