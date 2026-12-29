#!/usr/bin/env python3
"""Schreibt ../bilder/*.svg neu.   python3 machen.py"""
import os
import sys

sys.dont_write_bytecode = True
H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, H)
from motive import BILDER       # noqa: E402

Z = os.path.join(H, '..', 'bilder')
os.makedirs(Z, exist_ok=True)
for f in os.listdir(Z):
    if f.endswith('.svg') and f[:-4] not in BILDER:
        os.remove(os.path.join(Z, f))
for name, svg in BILDER.items():
    with open(os.path.join(Z, name + '.svg'), 'w', encoding='utf-8') as aus:
        aus.write(svg + '\n')
print(len(BILDER), 'Profilbilder geschrieben')
