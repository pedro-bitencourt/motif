# Presentation

Presentation is how information is arranged, shown and acted on. Its
vocabulary belongs to the library (`motif/library/presentation`), not to
React: React and Mantine realize it ([interfaces.md](interfaces.md)) but
never define it. Today the library holds section policy; the presentation
language is the next major phase.

## Section policy

`presentation.Presentation` is the open base a sectioned document type
embeds and extends (`#Presentation` is its closed form). Every section gets
`visible`, `order`, an optional `title`, `divider` and `hide_empty`, with
overridable defaults; `number_sections` numbers them. A type hides a section
by default with `#shown: false`, never by re-defaulting `visible`, because
two different CUE defaults cancel ([library.md](library.md)). The editor's
Presentation tab saves only the difference from these defaults.

## Direction

The language aims to be powerful with a small vocabulary. The table lists
what it must express; none of it is built yet.

| Capability | Meaning |
| --- | --- |
| Recursive spatial composition | Arrangements nest: beside, sections, tabs, at any depth |
| Shared identity and binding | Independently arranged representations of one thing share its identity and its information, so a selection or an edit in one updates the others |
| Generic semantic operators | Attention, navigation and interaction named once, independent of the domain |
| Progressive resolution | A partial presentation specification resolves through the core as information becomes available; discovering an operation is distinct from being authorized to invoke it |

## Composition today

An interface in Fieldbook or pedrOS is built in three steps, and Motif
participates only in the last.

| Step | Who does it | Fieldbook | pedrOS |
| --- | --- | --- | --- |
| Say what a page holds | Python | Pages and patterns, resolved against the Core computation graph | `presentation.py` declarations of views, controls, fields |
| Decide what is current | Each app's UI runtime | A server-side session, revision-aware | The URL address |
| Draw it | React, with Mantine and Motif | Renderers keyed by node type | Renderers keyed by form |

A Motif component is an ordinary React component: data in props, choices
out through callbacks or links. Each app writes a short adapter from its
own presented value to those props. For example, Fieldbook's navigator
turns a node into `CollectionItem`s and sends an intention on select;
pedrOS's renderer turns records into items whose `href` writes the
selection into the address. Neither runtime leaks into Motif.

A pattern is a function that arranges components for a task, such as a
collection beside an inspector. It needs no registry or class; it is
added when a second page needs the same arrangement. Mantine primitives
are used directly, and wrapped only when the wrapper adds behavior.

## Vocabulary

These words describe interfaces across Fieldbook and pedrOS. One concept
has one name; each application's Python vocabulary may differ, and the
glossary notes where. Only the words in use are listed.

| Term | Meaning | Fieldbook | pedrOS |
| --- | --- | --- | --- |
| Component | A reusable interface element taking ordinary props and callbacks | Component | Component |
| Collection | Things to choose among: a list, or sections grouped by category | `collection` node | `collection` form |
| Selection | Which item of a collection is current; owned by the caller | Session state, sent as an intention | A named field in the URL address |
| Facts | Labelled values, as a description list | Properties, metadata | Facts renderer |
| Inspector | What a selected thing is, beside the collection | Inspector | Facts view (no inspector yet) |
| Layout | An arrangement of children: beside, sections, tabs | Geometry (`row`, `column`, `tabs`) | Composition (`column`, `tabs`) |
| Pattern | A reusable composition of components and interactions for a task, written as an ordinary function | Pattern renderers | — |
| Representation | How a value is shown for a purpose | `show` | `form` (+ `renderer`) |
| Control | An action's invocation, its form derived from a schema (Motif's `SchemaForm` draws the form) | Control | Control |
| Specification | A CUE definition of a document's structure, with named rules under `#rules` | — | — |
| Requirement | A plain-English expectation, keyed by id, carried as data and never evaluated by Motif | — | — |
| Finding | One result of checking: failed, satisfied or not evaluated, at a JSON Pointer | — | — |
| Universal editor | One editor for any document, its tabs set by what the host supplies (`motif/editor`) | — | — |

General patterns (browse, inspect, edit, compare) belong in Motif once two
pages compose the same pieces the same way. Domain patterns (review a
measurement, build a release) stay in their application.

## Inventory interactions

Collection can give openable rows a caller-chosen cue and a separate
menu of secondary links or callbacks. Only the caller supplies those
actions. A glyph decorates the visible row title and does not convey
authorization. Use the existing application identity for color and type.

Set `collapsible` when an inventory should fold as a whole. The fold
preference is separate from any category's fold preference. Folding
hides the inventory while the caller keeps the selected item and its
detail visible. Give each independently folded inventory a storage key
or a distinct label.

The [editor example](../examples/universal-editor/web/main.tsx) applies
this to the real document list. Its rows change the URL and the separate
menu opens the existing source response. Run the backend and web
commands in the [interface guide](interfaces.md) to try it.

## Identity composition

Applications with their own renderer can import the dependency-free
`motif/identity` subpath. It resolves a validated sparse specialization
against a catalog of base identities. Its fields describe the same
palette, typography, layout and attention choices used by the
presentation identity. The application owns validation at its input
boundary, rendering, and settings storage.

```ts
import { composeIdentity, type IdentitySpecialization } from "motif/identity";

const specialization: IdentitySpecialization = {
  identity: "iron",
  overrides: { attention: { selected: "accent" } },
};
const resolved = composeIdentity(identities, specialization);
```

Groups inherit properties omitted from the specialization. Composition
leaves the original catalog unchanged and throws for an unknown key.

## Resolving visual roles

Run `uv run --locked python -m examples.presentation_roles` to see
an application-supplied glyph catalog, role mappings and a palette
compose through `Information`. The example resolves a glyph key, a
label and a color in Python and CUE, ready for a renderer to realize.
The caller can change the catalog, role mapping or palette separately.
The example's palette override uses CUE defaults for omitted values.

The example treats the objective statement and criterion as
specification inputs. Achievement uses independent evidence. Resolving
an objective's specification leaves unknown achievement open.
Conflicting evidence remains visible in the affected dimension. The
application supplies what establishes achievement and retains the
authority to decide which actions can be invoked.
