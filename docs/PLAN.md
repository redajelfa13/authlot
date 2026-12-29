# AuthLot build plan

Written 29 December 2026. Defence 6 January 2027, feature freeze 2 January in the evening.
The product brief is `AuthLot_prompt_Claude_Code.md`. This file records how we build it.

**Change of 29 December:** the demo runs on one PC with the Wi-Fi off. No phone, no hotspot,
no second laptop.

## 1. Architecture

```
browser on the PC ──> FastAPI (serves the built React app and the API, one port)
                        ├── SQLite: product sheets, scan log, demo accounts, Merkle proofs
                        └── web3.py ──> AuthLot contract
                                          └── Besu QBFT, 4 validators (Docker Compose)
```

One server and one port, bound to `localhost`, means no CORS, no second process and no
internet need. The customer page is shown in a phone-sized frame next to a staff view.
The QR codes hold a `localhost` URL, so scanning means clicking the label or typing its code.

| Part | Choice | Version checked on 29 Dec |
|---|---|---|
| Chain | Besu, QBFT, 2 s blocks, zero gas price | 26.12.1 |
| Contract | Solidity, OpenZeppelin `AccessControl` and `MerkleProof` | contracts 5.6.1 |
| Contract tests | Foundry, run from its Docker image, solc 0.8.39 | v1.11.0 |
| Merkle tree in Python | `multiproof`, a port of OpenZeppelin's tree | 0.1.10 |
| API | FastAPI, web3.py, SQLite, pytest | 0.170.2, 7.16.0, 9.2.0 |
| Labels | `segno` (QR) and `reportlab` (PDF) | 1.6.6, 5.2.0 |
| Interface | React, Vite, Tailwind, TypeScript 5.x | 19.3.1, 8.4.6, 4.3.5 |
| End-to-end tests | Playwright for Python | 1.66.1 |

`multiproof` is a weak dependency: last release October 2024, 3 stars. We accept it
because the brief asks for a standard Merkle library, and a test checks every proof it
produces against the on-chain OpenZeppelin verifier.

Code lives in `~/Documents/PROJECTS/authlot`:
`contracts/`, `chain/`, `backend/`, `frontend/`, `e2e/`, `scripts/`, `docs/`.

## 2. Design decisions beyond the brief

1. **The database cannot activate a box.** The label carries the secret. The app computes
   `p = hash(serial, secret)`. The Merkle leaf and SQLite hold `hash(p)` only, and
   `activateBox` takes `p`. Someone who copies the database cannot mark boxes as used.
2. **The rosette shows the data on screen.** The chain stores a hash of the lot's fields.
   The app draws the rosette from the hash of what SQLite says. When the two differ, it
   shows both rosettes side by side and names the changed field.
3. **Reset redeploys.** Chain history cannot be erased, so reset deploys a new contract and
   replays the story. The lot keeps the same codes, so printed boxes still work.
   Transaction hashes change after each reset. Target: under 30 seconds.
4. **Nothing listens outside the PC.** The app and the nodes' RPC ports bind to
   `127.0.0.1`.
5. **No confirmation without a block.** If the network is halted, the app never says
   "Authentique". It says the check cannot be recorded and to retry.
6. **Recalled and expired boxes are not activated.**
7. **Wrong codes lock a serial for a few minutes, never for good.** A permanent lock would
   let a stranger block a genuine box.
8. **City of a scan.** The customer picks it from a list, and may skip it. It is stored
   off-chain. The transaction time comes from the block.

9. **Membership.** A new manufacturer, distributor or pharmacy joins after 3 of the 4
   founders approve it. Founders vote once each, and nobody holds an admin role.
10. **Activations follow pharmacy stock.** A box can be activated only while the number of
    activations is below the quantity pharmacies accepted. Pharmacies cannot ship.
11. **One node only in the live demo.** The two-node halt stays as recorded proof.
12. **One server holds all the keys.** This is a demo shortcut, listed in "Limites". In
    production each organisation keeps its own key.

One limit to add to the "Limites" page and the jury questions: if a counterfeiter
copies a secret and that copy is checked first, the copy reads "Authentique" and the genuine
box reads "Déjà utilisé". The alert shows that two boxes exist, not which one is real.

## 3. Milestones

| Date | Work | Done when |
|---|---|---|
| 30 Dec | Network, contract, contract tests | tests pass; blocks continue with 1 node down, stop with 2, resume |
| 31 Dec | API, labels, verification, alerts, tamper check, reset | every result in brief section 2 has a passing API test |
| 1 Jan | Design directions, then interface | genuine and copied box scanned in the phone frame |
| 2 Jan | Network, economy and limits pages, end-to-end tests | full story passes on desktop and mobile sizes; freeze |
| 3 Jan | Screenshots, facts, diagrams, demo script, jury questions, video | files in `docs/` exist and `check.sh` passes |
| 4-5 Jan | Rehearsal and fixes only | two full runs of the demo |

Each milestone ends with tests, a browser check, a commit and a 5-line report.
If we are late, we cut in the order given in brief section 11.

## 4. Risks

| Risk | Effect | Answer |
|---|---|---|
| Besu recovers slowly after 2 nodes were stopped (measured: still halted after 120 s; 24 s when all 4 restart) | demo stalls, and reset may miss its 30 s target | the demo restarts all 4 validators; time the reset in milestone 2 |
| 11 GB free disk (96% used) | images or test browsers fail to download | download on 30 Dec; free space if it runs short |
| 7 GB RAM free, 4 Java nodes | slow demo | cap each node's heap; record memory used |
| Solidity compiler targets a newer fork than Besu runs | deployment fails | pin the EVM version and the genesis milestone together |
| Only one machine | no backup if the PC fails | the recorded video; keep a copy of it off the PC |
| 5 days for the whole scope | unfinished at the freeze | cut early, keep the never-cut list |

## 5. What only the team can do

The darija review, the business hypotheses, and keeping a copy of the backup video off
this PC.
