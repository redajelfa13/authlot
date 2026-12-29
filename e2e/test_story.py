"""The demo story (brief, section 6) in a real browser, on the running 4-node network.

Run with ./e2e/run.sh. It resets the demo, stops and restarts nodes, and writes docs/screens/.
Nothing may leave the PC: any request to another host fails the test.
"""

import json
import os
import re
import subprocess
import time
import urllib.request
from pathlib import Path
from urllib.parse import urlsplit

import pytest
from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
SHOTS = ROOT / "docs" / "screens"
if os.environ.get("BROWSER") == "firefox":
    SHOTS = ROOT / "data" / "screens-firefox"  # checked, not committed
    SHOTS.mkdir(parents=True, exist_ok=True)
APP = "http://127.0.0.1:8000"
# shortcut: reuse the Chromium already on this PC; `playwright install chromium` elsewhere
ENGINE = os.environ.get("BROWSER", "chromium")  # the demo may run in Firefox
LOCAL = Path.home() / ".cache/ms-playwright/chromium_headless_shell-1255/chrome-headless-shell-linux64/chrome-headless-shell"
outside, problems = [], []


def compose(*args):
    subprocess.run(["docker", "compose", "-f", str(ROOT / "chain/docker-compose.yml"), *args], check=True, capture_output=True)


@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as p:
        b = p.firefox.launch() if ENGINE == "firefox" else p.chromium.launch(executable_path=LOCAL if LOCAL.exists() else None)
        yield b
        b.close()
    compose("start")


def open_page(browser, width=1920, height=1080, scale=1, **options):
    context = browser.new_context(viewport={"width": width, "height": height}, device_scale_factor=scale,
                                  accept_downloads=True, locale="fr-FR", timezone_id="Africa/Casablanca", **options)

    def guard(route):
        if urlsplit(route.request.url).hostname in ("127.0.0.1", "mock"):
            return route.continue_()
        outside.append(route.request.url)
        route.abort()

    context.route(re.compile(r"^https?://"), guard)
    page = context.new_page()
    page.set_default_timeout(60_000)
    page.on("pageerror", lambda e: problems.append(str(e)))
    page.on("requestfailed", lambda r: print(f"\nrequest failed: {r.method} {r.url}: {r.failure}"))
    return page


# The repository is public: screenshots never show a secret code.
MASK = (
    "[data-testid=secret]{color:transparent!important;position:relative}"
    "[data-testid=secret]::after{content:'•••• •••• ••••';position:absolute;color:#12235a}"
    "#code{-webkit-text-security:disc}"
)


def shot(page, name, **options):
    page.evaluate("document.fonts.ready")
    for frame in page.frames:
        frame.add_style_tag(content=MASK)
    page.wait_for_timeout(1100)  # the seal closes in 0.9 s
    page.screenshot(path=SHOTS / f"{name}.png", **options)


def big_word(locator, pixels):
    """The status must read at arm's length: a build step once dropped its font silently."""
    size, weight, width, rtl = locator.evaluate(
        "e => { const s = getComputedStyle(e); return [parseFloat(s.fontSize), +s.fontWeight, parseFloat(s.fontStretch), s.direction === 'rtl'] }")
    assert size >= pixels and weight >= 700, f"status word is {size}px at weight {weight}"
    assert rtl or width < 90, "status word lost its condensed width"


def phone(page):
    return page.frame_locator("iframe[title='Téléphone du client']")


def status(frame, name):
    expect(frame.locator(f"main[data-status='{name}']")).to_be_visible(timeout=60_000)


def scratch(page, label):
    """Rubs the coating with the mouse until the code shows."""
    canvas = label.get_by_test_id("scratch")
    canvas.scroll_into_view_if_needed()
    box = canvas.bounding_box()
    page.mouse.move(box["x"] + 4, box["y"] + 8)
    page.mouse.down()
    for row in (8, 22, 36):
        page.mouse.move(box["x"] + 4, box["y"] + row, steps=2)
        page.mouse.move(box["x"] + box["width"] - 4, box["y"] + row, steps=30)
    page.mouse.up()
    expect(canvas).to_be_hidden()


def submit_scratched(frame):
    frame.get_by_role("button", name="Recopier le code gratté (démo)").click()
    frame.get_by_role("button", name="Vérifier le code").click()


