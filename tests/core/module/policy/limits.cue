// Two files, one package, one module import.
package policy

import "example.com/motif/units"

#Transfer: {payment: units.#Money, limit: number, payment: amount: <=limit}
