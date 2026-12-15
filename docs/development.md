# Development

Start with [Writing Motif](writing-motif.md) for core and library changes.
Use [Writing with Motif](writing-with-motif.md) for consumer code and the
runnable resolution examples.

`dev/check` runs every check CI runs and is the one entry point for agents
and for pedrOS's `projects.check`. It needs node, uv, Go and the `cue`
command line (v0.18), and stops at the first failure. The table lists what
it runs, in order.

| Check | Command inside `dev/check` |
| --- | --- |
| Types, `dist/` current, editor unit tests, gallery build | `npm run check` |
| CUE evaluator, built from source into `build/motif-cue` | `python -m motif evaluator build`, with `MOTIF_CUE_EVALUATOR` set |
| Core and library tests (Python) | `uv run --locked pytest -q` |
| CUE library and the example's specifications | `cue fmt --check` and `cue vet` |
| Runnable resolution examples | `uv run --locked python -m examples.progressive_resolution`, `uv run --locked python -m examples.partial_transpose` and `uv run --locked python -m examples.partial_projection` |
| The example host loads every document | `examples/universal-editor/server.py` |

There is no line budget: size is a diagnostic, not a target.

## Checkout diagnostic

`motif.development.checkout_status(checkout)` returns the full Git
revision and a Boolean for a clean working tree, including untracked
files in the status check. It runs read-only Git queries with optional
index writes disabled. Applications supply the checkout path, handle Git
errors, and present their package version and release channel.

## Changing things

The table says what to do after each kind of change.

| After changing | Do |
| --- | --- |
| `motif/interfaces/web/` | `npm run build` and commit `dist/` (CI fails on a stale `dist/`) |
| `motif/core/evaluator/` | nothing extra: `dev/check` rebuilds it from source |
| `motif/library/` | nothing extra: the package ships it in place, and consumers re-vendor on upgrade |
| A dependency | commit the regenerated `package-lock.json` or `uv.lock` |

To try a web change inside an app before tagging, link it and keep one React:

    cd <motif checkout> && npm link
    cd <app frontend> && npm link motif

and in the app's `vite.config.ts`:

    resolve: { dedupe: ["react", "react-dom", "@mantine/core", "@mantine/hooks"] }

## Releasing

A release is an immutable tag; a fix is a new patch tag, never a moved one.
The steps are ordered.

1. Bump `version` in `package.json` and `pyproject.toml` together (a test
   enforces that they match), run `npm install` and `uv lock`, and rebuild
   `dist/`.
2. Run `dev/check` on a fresh clone.
3. Tag `vX.Y.Z` and push the tag. `.github/workflows/release.yml` builds
   `motif-cue` for darwin-arm64 and linux-amd64 (`CGO_ENABLED=0`) and
   attaches both to the GitHub release, where `evaluator check` finds them.
4. Bump the pin in each application that adopts the change, in that
   application's own repository.