def test_the_demo_story(browser):
    for old in SHOTS.glob("*.png"):
        old.unlink()
    page = open_page(browser)
    page.goto(f"{APP}/demo")
    page.get_by_role("button", name="Réinitialiser la démo").click()
    expect(page.get_by_text("Démonstration réinitialisée.")).to_be_visible(timeout=90_000)
    expect(page.get_by_role("cell", name="L-042", exact=True)).to_be_visible()
    shot(page, "01-demo-depart")

    # steps 1 to 3 with a new lot: register, ship, receive twice, check one box
    page.get_by_label("Numéro de lot", exact=True).fill("L-100")
    page.get_by_label("Produit", exact=True).fill("Solvéane Lait après-soleil")
    page.get_by_label("Référence", exact=True).fill("AFTERSUN")
    page.get_by_label("Boîtes", exact=True).fill("3")
    page.get_by_label("Péremption", exact=True).fill("2028-01-31")
    page.get_by_role("button", name="Enregistrer le lot").click()
    with page.expect_download() as download:
        page.get_by_role("link", name="Télécharger les étiquettes du lot L-100").click()
    pdf = Path(download.value.path()).read_bytes()
    codes = [c.decode().replace(" ", "") for c in
             re.findall(rb"\(([2-9A-HJKMNP-Z]{4} [2-9A-HJKMNP-Z]{4} [2-9A-HJKMNP-Z]{4})\)", pdf)]
    assert len(codes) == 3
    shot(page, "02-fabricant-lot-cree")

    def ship(lot, to, quantity):
        page.get_by_label("Lot", exact=True).select_option(lot)
        page.get_by_label("Destinataire", exact=True).select_option(to)
        page.get_by_label("Quantité", exact=True).fill(str(quantity))
        page.get_by_role("button", name="Expédier").click()
        expect(page.get_by_text(re.compile(f"{quantity} boîtes du lot {lot} envoyées"))).to_be_visible()

    ship("L-100", "distributeur", 3)
    page.get_by_role("button", name="Distributeur", exact=True).click()
    page.get_by_role("button", name="Réceptionner 3 boîtes").click()
    expect(page.get_by_text("3 boîtes du lot L-100 réceptionnées.")).to_be_visible()
    ship("L-100", "pharmacie", 3)
    shot(page, "03-distributeur")
    page.get_by_role("button", name="Pharmacien", exact=True).click()
    page.get_by_role("button", name="Réceptionner 3 boîtes").click()
    expect(page.get_by_text("3 boîtes du lot L-100 réceptionnées.")).to_be_visible()
    page.get_by_label("Numéro de série", exact=True).fill("L042-0017")
    page.get_by_role("button", name="Contrôler").click()
    expect(page.get_by_test_id("check-result")).to_contain_text("Lot reçu par votre pharmacie")
    expect(page.get_by_test_id("check-result")).to_contain_text("Pas encore utilisée")
    shot(page, "04-pharmacien-controle")

    # step 4: scan, scratch, authentic
    genuine = page.get_by_role("article", name="Boîte authentique")
    genuine.get_by_role("button", name="Scanner", exact=True).click()
    status(phone(page), "code_connu")
    shot(page, "05-client-code-connu")
    scratch(page, genuine)
    submit_scratched(phone(page))
    status(phone(page), "authentique")
    expect(phone(page).locator(".foil.closing")).to_be_visible()
    assert phone(page).locator(".seal-ring").evaluate("e => getComputedStyle(e).boxShadow") == "none"
    big_word(phone(page).locator("main h1"), 40)
    # the pharmacist's check, still on screen, follows what the customer just did
    expect(page.get_by_test_id("check-result")).to_contain_text("Déjà vérifiée par un client", timeout=15_000)
    shot(page, "06-client-authentique")

    # step 5: the copy, in Agadir (keyboard alternative to scratching)
    copy = page.get_by_role("article", name="Boîte copiée")
    copy.get_by_role("button", name="Scanner", exact=True).click()
    status(phone(page), "code_connu")
    copy.get_by_role("button", name="Découvrir le code sans gratter").press("Enter")
    submit_scratched(phone(page))
    status(phone(page), "deja_utilise")
    expect(phone(page).locator(".why")).to_contain_text("Première vérification : ")
    expect(phone(page).locator(".why")).to_contain_text(", Fès")
    expect(phone(page).locator(".why")).to_contain_text("Cette vérification : ")
    expect(phone(page).locator(".why")).to_contain_text(", Agadir")
    expect(phone(page).locator(".why")).to_contain_text("Une de ces deux boîtes est peut-être une copie.")
    expect(page.get_by_text(re.compile("Règle « code réutilisé »"))).to_be_visible()
    page.get_by_text(re.compile("Règle « code réutilisé »")).scroll_into_view_if_needed()
    shot(page, "07-client-deja-utilise-et-alertes")

    # step 6: recall
    page.get_by_role("button", name="Fabricant", exact=True).click()
    row = page.get_by_role("row").filter(has=page.get_by_role("cell", name="L-042", exact=True))
    row.get_by_role("button", name="Rappeler").click()
    row.get_by_placeholder("Motif du rappel").fill("Filtre UV non conforme (donnée de démo)")
    row.get_by_role("button", name="Confirmer le rappel (définitif)").click()
    expect(row).to_contain_text("Rappelé")
    genuine.get_by_role("button", name="Scanner", exact=True).click()
    status(phone(page), "rappele")
    shot(page, "08-client-rappele")
    page.get_by_role("button", name="Explorateur", exact=True).click()
    expect(page.get_by_role("cell", name="Lot rappelé")).to_be_visible()
    shot(page, "09-explorateur")

    # step 7: the database is altered
    page.get_by_role("button", name="Altérer la base de données").click()
    expect(page.get_by_role("heading", name="Le sceau ne correspond plus au registre")).to_be_visible()
    expect(page.get_by_text("Un seul champ a été modifié : la date de péremption.")).to_be_visible()
    big_word(page.get_by_role("heading", name="Le sceau ne correspond plus au registre"), 30)
    seals = [page.get_by_role("img", name=n) for n in ("Sceau enregistré", "Sceau de la base de données")]
    assert seals[0].inner_html() != seals[1].inner_html()
    shot(page, "10-sceau-modifie")
    page.get_by_role("button", name="Revenir à l’écran").click()

    # step 8: one node is stopped from the network screen, a box of the other lot is still verified
    page.get_by_role("button", name="Réseau", exact=True).click()
    summary = page.get_by_test_id("network-summary")
    expect(summary).to_contain_text("4 nœuds sur 4")
    page.get_by_role("button", name="Arrêter le nœud Régulateur (simulé)").click()
    expect(summary).to_contain_text("3 nœuds sur 4 : le service continue")
    page.get_by_role("button", name="Arrêter le nœud Pharmacies").click()
    expect(page.get_by_text(re.compile("est déjà arrêté ou redémarre"))).to_be_visible()
    expect(summary).to_contain_text("3 nœuds sur 4")
    shot(page, "11-reseau-un-noeud-arrete")
    phone_page = open_page(browser, 360, 740, 2)
    phone_page.goto(f"{APP}/b/L100-0001?ville=Fès")
    phone_page.get_by_label("Code secret (12 caractères)").fill(codes[0])
    phone_page.get_by_role("button", name="Vérifier le code").click()
    status(phone_page, "authentique")
    shot(phone_page, "12-un-noeud-arrete-authentique")
    page.get_by_role("button", name="Redémarrer le nœud Régulateur (simulé)").click()
    expect(summary).to_contain_text("4 nœuds sur 4", timeout=60_000)  # the node has to start
    compose("stop", "regulateur")  # the reset below must also bring a node back

    started = time.time()
    page.get_by_role("button", name="Réinitialiser la démo").click()
    expect(page.get_by_text("Démonstration réinitialisée.")).to_be_visible(timeout=90_000)
    print(f"\nreset with one node stopped: {time.time() - started:.1f} s")


