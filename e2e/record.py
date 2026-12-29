"""Films the real app at 1920x1080 and writes video/authlot-demo.mp4.

Run with ./e2e/record.sh. The video shows demo secret codes, so it is never committed.
"""

import base64
import os
import re
import shutil
import subprocess
import time
from pathlib import Path

import imageio_ffmpeg
from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
FRAMES = ROOT / "data" / "video-frames"
OUT = ROOT / "video" / "authlot-demo.mp4"
APP = "http://127.0.0.1:8000"
LOCAL = Path.home() / ".cache/ms-playwright/chromium_headless_shell-1255/chrome-headless-shell-linux64/chrome-headless-shell"
PACE = float(os.environ.get("PACE", 1))  # multiplies every pause

OVERLAY = """
() => {
  const add = (id, css) => { const e = document.createElement('div'); e.id = id; e.style.cssText = css; document.body.append(e); return e }
  add('cap', 'position:fixed;left:20px;bottom:18px;width:1180px;z-index:90;background:#12235a;color:#fff;font:700 28px/1.3 "Archivo Variable";padding:14px 22px;border:3px solid #fff;display:none;pointer-events:none')
  add('cur', 'position:fixed;left:-50px;top:0;width:26px;height:26px;z-index:100;border-radius:50%;background:rgba(61,110,245,.45);border:3px solid #12235a;transform:translate(-50%,-50%);pointer-events:none')
  const pad = document.querySelector('.demo-view > div'); if (pad) pad.style.paddingBottom = '130px'
}
"""


def main():
    shutil.rmtree(FRAMES, ignore_errors=True)
    FRAMES.mkdir(parents=True)
    OUT.parent.mkdir(exist_ok=True)
    frames = []
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=LOCAL if LOCAL.exists() else None)
        context = browser.new_context(viewport={"width": 1920, "height": 1080}, locale="fr-FR",
                                      timezone_id="Africa/Casablanca", accept_downloads=True)
        context.route(re.compile(r"^https?://"), lambda r: r.continue_() if "127.0.0.1" in r.request.url else r.abort())
        page = context.new_page()
        page.set_default_timeout(90_000)
        prepare(page)

        cdp = context.new_cdp_session(page)

        def frame(event):
            path = FRAMES / f"{len(frames):06}.jpg"
            path.write_bytes(base64.b64decode(event["data"]))
            frames.append((time.time(), path))
            cdp.send("Page.screencastFrameAck", {"sessionId": event["sessionId"]})

        cdp.on("Page.screencastFrame", frame)
        cdp.send("Page.startScreencast", {"format": "jpeg", "quality": 92, "maxWidth": 1920, "maxHeight": 1080})
        try:
            film(page)
        finally:
            end = time.time()
            cdp.send("Page.stopScreencast")
            subprocess.run(["docker", "compose", "-f", str(ROOT / "chain/docker-compose.yml"), "start"],
                           check=True, capture_output=True)
            browser.close()
    encode(frames, end)


def prepare(page):
    """Off camera: the story starts without L-042, plus a second lot to check while a node is down."""
    api = page.request
    assert api.post(f"{APP}/api/demo/reset", data={"story": True}, timeout=120_000).ok
    pdf = api.post(f"{APP}/api/lots", data={"as": "fabricant", "lot": "L-100", "product_ref": "AFTERSUN",
                                           "product_name": "Solvéane Lait après-soleil", "quantity": 3,
                                           "expiry": "2028-01-31"}).body()
    page.spare_code = re.search(rb"\(([2-9A-HJKMNP-Z]{4} [2-9A-HJKMNP-Z]{4} [2-9A-HJKMNP-Z]{4})\)", pdf)[1].decode()
    for sender, to in (("fabricant", "distributeur"), ("distributeur", "pharmacie")):
        assert api.post(f"{APP}/api/shipments", data={"as": sender, "lot": "L-100", "to": to, "quantity": 3}).ok
        waiting = [s for s in api.get(f"{APP}/api/shipments").json() if s["lot"] == "L-100" and not s["accepted"]]
        assert api.post(f"{APP}/api/shipments/{waiting[0]['id']}/accept", data={"as": to}).ok
    page.goto(f"{APP}/demo")
    expect(page.get_by_role("cell", name="L-100", exact=True)).to_be_visible()
    page.evaluate("document.fonts.ready")
    page.evaluate(OVERLAY)


