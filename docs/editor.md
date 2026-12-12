# The universal editor

`UniversalEditor` (from `motif/editor`) edits any document through one
component. It knows no domain: the host application loads the document,
checks and renders drafts, and saves with its own authority. Motif never
persists anything.

## Host interface

The host is five plain functions, of which only `load` is required.

```ts
type EditorHost = {
  load: () => Promise<Editable>;
  check?: (draft: Draft) => Promise<Finding[]>;
  render?: (draft: Draft) => Promise<string>;      // Markdown for the preview
  save?: (draft: Draft) => Promise<string | void>; // the host's authorized save
  context?: () => Promise<Record<string, unknown>>;
};
type Draft = { content?: unknown; source?: string; presentation?: unknown };
```

`Editable` holds a title and any of `content` (value, JSON Schema, and
the pointer its findings use), `source` (plain text), `presentation`
(effective value, defaults, schema), `specification` (readable and raw
CUE, and `constituents`: `{name, cue}` per specification it is composed
from) and initial `findings`. The `labels` prop overrides item labels by
field path, for example `{ "variables": "label" }`.

## Tabs

A tab appears only when the host supplies what it needs, so a plain
Markdown document gets Source and Preview and nothing else.

| Tab | Shown when | What it does |
| --- | --- | --- |
| Content | `content` | RJSF + Mantine form from the JSON Schema; field order as written, shared by every item of an array; failed findings under their fields |
| Source | `source` | Plain-text editing |
| Specification | `specification` | The effective specification, readable (fields in the document's order) and raw CUE, derived and never edited; its constituents (its own source and each imported specification); rules and requirements, listed apart, with their status |
| Context | `host.context` | What the document can see, read-only |
| Presentation | `presentation` | A form over the effective presentation; edits are saved as the override, the difference from the defaults |
| Preview | `host.render`, or `source` | Rendered GitHub-flavoured Markdown (tables, task lists) through `remark-gfm`; raw HTML is escaped, never rendered |

## Findings

Each finding has one of three statuses, and the editor shows each status
differently.

| Status | Meaning | Where it shows |
| --- | --- | --- |
| `failed` | CUE reported a violation | Under its field when the form draws it, else in a document-level alert |
| `satisfied` | A named rule was evaluated and holds | Specification tab, header count |
| `not_evaluated` | A rule a failure blocked, or an incomplete document | Specification tab under Rules, header count, and a notice that validation may be incomplete |
| `not_evaluated` with `requirement: true` | A plain-English requirement: never evaluated by design, assessed outside Motif | Specification tab under Requirements, and its own header count; never raises the incomplete notice |

## What the form guarantees

The form sits between RJSF and the host; the table lists what a host can rely on.

| Guarantee | How |
| --- | --- |
| A draft keeps the document's key order | RJSF returns edits in schema (alphabetical) order; `ordered(value, loaded)` restores the loaded document's order, shared across array items, before the host sees a draft. One save never re-sorts a file |
| No invented optional objects | RJSF fills defaults with `emptyObjectFields: "populateRequiredDefaults"`, so an absent optional object (one with a constant such as a union's `kind`, or a required child) stays absent until the person adds it |
| Specification constants shown, never saved | A `const` property the document lacks (a requirement adopted from the specification, in an open map) is shown read-only, creating an absent object only to hold constants and never one with required fields; it leaves with an edit only if the document already had it (`withConstants`, `withoutConstants`) |
| Map entries show their key as a label | An entry of an open map (`additionalProperties`, a pattern constraint such as requirements) is labelled by its key, with a remove button; only an entry just added gets a box to name it |
| A failing host is visible | A `load` that throws or rejects replaces the editor with an error; a failing `check`, `render`, `save` or `context` shows a dismissible error above the tabs. Nothing hangs |

RJSF never validates (`noValidate`): CUE is the only judge. RJSF uses Ajv's
draft 2020-12 class because CUE exports that draft.

## The Python package

`motif` (in `python/`) wraps the `cue` CLI and has no other dependency.
Data is JSON unified at a package's root, so `{"plan": {...}}` fills the
package's `plan` field. The table lists its whole surface.

| Call | Returns |
| --- | --- |
| `load(path)` | A `Spec` for a package directory (inside a CUE module) or a `.cue` file |
| `spec.validate(data, partial=False)` | Failed findings, plus a status for each rule under `<root>.#rules` |
| `spec.export(expression, data)` | The concrete value as JSON, defaults filled in |
| `spec.schema(definition)` | JSON Schema, for editing only |
| `spec.effective(definition, data=None)` | `{"cue", "readable", "rules", "constituents"}`: evaluated CUE and an outline, its fields in the order the document in `data` writes them (as the form orders them), then the rest alphabetically |
| `spec.constituents()` | `[{"name", "cue"}]`: the package's own source, then each package it imports, transitively, from the module or `cue.mod/pkg`; the standard library is left out |
| `spec.render(expression, data)` | Text, typically from `text/template` |
| `spec.requirements(expression, data, assessments)` | Each plain-English requirement as `not_evaluated`, with any assessment attached. When anything in the enclosing value fails, even an unrelated rule, CUE exports nothing under it; the specification's requirements and the data's own are then reported as written |
| `fmt(source)` | `cue fmt` output |
| `library()` | The directory of Motif's CUE library inside the installed package |
| `vendor(module)` | Copies the library to `<module>/cue.mod/pkg/github.com/pedro-bitencourt/motif`, replacing what is there; also `python -m motif vendor <module>` |
| `__version__` | The installed version, equal to the npm package's |

A rule is any field of a `#rules` struct. When a value fails, CUE does
not evaluate what depends on it, and the CLI cannot say which rules ran;
so after any failure outside a rule, every unreported rule is
`not_evaluated` and a document-level `not_evaluated` finding says that
validation may be incomplete.

## Example

`examples/universal-editor` runs a synthetic research plan, a synthetic
codebook and a Markdown note through the same editor; only the server's
`DOCUMENTS` table differs between them.

    cd examples/universal-editor
    uv run --project ../../python python server.py &
    npx vite --config web/vite.config.ts    # http://localhost:61061
