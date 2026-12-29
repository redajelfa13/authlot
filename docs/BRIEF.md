# AuthLot: build prompt

You are building **AuthLot**, a university project for the course "Gestion d'entreprise" (EIDIA / UEMF, Fès).
Team: Reda Jelfa, Marwa Hanini, Moustapha Oulghazi (groupe 6). Defence: **6 January 2027**. Feature freeze: **2 January, evening**.
You build the working product. The team writes the report and the slides from it.

**Change of 29 December 2026 (overrides anything older):** the whole demo runs on one PC (HP Victus, Linux). No phone, no hotspot, no second laptop. It works with the Wi-Fi turned off.

## 0. How to work

1. List the skills available in this session and use every one that fits: brainstorming, planning, TDD, frontend design, data visualisation, debugging, code review, verification, writing. If one is missing, continue without it.
2. Read this whole file, then write `docs/PLAN.md`: architecture, milestones, risks. Show me a summary of 15 lines at most and ask only the questions that truly block you. Then wait for my "go".
3. Work milestone by milestone (section 11). After each one: run the tests, open the app in a real browser, look at the screenshots yourself, commit, and tell me in 5 lines what works and what doesn't.
4. Check current official documentation before configuring Besu, Solidity tooling or any library. Pin every version.
5. Never claim something works without having run it. Never invent a number, a test count, an interview, a partner or a customer.
6. Git: commit after each working step, stage files by name, never commit secrets. Push every small step to the public repository redajelfa13/authlot, one commit per step. Never force-push or delete a branch.

## 1. The product

**Problem.** Pharmacists cannot check whether a lot of parapharmacy products (creams, sunscreens, supplements) is authentic, so customers can buy fakes.

**Solution.** A register shared by manufacturers, distributors and pharmacies, on a blockchain that no single company controls, plus a code on every box.

**Who pays.** Manufacturers. Pharmacies and customers use it for free.

**Why a blockchain.** These companies compete and have no reason to trust a database owned by one of them. Each keeps a full copy, new entries need the validators' agreement, and history cannot be silently rewritten.

**Limits to state openly in the app's "Limites" page**
- The blockchain proves what was recorded. It does not prove what is physically inside a box. A genuine box that is refilled is not detected.
- A dishonest manufacturer can record false data, but it is signed and permanent.
- The 4 nodes run on one PC for the demo. In production, each organisation hosts its own.
- No real company or authority takes part. The regulator node is simulated.
- We have not interviewed pharmacists. Adoption is a hypothesis that the pilot must test.
- In the demo, one server holds the keys of all the organisations. In production, each organisation keeps its own.
- There is no login in the demo: a role switcher stands in for accounts, so anyone at the PC can act as any organisation.

## 2. Protection of the box: QR + scratch code

Each box has two codes:
- a **public QR**, visible outside, holding a URL with the box serial number only;
- a **secret code** under a scratch area, 12 characters from an unambiguous alphabet (no 0/O, 1/I/L), generated with a secure random source.

**Critical rule: a public QR can be photocopied, so scanning it alone must NEVER display "authentique".** It displays "Code connu, grattez pour confirmer" with the lot information.

Results on the customer page:

| Result | When | Message idea |
|---|---|---|
| Code connu | public QR valid, secret not entered | Grattez et saisissez le code pour confirmer |
| Authentique | secret valid, first use | Première vérification de cette boîte |
| Déjà utilisé | secret valid, already activated | Date and city of first activation, warn strongly |
| Code secret faux | secret doesn't match | Limited number of attempts |
| Inconnu | serial not in the register | Ne pas utiliser, prévenir le pharmacien |
| Rappelé | lot recalled | Shown before everything else |
| Périmé | expiry date passed | Shown even if authentic |

Extra detection: alerts on impossible scans (same serial in two distant cities in a short time), on a box scanned at a pharmacy that never received that lot, and on an unusual number of scans. Each alert explains in plain French **which rule fired and why**. Use simple rules, not "AI".

## 3. Blockchain

