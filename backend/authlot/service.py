"""What the app does: register and move lots, verify boxes, compare the database with the chain."""

import json
import functools
import subprocess
import threading
import time
from datetime import datetime, timezone

from eth_utils import keccak
from web3.exceptions import ContractCustomError, TimeExhausted
from web3.logs import DISCARD

from . import alerts, codes, db as database, labels
from .chain import Chain, Halted
from .codes import b32, hex32

MAX_ATTEMPTS = 5
LOCK_SECONDS = 300

MESSAGES = {
    "code_connu": ("Code connu", "Grattez et saisissez le code pour confirmer."),
    "authentique": ("Authentique", "Première vérification de cette boîte."),
    "deja_utilise": ("Déjà utilisé", "Ce code a déjà servi. Ne pas utiliser sans l'avis du pharmacien."),
    "code_faux": ("Code secret faux", "Vérifiez les 12 caractères sous la zone grattée."),
    "bloque": ("Trop d'essais", "Réessayez dans quelques minutes."),
    "inconnu": ("Inconnu", "Ne pas utiliser. Prévenez le pharmacien."),
    "rappele": ("Lot rappelé", "Ne pas utiliser. Rapportez la boîte à la pharmacie."),
    "perime": ("Périmé", "La date de péremption est dépassée. Ne pas utiliser."),
    "non_distribue": ("Jamais arrivé en pharmacie", "Aucune pharmacie n'a reçu cette quantité. Ne pas utiliser."),
    "indisponible": ("Vérification impossible", "Le registre ne peut rien enregistrer pour le moment. Réessayez."),
}
REFUSALS = {
    "BadQuantity": "Quantité supérieure au stock détenu.",
    "NotAllowed": "Cette organisation n'a pas le droit de faire cette action.",
    "NotReceiver": "Cette livraison est destinée à une autre organisation.",
    "BadReceiver": "Une livraison va à un distributeur ou à une pharmacie.",
    "LotExists": "Ce numéro de lot existe déjà.",
    "Recalled": "Ce lot est rappelé.",
    "Expired": "Ce lot est périmé.",
    "UnknownLot": "Lot inconnu.",
    "AccessControlUnauthorizedAccount": "Cette organisation n'a pas le rôle nécessaire.",
}
ORGANISATIONS = [  # invented names, demo data
    ("fabricant", "Laboratoires Sahlune", "Casablanca", "fabricant"),
    ("distributeur", "Atlaneo Distribution", "Casablanca", "distributeur"),
    ("pharmacie", "Pharmacie Zellivane", "Fès", "pharmacie"),
    ("regulateur", "Régulateur (simulé)", "Rabat", "regulateur"),
    ("fabricant2", "Laboratoires Nérolance", "Rabat", "fabricant"),
    ("pharmacie2", "Pharmacie Orvalune", "Agadir", "pharmacie"),
]
DEMO_LOTS = [  # lot, maker, product ref, product name, quantity, expiry
    ("L-042", "fabricant", "SUN-50", "Solvéane Solaire SPF 50", 500, "2028-06-30"),
    ("L-043", "fabricant", "HYDRA", "Solvéane Crème hydratante", 200, "2028-03-31"),
    ("L-017", "fabricant2", "VITC", "Nérolance Vitamine C", 120, "2027-11-30"),
    ("L-009", "fabricant", "BAUME", "Solvéane Baume lèvres", 50, "2026-06-30"),
    ("L-031", "fabricant", "GEL", "Solvéane Gel nettoyant", 80, "2028-01-31"),
]


class Refused(Exception):
    pass


def locked(method):
    """Reads wait too, so a screen never sees a half-finished reset."""
    @functools.wraps(method)
    def run(self, *args, **kwargs):
        with self.lock:
            return method(self, *args, **kwargs)
    return run


