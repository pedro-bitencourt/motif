# Motif

Motif is a lightweight, deterministic environment for specifying,
composing, presenting and editing structured information. It is shared by
Fieldbook and pedrOS and owns no domain: applications bring their
documents, their meaning and their authority to save.

Motif is a curated library, not a framework. The table lists what it
holds and where each part lives.

| Part | What it is | Where |
| --- | --- | --- |
| Components | React components on Mantine: `Collection`, `Facts`, `SchemaForm` | `src/`, imported from `motif` |
| Patterns | Compositions of components for a task, written as ordinary functions | `docs/composition.md` |
| Specifications | CUE definitions of structure: document sections, text, dates | `cue/document` |
| Contracts | Named rules checked by CUE, and plain-English requirements carried as data | `#rules`, `cue/requirements` |
| Templates | Text rendered by CUE's `text/template` | examples in `examples/universal-editor/specs` |
| Style | Presentation policy (`cue/presentation`) and stylesheet defaults (`motif/styles.css`) | `cue/presentation`, `docs/styling.md` |
| Editor | The universal editor: one editor for any document, tabs by what the host supplies | `motif/editor`, `docs/editor.md` |
| Core | `motif.core`: ordinary functions composed with `bind`, declared effects, structure and description; no execution, registry or authority | `python/src/motif/core.py`, `docs/core.md` |
| Python | A thin wrapper over the `cue` CLI: findings, exports, schemas, rendering | `python/` |

## Principles

Each addition follows these principles, and the three rules below.

| Principle | Meaning |
| --- | --- |
| AI-compatible, not AI-dependent | Everything works without a model. Plain-English requirements are carried as data; any assessment of them, by a person or an agent, is attached as data |
| Specifies and presents; does not speculate | Motif reports what CUE evaluated. What it could not evaluate is reported as not evaluated, never guessed |
| Integration over implementation | CUE validates and renders, RJSF generates forms, Mantine draws. Motif connects them and writes no parser, template language, constraint engine or override system |
| Symmetry encouraged, never compulsory | Documents may share shapes and presentation policy; nothing forces them to |
| No mandatory object model | There is no Spec class to inherit. Specifications, templates and ordinary objects stay independently usable values |

CUE's semantics are authoritative and documented, not corrected:
[docs/cue.md](docs/cue.md) lists the behaviours that matter. Where Motif
may go over time, and the rules for getting there, is in
[docs/direction.md](docs/direction.md).

## Three rules

Every addition satisfies all three: it has a concrete consumer (the
extracting change switches an app to it and deletes the app's copy); it
names no Fieldbook or pedrOS concept; and it reduces maintenance or
conceptual complexity somewhere.

## Use

Add the dependency pinned to a tag; the lockfile records the commit.

    npm install github:pedro-bitencourt/motif#v0.6.0

```tsx
import { Collection } from "motif";
import { UniversalEditor } from "motif/editor"; // needs the optional RJSF peers
import "motif/styles.css"; // optional defaults; your own CSS wins
```

Mantine and React are peer dependencies. The editor's peers (`@rjsf/core`,
`@rjsf/mantine`, `@rjsf/utils`, `@rjsf/validator-ajv8`, `@mantine/dates`,
`ajv`, `react-markdown`, `remark-gfm`) are optional and needed only by `motif/editor`.

The Python package needs Python 3.12; `motif.cue` also needs the `cue` binary (v0.18), and `motif.core` needs nothing beyond the standard library:

    uv add "motif @ git+https://github.com/pedro-bitencourt/motif@v0.6.0#subdirectory=python"

The Python package ships Motif's CUE library as package data. An
application's CUE module imports it as `github.com/pedro-bitencourt/motif/...`
after vendoring it into the module's `cue.mod/pkg/`, which CUE resolves
without a registry:

    uv run python -m motif vendor path/to/cue-module   # or motif.vendor(path) in code

Run it again after upgrading the pin; it replaces the vendored copy, so the
CUE always matches the installed package. Commit the copy or ignore it and
vendor at startup; both work. The repository's own examples symlink `cue/`
instead. The npm and Python packages carry one version, checked in CI.

| Document | What it covers |
| --- | --- |
| [docs/core.md](docs/core.md) | `motif.core`: its surface and every invariant |
| [docs/editor.md](docs/editor.md) | The universal editor, its host interface and the Python package |
| [docs/cue.md](docs/cue.md) | CUE behaviours Motif relies on, and what the JSON Schema export loses |
| [docs/vocabulary.md](docs/vocabulary.md) | What components, layouts, patterns, representations and controls mean |
| [docs/styling.md](docs/styling.md) | Themes, typography, spacing and defaults through Mantine |
| [docs/composition.md](docs/composition.md) | How the pieces fit together |
| `npm run gallery` | Motif Studio: every component live, under several Mantine configurations |

## Develop

`dist/` is committed, so installing needs no build. After changing `src/`,
run `npm run build` and commit `dist/`. CI runs the checks in the table on
every push, on Linux.

| Check | Command |
| --- | --- |
| Types, `dist/` current, editor unit tests, gallery build | `npm run check` |
| Python package | `cd python && uv run pytest` |
| CUE library and examples | `cue vet` (see `.github/workflows/check.yml`) |

To try a change inside an app before tagging, link it and keep one React:

    cd ~/Motif && npm link
    cd <app frontend> && npm link motif

and in the app's `vite.config.ts`:

    resolve: { dedupe: ["react", "react-dom", "@mantine/core", "@mantine/hooks"] }

Release by bumping the version, building `dist/`, tagging
(`git tag v0.x.y && git push --tags`) and bumping the pin in the apps that
adopt the change.
