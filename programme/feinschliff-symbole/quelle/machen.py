#!/usr/bin/env python3
"""Schreibt ../symbole/*.svg und ../symbole/kalender/1-31.svg neu.   python3 machen.py"""
import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from motive import MOTIVE  # noqa: E402

ZIEL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "symbole")
os.makedirs(os.path.join(ZIEL, "kalender"), exist_ok=True)
for name, bauen in MOTIVE.items():
    if name == "kalender":
        for tag in range(1, 32):
            open(os.path.join(ZIEL, "kalender", "%d.svg" % tag), "w", encoding="utf-8").write(bauen(tag))
    else:
        open(os.path.join(ZIEL, name + ".svg"), "w", encoding="utf-8").write(bauen())
print("%d Motive und 31 Kalenderblaetter" % (len(MOTIVE) - 1))
