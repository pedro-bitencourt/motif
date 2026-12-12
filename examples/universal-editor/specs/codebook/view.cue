package codebook

import "github.com/pedro-bitencourt/motif/presentation"

let S = presentation.#Section

#View: {
	presentation.Presentation
	sections: close({
		overview:     S & {order: *10 | int, title: *"Overview" | string}
		variables:    S & {order: *20 | int, title: *"Variables" | string}
		requirements: S & {order: *30 | int, #shown: false, title: *"Requirements" | string}
	})
}
