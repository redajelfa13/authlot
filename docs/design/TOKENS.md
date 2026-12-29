# Design tokens: "security seal"

Proposal for milestone 3. Nothing here is built into the app yet.

## Colour

| Token | Value | Used for |
|---|---|---|
| ink | `#12235A` | text, frames, the seal when nothing is being judged |
| ink-soft | `#465277` | labels and secondary text |
| silver | `#B8C1D1` | rules, borders, foil |
| paper | `#F3F6FA` | page background, cool white |
| white | `#FFFFFF` | reading surfaces |
| ok | `#0A6847` | Authentique only |
| warn | `#8F4B00` | Déjà utilisé, Code secret faux, Périmé, Trop d'essais |
| stop | `#A8112D` | Rappelé, Inconnu, Jamais arrivé en pharmacie, altered data |

Code connu and Vérification impossible use ink. White text on ok, warn and stop has a
contrast of at least 6.6:1, and ink on silver 8.2:1. Every status has an icon and words,
so colour is never the only sign.

## Type

| | Direction A, certificate | Direction B, security label |
|---|---|---|
| Titles | Spectral 600 | Archivo 850, condensed |
| Text | Source Sans 3 | Archivo |
| Darija | Noto Naskh Arabic | Noto Naskh Arabic |

All fonts are open (OFL), installed from npm and served by the app, so they work offline.
Numbers are tabular.

## Shape and motion

- 4 px corners on controls, square frames elsewhere. No drop shadows.
- Spacing steps: 4, 8, 12, 16, 24, 32.
- One animation: the seal closing when a box is confirmed. It is off with reduced motion.

## The seal

`frontend/src/rosette.js` draws it from the 32-byte fingerprint of the lot. The heavy
outline has 5 to 13 lobes, readable from far away. Two different fingerprints give the
same lobe count about 1 time in 9, so an altered seal is also red and named in words.
