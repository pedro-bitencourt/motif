# Vocabulary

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
