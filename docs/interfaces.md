# Interfaces

Interfaces are how one reaches Motif: the command line and the web
realization. A thin MCP adapter would land here too. What one does with
Motif, the application, is not part of this repository yet.

## Command line

`python -m motif` has two commands.

| Command | Does |
| --- | --- |
| `vendor <module>` | Copies the CUE library into `<module>/cue.mod/pkg/github.com/pedro-bitencourt/motif` ([library.md](library.md)) |
| `evaluator path \| check \| build` | Finds, fetches or builds core's CUE evaluator ([core.md](core.md)) |

## Application terminal menu

`motif.interfaces.terminal.menu(title, *, open_app, development, additional=())`
shows **Open** and **Development tools** first. An application supplies
its Open callback and ordered pairs of labels and zero-argument callbacks
for development and any additional choices. The selected callback runs
under the application's existing authority. Enter a number to select a
choice, or `q` to go back or quit.

The [Python integration example](../examples/terminal_menu.py) shows how
to offer the menu for an interactive invocation with no arguments while
passing explicit arguments and non-interactive calls to the existing
parser. Run it in a terminal with
`uv run --locked python -m examples.terminal_menu`. The example uses
the [shared checkout diagnostic](development.md#checkout-diagnostic).

## The web realization

`motif/interfaces/web/` holds React components on Mantine, built into the
committed `dist/` and imported from npm as `motif`, `motif/editor` and
`motif/styles.css`. Data goes in through props and choices come out through
callbacks or links; neither application's runtime leaks in.

| Export | What it is |
| --- | --- |
| `Collection` | Things to choose among: a list, or sections grouped by category, with search |
| `Facts` | Labelled values, as a description list |
| `SchemaForm`, `defaultsOf` | An action's form, derived from a JSON Schema |
| `UniversalEditor` (`motif/editor`) | One editor for any document; needs the optional RJSF peers |

`npm run gallery` opens every component live under several Mantine
configurations (the stories are in `motif/interfaces/web/stories/`).

## The universal editor

`UniversalEditor` (from `motif/editor`) edits any document through one
component. It knows no domain: the host application loads the document,
checks and renders drafts, and saves with its own authority. Motif never
persists anything.

### Host interface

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

### Tabs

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

### Findings

Each finding has one of three statuses, and the editor shows each status
differently.

| Status | Meaning | Where it shows |
| --- | --- | --- |
| `failed` | CUE reported a violation | Under its field when the form draws it, else in a document-level alert |
| `satisfied` | A named rule was evaluated and holds | Specification tab, header count |
| `not_evaluated` | A rule a failure blocked, or an incomplete document | Specification tab under Rules, header count, and a notice that validation may be incomplete |
| `not_evaluated` with `requirement: true` | A plain-English requirement: never evaluated by design, assessed outside Motif | Specification tab under Requirements, and its own header count; never raises the incomplete notice |

### What the form guarantees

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

### Example

`examples/universal-editor` runs a synthetic research plan, a synthetic
codebook and a Markdown note through the same editor; only the server's
`DOCUMENTS` table differs between them.

The example shell uses Motif's full lockup on wider screens, its 24 px
optical mark on narrow screens, and its 16 px favicon. The example owns
these assets and their placement.

    cd examples/universal-editor
    uv run --project ../.. python server.py &
    npx vite --config web/vite.config.ts    # http://localhost:61061

## Styling

Appearance comes from Mantine, configured by each application. Motif ships
no theme and no settings system, and its components respect whatever theme
the application provides.

| Mantine mechanism | Use it for |
| --- | --- |
| `createTheme` and `MantineProvider` | Colors, typography, spacing, radius, shadows, breakpoints for the whole app |
| `Component.extend({ defaultProps })` | Defaults such as button variant or input size |
| Styles API (`classNames`, `styles`) | Adjusting one part of one component |
| CSS variables (`--mantine-spacing-sm`, `--mantine-color-dimmed`, …) | Custom CSS that follows the theme |
| `mergeThemeOverrides` | Layering shared defaults, an app's identity and personal overrides |
| Color scheme manager | Light and dark, and remembering the choice |

Motif components style through Mantine props first. Where a stylesheet is
simpler, `motif/styles.css` provides defaults that read only Mantine
variables and sit in `@layer motif`, so any unlayered application CSS
overrides them. Each component exposes stable class names
(`motif-collection-item`, `motif-collection-fact`, …) and state as
attributes (`aria-current`, `aria-expanded`, `data-flagged`) for the
application to style. Motif never introduces a competing set of tokens.

### Using the defaults

Import `motif/styles.css` after Mantine's styles and before the
application's own, so every Motif component has working defaults even when
an application's overrides drift, and the application's CSS only needs to
hold genuine overrides. The defaults cover layout; how labels and values
read stays the application's.

An application that imports Mantine's CSS per component must include the
components Motif draws with. The table lists them.

| Motif component | Mantine styles it needs |
| --- | --- |
| Collection | `Text`, `Input` (search field) |
| Facts | none |
| SchemaForm | `Stack`, `Text`, `Input`, `InlineInput`, `Switch`, `SegmentedControl`, `NumberInput`, `Combobox`, `Popover`, `Pill`, `PillsInput` |
| UniversalEditor | All of Mantine's core styles (RJSF's Mantine theme uses most inputs), plus `@mantine/dates` for date widgets |
