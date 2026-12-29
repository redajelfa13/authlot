# AuthLot

AuthLot lets a customer check whether a box of parapharmacy product is authentic. It is a
university project for the "Gestion d'entreprise" course at EIDIA / UEMF, Fès, by groupe 6.

Manufacturers, distributors and pharmacies share a register on a private Hyperledger Besu
blockchain. Each box carries a public QR code and a secret code under a scratch area.

All companies, brands and people in the demo are invented. The regulator is simulated.

## Status

Milestones 1 to 4 are done: the 4-node network, the contract, the API and the interface,
including the network screen and the economy page.

After `./start.sh`, open <http://127.0.0.1:8000/demo>. The staff screens are on the left, two
boxes to scan are in the middle and the customer's phone is on the right.

## Limits

- In the demo, one server holds the keys of all the organisations. In production, each
  organisation keeps its own.
- There is no login in the demo. A role switcher stands in for accounts, so anyone at the
  PC can act as any organisation.
- The blockchain proves what was recorded. It does not prove what is inside a box.
- The 4 nodes run on one PC. No real company or authority takes part.

## Run it

You need Linux, Docker with Compose, `git` and `curl`. The first command needs internet once.

```bash
./scripts/setup.sh   # images, contract libraries, compiler, Python packages
./start.sh           # 4 nodes and the app on http://127.0.0.1:8000 (API list: /docs)
./reset.sh           # back to the start of the demo story (app must be running)
./stop.sh            # stops the nodes and keeps the chain
./check.sh           # before the defence: Docker, nodes, blocks, one customer page
```

The first start writes demo keys and box codes to `secrets/` and the labels of lot L-042
to `labels/`. Git ignores both folders.

## Tests

```bash
./scripts/test-contracts.sh                       # 32 contract tests, no network
.venv/bin/pytest                                  # 45 API tests on a throwaway local chain
AUTHLOT_TEST_RPC=http://127.0.0.1:8545 .venv/bin/pytest   # the same on the 4 Besu nodes
./chain/prove.sh                                  # stops and restarts nodes
./e2e/run.sh                                      # the demo story in a browser, about 9 minutes
./e2e/record.sh                                   # films video/authlot-demo.mp4, about 5 minutes
(cd frontend && npm test)                         # 11 tests: seal drawing and economy
```

The 4 nodes are Fabricant (port 8545), Distributeur (8546), Pharmacies (8547) and
Régulateur, which is simulated (8548). All ports listen on `127.0.0.1` only.

The app talks to one node and moves to the next if it stops answering. It never sends a
transaction twice. `./e2e/run.sh` also works with the Wi-Fi off. In Firefox:
`.venv/bin/playwright install firefox`, then `BROWSER=firefox ./e2e/run.sh`.

If 2 nodes were stopped, restart all 4 (`docker compose -f chain/docker-compose.yml restart`).
Starting only the 2 stopped nodes left the chain halted for over 120 seconds in our test.

The contract tests read proofs from `contracts/test/fixture.json`. To rebuild that file,
run `.venv/bin/python contracts/test/make_fixture.py`.

- [Brief](docs/BRIEF.md)
- [Screenshots](docs/screens/)
- [Demo script](docs/DEMO.md), [jury questions](docs/QUESTIONS_JURY.md), [threat model](docs/THREAT_MODEL.md)
- [Pour l'équipe](docs/EQUIPE.md)
- [Report material](docs/rapport/), [decisions](docs/DECISIONS.md)
- [Darija text, à relire](docs/DARIJA.md)
- [Build plan](docs/PLAN.md)
- [Progress](docs/PROGRESS.md)
