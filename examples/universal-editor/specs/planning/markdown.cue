package planning

import (
	"list"
	"strings"
	"text/template"
	"github.com/pedro-bitencourt/motif/document"
	"github.com/pedro-bitencourt/motif/presentation"
)

// A plan as Markdown under a presentation: order, visibility, numbering,
// titles, dividers and empty sections all come from `view`.
#Markdown: {
	plan: #Plan
	view: #View
	out:  strings.Join(list.Concat([["# \(plan.title)\n\n\(plan.period)"], [for k in _keys if _shown[k] {_chunk[k]}]]), "\n\n") + "\n"

	_keys: (presentation.#Layout & {in: view}).keys
	_has: {
		objective:    true
		priorities:   len(plan.priorities) > 0
		workstreams:  true
		deferred:     len(plan.deferred) > 0
		requirements: len(plan.requirements) > 0
	}
	_shown: {for k, v in _has {(k): v || !view.sections[k].hide_empty}}
	_body: {
		objective:    plan.objective
		priorities:   strings.Join([for p in plan.priorities {"- " + p}], "\n")
		workstreams:  strings.Join([for w in plan.workstreams {(#WorkstreamMarkdown & {"w": w, boxes: view.checkboxes}).out}], "\n\n")
		deferred:     strings.Join([for d in plan.deferred {"- " + d}], "\n")
		requirements: strings.Join([for id, r in plan.requirements {"- \(r) (`\(id)`)"}], "\n")
	}
	_chunk: {for k, b in _body {
		let c = (presentation.#Heading & {in: view, key: k}).out + "\n\n" + b
		(k): [if view.sections[k].divider {"---\n\n\(c)\n\n---"}, c][0]
	}}
}

// One workstream, through CUE's text/template.
#WorkstreamMarkdown: {
	w:     #Workstream
	boxes: bool
	out: strings.TrimSpace(template.Execute("""
		### {{ .w.name }}

		{{ .w.objective }}

		{{ range .w.milestones }}- {{ if $.boxes }}[{{ if .done }}x{{ else }} {{ end }}] {{ end }}{{ .title }}{{ if .due }} (due {{ .due }}){{ end }}
		{{ end }}{{ range .notes }}
		{{ . }}
		{{ end }}
		""", {"w": w, "boxes": boxes, notes: [for s in w.notes {(document.#SectionMarkdown & {in: s, level: 4}).out}]}))
}
