#!/usr/bin/env python3
# Schreibt alle Pixel-Symbole nach ../symbole (ein SVG je Motiv) und 31 Kalenderblaetter nach ../symbole/kalender.
# Spuernase und Einstellungen liegen bei ihren Programmen (../finder-symbol, ../systemeinstellungen).
import os, sys
H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, H)
from satz import S, kalender_voll
Z = os.path.join(H, '..', 'symbole')
WOANDERS = {'finder': os.path.join(H, '..', '..', 'finder-symbol', 'boskoop-finder.svg'),
            'einstellungen': os.path.join(H, '..', '..', 'systemeinstellungen', 'boskoop-einstellungen.svg')}
os.makedirs(os.path.join(Z, 'kalender'), exist_ok=True)
for k, v in S.items():
    if k == 'kalender':
        continue
    open(WOANDERS.get(k) or os.path.join(Z, k + '.svg'), 'w').write(v + '\n')
for t in range(1, 32):
    open(os.path.join(Z, 'kalender', f'{t}.svg'), 'w').write(kalender_voll(t) + '\n')
print(len(S) - 1, 'Symbole und 31 Kalenderblaetter geschrieben')
