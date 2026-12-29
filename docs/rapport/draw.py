"""Draws architecture.svg and sequence-verification.svg in the project's colours."""
from html import escape
from pathlib import Path

HERE = Path(__file__).parent
INK, SOFT, LINE, PAPER, OK = "#12235a", "#465277", "#b8c1d1", "#f3f6fa", "#0a6847"


def text(x, y, value, size=16, weight=400, fill=INK, anchor="middle"):
    return (f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{fill}" '
            f'text-anchor="{anchor}">{escape(value)}</text>')


def box(x, y, w, h, name, sub="", fill="#fff", stroke=INK):
    out = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="{fill}" stroke="{stroke}" stroke-width="1.5"/>'
    out += text(x + w / 2, y + (h / 2 + 6 if not sub else h / 2 - 3), name, 17, 700)
    return out + (text(x + w / 2, y + h / 2 + 19, sub, 13, fill=SOFT) if sub else "")


def arrow(points, dashed=False):
    d = "M" + " L".join(f"{x} {y}" for x, y in points)
    dash = ' stroke-dasharray="6 4"' if dashed else ""
    return f'<path d="{d}" fill="none" stroke="{SOFT}" stroke-width="1.5" marker-end="url(#a)"{dash}/>'


def svg(name, title, desc, w, h, body):
    (HERE / name).write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" '
        f'aria-labelledby="t d" font-family="Archivo, \'Source Sans 3\', sans-serif">\n<title id="t">{escape(title)}</title>\n'
        f'<desc id="d">{escape(desc)}</desc>\n<defs><marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" '
        f'markerHeight="8" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="{SOFT}"/></marker></defs>\n'
        f'<rect width="{w}" height="{h}" fill="#fff"/>\n' + "\n".join(body) + "\n</svg>\n")


body = [text(32, 40, "Architecture de la démonstration : tout tient sur un PC", 22, 800, anchor="start"),
        arrow([(230, 148), (348, 148)]), text(289, 138, "HTTP local", 13, fill=SOFT),
        arrow([(470, 188), (470, 260)]), arrow([(590, 148), (708, 148)]), text(649, 138, "JSON-RPC", 13, fill=SOFT),
        box(40, 108, 190, 80, "Navigateur", "écrans métier et client"),
        box(350, 108, 240, 80, "Serveur AuthLot", "FastAPI + interface React"),
        box(350, 262, 240, 80, "Base SQLite", "fiches, preuves, scans", PAPER),
        f'<rect x="710" y="70" width="410" height="290" rx="8" fill="{PAPER}" stroke="{LINE}" stroke-width="1.5"/>',
        text(915, 98, "4 nœuds Besu (QBFT), contrat AuthLot", 15, 700)]
for i, name in enumerate(["Fabricant", "Distributeur", "Pharmacies", "Régulateur (simulé)"]):
    body.append(box(726 + 196 * (i % 2), 116 + 96 * (i // 2), 182, 76, name, f"port {8545 + i}"))
body += [text(915, 332, "3 signatures sur 4 valident un bloc", 14, fill=SOFT),
         text(32, 392, "Le serveur utilise un nœud à la fois et passe au suivant s'il ne répond plus. "
                       "Dans la démonstration, il détient les clés de toutes les organisations.", 14, fill=SOFT, anchor="start")]
svg("architecture.svg", "Architecture d'AuthLot",
    "Le navigateur parle au serveur AuthLot, qui lit SQLite et écrit sur 4 nœuds Besu.", 1152, 420, body)

actors = [(110, "Client"), (380, "Serveur AuthLot"), (660, "Base SQLite"), (940, "Contrat sur le registre")]
body = [text(32, 40, "Vérification d'une boîte", 22, 800, anchor="start")]
for x, name in actors:
    body += [f'<line x1="{x}" y1="112" x2="{x}" y2="640" stroke="{LINE}" stroke-width="1.5" stroke-dasharray="4 4"/>',
             box(x - 100, 64, 200, 48, name)]
steps = [(0, 1, "numéro de série (QR)", False), (1, 2, "cherche la boîte et le lot", False),
         (1, 0, "« Code connu », rien n'est prouvé", True), (0, 1, "code secret gratté, ville (facultative)", False),
         (1, 2, "compare l'empreinte du code", False), (1, 3, "activateBox(lot, boîte, préimage, preuve)", False),
         (3, 3, "lot valide, preuve juste, jamais activée, stock pharmacie", False),
         (3, 1, "BoxActivated, signé par au moins 3 nœuds sur 4", True), (1, 2, "enregistre le scan", False),
         (1, 0, "« Authentique »", True)]
y = 160
for a, b, label, reply in steps:
    xa, xb = actors[a][0], actors[b][0]
    if a == b:
        body += [arrow([(xa, y - 12), (xa + 36, y - 12), (xa + 36, y + 8), (xa + 2, y + 8)]),
                 text(xa - 12, y + 3, label, 13, anchor="end")]
    else:
        body += [arrow([(xa, y), (xb, y)], reply),
                 text((xa + xb) / 2, y - 8, label, 14, 700 if label == "« Authentique »" else 400,
                      OK if label == "« Authentique »" else INK)]
    y += 50
svg("sequence-verification.svg", "Vérification d'une boîte",
    "Le QR montre un code connu ; le code secret déclenche l'activation unique de la boîte sur le registre.",
    1090, 660, body)
