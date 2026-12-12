// Package planning: what a research plan is. An example of a domain
// definition built on Motif's library; Motif itself owns no plan semantics.
package planning

import (
	"list"
	"github.com/pedro-bitencourt/motif/document"
	reqs "github.com/pedro-bitencourt/motif/requirements"
)

#Milestone: {
	title!:    document.#Text
	due?:      document.#Date
	done:      bool | *false
	evidence?: document.#Text // the release, the exhibit, the sent draft
	if done {evidence!: document.#Text}
}

#Workstream: {
	name!:       document.#Text
	objective!:  document.#Text
	milestones!: [...#Milestone] & list.MinItems(1)
	notes:       [...document.#Section] | *[]
}

#Plan: {
	title!:       document.#Text
	period!:      document.#Text
	objective!:   document.#Text
	priorities:   [...document.#Text] | *[]
	workstreams!: [...#Workstream] & list.MinItems(1) & list.MaxItems(4)
	deferred:     [...document.#Text] | *[]
	requirements: reqs.#Requirements

	// Overridable defaults: a plan may raise them.
	#limits: max_priorities: int | *3

	// Named rules: Motif reports each as failed, satisfied or not evaluated.
	#rules: {
		unique_workstreams:      [for w in workstreams {w.name}] & list.UniqueItems()
		priorities_within_limit: len(priorities) & <=#limits.max_priorities
		milestones_in_order: [for w in workstreams for i, m in w.milestones if i > 0
		let p = w.milestones[i-1] if m.due != _|_ && p.due != _|_ if m.due < p.due {
			error("\(w.name): \"\(m.title)\" is due before the milestone listed above it.")
		}]
	}
}

// Plain-English requirement fragments a plan may adopt by unifying them.
fragments: {
	milestones: {
		"milestone.accomplishment": "A milestone is a verifiable accomplishment, not a task."
		"milestone.evidence":       "Mark a milestone done only with its evidence named."
		...
	}
	scope: {
		"scope.credibility": "Cut scope before credibility."
		"scope.objective":   "Introduce no new objective without agreement."
		...
	}
}
