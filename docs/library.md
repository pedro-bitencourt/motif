# Library

The library is Motif's CUE, one package per subject, shipped inside the
Python package at `motif/library/` and imported as
`github.com/pedro-bitencourt/motif/<package>`. Only subjects with content
exist; templates get a directory with their first member.

| Package | Holds |
| --- | --- |
| `document` | Non-empty text, ISO dates, recursive sections of typed blocks (paragraph, list, checklist, table) and the Markdown of a block |
| `requirements` | `#Requirements`: plain-English requirements keyed by a stable id, carried as data and never evaluated |
| `presentation` | Section policy for a sectioned document: visibility, order, titles, numbering ([presentation.md](presentation.md)) |

## Getting the library

An application's CUE module vendors the library into its `cue.mod/pkg/`,
which CUE resolves without a registry:

    uv run python -m motif vendor path/to/cue-module   # or motif.vendor(path)

Run it again after upgrading the pin; it replaces the vendored copy with the
installed package's, so the CUE always matches the pin. Commit the copy or
ignore it and vendor at startup. The repository's own examples and fixtures
symlink `motif/library` instead.

## The CUE engine, `motif.cue`

`motif.cue` runs the `cue` command line (v0.18) for specifications and turns
its errors into findings; it stays until core's `Information` replaces it.
The top-level `motif` re-exports it.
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

## CUE behaviours

CUE is authoritative in Motif. Its semantics are learned and written
down here, never "corrected" by Motif. Each behaviour was checked with
CUE v0.18.0; the table says what it means for a specification.

| Behaviour | Example | Consequence |
| --- | --- | --- |
| Definitions are closed | `#C: {a: int}`; `#C & {z: 1}` fails: `z: field not allowed` | Typos and unknown fields are errors. Every nested shape should be a definition: `close()` is shallow, so an inline struct inside it stays open |
| Open fragments use `...` | `{"k": "one", ...} & {"j": "two", ...}` gives both | Requirement fragments compose by unification; one id with two texts is a conflict, not a silent override |
| Conflicting defaults cancel | `(bool \| *true) & (*false \| bool)` has no default | A type cannot re-default a base's field. Pass the default through a definition field instead: `#shown: bool \| *true`, `visible: bool \| *#shown`. An overridable value is written `*60 \| int`, not `60` |
| Embedding a definition closes the result | `#B: {#A, b: 1}` rejects `b` | An extensible base is a regular field (`Presentation`), with a closed alias (`#Presentation: Presentation`) |
| Errors mask what depends on them | A list with an invalid element and five items under `MaxItems(4)` reports only the element | Validation may be incomplete after any failure. Motif reports blocked rules as `not_evaluated` and says so; fix and check again |
| Struct unions report every alternative | One bad table row in `#Paragraph \| #List \| #Table` gives one error per alternative | Motif keeps the alternative that got furthest and drops the others' discriminator conflicts |
| `_test.cue` files are skipped | A file named `x_test.cue` is invisible to `cue eval ./pkg` | Do not name specification files `*_test.cue` |
| `&&` does not short-circuit in comprehensions | `if i > 0 && xs[i-1] ...` fails at `i = 0` | Guard with separate clauses: `if i > 0 let p = xs[i-1] if ...` |
| Hidden fields are package-scoped | `_rule` in one package is not reachable from another | Motif's named rules live in a definition field, `#rules`, which any package can reach |

### What the JSON Schema export loses

JSON Schema carries the structure a form needs; CUE stays the contract.
The table lists what `cue def --out jsonschema` keeps and loses.

| CUE | In the export | Handled by |
| --- | --- | --- |
| Required and optional fields (`!`, `?`) | Kept | — |
| Bounds, `MinRunes`, `MaxItems`, `UniqueItems`, regex | Kept as `minLength`, `maxItems`, `uniqueItems`, `pattern` | Write limits on fields where possible |
| Scalar and struct disjunctions | Kept as `enum` and `anyOf` | The editor titles union options by definition name |
| Defaults (`*x`) | Dropped | `export` fills them; the presentation form starts from the exported value |
| Conditionals (`if done {evidence!: ...}`) | Dropped | CUE reports the missing field as a finding under it |
| Rules (`#rules`, hidden fields) and `error()` messages | Dropped | Findings from `validate` |
| Field order | Lost: alphabetical | The editor's form and `effective`'s readable outline order every object, including array items, as the document writes them |
| Comments | Become `description`, and can attach to the wrong node | Separate a file comment from a definition with a blank line |
| Pattern constraints with named fields | Wrapped in `allOf: [{type: object}, {...}]`; a form then draws a "Key" box per named field | The editor merges such `allOf` parts |
| A pattern constraint's fields on named properties | Dropped | Repeat the shape on each named field (`S & {...}`) |
| A definition unified with more fields | `$ref` beside `properties`; forms draw only one | The editor merges the reference into the properties |
| Partial vs complete | One notion of `required` | `validate(partial=True)` runs CUE with `-c=false` |

### Where declaration order survives

The editor wants fields in the order a definition declares them; the table
records what CUE v0.18.0 offers, which is why the editor takes the order from
the document instead.

| Output | Declaration order | Usable for a form |
| --- | --- | --- |
| `cue def --out jsonschema` | Lost: properties sorted | No |
| `cue def` / `cue eval` (CUE text) | Kept | Only by parsing CUE; nested definitions stay references |
| `cue export --out json` of a definition | Fails: required fields are not concrete | No |
| `cue export` of a document | Kept when the document's order agrees with the declaration; otherwise alphabetical | Only as a check |
| `cue def --out openapi` | Kept, defaults too | No: fails on definitions whose rules need concrete values (`#rules`, `MinItems`) |

### Routes to an imported module

CUE v0.18.0 offers three routes to an imported module; Motif uses the
legacy `cue.mod/pkg` directory because it needs no service and no network.
The Python package ships the library and `motif.vendor(module)` copies it in.

| Route | What it needs | Verdict |
| --- | --- | --- |
| `cue.mod/pkg/<import path>` (vendored copy) | A copy in the app's module; still resolved by v0.18 alongside modules | Used: `python -m motif vendor <module>` writes it from the installed package, so it matches the pin |
| Module registry (`CUE_REGISTRY`, `cue mod publish`) | Publishing each release to an OCI registry, and network access or a cache at evaluation | Not now: a service to run for three small packages |
| A local `replace` | Not supported by CUE modules | Unavailable |
