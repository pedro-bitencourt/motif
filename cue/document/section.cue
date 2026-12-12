package document

import "list"

// A recursive section of typed blocks.
#Section: {
	title!:   #Text
	blocks:   [...#Block] | *[]
	sections: [...#Section] | *[]
}

#Block: #Paragraph | #List | #Checklist | #Table

#Paragraph: {kind: "paragraph", text!: #Text}
#List:      {kind: "list", items!: [...#Text] & list.MinItems(1)}
#Checklist: {kind: "checklist", items!: [...#Check] & list.MinItems(1)}
#Check:     {text!: #Text, done: bool | *false}

#Table: {
	kind:    "table"
	header!: [...#Text] & list.MinItems(1)
	rows:    [...[...string]] | *[]
	#rules: {
		// Every row has one cell per column.
		shape: [for r in rows {len(r) & len(header)}]
	}
}
