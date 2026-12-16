#!/usr/bin/env python3
# Schreibt alle Pixel-Symbole nach ../symbole (ein SVG je Motiv) und 31 Kalenderblaetter nach ../symbole/kalender.
# Spuernase und Einstellungen liegen bei ihren Programmen (../finder-symbol, ../systemeinstellungen).
# Mit "messen" als Argument: zeigt je Motiv laengste Kante, Teile und Masse (wie an Heidis Apfel gemessen).
import os, sys
H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, H)
from satz import S, B, kalender_voll
from heidi import messen
if sys.argv[1:] == ['messen']:
    for k, (bild, z) in B.items():
        print('%-20s' % k, messen(bild, z))
    sys.exit()
Z = os.environ.get('SYMBOLE_ZIEL') or os.path.join(H, '..', 'symbole')
WOANDERS = {} if os.environ.get('SYMBOLE_ZIEL') else {
    'finder': os.path.join(H, '..', '..', 'finder-symbol', 'boskoop-finder.svg'),
    'einstellungen': os.path.join(H, '..', '..', 'systemeinstellungen', 'boskoop-einstellungen.svg')}
os.makedirs(os.path.join(Z, 'kalender'), exist_ok=True)
for k, v in S.items():
    if k == 'kalender':
        continue
    open(WOANDERS.get(k) or os.path.join(Z, k + '.svg'), 'w').write(v + '\n')
for t in range(1, 32):
    open(os.path.join(Z, 'kalender', f'{t}.svg'), 'w').write(kalender_voll(t) + '\n')
print(len(S) - 1, 'Symbole und 31 Kalenderblaetter geschrieben')
