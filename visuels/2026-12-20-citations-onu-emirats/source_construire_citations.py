#!/usr/bin/env python3
"""Visuel le1 « citation face à citation » (Abdulla / Haigh), rendu PNG 1080x1350 avec Chrome."""
import base64, json
from pathlib import Path
from playwright.sync_api import sync_playwright

ICI = Path(__file__).resolve().parent
POLICE = Path("/home/claude/laarabi-kinsta/insightma/visuels/gabarits/fonts/WorkSans-wght.ttf")
NOM = "le1-citations-onu-emirats-royaume-uni"


def b64(p: Path, mime: str) -> str:
    return f"data:{mime};base64," + base64.b64encode(p.read_bytes()).decode()


marques = json.loads((ICI.parent / "marques.json").read_text())
html = (ICI / "citations.html").read_text(encoding="utf-8")
for k, v in {"{{POLICE}}": b64(POLICE, "font/ttf"), "{{MR}}": marques["mr"],
             "{{ABDULLA}}": b64(ICI / "abdulla.jpg", "image/jpeg"),
             "{{HAIGH}}": b64(ICI / "haigh.jpg", "image/jpeg")}.items():
    assert k in html, k
    html = html.replace(k, v)
out_html = ICI / f"{NOM}.html"
out_html.write_text(html, encoding="utf-8")

with sync_playwright() as p:
    nav = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
    page = nav.new_page(viewport={"width": 1080, "height": 1350}, device_scale_factor=1)
    erreurs = []
    page.on("pageerror", lambda e: erreurs.append(str(e)))
    page.goto(out_html.as_uri(), wait_until="load")
    page.evaluate("document.fonts.ready")
    page.wait_for_timeout(300)
    infos = page.evaluate("""() => {
      const cits = [...document.querySelectorAll('.cit')].map(c => ({deborde: c.scrollHeight > c.clientHeight + 1,
         q_bas: Math.round(c.querySelector('.q').getBoundingClientRect().bottom),
         qui_haut: Math.round(c.querySelector('.qui').getBoundingClientRect().top)}));
      return {police: document.fonts.check('600 31px "Work Sans"'),
        ctx_bas: Math.round(document.getElementById('ctx').getBoundingClientRect().bottom), cits};
    }""")
    page.screenshot(path=str(ICI / f"{NOM}.png"))
    nav.close()
infos["erreurs_js"] = erreurs
print(json.dumps(infos))