def test_every_customer_state_and_darija(browser):
    page = open_page(browser, 360, 740, 2)

    def customer(url, state, name, lang="fr"):
        page.goto(f"{APP}{url}{'&' if '?' in url else '?'}lang={lang}")
        status(page, state)
        assert page.evaluate("document.documentElement.scrollWidth") <= 360, f"{name} overflows sideways"
        if state != "loading":
            big_word(page.locator("main h1"), 40)
        shot(page, name)

    assert page.request.post(f"{APP}/api/demo/reset", data={}, timeout=120_000).ok
    boxes = page.request.get(f"{APP}/api/demo/boxes").json()
    genuine, unsold = boxes[0], boxes[2]

    def enter(code, city=""):
        page.locator("#code").fill(code)
        page.locator("#city").select_option(city)
        page.locator("button[type=submit]").click()

    customer("/client", "empty", "20-etat-vide")
    customer(f"/b/{genuine['serial']}", "code_connu", "21-etat-code-connu")
    wrong = ("B" if genuine["code"][0] == "A" else "A") + genuine["code"][1:]
    enter(wrong)
    status(page, "code_faux")
    shot(page, "22-etat-code-faux")
    for _ in range(4):
        with page.expect_response(re.compile("/verify")):
            enter(wrong)
    with page.expect_response(re.compile("/verify")):
        enter(wrong)
    status(page, "bloque")
    shot(page, "23-etat-trop-d-essais")
    # a slow check says so while it waits
    held = []
    page.route("**/verify", lambda route: held.append(route))
    customer(f"/b/{unsold['serial']}", "code_connu", "tmp")
    enter(unsold["code"])
    expect(page.get_by_role("button", name="Vérification en cours")).to_be_visible()
    shot(page, "29-etat-verification-en-cours")
    held[0].continue_()
    status(page, "non_distribue")
    page.unroute("**/verify")
    customer("/b/L042-9999", "inconnu", "24-etat-inconnu")
    customer("/b/L009-0001", "perime", "25-etat-perime")
    customer(f"/b/{unsold['serial']}", "code_connu", "tmp")
    enter(unsold["code"])
    status(page, "non_distribue")
    shot(page, "26-etat-jamais-arrive")

    # darija, right to left: a lot with its own box so the wrong attempts above do not block it
    page.request.post(f"{APP}/api/demo/reset", data={}, timeout=90_000)
    customer(f"/b/{genuine['serial']}?ville=F%C3%A8s", "code_connu", "30-darija-code-connu", "ar")
    assert page.locator("main").get_attribute("dir") == "rtl"
    enter(genuine["code"], "Fès")
    status(page, "authentique")
    shot(page, "31-darija-authentique")
    shot(page, "31-darija-authentique-page-entiere", full_page=True)
    customer(f"/b/{genuine['serial']}", "code_connu", "tmp", "ar")
    enter(genuine["code"], "Agadir")
    status(page, "deja_utilise")
    shot(page, "32-darija-deja-utilise")
    customer("/b/L031-0001", "rappele", "33-darija-rappele", "ar")
    (SHOTS / "tmp.png").unlink()

    # loading, and a server that does not answer (both simulated in the browser)
    held = []
    page.route("**/api/box/L042-0001", lambda route: held.append(route))
    page.goto(f"{APP}/b/L042-0001?lang=fr")
    status(page, "loading")
    shot(page, "27-etat-chargement")
    page.route("**/api/box/L042-0001", lambda route: route.abort())  # the retries fail too
    held[0].abort()
    status(page, "indisponible")


