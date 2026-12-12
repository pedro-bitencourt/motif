// A codebook document: the host supplies the content at `codebook` and a
// presentation override at `personal`.
package codebook

import cb "example.com/universal-editor/codebook"

personal: {...}

codebook: cb.#Codebook & {requirements: cb.fragments.clarity}
view:     cb.#View & personal
markdown: (cb.#Markdown & {"codebook": codebook, "view": view}).out
