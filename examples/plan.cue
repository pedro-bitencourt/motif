import "list"

// A research-plan-like specification (after cue-plan/planning/plan.cue), native CUE.
#Workstream: {name!: string, milestones!: [...]}
#Plan: {
	title!:       string
	period!:      =~"^(January|February|March|April|May|June|July|August|September|October|November|December) [0-9]{4}$"
	status:       *"draft" | "final" // a default: never evidence that the plan is final
	workstreams!: [...#Workstream] & list.MinItems(1)
	requirements: {...} // facts required of the release, as data
}
