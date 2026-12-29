# AuthLot

AuthLot lets a customer check whether a box of parapharmacy product is authentic. It is a
university project for the "Gestion d'entreprise" course at EIDIA / UEMF, Fès, by groupe 6.

Manufacturers, distributors and pharmacies share a register on a private Hyperledger Besu
blockchain. Each box carries a public QR code and a secret code under a scratch area.

All companies, brands and people in the demo are invented. The regulator is simulated.

## Status

Milestone 1 is done: the 4-node network and the contract. There is no API or interface yet.

## Limits

- In the demo, one server holds the keys of all the organisations. In production, each
  organisation keeps its own.
- The blockchain proves what was recorded. It does not prove what is inside a box.
- The 4 nodes run on one PC. No real company or authority takes part.

## Run it

You need Linux, Docker with Compose, `git` and `curl`. The first command needs internet once.

```bash
./scripts/setup.sh                          # images, contract libraries, compiler
./chain/init.sh                             # validator keys and genesis, kept on your PC
docker compose -f chain/docker-compose.yml up -d
./chain/prove.sh                            # stops and restarts nodes, about 5 minutes
./scripts/test-contracts.sh                 # 32 contract tests, no network
./scripts/smoke-deploy.sh                   # deploys the contract on the running chain
docker compose -f chain/docker-compose.yml stop
```

The 4 nodes are Fabricant (port 8545), Distributeur (8546), Pharmacies (8547) and
Régulateur, which is simulated (8548). All ports listen on `127.0.0.1` only.

If 2 nodes were stopped, restart all 4 (`docker compose -f chain/docker-compose.yml restart`).
Starting only the 2 stopped nodes left the chain halted for over 120 seconds in our test.

The contract tests read proofs from `contracts/test/fixture.json`. To rebuild that file,
install `requirements.txt` in a virtual environment and run `contracts/test/make_fixture.py`.

- [Brief](docs/BRIEF.md)
- [Build plan](docs/PLAN.md)
- [Progress](docs/PROGRESS.md)
