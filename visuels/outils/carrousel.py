#!/usr/bin/env python3
"""Prépare des photos pour un carrousel Instagram le1.ma (provisoire, avant le gabarit standard).

Chaque photo est recadrée en 1080 × 1350 (4:5) et reçoit le logo le1.ma, petit, en haut à droite.
Couleur du logo choisie selon la luminosité du coin : rouge sur fond clair, blanc (avec ombre légère) sur fond sombre.

Usage : python3 carrousel.py --logo-svg le1_logo-le1ma_couleur_transparent.svg --out dossier photo1.jpg photo2.jpg ...
"""
import argparse
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageFilter, ImageStat

W, H = 1080, 1350
LOGO_L = 150      # largeur du logo en px
MARGE = 48        # marge haut et droite en px
SEUIL_CLAIR = 135  # luminosité moyenne du coin au-delà de laquelle le logo est rouge


def logo_png(svg: Path, couleur: str, largeur: int) -> Image.Image:
    texte = svg.read_text(encoding="utf-8").replace("#EC3535", couleur)
    with tempfile.TemporaryDirectory() as d:
        src, dst = Path(d) / "l.svg", Path(d) / "l.png"
        src.write_text(texte, encoding="utf-8")
        subprocess.run(["rsvg-convert", "-w", str(largeur * 3), "-o", str(dst), str(src)], check=True)
        im = Image.open(dst).convert("RGBA")
    return im.resize((largeur, round(im.height * largeur / im.width)), Image.LANCZOS)


def recadrer(photo: Path) -> Image.Image:
    im = Image.open(photo).convert("RGB")
    echelle = max(W / im.width, H / im.height)
    im = im.resize((round(im.width * echelle), round(im.height * echelle)), Image.LANCZOS)
    x0, y0 = (im.width - W) // 2, (im.height - H) // 2
    return im.crop((x0, y0, x0 + W, y0 + H))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--logo-svg", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("photos", nargs="+")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    rouge = logo_png(Path(a.logo_svg), "#EC3535", LOGO_L)
    blanc = logo_png(Path(a.logo_svg), "#FFFFFF", LOGO_L)
    ombre = blanc.split()[-1].point(lambda v: int(v * 0.45)).filter(ImageFilter.GaussianBlur(6))

    for i, p in enumerate(a.photos, start=1):
        im = recadrer(Path(p))
        x, y = W - MARGE - LOGO_L, MARGE
        coin = im.crop((x - 10, y - 10, x + LOGO_L + 10, y + rouge.height + 10)).convert("L")
        lum = ImageStat.Stat(coin).mean[0]
        if lum >= SEUIL_CLAIR:
            im.paste(rouge, (x, y), rouge)
            choix = "rouge"
        else:
            noir = Image.new("RGBA", blanc.size, (0, 0, 0, 255))
            im.paste(noir, (x + 2, y + 3), ombre)
            im.paste(blanc, (x, y), blanc)
            choix = "blanc"
        nom = out / f"slide-{i + 1:02d}.jpg"
        im.save(nom, "JPEG", quality=95, subsampling=0, optimize=True)
        print(f"{nom.name}  logo {choix}  (luminosité coin {lum:.0f})")


if __name__ == "__main__":
    main()
