package planning

import "github.com/pedro-bitencourt/motif/presentation"

// How a plan is presented: defaults for every section a plan has. Closed, so
// an unknown section or option (a typo) is an error, not a silent no-op.
// `S &` repeats the base's pattern constraint for the JSON Schema export,
// which drops a pattern's fields from named properties (docs/library.md).
let S = presentation.#Section

#View: {
	presentation.Presentation
	sections: close({
		objective:    S & {order: *10 | int, visible: true, title: *"Objective" | string} // hard
		priorities:   S & {order: *20 | int, title: *"Priorities" | string}
		workstreams:  S & {order: *30 | int, title: *"Workstreams" | string}
		deferred:     S & {order: *40 | int, title: *"Deferred" | string}
		requirements: S & {order: *50 | int, #shown: false, title: *"Requirements" | string}
	})
	checkboxes: bool | *true
}