class Service:
    def __init__(self, settings, clock=time.time):
        self.settings, self.clock = settings, clock
        self.chain = Chain(settings)
        self.db = database.connect(settings.db_path)
        # shortcut: one lock for every request. Fine for one screen; queue per account for real traffic.
        self.lock = threading.RLock()
        self.block_times = {}
        self.answers = {}  # (serial, request id) -> answer, the last 100
        self.resets = {}  # request id -> seconds it took

    def start(self):
        self._wait_for_blocks(60)  # nodes started a moment ago don't answer yet
        meta = dict(self.db.execute("SELECT key, value FROM meta").fetchall())
        if "contract" not in meta or not self.chain.attach(meta["contract"], int(meta["block"])):
            self.reset()

    # demo data

    def _seed(self):
        """Codes are generated once, so a reset keeps the printed labels valid."""
        seed_path = self.settings.secrets_dir / "demo_seed.json"
        labels_path = self.settings.secrets_dir / "demo_labels.json"
        # codes are only ever in this file: if a box the demo needs is missing from it, print everything again
        if not seed_path.exists() or '"autre"' not in labels_path.read_text():
            seed, demo_labels = {}, []
            for lot, _, _, name, quantity, _ in DEMO_LOTS:
                rows, secret_codes, root = codes.make_boxes(lot, quantity)
                seed[lot] = {"root": root, "boxes": rows}
                if lot == "L-042":
                    self.settings.labels_dir.mkdir(parents=True, exist_ok=True)
                    ref, expiry = DEMO_LOTS[0][2], DEMO_LOTS[0][5]
                    (self.settings.labels_dir / f"{lot}.pdf").write_bytes(labels.pdf(
                        lot, name, secret_codes, self.settings.base_url,
                        self._fingerprint(lot, ref, name, quantity, expiry, root)))
                    serial, code = secret_codes[16]  # box 0017
                    demo_labels += [
                        {"kind": "authentique", "serial": serial, "code": code, "city": "Fès"},
                        {"kind": "copie", "serial": serial, "code": code, "city": "Agadir"},
                    ]
                if lot == "L-043":
                    serial, code = secret_codes[0]
                    other = {"kind": "autre", "serial": serial, "code": code, "city": "Fès"}
                if lot == "L-017":
                    serial, code = secret_codes[0]
                    demo_labels.append({"kind": "non_distribue", "serial": serial, "code": code, "city": "Rabat"})
            labels_path.write_text(json.dumps(demo_labels + [other], indent=1))
            seed_path.write_text(json.dumps(seed))
        return json.loads(seed_path.read_text())

    def _docs_hash(self, lot, name):
        return hex32(keccak(text=f"Fiche de lot {lot} {name}"))

    def _fingerprint(self, lot, ref, name, quantity, expiry, root):
        docs = bytes.fromhex(self._docs_hash(lot, name)[2:])
        return codes.lot_hash(b32(lot), b32(ref), quantity, codes.expiry_timestamp(expiry),
                              bytes.fromhex(root[2:]), docs)

    @locked
    def demo_boxes(self):
        boxes = json.loads((self.settings.secrets_dir / "demo_labels.json").read_text())
        relabelled = self.settings.secrets_dir / "story_labels.json"
        if relabelled.exists():  # L-042 was registered on screen, so its boxes carry new codes
            new = json.loads(relabelled.read_text())
            boxes = [{**box, **new} if box["serial"] == new["serial"] else box for box in boxes]
        return boxes

    def _revive_network(self):
        compose = self.settings.compose_file
        if not compose:
            return
        run = lambda verb: subprocess.run(["docker", "compose", "-f", str(compose), verb], check=True, capture_output=True)
        halted = self.chain.halted()  # read before starting: a halt needs a restart of all four
        run("start")
        if not halted and self._wait_for_blocks(8):
            return
        run("restart")  # after a halt, only a restart of all four resets the round timeouts

    def _wait_for_blocks(self, seconds) -> bool:
        end = time.time() + seconds
        first = None
        while time.time() < end:
            try:
                height = self.chain.w3.eth.block_number
                first = height if first is None else first
                if height > first:
                    return True
            except OSError:
                pass
            time.sleep(0.3)
        return False

    def reset(self, story=False, request_id=None) -> float:
        """`story` leaves L-042 out, so that the manufacturer can register it on screen."""
        with self.lock:
            if request_id and request_id in self.resets:  # a browser that lost the answer asked again
                return self.resets[request_id]
            started = time.time()
            self._revive_network()
            if not self._wait_for_blocks(90):
                raise Halted
            seed = self._seed()
            (self.settings.secrets_dir / "story_labels.json").unlink(missing_ok=True)
            wanted = lambda lot: not (story and lot == "L-042")
            chain = self.chain
            chain.deploy()
            c = chain.contract.functions
            address = {org: a.address for org, a in chain.accounts.items()}

            self.answers.clear()
            self.db.execute("BEGIN")
            for table in database.TABLES:
                self.db.execute(f"DELETE FROM {table}")
            self.db.executemany("INSERT INTO accounts VALUES (?, ?, ?, ?)", ORGANISATIONS)
            registrations = {}
            for lot, maker, ref, name, quantity, expiry in DEMO_LOTS:
                if not wanted(lot):
                    continue
                registrations[lot] = (
                    maker, self._store_lot(lot, maker, ref, name, quantity, expiry, seed[lot]["boxes"], seed[lot]["root"]))
            self.db.execute("COMMIT")

            def ship(lot, src, to, quantity):
                return src, c.ship(b32(lot), address[to], quantity)

            def accepts(receipts, receivers):
                ids = [chain.contract.events.Shipped().process_receipt(r, errors=DISCARD)[0].args.shipmentId
                       for r in receipts]
                return [(to, c.accept(i)) for i, to in zip(ids, receivers)]

            # Each batch below is one block. Order inside a block is only guaranteed for one sender,
            # so a batch never depends on another organisation's transaction in the same batch.
            roles = {"fabricant2": c.MANUFACTURER_ROLE().call(), "pharmacie2": c.PHARMACY_ROLE().call()}
            chain.send_many(
                [(voter, c.approveMember(address[org], role))
                 for org, role in roles.items() for voter in ("fabricant", "distributeur", "pharmacie")]
                + [call for call in registrations.values() if call[0] == "fabricant"])

            # (lot, from, to, quantity): the custody history each demo lot starts with
            sent = [s for s in [("L-042", "fabricant", "distributeur", 500), ("L-043", "fabricant", "distributeur", 200),
                                ("L-031", "fabricant", "pharmacie", 40)] if wanted(s[0])]
            onward = [s for s in [("L-042", "distributeur", "pharmacie", 100), ("L-043", "distributeur", "pharmacie2", 60)]
                      if wanted(s[0])]
            first = chain.send_many([registrations["L-017"]] + [ship(*s) for s in sent])[1:]

            recall = c.recallLot(b32("L-031"), "Conservateur non conforme (donnée de démo)")
            second = chain.send_many(
                accepts(first, [s[2] for s in sent]) + [ship(*s) for s in onward]
                + [ship("L-017", "fabricant2", "distributeur", 120),  # stays in transit on purpose
                   ("fabricant", recall)])

            chain.send_many(accepts(second[len(sent):len(sent) + len(onward)], [s[2] for s in onward]))
            self.db.executemany("INSERT INTO meta VALUES (?, ?)",
                                [("contract", chain.contract.address), ("block", str(chain.deploy_block))])
            seconds = round(time.time() - started, 1)
            if request_id:
                self.resets[request_id] = seconds
            return seconds

    # lots and custody

    def _store_lot(self, lot, maker, ref, name, quantity, expiry, rows, root):
        """Writes the product sheet and box proofs, and returns the matching contract call."""
        docs = self._docs_hash(lot, name)
        self.db.execute("INSERT INTO lots VALUES (?, ?, ?, ?, ?, ?, ?)", (lot, ref, name, maker, quantity, expiry, docs))
        self.db.executemany("INSERT INTO boxes VALUES (?, ?, ?, ?)",
                            [(r["serial"], lot, r["commitment"], json.dumps(r["proof"])) for r in rows])
        return self.chain.contract.functions.registerLot(
            b32(lot), b32(ref), quantity, codes.expiry_timestamp(expiry), root, docs)

    def _transact(self, org, call):
        try:
            return self.chain.send(org, call)
        except ContractCustomError as error:
            name = self.chain.error_name(error)
            raise Refused(REFUSALS.get(name, f"Refusé par le contrat ({name}).")) from None

    def create_lot(self, org, lot, ref, name, quantity, expiry) -> bytes:
        """Returns the labels. The secret codes exist only in that PDF."""
        with self.lock:
            rows, secret_codes, root = codes.make_boxes(lot, quantity)
            self.db.execute("BEGIN")
            try:
                self._transact(org, self._store_lot(lot, org, ref, name, quantity, expiry, rows, root))
            except BaseException:
                self.db.execute("ROLLBACK")
                raise
            self.db.execute("COMMIT")
            if lot == "L-042" and quantity >= 17:
                serial, code = secret_codes[16]
                (self.settings.secrets_dir / "story_labels.json").write_text(json.dumps({"serial": serial, "code": code}))
            return labels.pdf(lot, name, secret_codes, self.settings.base_url,
                              self._fingerprint(lot, ref, name, quantity, expiry, root))

    def ship(self, org, lot, to, quantity):
        with self.lock:
            address = self.chain.accounts[to].address
            self._transact(org, self.chain.contract.functions.ship(b32(lot), address, quantity))

    def accept(self, org, shipment_id):
        with self.lock:
            self._transact(org, self.chain.contract.functions.accept(shipment_id))

    def recall(self, org, lot, reason):
        with self.lock:
            self._transact(org, self.chain.contract.functions.recallLot(b32(lot), reason))

    def _names(self):
        names = {row["org"]: row["name"] for row in self.db.execute("SELECT org, name FROM accounts")}
        return {account.address: (org, names.get(org, org)) for org, account in self.chain.accounts.items()}

    @locked
    def accounts(self):
        return [dict(r) for r in self.db.execute("SELECT org, name, city, role FROM accounts")]

    @locked
    def stock(self, org):
        address = self.chain.accounts[org].address
        balance = self.chain.contract.functions.balanceOf
        rows = self.db.execute("SELECT lot, product_name FROM lots ORDER BY lot").fetchall()
        return [{"lot": r["lot"], "product": r["product_name"], "quantity": held}
                for r in rows if (held := balance(b32(r["lot"]), address).call())]

    def _block_time(self, number):
        if number not in self.block_times:
            self.block_times[number] = self.chain.w3.eth.get_block(number).timestamp
        return self.block_times[number]

    @locked
    def shipments(self):
        names, events = self._names(), self.chain.events()
        accepted = {e.args.shipmentId for e in events if e.event == "Accepted"}
        return [
            {"id": e.args.shipmentId, "lot": e.args.lotId.rstrip(b"\0").decode(), "from": names[e.args["from"]][0],
             "to": names[e.args.to][0], "quantity": e.args.quantity, "accepted": e.args.shipmentId in accepted}
            for e in events if e.event == "Shipped"
        ]

    @locked
    def events(self, lot):
        names = self._names()
        out = []
        for e in self.chain.events(b32(lot)):
            args = {}
            for key, value in e.args.items():
                if key == "lotId":
                    continue
                if isinstance(value, bytes):
                    value = value.rstrip(b"\0").decode() if key in ("serial", "productRef") else hex32(value)
                args[key] = names[value][1] if isinstance(value, str) and value in names else value
            out.append({"event": e.event, "block": e.blockNumber, "at": self._block_time(e.blockNumber), "tx": "0x" + e.transactionHash.hex().removeprefix("0x"),
                        "args": args})
        return out

    def _chain_lot(self, lot):
        try:
            return self.chain.contract.functions.getLot(b32(lot)).call()
        except ContractCustomError:
            return None

    @locked
    def lot_view(self, lot):
        """The lot as the chain records it, plus the off-chain names."""
        row = self.db.execute("SELECT * FROM lots WHERE lot = ?", (lot,)).fetchone()
        on_chain = self._chain_lot(lot)
        if not row or not on_chain:
            return None
        maker, quantity, expiry, recalled, ref, root, docs = on_chain
        reason = None
        if recalled:
            logs = self.chain.contract.events.LotRecalled().get_logs(
                argument_filters={"lotId": b32(lot)}, from_block=self.chain.deploy_block)
            reason = logs[0].args.reason
        return {"seal": codes.lot_hash(b32(lot), ref, quantity, expiry, root, docs), "recall_reason": reason, "lot": lot, "product": row["product_name"], "maker": self._names()[maker][1], "quantity": quantity,
                "expiry": codes.expiry_day(expiry), "recalled": recalled,
                "activated": self.chain.contract.functions.activatedCount(b32(lot)).call()}

    @locked
    def lots(self):
        return [v for row in self.db.execute("SELECT lot FROM lots ORDER BY lot") if (v := self.lot_view(row["lot"]))]

    @locked
    def integrity(self, lot):
        """Compares the database with the chain, field by field."""
        row = self.db.execute("SELECT * FROM lots WHERE lot = ?", (lot,)).fetchone()
        on_chain = self._chain_lot(lot)
        if not row or not on_chain:
            return None
        owner, quantity, expiry, _, ref, root, docs = on_chain
        boxes = [(r["serial"], bytes.fromhex(r["commitment"][2:]))
                 for r in self.db.execute("SELECT serial, commitment FROM boxes WHERE lot = ? ORDER BY rowid", (lot,))]
        db_root = codes.tree(lot, boxes).root
        db_root = bytes.fromhex(db_root[2:]) if isinstance(db_root, str) else db_root
        db_expiry = codes.expiry_timestamp(row["expiry"])
        maker = self._names()[owner][0]
        # the register holds a hash of the lot sheet, which carries the product name
        sheet = bytes.fromhex(self._docs_hash(lot, row["product_name"])[2:])
        # an edited maker has no address on the register, so its name stands in for it
        db_owner = row["maker"] if row["maker"] != maker else maker
        fields = [
            ("maker", db_owner, maker),
            ("product_name", row["product_name"], row["product_name"] if sheet == docs else "un autre nom"),
            ("product_ref", row["product_ref"], ref.rstrip(b"\0").decode()),
            ("quantity", row["quantity"], quantity),
            ("expiry", row["expiry"], codes.expiry_day(expiry)),
            ("docs_hash", row["docs_hash"], hex32(docs)),
            ("boxes", hex32(db_root), hex32(root)),
        ]
        differences = [{"field": f, "db": d, "chain": c} for f, d, c in fields if d != c]
        return {
            "ok": not differences,
            "differences": differences,
            "db_hash": codes.lot_hash(b32(lot), b32(row["product_ref"]), row["quantity"], db_expiry, db_root,
                                      sheet if row["docs_hash"] == hex32(docs) else bytes.fromhex(row["docs_hash"][2:]))
            if row["maker"] == maker else "0x" + keccak(text=f"{lot}:{row['maker']}").hex(),
            "chain_hash": codes.lot_hash(b32(lot), ref, quantity, expiry, root, docs),
        }

    def tamper(self):
        """What a dishonest administrator would do: edit the database directly."""
        with self.lock:
            self.db.execute("UPDATE lots SET expiry = date(expiry, '+1 year') WHERE lot = 'L-042'")

    # box verification

    def _box(self, serial):
        box = self.db.execute("SELECT * FROM boxes WHERE serial = ?", (serial,)).fetchone()
        lot = box and self.lot_view(box["lot"])
        return (box, lot) if lot else (None, None)

    def _answer(self, status, lot=None, **extra):
        title, message = MESSAGES[status]
        if status == "rappele":
            message = f"{message} Motif : {lot['recall_reason']}"
        return {"status": status, "title": title, "message": message, "lot": lot, **extra}

    def _status_without_code(self, lot):
        if not lot:
            return "inconnu"
        if lot["recalled"]:
            return "rappele"
        if self.chain.contract.functions.getLot(b32(lot["lot"])).call()[2] < time.time():
            return "perime"
        return None

    @locked
    def look(self, serial):
        """A scan of the public QR. It can be photocopied, so it never says authentic."""
        _, lot = self._box(serial)
        return self._answer(self._status_without_code(lot) or "code_connu", lot)

    def verify(self, serial, code, city, request_id=None):
        with self.lock:
            # a browser that lost the answer asks again: give the same one, don't count a second scan
            if (serial, request_id) in self.answers:
                return self.answers[serial, request_id]
            at = self.clock()
            box, lot = self._box(serial)
            answer = self._verify(serial, code, at, box, lot)
            if answer["status"] != "bloque":
                self.db.execute("INSERT INTO scans (serial, at, kind, city, result) VALUES (?, ?, 'client', ?, ?)",
                                (serial, at, city, answer["status"]))
                if box:
                    alerts.after_scan(self.db, serial, at, city)
            if request_id and answer["status"] != "indisponible":
                self.answers[serial, request_id] = answer
                while len(self.answers) > 100:
                    del self.answers[next(iter(self.answers))]
            return answer

    def _wrong_attempts(self, serial, at):
        return self.db.execute("SELECT COUNT(*) FROM scans WHERE serial = ? AND result = 'code_faux' AND at > ?",
                               (serial, at - LOCK_SECONDS)).fetchone()[0]

    def _verify(self, serial, code, at, box, lot):
        status = self._status_without_code(lot)
        if status:  # unknown, recalled and expired are shown whatever the code is
            return self._answer(status, lot)
        wrong = self._wrong_attempts(serial, at)
        if wrong >= MAX_ATTEMPTS:
            return self._answer("bloque", lot)
        secret = codes.normalise(code)
        if hex32(codes.commitment(serial, secret)) != box["commitment"]:
            return self._answer("code_faux", lot, attempts_left=MAX_ATTEMPTS - wrong - 1)

        activate = self.chain.contract.functions.activateBox(
            b32(box["lot"]), b32(serial), codes.preimage(serial, secret), json.loads(box["proof"]))
        try:
            if self.chain.contract.functions.activatedAt(b32(box["lot"]), b32(serial)).call():
                return self._already_used(serial, at, box, lot)
            # shortcut: a block that stops between this check and the send leaves the transaction pending.
            self.chain.send("pharmacie", activate)
        except ContractCustomError as error:
            if self.chain.error_name(error) == "NoPharmacyStock":
                alerts.raise_alert(
                    self.db, "non_distribue", serial, at,
                    f"Règle « jamais arrivée en pharmacie » : le code de la boîte {serial} est juste, mais les "
                    f"pharmacies n'ont pas reçu assez de boîtes du lot {box['lot']}.")
                return self._answer("non_distribue", lot)
            return self._answer("inconnu", lot)  # the proof in the database does not match the chain
        except (Halted, TimeExhausted, OSError):
            return self._answer("indisponible", lot)
        return self._answer("authentique", lot)

    def _already_used(self, serial, at, box, lot):
        when = self.chain.contract.functions.activatedAt(b32(box["lot"]), b32(serial)).call()
        first = self.db.execute("SELECT city FROM scans WHERE serial = ? AND result = 'authentique' ORDER BY at LIMIT 1",
                                (serial,)).fetchone()
        date = datetime.fromtimestamp(when, timezone.utc).strftime("%d/%m/%Y")
        city = first["city"] if first else None
        alerts.raise_alert(
            self.db, "code_reutilise", serial, at,
            f"Règle « code réutilisé » : le code secret de la boîte {serial} a déjà servi le {date}"
            f"{f' à {city}' if city else ''}. Une copie de l'étiquette est probable.")
        return self._answer("deja_utilise", lot, first_activation={"date": date, "city": city})

    @locked
    def pharmacy_look(self, org, serial):
        """What the pharmacist sees about a box. Records nothing: their screen rereads it."""
        box, lot = self._box(serial)
        if not box:
            return self._answer("inconnu")
        address = self.chain.accounts[org].address
        # pharmacies cannot ship, so a non-zero balance means "has received this lot"
        received = self.chain.contract.functions.balanceOf(b32(box["lot"]), address).call() > 0
        activated = self.chain.contract.functions.activatedAt(b32(box["lot"]), b32(serial)).call() > 0
        status = self._status_without_code(lot) or "code_connu"
        return self._answer(status, lot, lot_received=received, activated=activated)

    def pharmacy_check(self, org, serial):
        """The pharmacist looks a box up. It does not use the box."""
        with self.lock:
            at = self.clock()
            answer = self.pharmacy_look(org, serial)
            box, _ = self._box(serial)
            if not box:
                return answer
            address = self.chain.accounts[org].address
            status, received = answer["status"], answer["lot_received"]
            self.db.execute("INSERT INTO scans (serial, at, kind, city, result) VALUES (?, ?, 'pharmacie', NULL, ?)",
                            (serial, at, status))
            if not received:
                alerts.raise_alert(
                    self.db, "pharmacie_sans_lot", serial, at,
                    f"Règle « pharmacie sans ce lot » : la boîte {serial} a été présentée à "
                    f"{self._names()[address][1]}, qui n'a jamais reçu le lot {box['lot']}.")
            alerts.after_scan(self.db, serial, at, None)
            return answer

    @locked
    def all_alerts(self):
        return [dict(r) for r in self.db.execute("SELECT rule, serial, at, explanation FROM alerts ORDER BY id DESC")]
