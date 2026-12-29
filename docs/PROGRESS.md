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

## Next
- Milestone 2 (API, labels, verification, alerts, tamper check, reset) starts only when Reda says so.

## Notes
- The app's "bring nodes back" and reset must restart all 4 validators.
- 1 node down slows the chain: 5 blocks in 40 s instead of about 20.
- `activateBox` takes the preimage. The database stores only its hash (PLAN, decision 1).
- Roles are fixed at deployment, one address per organisation. Nobody can add a member later.
- A shipment can't be cancelled or refused.
- Labels and screenshots of labels show secret codes. Use demo boxes only and keep label files out of git.
