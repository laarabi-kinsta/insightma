#!/usr/bin/env python3
"""Visuel le1 : classement IATA des fonds bloqués (fin octobre 2026), rendu PNG 1080x1350 avec Chrome."""
import base64, json, sys
from pathlib import Path
from playwright.sync_api import sync_playwright

ICI = Path(__file__).resolve().parent
POLICE = Path("/home/claude/laarabi-kinsta/insightma/visuels/gabarits/fonts/WorkSans-wght.ttf")
DRAPEAUX = ICI / "npm/package/flags/1x1"
NOM = "le1-iata-fonds-bloques-2026"

# Données : IATA, communiqué du 9 décembre 2026 (en millions de dollars)
PAYS = [
    ("dz", "Algérie", None, 144), ("lb", "Liban", None, 139), ("ao", "Angola", None, 98),
    ("er", "Érythrée", None, 71), (None, "Zone CEMAC", "franc CFA", 69), ("zw", "Zimbabwe", None, 55),
    ("mz", "Mozambique", None, 48), ("ly", "Libye", None, 27), ("et", "Éthiopie", None, 21),
    ("mw", "Malawi", None, 20),
]
TOTAL = 716
assert round(144 / TOTAL * 100, 1) == 20.1
assert [p[3] for p in PAYS] == sorted([p[3] for p in PAYS], reverse=True)


def b64(p: Path, mime: str) -> str:
    return f"data:{mime};base64," + base64.b64encode(p.read_bytes()).decode()


lignes = []
vmax = PAYS[0][3]
for i, (code, nom, sous, v) in enumerate(PAYS, 1):
    dr = (f'<span class="dr"><img src="{b64(DRAPEAUX / (code + ".svg"), "image/svg+xml")}" alt=""></span>'
          if code else '<span class="dr cfa">CFA</span>')
    n = nom + (f"<small>({sous})</small>" if sous else "")
    w = round(v / vmax * 100, 1)
    cls = "l top" if i == 1 else "l"
    lignes.append(f'<div class="{cls}"><span class="r">{i}</span>{dr}<span class="n">{n}</span>'
                  f'<span class="b"><i style="width:{w}%"></i></span><span class="v">{v}<span>&#8239;M$</span></span></div>')

marques = json.loads((ICI / "marques.json").read_text())
THEMES = sys.argv[1:] or ["noir"]
for theme in THEMES:
  suffixe = "" if theme == "noir" else f"_fond-{theme}"
  html = (ICI / "classement.html").read_text(encoding="utf-8")
  for k, val in {"{{POLICE}}": b64(POLICE, "font/ttf"), "{{WM}}": marques["wm"], "{{MW}}": marques["mw"],
                 "{{LIGNES}}": "\n  ".join(lignes), "{{THEME}}": theme}.items():
      assert k in html, k
      html = html.replace(k, val)
  out_html = ICI / f"{NOM}{suffixe}.html"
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
        const r = el => el.getBoundingClientRect();
        const t = r(document.getElementById('titre')), cl = r(document.getElementById('cl'));
        const pied = r(document.querySelector('.pied')), tri = r(document.querySelector('.tri'));
        const noms = [...document.querySelectorAll('.l .n')].map(e => e.scrollWidth > e.clientWidth);
        return {police: document.fonts.check('900 58px "Work Sans"'), titre_bas: Math.round(t.bottom),
          tri_haut: Math.round(tri.top), lignes_titre: Math.round(t.height / (58*0.98)),
          sous_bas: Math.round(r(document.getElementById('sous')).bottom),
          cl_bas: Math.round(cl.bottom), pied_haut: Math.round(pied.top), nom_coupe: noms.some(Boolean)};
      }""")
      page.screenshot(path=str(ICI / f"{NOM}{suffixe}.png"))
      nav.close()
  infos["erreurs_js"] = erreurs
  infos["theme"] = theme
  print(json.dumps(infos))