def test_staff_screens_and_small_projector(browser):
    page = open_page(browser, 1280, 720)
    assert page.request.post(f"{APP}/api/demo/reset", data={}, timeout=90_000).ok
    page.goto(f"{APP}/")
    expect(page.get_by_role("img", name="Sceau du lot L-042")).to_be_visible()
    shot(page, "41-accueil")
    page.goto(f"{APP}/demo")
    page.get_by_role("article", name="Boîte authentique").get_by_role("button", name="Scanner", exact=True).click()
    status(phone(page), "code_connu")
    shot(page, "42-demo-1280x720")


def test_halted_network_is_said_plainly(browser):
    page = open_page(browser, 360, 740, 2)
    page.request.post(f"{APP}/api/demo/reset", data={}, timeout=90_000)
    genuine = page.request.get(f"{APP}/api/demo/boxes").json()[0]
    page.goto(f"{APP}/b/{genuine['serial']}?lang=fr")
    status(page, "code_connu")
    compose("stop", "regulateur", "pharmacies")
    time.sleep(35)
    page.locator("#code").fill(genuine["code"])
    page.locator("button[type=submit]").click()
    status(page, "indisponible")
    shot(page, "28-etat-verification-impossible")
    started = time.time()
    assert page.request.post(f"{APP}/api/demo/reset", data={}, timeout=180_000).ok
    print(f"\nreset with two nodes stopped: {time.time() - started:.1f} s")


def test_the_explorer_lists_a_lot_registered_elsewhere(browser):
    page = open_page(browser)
    assert page.request.post(f"{APP}/api/demo/reset", data={}, timeout=120_000).ok
    page.goto(f"{APP}/explorateur")
    expect(page.locator("option", has_text="L-042")).to_have_count(1)
    assert page.request.post(f"{APP}/api/lots", data={
        "as": "fabricant", "lot": "L-300", "product_name": "Solvéane Lait après-soleil", "product_ref": "AFTERSUN",
        "quantity": 1, "expiry": "2028-01-31"}).ok
    expect(page.locator("option", has_text="L-300")).to_have_count(1, timeout=15_000)