def film(page):
    wait = lambda seconds: page.wait_for_timeout(seconds * 1000 * PACE)
    at = [960, 540]

    def caption(text):
        page.evaluate("t => { const c = document.getElementById('cap'); c.textContent = t; c.style.display = t ? 'block' : 'none' }", text)

    def point(x, y, steps=22):
        x0, y0 = at
        for i in range(1, steps + 1):
            k = i / steps
            k = k * k * (3 - 2 * k)
            px, py = x0 + (x - x0) * k, y0 + (y - y0) * k
            page.mouse.move(px, py)
            page.evaluate("([x, y]) => { const c = document.getElementById('cur'); c.style.left = x + 'px'; c.style.top = y + 'px' }", [px, py])
            page.wait_for_timeout(18)
        at[:] = x, y

    def show(locator, seconds=0.9):
        locator.wait_for()
        locator.evaluate("e => e.scrollIntoView({behavior: 'smooth', block: 'center'})")
        wait(seconds)

    def click(locator, after=1.2):
        show(locator, 0.7)
        box = locator.bounding_box()
        point(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
        locator.click()
        wait(after)

    def fill(label, text):
        field = page.get_by_label(label, exact=True)
        click(field, 0.1)
        if field.get_attribute("type") in ("date", "number"):
            field.fill(text)
            wait(0.4)
        else:
            field.press_sequentially(text, delay=55 * PACE)

    def tab(name):
        click(page.get_by_role("button", name=name, exact=True), 1.2)

    def card(title, sub, seconds):
        page.evaluate("""([t, s]) => { const d = document.createElement('div'); d.id = 'card';
          d.style.cssText = 'position:fixed;inset:0;z-index:120;background:#12235a;color:#fff;display:flex;flex-direction:column;justify-content:center;padding:0 160px';
          d.innerHTML = '<p style="font:850 76px/1.1 \\'Archivo Variable\\';font-stretch:75%"></p><p style="font:500 34px/1.4 \\'Archivo Variable\\';margin-top:32px"></p>';
          d.children[0].textContent = t; d.children[1].textContent = s; document.body.append(d) }""", [title, sub])
        wait(seconds)
        page.evaluate("document.getElementById('card').remove()")

    def ship(to, quantity):
        lot = page.get_by_label("Lot", exact=True)
        show(lot)
        lot.select_option("L-042")
        page.get_by_label("Destinataire", exact=True).select_option(to)
        fill("Quantité", str(quantity))
        click(page.get_by_role("button", name="Expédier"), 0.3)
        expect(page.get_by_text(re.compile(f"{quantity} boîtes du lot L-042 envoyées"))).to_be_visible()
        wait(2)

    phone = page.frame_locator("iframe[title='Téléphone du client']")
    status = lambda name: expect(phone.locator(f"main[data-status='{name}']")).to_be_visible(timeout=90_000)
    genuine = page.get_by_role("article", name="Boîte authentique")
    copy = page.get_by_role("article", name="Boîte copiée")

    card("Devant une boîte de parapharmacie, le client ne peut pas savoir si elle est authentique.",
         "AuthLot : un registre partagé entre fabricants, distributeurs et pharmacies. Démonstration, marques inventées.", 8)

    caption("1. Le fabricant enregistre le lot L-042 : 500 boîtes de crème solaire.")
    wait(2)
    fill("Numéro de lot", "L-042")
    fill("Produit", "Solvéane Solaire SPF 50")
    fill("Référence", "SUN-50")
    fill("Boîtes", "500")
    fill("Péremption", "2028-06-30")
    click(page.get_by_role("button", name="Enregistrer le lot"), 0.5)
    link = page.get_by_role("link", name="Télécharger les étiquettes du lot L-042")
    show(link, 1)
    caption("Le registre enregistre le lot. Les étiquettes (QR et code secret à gratter) sont produites une seule fois.")
    with page.expect_download():
        click(link, 2)
    wait(2)
    show(page.get_by_role("cell", name="L-042", exact=True), 1)
    caption("Chaque lot a son sceau, dessiné à partir de son empreinte sur le registre.")
    wait(5)
    caption("Le fabricant expédie les 500 boîtes au distributeur.")
    ship("distributeur", 500)

    tab("Distributeur")
    caption("2. Le distributeur réceptionne, puis envoie 100 boîtes à la pharmacie de Fès.")
    click(page.get_by_role("button", name="Réceptionner 500 boîtes"), 2)
    ship("pharmacie", 100)

    tab("Pharmacien")
    caption("3. La pharmacie réceptionne les 100 boîtes et en contrôle une.")
    click(page.get_by_role("button", name="Réceptionner 100 boîtes"), 2)
    fill("Numéro de série", "L042-0017")
    click(page.get_by_role("button", name="Contrôler"), 0.5)
    show(page.get_by_test_id("check-result"), 2)
    wait(3)

    caption("4. Un client achète la boîte 17. Il scanne le code QR : le QR seul ne prouve rien.")
    click(genuine.get_by_role("button", name="Scanner", exact=True), 0.5)
    status("code_connu")
    wait(3.5)
    caption("Il gratte la zone et découvre le code secret.")
    canvas = genuine.get_by_test_id("scratch")
    show(canvas)
    box = canvas.bounding_box()
    point(box["x"] + 6, box["y"] + 8)
    page.mouse.down()
    for row in (8, 22, 36):
        point(box["x"] + 6, box["y"] + row, 6)
        point(box["x"] + box["width"] - 6, box["y"] + row, 26)
    page.mouse.up()
    wait(1.5)
    click(phone.get_by_role("button", name="Recopier le code gratté (démo)"), 1)
    click(phone.get_by_role("button", name="Vérifier le code"), 0.2)
    status("authentique")
    caption("Première vérification de ce code : Authentique. Le sceau se ferme.")
    wait(6)

    caption("5. Une copie de la même boîte, avec les mêmes codes, apparaît à Agadir.")
    click(copy.get_by_role("button", name="Scanner", exact=True), 0.5)
    status("code_connu")
    wait(1.5)
    click(copy.get_by_role("button", name="Découvrir le code sans gratter"), 1)
    click(phone.get_by_role("button", name="Recopier le code gratté (démo)"), 0.8)
    click(phone.get_by_role("button", name="Vérifier le code"), 0.2)
    status("deja_utilise")
    caption("Déjà utilisé : la première vérification a eu lieu à Fès. L’une des deux boîtes est peut-être une copie.")
    wait(7)
    alert = page.get_by_text(re.compile("Règle « code réutilisé »"))
    show(alert, 1)
    caption("Les organisations reçoivent une alerte, avec la règle qui l’a déclenchée.")
    wait(5)

    tab("Fabricant")
    caption("6. Le fabricant rappelle le lot.")
    row = page.get_by_role("row").filter(has=page.get_by_role("cell", name="L-042", exact=True))
    click(row.get_by_role("button", name="Rappeler"), 0.5)
    reason = row.get_by_placeholder("Motif du rappel")
    click(reason, 0.1)
    reason.press_sequentially("Filtre UV non conforme (donnée de démo)", delay=40 * PACE)
    click(row.get_by_role("button", name="Confirmer le rappel (définitif)"), 0.5)
    expect(row).to_contain_text("Rappelé")
    click(genuine.get_by_role("button", name="Scanner", exact=True), 0.5)
    status("rappele")
    caption("Tous les scans suivants disent que le lot est rappelé.")
    wait(5)
    tab("Pharmacien")
    show(page.get_by_text(re.compile("Rappel : retirez de la vente vos .* L-042")), 1)
    caption("La pharmacie voit combien de boîtes retirer de la vente.")
    wait(5)

    caption("7. Quelqu’un modifie directement la base de données de l’application.")
    click(page.get_by_role("button", name="Altérer la base de données"), 0.5)
    expect(page.get_by_role("heading", name="Le sceau ne correspond plus au registre")).to_be_visible()
    wait(3)
    caption("Le sceau change, et le champ modifié est nommé : la date de péremption.")
    wait(8)
    click(page.get_by_role("button", name="Revenir à l’écran"), 1)

    tab("Réseau")
    caption("8. Le registre tourne sur 4 nœuds. Chaque bloc montre qui l’a signé.")
    wait(6)
    click(page.get_by_role("button", name="Arrêter le nœud Pharmacies"), 0.5)
    expect(page.get_by_test_id("network-summary")).to_contain_text("3 nœuds sur 4")
    caption("Un nœud est arrêté. Les trois autres continuent de valider des blocs.")
    wait(9)
    show(genuine, 0.2)
    caption("Une boîte d’un autre lot est vérifiée pendant que le nœud est arrêté.")
    page.evaluate("document.querySelector('iframe').src = '/b/L100-0001?ville=F%C3%A8s'")
    status("code_connu")
    wait(2)
    field = phone.locator("#code")
    click(field, 0.2)
    field.press_sequentially(page.spare_code, delay=90 * PACE)
    click(phone.get_by_role("button", name="Vérifier le code"), 0.2)
    status("authentique")
    caption("Authentique : le service continue avec 3 nœuds sur 4.")
    wait(7)
    click(page.get_by_role("button", name="Redémarrer le nœud Pharmacies"), 0.5)
    expect(page.get_by_test_id("network-summary")).to_contain_text("4 nœuds sur 4")
    caption("Le nœud redémarre et rattrape les blocs.")
    wait(6)
    caption("")
    card("AuthLot", "Le registre prouve ce qui a été enregistré, pas le contenu d’une boîte. "
         "Projet universitaire, EIDIA / UEMF, groupe 6. Entreprises, marques et personnes inventées.", 8)


def encode(frames, end):
    listing = FRAMES / "frames.txt"
    lines = []
    for (at, path), (next_at, _) in zip(frames, frames[1:] + [(end, None)]):
        lines += [f"file '{path.name}'", f"duration {max(next_at - at, 0.001):.3f}"]
    listing.write_text("\n".join(lines + [f"file '{frames[-1][1].name}'"]))
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error", "-f", "concat", "-safe", "0",
                    "-i", str(listing), "-vf", "fps=25,scale=1920:1080,format=yuv420p", "-c:v", "libx264",
                    "-crf", "20", "-movflags", "+faststart", str(OUT)], check=True)
    print(f"{OUT}: {len(frames)} frames, {end - frames[0][0]:.0f} s")
    shutil.rmtree(FRAMES)


if __name__ == "__main__":
    main()
