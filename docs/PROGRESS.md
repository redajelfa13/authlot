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
- No interface: customer page in the phone frame, staff screens, network, explorer, economy, limits.
- No endpoint yet for node status or for stopping one node from the app.
- No `check.sh`. No threat model, screenshots, diagrams, demo script or video.
- A fresh clone was not retested after `setup.sh` gained the Python install.

## Milestone 3, design step (29 Dec)
- Tokens (`docs/design/TOKENS.md`), seal drawing (`frontend/src/rosette.js`, 5 tests).
- Two directions of the customer result page, screenshots in `docs/design/`.
- Mockups only. They are rebuilt with `.venv/bin/python design/shoot.py`.

## Next
- Reda chooses direction A or B. No screen is built before that.

## Notes
- The app's "bring nodes back" and reset must restart all 4 validators.
- 1 node down slows the chain: 5 blocks in 40 s instead of about 20.
- `activateBox` takes the preimage. The database stores only its hash (PLAN, decision 1).
- A shipment can't be cancelled or refused.
- The API has no login. The `as` field is the demo role switcher.
- If blocks stop between the liveness check and the send, the activation stays pending and is mined later.
- The result `non_distribue` is an addition to the brief's table.
- Labels and screenshots of labels show secret codes. Use demo boxes only and keep label files out of git.