SCREENS = ["", "fabricant", "distributeur", "pharmacien", "regulateur", "reseau", "explorateur", "economie",
           "limites", "demo"]


@pytest.mark.parametrize("size,width,height", [("projecteur", 1920, 1080), ("petit-projecteur", 1280, 720),
                                              ("telephone", 360, 740)])
def test_every_screen_fits(browser, size, width, height):
    page = open_page(browser, width, height, 2 if width < 500 else 1)
    wide = []
    for name in SCREENS:
        page.goto(f"{APP}/{name}")
        ready = (page.get_by_role("img", name="Sceau du lot L-042") if name == ""
                 else page.locator("dl dt").first if name == "limites"
                 else page.get_by_role("article").first if name == "demo" else page.locator("table").first)
        expect(ready).to_be_visible()
        page.wait_for_load_state("networkidle") if name not in ("reseau", "demo") else page.wait_for_timeout(2500)
        if page.evaluate("document.documentElement.scrollWidth") > width:
            wide.append(name or "accueil")
        shot(page, f"{size}-{name or 'accueil'}", full_page=True)
    assert wide == [], f"these screens scroll sideways at {width}px: {wide}"


def test_economy_is_calculated_and_reacts(browser):
    page = open_page(browser)
    page.goto(f"{APP}/economie")
    expect(page.get_by_test_id("break-even")).to_have_text("20 clients")
    expect(page.get_by_test_id("arpu")).to_have_text(re.compile(r"1\s351,5 MAD / mois"))
    expect(page.get_by_text("hypothèse de l’équipe").first).to_be_visible()
    page.get_by_label("Coût variable par client", exact=True).fill("300")
    expect(page.get_by_test_id("break-even")).to_have_text("23 clients")


def heights():
    out = []
    for port in (8545, 8546, 8547, 8548):
        body = b'{"jsonrpc":"2.0","method":"eth_blockNumber","params":[],"id":1}'
        request = urllib.request.Request(f"http://127.0.0.1:{port}", body, {"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(request, timeout=3) as response:
                out.append(int(json.load(response)["result"], 16))
        except OSError:
            out.append(None)
    return out


def all_four_in_step():
    """Every node answers, they agree on the height, and it is still growing."""
    end, first = time.time() + 120, None
    while time.time() < end:
        h = heights()
        if None not in h and max(h) - min(h) <= 1:
            first = first or min(h)
            if min(h) >= first + 3:
                return
        time.sleep(1)
    raise AssertionError(f"the 4 nodes did not get back in step: {heights()}")


def test_each_node_can_stop_and_a_new_box_is_still_verified(browser):
    page = open_page(browser, 360, 740, 2)
    assert page.request.post(f"{APP}/api/demo/reset", data={}, timeout=120_000).ok
    labels = page.request.post(f"{APP}/api/lots", data={
        "as": "fabricant", "lot": "L-200", "product_name": "Solvéane Lait après-soleil", "product_ref": "AFTERSUN",
        "quantity": 4, "expiry": "2028-01-31"}).body()
    codes = [c.decode().replace(" ", "") for c in
             re.findall(rb"\(([2-9A-HJKMNP-Z]{4} [2-9A-HJKMNP-Z]{4} [2-9A-HJKMNP-Z]{4})\)", labels)]
    for sender, to in (("fabricant", "distributeur"), ("distributeur", "pharmacie")):
        sent = page.request.post(f"{APP}/api/shipments", data={"as": sender, "lot": "L-200", "to": to, "quantity": 4})
        assert sent.ok, sent.text()
        waiting = [s for s in page.request.get(f"{APP}/api/shipments").json() if s["lot"] == "L-200" and not s["accepted"]]
        assert page.request.post(f"{APP}/api/shipments/{waiting[0]['id']}/accept", data={"as": to}).ok

    for number, node in enumerate(("fabricant", "distributeur", "pharmacies", "regulateur"), 1):
        all_four_in_step()
        compose("stop", node)
        try:
            page.goto(f"{APP}/b/L200-000{number}?lang=fr")
            page.locator("#code").fill(codes[number - 1])
            started = time.time()
            page.locator("button[type=submit]").click()
            status(page, "authentique")
            print(f"\n{node} stopped: box L200-000{number} authentic in {time.time() - started:.1f} s")
        finally:
            compose("start", node)


def test_nothing_left_the_pc_and_no_script_error():
    assert outside == [], outside
    assert problems == [], problems
