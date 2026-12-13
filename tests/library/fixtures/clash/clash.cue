// Two requirement fragments that give one id different text: CUE reports the conflict.
package clash

import reqs "github.com/pedro-bitencourt/motif/requirements"

a:            {"tone.polite": "Messages are polite.", ...}
b:            {"tone.polite": "Messages are curt.", ...}
requirements: reqs.#Requirements & a & b
