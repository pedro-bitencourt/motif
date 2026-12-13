// A synthetic order, for the tests: fields, named rules, requirements,
// a recursive note and a text/template rendering.
package order

import (
	"list"
	"text/template"
	"github.com/pedro-bitencourt/motif/document"
	reqs "github.com/pedro-bitencourt/motif/requirements"
)

#Line: {
	sku!:      =~"^[A-Z]{3}-[0-9]+$"
	quantity!: int & >=1
	price!:    number & >=0
}

#Order: {
	customer!:    document.#Text
	lines!:       [...#Line] & list.MaxItems(3)
	budget:       number | *100
	note?:        document.#Section
	express:      bool | *false
	requirements: reqs.#Requirements

	#rules: {
		unique_skus:   [for l in lines {l.sku}] & list.UniqueItems()
		within_budget: list.Sum([for l in lines {l.quantity * l.price}]) & <=budget
	}
}

polite: {"tone.polite": "Messages to the customer are polite.", ...}
brief:  {"tone.brief": "Messages fit on one screen.", ...}

order: #Order & {requirements: polite & brief}

summary: template.Execute("""
	{{ .customer }}: {{ len .lines }} line(s){{ if .express }}, express{{ end }}
	""", order)
