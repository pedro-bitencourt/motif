// Package document: generic material for structured documents. It names no
// domain: a plan, a codebook or a note builds on it.
package document

import "strings"

// Non-empty text. MinRunes exports to JSON Schema as minLength: 1, which form
// libraries understand; !="" exports as a `not` they report badly.

#Text: string & strings.MinRunes(1)

// An ISO date.
#Date: =~"^\\d{4}-\\d{2}-\\d{2}$"
