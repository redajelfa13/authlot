# Decisions taken while working alone (from 29 Dec, 17:26)

Reda can change any of these.

| Question | Choice | Why |
|---|---|---|
| Reda's instructions stopped mid-sentence at "one node is stopped and" | The video goes on to verify a box while the node is down, then ends | It is what the brief's demo story does (section 6, step 8) |
| Order of work | Finish milestone 3, milestone 4, video, then the brief's other deliverables if time remains | "Work alone until everything is finished" |
| Where the economy is calculated | In the browser, in `frontend/src/economy.js`, with `node --test` tests | Values change as you type, and the code is still tested |
| Customer ramp-up (the brief gives none) | 2 customers in month 1, then 2 more each month | A simple line. Team hypothesis, editable on screen |
| Price of one printed label (the brief gives none) | Left empty | No number is invented. The team types it on the page |
| Starting cash (the brief gives none) | 0 MAD | The lowest point is then the funding need |
| Who signed a block | Read from the seals inside each block | The screen shows the real signers, not a guess |
| The video must show L-042 being registered, but a reset already creates it | A reset option `{"story": true}` leaves L-042 out. It is used by the video only | The registration on screen is real, and the live demo is unchanged |
| After the recall, no authentic box was left for the "one node stopped" step | A third ready box, from lot L-043, under "Autres boîtes à essayer" | The step can be done live |
| Browsers drop requests when Docker adds or removes a network interface | The interface retries requests that are safe to repeat. A scan carries a number so a retry gets the same answer | A retried scan must not turn "Authentique" into "Déjà utilisé" |
| The video needs an MP4 encoder and this PC has no ffmpeg | `imageio-ffmpeg`, installed in the project's `.venv` | No system install, no sudo |
| Video length | 3 min 47 | Inside the 3 to 4 minutes asked |
| Video in git or not | Not committed (`video/` holds it) | It shows demo secret codes |
| `data/clone-check` (fresh-clone test) | Left on disk for Reda to delete | A safety check blocked the removal and it was not worked around |
