# Progress

## Done
- Brief and plan, updated for the one-PC demo (29 Dec).
- Milestone 1 (29 Dec): 4-node QBFT network, contract, 22 contract tests, deploy check at gas price 0.

## Measured on 29 Dec (`./chain/prove.sh`)
| Step | Result |
|---|---|
| 4 nodes running | block 8 to 17 in 20 s |
| 1 node stopped | block 17 to 22 in 40 s |
| 2 nodes stopped | block 22 to 22 in 40 s |
| Start the 2 stopped nodes only | no new block in 120 s |
| Then restart all 4 | new block after 24 s |

Memory: 281 to 337 MiB per node (`docker stats --no-stream`).

## Slow recovery after a two-node halt (29 Dec, `chain/recovery-experiment.sh`)
Besu docs: with more than a third of validators down, `requesttimeoutseconds` doubles at each
round change. Restarting only the 2 stopped nodes:

| Halt length | New block after |
|---|---|
| 15 s | 40 s |
| 45 s | 136 s |
| 120 s | 266 s |

Recovery grows with the halt, as the docs describe. Restarting all 4 resets the timeouts.

## Milestone 2 (29 Dec)
- Contract: members join by 3 of 4 founder votes, activations capped by pharmacy stock, 32 tests.
- API, labels, verification, alerts, tamper check, reset.
- API tests on Besu: 24 passed, 1 skipped (halted network, anvil only; checked by hand on Besu).
- API tests on anvil: 25 passed.

| Reset on Besu | Time |
|---|---|
| 4 nodes up (3 runs) | 13.9, 13.9, 14.1 s |
| 1 node stopped | 19.9 s |
| 2 nodes stopped (not in the live demo) | 45.5 s |

## Not finished
- The contract cannot remove a member or change a key (see the threat model).
- A fresh clone was tested for `setup.sh` and the unit tests, not for starting a second network.

## Milestone 3, design step (29 Dec)
- Tokens (`docs/design/TOKENS.md`), seal drawing (`frontend/src/rosette.js`, 5 tests).
- Two directions of the customer result page, screenshots in `docs/design/`.
- Mockups only. They are rebuilt with `.venv/bin/python design/shoot.py`.

## Milestone 3 (29 Dec)
- Customer page (French and darija), staff screens, demo view, altered-seal screen, home, limits.
- The app uses all 4 nodes and fails over. web3's retry is off because it resends transactions.
- One box verified after stopping each node in turn: see the report for the times.
- Not explained: one Firefox scan showed "Vérification impossible" just after a node stopped and
  never reached the server. Block times were normal. Chromium reports `ERR_NETWORK_CHANGED`
  when Docker adds or removes a container's network interface, which may be the cause.
  For the live demo, wait a few seconds after stopping a node.

## Milestone 4, video and deliverables (29 Dec, alone)
- Network screen (live nodes, block signers, stop one node only) and economy page (tested).
- The app now detects an edited product name or maker, not only the lot numbers.
- Explained the old Firefox failure: the browser drops requests when a node's network interface
  changes (`NS_ERROR_ABORT`). The interface now retries the safe ones.
- Demo video: `./e2e/record.sh` writes `video/authlot-demo.mp4` (1920x1080, 3 min 43). Not in git.
- Report material: `docs/rapport/`, `docs/DEMO.md`, `docs/QUESTIONS_JURY.md`, `docs/THREAT_MODEL.md`.
- Measured numbers: `docs/rapport/FACTS.md`.
- Last runs: 45 API, 32 contract, 11 frontend and 11 browser tests (Chromium) pass.
- Fixed: the pharmacist's check and the explorer now follow what happens on other screens.
- `docs/EQUIPE.md` for Marwa and Moustapha.
- Video: the PC's time zone data is older than Morocco's return to GMT (20 Sept 2026), and the
  date field shows mm/dd/yyyy because the recording browser is in English.
- Over the brief's 30 s target: reset after two stopped nodes (36.7 to 45.4 s). Not part of the live demo.

## Next
- Reda: watch the video, read `docs/DECISIONS.md`, have the darija reread (`docs/DARIJA.md`).
- Delete `data/clone-check` (left by the fresh-clone test).
- Rehearse `docs/DEMO.md` with the Wi-Fi off: `./e2e/run.sh` works offline, not tried with Wi-Fi off.

## Notes
- The app's "bring nodes back" and reset must restart all 4 validators.
- 1 node down slows the chain: 5 blocks in 40 s instead of about 20.
- `activateBox` takes the preimage. The database stores only its hash (PLAN, decision 1).
- A shipment can't be cancelled or refused.
- The API has no login. The `as` field is the demo role switcher.
- If blocks stop between the liveness check and the send, the activation stays pending and is mined later.
- The result `non_distribue` is an addition to the brief's table.
- Labels and screenshots of labels show secret codes. Use demo boxes only and keep label files out of git.
