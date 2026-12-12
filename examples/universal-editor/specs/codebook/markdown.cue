package codebook

import (
	"list"
	"strings"
	"text/template"
	"github.com/pedro-bitencourt/motif/presentation"
)

#Markdown: {
	codebook: #Codebook
	view:     #View
	out:      strings.Join(list.Concat([["# \(codebook.title)"], [for k in _keys {_chunk[k]}]]), "\n\n") + "\n"

	_keys: (presentation.#Layout & {in: view}).keys
	_body: {
		overview: "Population: \(codebook.population). One row is \(codebook.grain); the key is `\(codebook.key)`."
		variables: strings.TrimSpace(template.Execute("""
			| Variable | Type | Definition |
			|----------|------|------------|
			{{ range . }}| `{{ .name }}` {{ .label }} | {{ .type }}{{ if .unit }} ({{ .unit }}){{ end }} | {{ .definition }}{{ range .categories }} {{ .code }} = {{ .label }};{{ end }} |
			{{ end }}
			""", codebook.variables))
		requirements: strings.Join([for id, r in codebook.requirements {"- \(r) (`\(id)`)"}], "\n")
	}
	_chunk: {for k, b in _body {
		let c = (presentation.#Heading & {in: view, key: k}).out + "\n\n" + b
		(k): [if view.sections[k].divider {"---\n\n\(c)\n\n---"}, c][0]
	}}
}
