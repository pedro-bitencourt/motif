# Motif

Motif is a lightweight, deterministic environment for specifying,
composing, presenting and editing structured information. It is shared by
Fieldbook and pedrOS and owns no domain: applications bring their
documents, their meaning and their authority to save.

Motif is a curated library, not a framework. The table lists its parts and
where each is documented.

| Part | What it is | Documented in |
| --- | --- | --- |
| Core | `motif.core`: ordinary functions composed with `bind`, information about values as CUE answered by a native evaluator, a registry, and a runtime that runs compositions under the application's policies | [docs/core.md](docs/core.md) |
| Library | The CUE library (`document`, `requirements`, `presentation`), shipped as package data and vendored into an application's CUE module; `motif.cue` runs the `cue` CLI for specifications | [docs/library.md](docs/library.md) |
| Presentation | Section policy today; the presentation language next | [docs/presentation.md](docs/presentation.md) |
| Interfaces | The command line, and the web realization: React components on Mantine (`Collection`, `Facts`, `SchemaForm`) and the universal editor | [docs/interfaces.md](docs/interfaces.md) |

Where Motif is going, and the principles every addition follows, are in
[docs/vision.md](docs/vision.md); how to check and release it is in
[docs/development.md](docs/development.md).

## Writing guides

[Writing Motif](docs/writing-motif.md) is for core and library contributors.
[Writing with Motif](docs/writing-with-motif.md) is for application authors
and includes a runnable example of progressive resolution.

## Install

Pin a tag; the lockfile records the commit. For the web realization:

    npm install github:pedro-bitencourt/motif#v0.7.0

```tsx
import { Collection } from "motif";
import { UniversalEditor } from "motif/editor"; // needs the optional RJSF peers
import "motif/styles.css"; // optional defaults; your own CSS wins
```

Mantine and React are peer dependencies. The editor's peers (`@rjsf/core`,
`@rjsf/mantine`, `@rjsf/utils`, `@rjsf/validator-ajv8`, `@mantine/dates`,
`ajv`, `react-markdown`, `remark-gfm`) are optional and needed only by
`motif/editor`.

For Python (3.12 or later):

    uv add "motif @ git+https://github.com/pedro-bitencourt/motif@v0.7.0"
    uv run python -m motif evaluator check   # once per machine and version

`motif.core` needs the CUE evaluator as soon as it asks a question about
information, which every registered function does; `evaluator check`
downloads the release's prebuilt binary (darwin-arm64, linux-amd64) or
builds it with Go. `motif.cue` needs the `cue` binary (v0.18). Before
0.7.0 the Python pin carried `#subdirectory=python`; it no longer does. The
npm and Python packages carry one version, checked by a test.

## Layout

The repository is one semantic tree, `motif/`, beside the manifests the
toolchains force to the root.

```
motif/
  core/          computation, information, registry, runtime; evaluator/ (Go)
  library/       the CUE library, one package per subject, and vendor()
  interfaces/    cli.py; web/ (React: src/, assets/, stories/)
  cue.py         the CUE command-line engine, until core replaces it
examples/        the core as Fieldbook and pedrOS use it; the universal editor
tests/           core/, library/, interfaces/web/
docs/  dev/      guides and references; check and build.mjs
dist/            the built web realization, committed
```

Eight toolchain constraints shape the root, and two choices that look odd
are load-bearing: the root `package.json` and the committed `dist/`. The
table states each constraint and what it forces.

| # | Constraint | Consequence here |
| --- | --- | --- |
| C1 | npm git dependencies (`github:…#vX`) cannot point at a subdirectory, and install without building | `package.json` and `package-lock.json` stay at the root, and the built `dist/` is committed so a git install needs no build and no devDependencies; CI fails if `dist/` is stale. Moving either breaks every app's npm pin |
| C2 | pip and uv git dependencies may point at a subdirectory | Not needed: `pyproject.toml` sits at the root with `packages = ["motif"]`, and the web realization is excluded from the wheel |
| C3 | A CUE module needs `cue.mod/module.cue` at its root; imports resolve through `cue.mod/pkg/` | `motif/library/` is the module `github.com/pedro-bitencourt/motif`; applications vendor it, never import it by path |
| C4 | Python package data must lie inside the installed package | The CUE library lives once, inside the package; nothing is copied at build time |
| C5 | The Go evaluator needs `go.mod` beside its source | `motif/core/evaluator/` ships as package data beside `information.py`; release assets are built from it |
| C6 | TypeScript compiles from one `rootDir` into `dist/` | `rootDir` is `motif/interfaces/web/src` |
| C7 | Ladle reads `.ladle/` and GitHub Actions reads `.github/` at the root | Both stay at the root |
| C8 | Generated files a consumer needs are tracked; regenerable ones are ignored | `dist/` and the lockfiles are tracked; `node_modules/`, `.venv/`, `build/` and `motif-cue` are ignored |
