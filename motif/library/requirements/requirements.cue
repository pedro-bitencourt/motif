// Package requirements: plain-English requirements, keyed by a stable id.
//
// The map is open on purpose. Independent fragments unify, and two fragments
// that give one id different text conflict instead of one silently winning.
// Motif carries the text as data and never interprets it: a requirement is
// always "not evaluated" by Motif, and an outside assessment (a person, a
// review, an agent) is attached as data.
package requirements

import "strings"

#Requirements: [string]: string & strings.MinRunes(1)
