#!/usr/bin/env python3
"""Erzeugt die Bilder fuer den boskoop-Startbildschirm (Plymouth) aus den Logo-SVGs in iso/.
Aufruf im Repo-Ordner:  python3 extras/startbild/bilder-machen.py   (braucht python3-cairosvg, python3-pil)
Je Bild zwei Groessen: normal und @2x fuer Retina-Bildschirme (ab 1200 Pixel Hoehe)."""
import io, os, re, cairosvg
from PIL import Image
C = os.path.dirname(os.path.abspath(__file__))
ISO = os.path.join(C, '..', '..', 'iso')
ZIEL = os.path.join(C, 'boskoop')

def png(svg, breite):
    return Image.open(io.BytesIO(cairosvg.svg2png(bytestring=svg.encode(), output_width=breite))).convert('RGBA')

def speichern(bild, name):
    bild.crop(bild.getbbox()).save(os.path.join(ZIEL, name), optimize=True)

# Zeichen: gestufte Raute mit Pixel-Apfel (Apfel-Symbol: Heidi Trimmel)
zeichen = open(os.path.join(ISO, 'boskoop-zeichen.svg')).read()
# Schriftzug: nur die Buchstaben-Pfade aus dem dunklen Schriftzug
s = open(os.path.join(ISO, 'boskoop-schriftzug-dunkel.svg')).read()
buchstaben = ''.join(re.findall(r'<path transform="translate\([^"]*\)"[^>]*/>', s))
schrift = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="370 100 650 200">{buchstaben}</svg>'

for faktor, endung in ((1, ''), (2, '@2x')):
    speichern(png(zeichen, 150 * faktor), f'zeichen{endung}.png')
    speichern(png(schrift, 210 * faktor), f'schriftzug{endung}.png')
    # Ladepunkte: drei Pixel-Quadrate in den Logo-Farben
    for i, farbe in enumerate(('#a8352a', '#f4bd45', '#dc7a2f')):
        Image.new('RGBA', (10 * faktor, 10 * faktor), farbe).save(os.path.join(ZIEL, f'punkt{i}{endung}.png'))
print('Bilder in', ZIEL)