- **Hyperledger Besu**, private network, **QBFT** consensus, **4 validator nodes** in Docker Compose: Fabricant, Distributeur, Réseau de pharmacies, Régulateur (simulé). Zero gas price.
- With 4 validators, QBFT tolerates 1 failure: with one node stopped, the network continues; with two stopped, it must stop producing blocks. Test both and show both in the app.
- Everything must run **offline** once images and packages are downloaded. Keep memory low and measure it.
- **Solidity** contract with tests. Suggested shape, improve it if you can justify it:
  - roles per organisation (manufacturer, distributor, pharmacy, regulator). Several organisations per trade role: a new one joins after 3 of the 4 founding members approve it, one vote each, with no single admin;
  - `registerLot`: lot number, product reference, quantity, expiry date, **Merkle root** of the boxes, hash of the lot's documents;
  - custody in two steps: sender ships, receiver accepts, with quantities that can never exceed what the sender holds;
  - `activateBox`: verifies the Merkle proof and marks the box as used, exactly once. It fails if no pharmacy has accepted the lot, and activations can never exceed the quantity pharmacies accepted;
  - `recallLot` with a reason, by the manufacturer or the regulator;
  - an event for every action.
- Do not write each box separately on-chain. A Merkle leaf binds lot, serial and the hash of the secret. Use a standard, tested Merkle library.
- No personal data on-chain, ever.
- Demo private keys live in ignored local files, clearly marked as demo keys.

## 4. Application

**Stack:** React + TypeScript + Vite, Tailwind, FastAPI (Python), SQLite for off-chain data (scan log, product sheets, demo accounts), web3.py, pytest, Playwright.

**Screens (French interface)**
1. **Accueil**: what AuthLot is, in one screen, with a scan entry point.
2. **Fabricant**: create a lot, generate the boxes, print the labels (PDF with QR and secret code), follow lots, recall a lot, see alerts.
3. **Distributeur**: receive, check quantities, ship.
4. **Pharmacien**: receive a lot, check a box, see the lot's journey, get recall alerts.
5. **Client** (no account, mobile first): shown in a phone-sized frame next to the pharmacist or manufacturer view, so the jury sees both. To scan, click a box's label on screen or type its code; a "genuine box" and a "copied box" are ready to scan. Result page after the scan, scratch code entry, journey of the lot in simple words. French + **darija in Arabic script, RTL**. Mark the darija text for human review.
6. **Régulateur (simulé)**: read-only view, alerts, recalls.
7. **Réseau**: the 4 nodes live, block height, last blocks, who signed. Shows a node going down and coming back.
8. **Explorateur**: every event of a lot, with its transaction hash.
9. **Limites**: section 1.

Accounts are demo accounts with a simple role switcher. Say so on screen.

## 5. The two "wow" moments

**A. The jury watches a fake get caught.**
The screen shows the customer page in a phone-sized frame beside the pharmacist or manufacturer view. Two boxes are ready to scan: one genuine, one copy carrying the same codes. The first is authentic, the second is caught. Labels keep their QR codes; scanning is done by clicking a label or typing its code.

**B. The cheating attempt.**
A "Mode démonstration" page has a button that alters a lot's expiry date directly in the SQLite database, as a dishonest administrator would. The app compares with the blockchain and shows the exact field that was changed. Then stop ONE node: the service continues. The two-node halt is shown as recorded proof, not live.

Each of these must be repeatable with one "Réinitialiser la démo" button in under 30 seconds.

## 6. Demo story (used by the app, the report and the slides)

One lot of sunscreen, **L-042**, 500 boxes:
1. The manufacturer in Casablanca registers it.
2. The distributor accepts it and ships 100 boxes to a pharmacy in Fès.
3. The pharmacist accepts the 100 boxes and checks one.
4. A customer buys box 0017, scans, scratches: authentic.
5. A copy of box 0017 appears in Agadir: already used, alert raised.
6. The manufacturer recalls the lot; every later scan says so.
7. Someone alters the database: detected.
8. One node goes down: service continues.

Use invented brands, companies and people only. Search each invented name first, and change it if it belongs to a real company. Mark demo data as demo data. Add enough other lots so the screens don't look empty.

## 7. Design: "security seal"

