// A specification composed from another package of the module, which in turn
// imports Motif's library: for constituents.
package composed

import (
	"strings"
	"example.com/fixtures/order"
)

shop: order.#Order & {customer: strings.ToUpper("ada")}
