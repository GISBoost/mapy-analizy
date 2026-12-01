# Notice

The relief-arc rendering in `app.js` follows the approach of the mobility map of DoveVannoINostriSoldi
(https://github.com/Italian-Builders-Org/DoveVannoINostriSoldi, `public/mappe/mobilita/explorer/index.html`, licensed
AGPL-3.0-or-later): the height profile `sin(pi * progress)^2` along the segment, the height from minutes per kilometre
and the colour that follows the drawn height (pale feet, the segment's value at the crest). The functions `lift`,
`peakMetres`, `colorRow` and `rampColor` are derived from that work and are therefore offered under the GNU Affero General
Public License v3.0 or later; the whole repository, including this folder, is AGPL-3.0-or-later.
The data and rendering stack here (deck.gl `PathLayer` over MapLibre, own pipeline and data) are our own.
