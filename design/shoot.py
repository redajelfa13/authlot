"""Screenshots of the mockups into docs/design/. No server and no internet: files are served by the browser hook."""

import mimetypes
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "design"
STATES = {"authentique": "1-authentique", "utilise": "2-deja-utilise", "rappele": "3-rappele"}
# shortcut: reuse the Chromium already on this PC, one build behind; `playwright install chromium` elsewhere
LOCAL = Path.home() / ".cache/ms-playwright/chromium_headless_shell-1255/chrome-headless-shell-linux64/chrome-headless-shell"


def serve(route):
    path = (ROOT / urlsplit(route.request.url).path.lstrip("/")).resolve()
    if not path.is_relative_to(ROOT / "frontend") and not path.is_relative_to(ROOT / "design"):
        return route.abort()
    kind = "text/javascript" if path.suffix == ".js" else mimetypes.guess_type(path.name)[0]
    route.fulfill(path=path, content_type=kind)


with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=LOCAL if LOCAL.exists() else None)

    def shot(direction, state, name, width, height, scale, full=False):
        page = browser.new_page(viewport={"width": width, "height": height}, device_scale_factor=scale)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.route("http://mock/**", serve)
        page.goto(f"http://mock/design/mockups.html?dir={direction}&state={state}")
        page.wait_for_selector("body[data-ready]", timeout=15000)
        page.screenshot(path=OUT / name, full_page=full)
        assert not errors, errors
        page.close()

    OUT.mkdir(parents=True, exist_ok=True)
    for direction, label in (("a", "A-certificat"), ("b", "B-etiquette")):
        for state, suffix in STATES.items():
            shot(direction, state, f"{label}-{suffix}.png", 360, 740, 2)
        shot(direction, "sceau", f"{label}-4-sceau-modifie.png", 1280, 720, 1)
    shot("b", "utilise", "B-etiquette-page-entiere.png", 360, 740, 2, full=True)
    shot("a", "utilise", "A-certificat-page-entiere.png", 360, 740, 2, full=True)

    # one sheet per direction: the three states side by side
    for label in ("A-certificat", "B-etiquette"):
        page = browser.new_page(viewport={"width": 1160, "height": 780})
        import base64

        images = "".join(
            f'<img width="360" src="data:image/png;base64,{base64.b64encode((OUT / f"{label}-{s}.png").read_bytes()).decode()}">'
            for s in STATES.values()
        )
        page.set_content(f'<body style="margin:0;background:#5b6070;display:flex;gap:20px;padding:20px">{images}')
        page.screenshot(path=OUT / f"{label}-planche.png")
        page.close()
    browser.close()
print(*sorted(f.name for f in OUT.glob("*.png")), sep="\n")