It should feel like a certificate or a hologram label, not a SaaS template.
- Deep ink blue, silver and cool white. One reserved colour for each status, always with an icon and text too.
- **Signature element: each lot has its own guilloche rosette (fine interlaced security lines) generated from its on-chain hash.** Same data, same pattern. Alter one field and the pattern visibly changes, so moment B can be seen from the back of the room.
- That rosette appears on the lot page, the label, and the result page. Keep the rest quiet.
- Don't imitate a real banknote, a state seal, or any official logo.
- One careful animation: the seal closing when a box is confirmed. Respect reduced motion.
- No purple gradients, no identical card grids, no emoji as icons, no decorative numbers.
- Customer page: readable at arm's length on a small phone. Dashboards: readable on a projector.
- Accessible contrast, keyboard focus, clear empty, loading and error states in plain French.

Before coding the interface, propose the design tokens and two directions for the customer result page as screenshots. I choose.

## 8. Business page

An "Économie" page where the team can change assumptions and see results instantly. **Every value below is a team hypothesis and must be labelled so.**

| Pack (manufacturers) | Price per month | Boxes per month | Assumed mix |
|---|---|---|---|
| Pilote | 490 MAD | 5,000 | 50% |
| Croissance | 1,490 MAD | 25,000 | 35% |
| Industriel | 3,900 MAD | 100,000 | 15% |

- Average revenue per customer: 1,351.50 MAD.
- Variable cost per customer: 150 MAD.
- Fixed costs: 24,000 MAD (hosting 4,000, sales and support 12,000, maintenance 5,000, legal and accounting 3,000).
- Break-even: 24,000 / 1,201.50 = **20 customers**. If the variable cost doubles: **23 customers**.
- 12-month cash projection with an editable customer ramp-up; show the lowest point, which is the funding need.
- Cost of the printed labels is paid by the manufacturer: show it as a separate assumption.

Compute everything in tested code, never by hand-typed results.

## 9. Security and quality

- Contract tests: roles, quantities, double activation, bad proofs, recall, expiry.
- API tests: every result in section 2, rate limiting on secret codes, tamper detection, reset.
- End-to-end tests: the whole demo story, on desktop and mobile sizes, and one node stopped then two.
- Don't log secret codes. Don't return them from the API after the label is generated.
- Privacy: store only an approximate city for a scan, no GPS, no name. Mention law 09-08 and the CNDP as a point to validate, not as compliance already obtained.
- Write a short threat model: copied QR, stolen secret, dishonest member, stolen key, refilled box. For each: covered, partly covered, or not covered.

## 10. What the team needs from you

- `./start.sh`, `./stop.sh`, `./reset.sh`, and `./check.sh`, which tests Docker, ports, nodes and one customer page URL before the defence.
- `README.md` with installation and execution instructions.
- `docs/rapport/screenshots/`: about 20 clean screenshots following the story in section 6, numbered, with a French caption file.
- `docs/rapport/FACTS.md`: only measured facts (real number of tests, screens, contract functions, block time, memory used), each with the command that produced it.
- `docs/rapport/architecture.svg` and a sequence diagram of the box check.
- `docs/DEMO.md`: a 4-minute demo script, second by second, with a fallback for each step.
- A recorded backup video of the full demo.
- `docs/QUESTIONS_JURY.md`: 20 hard questions with short, honest French answers, starting with "Pourquoi pas une simple base de données ?", "Un QR code, ça se copie, non ?" and "Qui a accepté de partager le registre ?".

## 11. Milestones

1. **30 Dec:** 4-node network + contract + contract tests. Prove that one node can stop.
2. **31 Dec:** API, labels, box verification, tamper detection.
3. **1 Jan:** interface, customer page in the phone-sized frame.
4. **2 Jan:** network page, business page, end-to-end tests, freeze.
5. **3 Jan:** screenshots, facts, video.

**If we are late, cut in this order:** regulator screen, scan-anomaly map or charts, distributor polish, darija. **Never cut:** 4 nodes, scratch code, tamper detection, on-screen scan demo, reset button.

Start with section 0, step 1.
