package document

import (
	"list"
	"strings"
)

// Markdown for one block. Plain interpolation is simpler than a template here.
#BlockMarkdown: {
	in:  #Block
	out: string
	if in.kind == "paragraph" {out: in.text}
	if in.kind == "list" {out: strings.Join([for i in in.items {"- \(i)"}], "\n")}
	if in.kind == "checklist" {out: strings.Join([for c in in.items {"- [\([if c.done {"x"}, " "][0])] \(c.text)"}], "\n")}
	if in.kind == "table" {
		out: strings.Join(list.Concat([
			["| " + strings.Join(in.header, " | ") + " |"],
			["|" + strings.Join([for h in in.header {strings.Repeat("-", len(h)+2)}], "|") + "|"],
			[for r in in.rows {"| " + strings.Join(r, " | ") + " |"}],
		]), "\n")
	}
}

// Markdown for a section and, recursively, its subsections.
#SectionMarkdown: {
	in:    #Section
	level: int | *2
	out: strings.Join(list.Concat([
		[strings.Repeat("#", level) + " " + in.title],
		[for b in in.blocks {(#BlockMarkdown & {"in": b}).out}],
		[for s in in.sections {(#SectionMarkdown & {"in": s, "level": level + 1}).out}],
	]), "\n\n")
}
