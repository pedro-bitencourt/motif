// Package codebook: what a dataset's codebook is. An example of a domain
// definition built on Motif's library; Motif itself owns no codebook semantics.
package codebook

import (
	"list"
	"github.com/pedro-bitencourt/motif/document"
	reqs "github.com/pedro-bitencourt/motif/requirements"
)

#Category: {
	code!:  int
	label!: document.#Text
}

#Variable: {
	name!:       =~"^[a-z][a-z0-9_]*$"
	label!:      document.#Text
	type!:       "string" | "integer" | "numeric" | "date" | "category"
	definition!: document.#Text
	unit?:       document.#Text
	categories?: [...#Category]
	if type == "numeric" {unit!: document.#Text}
	if type == "category" {categories!: [...#Category] & list.MinItems(1)}
}

#Codebook: {
	title!:       document.#Text
	population!:  document.#Text
	grain!:       document.#Text // what one row is
	key!:         string
	variables!:   [...#Variable] & list.MinItems(1)
	requirements: reqs.#Requirements

	#rules: {
		unique_names: [for v in variables {v.name}] & list.UniqueItems()
		key_declared: [if !list.Contains([for v in variables {v.name}], key) {
			error("The key \"\(key)\" is not a declared variable.")
		}]
	}
}

fragments: clarity: {
	"codebook.circularity":  "Definitions do not refer to the variable they define."
	"codebook.construction": "Each definition says how a reader could reconstruct the value."
	...
}
