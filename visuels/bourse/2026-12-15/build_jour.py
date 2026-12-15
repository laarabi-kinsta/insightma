"""Visuel X/réseaux (1600x900) d'une séance de la Bourse de Casablanca, même gabarit que le visuel du 11 décembre.
Usage : python3 build_jour.py seance.json   (chiffres : base de l'outil le1 Bourse, relevés officiels)"""
import asyncio
import json
import sys
from pathlib import Path

ICI = Path(__file__).parent
LOGO = (ICI / "logo.svg.txt").read_text(encoding="utf-8")
ROUGE, NOIR, VERT, GRIS = "#EC3535", "#1D1D1B", "#0A7D3B", "#8A8A86"
NB = " "  # espace fine insécable
MOINS = "−"


def fr(x, d=2, signe=False):
    s = f"{abs(x):,.{d}f}".replace(",", " ").replace(".", ",").replace(" ", NB)
    if signe:
        s = ("+" if x > 0 else MOINS if x < 0 else "") + s
    elif x < 0:
        s = MOINS + s
    return s


def couleur(v):
    return VERT if v > 0 else ROUGE if v < 0 else GRIS


BASE_CSS = f"""
*{{margin:0;padding:0;box-sizing:border-box}}
body{{width:1600px;height:900px;background:#fff;color:{NOIR};font-family:'Inter Display','Inter',sans-serif;overflow:hidden}}
.cadre{{position:absolute;inset:0;padding:64px 80px 56px 80px;display:flex;flex-direction:column}}
.haut{{display:flex;justify-content:space-between;align-items:flex-start}}
.etiquette{{font-weight:500;font-size:20px;letter-spacing:.32em;text-transform:uppercase;color:{NOIR};padding-top:14px}}
.etiquette b{{color:{ROUGE};font-weight:800}}
.titre{{font-weight:900;text-transform:uppercase;letter-spacing:-.035em;line-height:.9;margin-top:40px;font-size:112px}}
.sous{{font-weight:400;font-size:21px;letter-spacing:.3em;text-transform:uppercase;margin-top:26px;color:{NOIR}}}
.filet{{height:3px;width:120px;margin-top:26px}}
.pied{{margin-top:auto;display:flex;justify-content:space-between;font-size:17px;letter-spacing:.22em;text-transform:uppercase;color:{GRIS}}}
.grille{{display:flex;gap:72px;margin-top:8px;flex:1}}
.gauche{{flex:1.25}}
.droite{{flex:1;padding-top:52px}}
.bloc h3{{font-size:17px;font-weight:700;letter-spacing:.26em;text-transform:uppercase;color:{GRIS};margin-bottom:14px}}
.barre{{display:flex;height:22px;border-radius:3px;overflow:hidden;margin-bottom:12px}}
.leg{{display:flex;gap:26px;font-size:22px;font-weight:600}}
.leg i{{display:inline-block;width:14px;height:14px;border-radius:2px;margin-right:8px;vertical-align:-1px}}
.l{{display:flex;justify-content:space-between;font-size:25px;font-weight:500;padding:9px 0;border-bottom:1px solid #E6E6E3}}
.l .v{{font-variant-numeric:tabular-nums;display:flex;align-items:baseline}}
.l .v b{{font-weight:800;display:inline-block;min-width:112px;text-align:right}}
.l small{{font-size:19px;font-weight:500;color:{GRIS};margin-right:22px;letter-spacing:.02em}}
.bloc{{margin-bottom:34px}}
"""


def visuel(s):
    var = s["variation"]
    accent = couleur(var)
    up, down, flat = s["hausses"], s["baisses"], s["inchanges"]
    tot = up + down + flat
    def ligne(r):
        n, v = r[0], r[1]
        mont = f"<small>{fr(r[2] / 1e6, 1)}{NB}M{NB}DH</small>" if len(r) > 2 else ""
        return f"<div class='l'><span>{n}</span><span class='v'>{mont}<b style='color:{couleur(v)}'>{fr(v, signe=True)}{NB}%</b></span></div>"
    lignes = lambda l: "".join(ligne(r) for r in l)
    corps = f"""
<div class='haut'>{LOGO.replace('height="HEIGHT"', 'height="92"')}<div class='etiquette'>Bourse de Casablanca · <b>{s.get('etiquette', 'Clôture')}</b></div></div>
<div class='grille'>
 <div class='gauche'>
  <div class='titre'>Le MASI<br>{s['verbe']}<br><span style='color:{accent}'>{fr(abs(var))}{NB}%</span></div>
  <div class='filet' style='background:{accent}'></div>
  <div class='sous'>{s['date_longue']}{(' · ' + s['heure']) if s.get('heure') else ''}<br>{fr(s['masi'])} points</div>
 </div>
 <div class='droite'>
  <div class='bloc'><h3>Titres traités</h3>
   <div class='barre'><div style='width:{down/tot*100:.1f}%;background:{ROUGE}'></div><div style='width:{flat/tot*100:.1f}%;background:#C9C9C5'></div><div style='width:{up/tot*100:.1f}%;background:{VERT}'></div></div>
   <div class='leg'><span><i style='background:{ROUGE}'></i>{down} en baisse</span><span><i style='background:#C9C9C5'></i>{flat} inchangés</span><span><i style='background:{VERT}'></i>{up} en hausse</span></div>
  </div>
  <div class='bloc'><h3>{s['titre_poids']}</h3>{lignes(s['poids'])}</div>
  <div class='bloc'><h3>{s['titre_extremes']}</h3>{lignes(s['extremes'])}</div>
 </div>
</div>
<div class='pied'><span>{s.get('pied', 'Données : Bourse de Casablanca')}</span><span>le1.ma</span></div>"""
    return f"<!doctype html><html lang='fr'><head><meta charset='utf-8'><style>{BASE_CSS}</style></head><body><div class='cadre'>{corps}</div></body></html>"


async def rendre(s):
    from playwright.async_api import async_playwright
    html = visuel(s)
    nom = f"le1_bourse_{s.get('moment', 'cloture')}_{s['date']}.png"
    (ICI / nom.replace(".png", ".html")).write_text(html, encoding="utf-8")
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        pg = await b.new_page(viewport={"width": 1600, "height": 900}, device_scale_factor=1)
        await pg.set_content(html)
        await pg.wait_for_timeout(300)
        deborde = await pg.evaluate("[...document.querySelectorAll('.titre,.l span')].some(e=>e.scrollWidth>e.clientWidth+1)")
        await pg.screenshot(path=str(ICI / nom), full_page=False)
        await b.close()
    print("ok", nom, "deborde" if deborde else "")


if __name__ == "__main__":
    asyncio.run(rendre(json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))))
