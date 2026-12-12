# Composition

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
