// Package presentation: generic policy for presenting a sectioned document:
// which sections show, in what order, under which titles, numbered or not.
// Defaults (*) are overridable; plain values are hard.
package presentation

import (
	"list"
	"strings"
)

#Section: {
	// A type that wants a section hidden by default sets #shown: false.
	// Writing visible: *false | bool instead would meet this default, and two
	// different defaults cancel each other (see docs/library.md).
	#shown:     bool | *true
	visible:    bool | *#shown
	order:      int
	title?:     string        // the heading; the document type supplies a default
	divider:    bool | *false // a horizontal rule around the section
	hide_empty: bool | *true  // leave the section out when it has nothing to show
}

// The open base, for document types to embed and extend. Embedding a
// definition closes the result against the embedder's own fields, so the
// extensible base is a regular field and #Presentation its closed form.
Presentation: {
	// Every section, whatever its key, gets #Section's fields and defaults.
	sections: [string]: #Section
	number_sections: bool | *false
}

#Presentation: Presentation

// The keys of the visible sections, in order.
#Layout: {
	in:      Presentation
	ordered: list.Sort([for k, s in in.sections if s.visible {key: k, order: s.order}], {x: {}, y: {}, less: x.order < y.order})
	keys:    [for s in ordered {s.key}]
}

// A section's heading, numbered when the presentation says so.
#Heading: {
	in:    Presentation
	key:   string
	level: int | *2
	_n:    {for i, k in (#Layout & {"in": in}).keys {(k): i + 1}}
	out:   strings.Repeat("#", level) + " " + [if in.number_sections {"\(_n[key]). "}, ""][0] + in.sections[key].title
}
