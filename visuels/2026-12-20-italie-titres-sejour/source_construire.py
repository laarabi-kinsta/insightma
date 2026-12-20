#!/usr/bin/env python3
"""Assemble le tableau le1 (HTML autonome) et le rend en PNG 1080x1350 avec Chrome."""
import base64, json, sys
from pathlib import Path
from playwright.sync_api import sync_playwright

ICI = Path(__file__).resolve().parent
POLICE = Path("/home/claude/laarabi-kinsta/insightma/visuels/gabarits/fonts/WorkSans-wght.ttf")
DRAPEAUX = ICI / "npm/package/flags/1x1"

# Données : Istat via Asharq Bloomberg (infographie fournie par l'utilisateur)
MOTIFS = [
    ("Famille", "regroupement familial", (52.7, 39.2, 34.7)),
    ("Travail", None, (23.7, 15.9, 24.8)),
    ("Asile et protection", None, (18.4, 30.5, 26.1)),
    ("Études", None, (2.7, 2.4, 9.6)),
    ("Autres motifs", None, (2.5, 12.0, 4.8)),
]
TOTAUX = (44549, 32235, 22592)
MAX_BARRE = 60.0  # 60 % = barre pleine

# Contrôles : chaque colonne fait 100 %, le total fait ~99 000
for i in range(3):
    s = round(sum(m[2][i] for m in MOTIFS), 1)
    assert s == 100.0, (i, s)
assert 99000 <= sum(TOTAUX) < 100000, sum(TOTAUX)


def b64(p: Path, mime: str) -> str:
    return f"data:{mime};base64," + base64.b64encode(p.read_bytes()).decode()


def pct(v: float) -> str:
    return f"{v:.1f}".replace(".", ",")


lignes = []
for nom, sous, vals in MOTIFS:
    lab = nom + (f"<small>{sous}</small>" if sous else "")
    cells = []
    for i, v in enumerate(vals):
        cls = "v ma" if i == 0 else "v"
        w = round(v / MAX_BARRE * 100, 1)
        cells.append(f'<td class="{cls}">{pct(v)}<span>%</span><b class="barre"><i style="width:{w}%"></i></b></td>')
    lignes.append(f'<tr class="m"><td class="l">{lab}</td>{"".join(cells)}</tr>')

marques = json.loads((ICI / "marques.json").read_text())
html = (ICI / "tableau.html").read_text(encoding="utf-8")
for k, v in {
    "{{POLICE}}": b64(POLICE, "font/ttf"),
    "{{WM}}": marques["wm"],
    "{{MW}}": marques["mw"],
    "{{MA}}": b64(DRAPEAUX / "ma.svg", "image/svg+xml"),
    "{{EG}}": b64(DRAPEAUX / "eg.svg", "image/svg+xml"),
    "{{TN}}": b64(DRAPEAUX / "tn.svg", "image/svg+xml"),
    "{{MOTIFS}}": "\n  ".join(lignes),
}.items():
    assert k in html, k
    html = html.replace(k, v)

out_html = ICI / "le1-italie-titres-sejour-2025.html"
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
      const r = id => document.getElementById(id).getBoundingClientRect();
      const t = r('titre'), s = r('sous'), tab = r('tab');
      const pied = document.querySelector('.pied').getBoundingClientRect();
      const tri = document.querySelector('.tri').getBoundingClientRect();
      return {police: document.fonts.check('900 58px "Work Sans"'),
        titre_bas: Math.round(t.bottom), tri_haut: Math.round(tri.top),
        lignes_titre: Math.round(t.height / (58*0.98)),
        sous_bas: Math.round(s.bottom), tab_haut: Math.round(tab.top), tab_bas: Math.round(tab.bottom),
        pied_haut: Math.round(pied.top)};
    }""")
    page.screenshot(path=str(ICI / "le1-italie-titres-sejour-2025.png"))
    nav.close()
infos["erreurs_js"] = erreurs
print(json.dumps(infos))
