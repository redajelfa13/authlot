"""Printable labels: public QR (serial only) and the secret code to put under the scratch area."""

from io import BytesIO

import segno
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

from .seal import rosette

COLUMNS, ROWS = 3, 8


def _define_seal(page, fingerprint: str):
    """One reusable drawing of the lot's rosette, shared by all its labels."""
    page.beginForm("seal", -100, -100, 100, 100)
    page.setStrokeColorRGB(0.07, 0.14, 0.35)
    for ring in rosette(fingerprint):
        page.setLineWidth(ring["width"])
        path = page.beginPath()
        path.moveTo(*ring["points"][0])
        for point in ring["points"][1:]:
            path.lineTo(*point)
        path.close()
        page.drawPath(path)
    page.endForm()


def pdf(lot: str, product: str, codes: list[tuple[str, str]], base_url: str, fingerprint: str) -> bytes:
    out = BytesIO()
    page = canvas.Canvas(out, pagesize=A4, pageCompression=0)
    width, height = A4[0] / COLUMNS, A4[1] / ROWS
    _define_seal(page, fingerprint)
    for i, (serial, secret) in enumerate(codes):
        if i and i % (COLUMNS * ROWS) == 0:
            page.showPage()
        slot = i % (COLUMNS * ROWS)
        x, y = (slot % COLUMNS) * width, A4[1] - (slot // COLUMNS + 1) * height
        png = BytesIO()
        segno.make(f"{base_url}/b/{serial}", error="m").save(png, kind="png", scale=4, border=2)
        png.seek(0)
        page.drawImage(ImageReader(png), x + 3 * mm, y + 8 * mm, 24 * mm, 24 * mm)
        page.saveState()
        page.translate(x + 62 * mm, y + 17 * mm)
        page.scale(0.07 * mm, 0.07 * mm)
        page.doForm("seal")
        page.restoreState()
        page.setFont("Helvetica-Bold", 7)
        page.drawString(x + 29 * mm, y + 27 * mm, product[:22])
        page.setFont("Helvetica", 7)
        page.drawString(x + 29 * mm, y + 23 * mm, f"Lot {lot}  {serial}")
        page.drawString(x + 29 * mm, y + 15 * mm, "Grattez :")
        page.setFont("Courier-Bold", 9)
        page.drawString(x + 29 * mm, y + 11 * mm, " ".join(secret[j : j + 4] for j in (0, 4, 8)))
    page.save()
    return out.getvalue()
