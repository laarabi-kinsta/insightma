#!/usr/bin/env python3
"""Rendu PNG des visuels le1.ma à partir du gabarit HTML « Diagonale ».

Usage :
  python3 rendu.py --post post.json --out visuel.png [--photo photo.jpg]
                   [--gabarit ../gabarits/le1_gabarit_instagram_complet.html]

post.json contient les champs du bloc POST du gabarit :
  univers, logo, rubrique, titre, chapo, photo, cadrage, heure, date
Le gabarit n'est jamais modifié : seul le bloc POST est remplacé, et la police
Work Sans est chargée depuis le fichier local au lieu de Google Fonts.
"""
import argparse
import base64
import json
import mimetypes
import re
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ICI = Path(__file__).resolve().parent
GABARIT_DEFAUT = ICI.parent / "gabarits" / "le1_gabarit_instagram_complet.html"
POLICE = ICI.parent / "gabarits" / "fonts" / "WorkSans-wght.ttf"
CHAMPS = ["univers", "logo", "rubrique", "titre", "chapo", "photo", "cadrage", "heure", "date"]
LARGEUR, HAUTEUR = 1080, 1350


def data_url(chemin: Path) -> str:
    mime = mimetypes.guess_type(str(chemin))[0] or "application/octet-stream"
    return f"data:{mime};base64," + base64.b64encode(chemin.read_bytes()).decode()


def preparer_html(gabarit: Path, post: dict) -> str:
    html = gabarit.read_text(encoding="utf-8")
    # Police locale à la place de Google Fonts (même police, même graisses)
    police = (
        "<style>@font-face{font-family:'Work Sans';"
        f"src:url('{data_url(POLICE)}') format('truetype');"
        "font-weight:100 900;font-style:normal;}</style>"
    )
    html, n = re.subn(r'<link[^>]+fonts\.googleapis\.com[^>]*>', police, html)
    if n != 1:
        sys.exit("Lien Google Fonts introuvable dans le gabarit")
    # Remplacement du seul bloc POST
    bloc = "const POST = {\n" + ",\n".join(
        f"  {k}: {json.dumps(post.get(k, ''), ensure_ascii=False)}" for k in CHAMPS
    ) + "\n};"
    html, n = re.subn(r"const POST = \{.*?\n\};", lambda m: bloc, html, count=1, flags=re.S)
    if n != 1:
        sys.exit("Bloc POST introuvable dans le gabarit")
    return html


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--post", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--photo")
    ap.add_argument("--gabarit", default=str(GABARIT_DEFAUT))
    a = ap.parse_args()

    post = json.loads(Path(a.post).read_text(encoding="utf-8"))
    if a.photo:
        post["photo"] = data_url(Path(a.photo))
    html = preparer_html(Path(a.gabarit), post)

    with sync_playwright() as p:
        nav = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        page = nav.new_page(viewport={"width": LARGEUR, "height": HAUTEUR}, device_scale_factor=1)
        erreurs = []
        page.on("pageerror", lambda e: erreurs.append(str(e)))
        page.set_content(html, wait_until="load")
        page.evaluate("document.fonts.ready")
        page.wait_for_timeout(400)  # laisse fit() ajuster la taille du titre
        infos = page.evaluate("""() => {
            const t = document.getElementById('txt'), ti = document.getElementById('titre');
            return {
              police_chargee: document.fonts.check('800 62px "Work Sans"'),
              taille_titre: parseFloat(getComputedStyle(ti).fontSize),
              deborde: t.scrollHeight > t.clientHeight,
              lignes_titre: Math.round(ti.getBoundingClientRect().height / (parseFloat(getComputedStyle(ti).fontSize) * 1.12)),
            };
        }""")
        page.screenshot(path=a.out, clip={"x": 0, "y": 0, "width": LARGEUR, "height": HAUTEUR})
        nav.close()

    print(json.dumps({"sortie": a.out, **infos, "erreurs_js": erreurs}, ensure_ascii=False))


if __name__ == "__main__":
    main()
