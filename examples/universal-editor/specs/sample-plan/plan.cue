// A plan document: the host supplies the content at `plan`, a personal
// presentation override at `personal`, and its context at `context`.
package plan

import "example.com/universal-editor/planning"

context:  {today?: string, ...}
personal: {...}

plan: planning.#Plan & {
	requirements: planning.fragments.milestones & planning.fragments.scope
}
view:     planning.#View & personal
markdown: (planning.#Markdown & {"plan": plan, "view": view}).out
