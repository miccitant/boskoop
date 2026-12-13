#!/usr/bin/env python3
"""Zeichnet den wachsenden Pixel-Setzling fuer das Fortschrittsfenster (Resources/baum/baum-S-W.png).
S = Wachstumsstufe 0..9 (aus dem Fortschritt), W = Windbild 0..1 (sanftes Wiegen). 32x32 Pixel, 4x vergroessert.
Aufruf: python3 programme/setzling/quelle/baum-zeichnen.py"""
import os, math
from PIL import Image

H = os.path.dirname(os.path.abspath(__file__))
ZIEL = os.path.join(H, '..', 'Setzling.app', 'Contents', 'Resources', 'baum')
N = 32; FAKTOR = 4
ERDE = (122, 74, 44); ERDE2 = (150, 95, 58)
STAMM = (110, 68, 40); STAMM2 = (138, 88, 52)
GRUEN = [(74, 140, 60), (98, 168, 72), (132, 190, 88)]
GOLD = (226, 170, 58); ROST = (196, 92, 44); GLANZ = (250, 222, 140)

def bild(stufe, wind):
    px = {}
    def setz(x, y, c):
        if 0 <= x < N and 0 <= y < N: px[(x, y)] = c
    # Erde (Huegelchen)
    for x in range(6, 26):
        for y in range(28, 32):
            if y == 28 and (x < 9 or x > 22): continue
            setz(x, y, ERDE2 if (x + y) % 5 == 0 else ERDE)
    hoehe = [2, 4, 6, 8, 10, 12, 14, 15, 16, 16][stufe]
    oben = 28 - hoehe
    neig = wind if stufe >= 1 else 0          # Wipfel wiegt sich um 1 Pixel
    for y in range(oben, 28):
        anteil = (28 - y) / max(hoehe, 1)
        dx = neig if anteil > 0.6 else 0
        setz(16 + dx, y, STAMM)
        if stufe >= 5 and y > oben + 3: setz(15 + dx, y, STAMM2)
    if stufe <= 2:   # Keimblaetter
        for i in range(1, 2 + stufe):
            setz(16 + neig - i, oben - (i // 2), GRUEN[1]); setz(16 + neig + i, oben - (i // 2), GRUEN[2])
        setz(16 + neig, oben - 1, GRUEN[0])
    else:            # Krone
        r = [0, 0, 0, 3, 4, 5, 6.5, 7.5, 8.5, 9][stufe]
        cx = 16 + neig * 1.5; cy = oben - r * 0.55
        for x in range(N):
            for y in range(N):
                d = math.hypot((x - cx) * 0.95, (y - cy) * 1.1)
                if d <= r:
                    schatten = (x - cx) + (y - cy) > r * 0.3
                    licht = (x - cx) + (y - cy) < -r * 0.5
                    c = GRUEN[0] if schatten else (GRUEN[2] if licht else GRUEN[1])
                    if (x * 7 + y * 3) % 11 == 0 and not licht: c = GRUEN[0]
                    setz(x, y, c)
        # Boskoop-Aepfel: goldgelb mit rostroter Backe
        aepfel = [(-4, 1), (3, 2), (0, -3), (-6, -2), (6, -1), (-2, 5), (4, -5), (-5, 4)]
        anzahl = {7: 2, 8: 5, 9: 8}.get(stufe, 0)
        for ax, ay in aepfel[:anzahl]:
            x, y = int(cx + ax), int(cy + ay)
            setz(x, y, GOLD); setz(x + 1, y, ROST); setz(x, y + 1, ROST); setz(x + 1, y + 1, GOLD)
            setz(x, y - 1, GLANZ if stufe == 9 else GOLD)
    im = Image.new('RGBA', (N, N), (0, 0, 0, 0))
    for (x, y), c in px.items(): im.putpixel((x, y), c + (255,))
    return im.resize((N * FAKTOR, N * FAKTOR), Image.NEAREST)

os.makedirs(ZIEL, exist_ok=True)
for s in range(10):
    for w in (0, 1):
        bild(s, w).save(os.path.join(ZIEL, f'baum-{s}-{w}.png'), optimize=True)
# Symbol fuer die Fertig-Meldung: der volle Baum mit Aepfeln
voll = bild(9, 0).resize((256, 256), Image.NEAREST)
gross = Image.new('RGBA', (1024, 1024), (0, 0, 0, 0)); gross.paste(bild(9, 0).resize((1024, 1024), Image.NEAREST))
gross.save(os.path.join(ZIEL, '..', 'fertig.icns'), sizes=[(32, 32), (64, 64), (128, 128), (256, 256), (512, 512), (1024, 1024)])
print('gezeichnet:', os.path.normpath(ZIEL))
