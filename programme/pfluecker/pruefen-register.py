#!/usr/bin/python3 -I
"""Prueft, dass Pflücker und Obstkorb das Programm-Register gleichzeitig schreiben duerfen, ohne dass Eintraege
verloren gehen oder das JSON kaputt geht. Nur in einem Wegwerf-HOME.   python3 -I programme/pfluecker/pruefen-register.py"""
import json
import multiprocessing
import os
import sys
import tempfile

H = os.path.dirname(os.path.abspath(__file__))
T = tempfile.mkdtemp()
os.environ["HOME"] = T
os.environ["XDG_DATA_HOME"] = os.path.join(T, ".local/share")
sys.path.insert(0, H)
sys.path.insert(1, os.path.join(H, "..", "obstkorb"))
N = 150


def pfluecker(nr):
    import pfluecker_kern as kern
    for i in range(N):
        kern.register_setzen("p%d-%d" % (nr, i), {"art": "deb", "kennung": "paket-%d-%d" % (nr, i)})


def obstkorb():
    import programme_entfernen as pe
    for i in range(N):
        pe._register_weg("gibt-es-nicht-%d" % i, "wegwerf")     # liest und schreibt das Register jedes Mal neu
        pe._register_weg("paket-9-0")


if __name__ == "__main__":
    import pfluecker_kern as kern
    import programme_entfernen as pe
    assert pe.PFLUECKER_REGISTER == kern.REGISTER, (pe.PFLUECKER_REGISTER, kern.REGISTER)
    for i in range(3):    # damit _register_weg wirklich schreibt: "wegwerf"-Eintrag immer wieder anlegen
        kern.register_setzen("wegwerf", {"kennung": "x"})
    jobs = [multiprocessing.Process(target=pfluecker, args=(n,)) for n in (1, 2)]
    jobs.append(multiprocessing.Process(target=obstkorb))
    for j in jobs:
        j.start()
    for j in jobs:
        j.join()
    fehler = 0
    try:
        d = json.load(open(kern.REGISTER, encoding="utf-8"))
        ok = isinstance(d, dict)
    except ValueError:
        d, ok = {}, False
    print(("  ok      " if ok else "  FEHLER  ") + "Register ist gueltiges JSON")
    fehlt = [k for n in (1, 2) for k in ("p%d-%d" % (n, i) for i in range(N)) if k not in d]
    print(("  ok      " if not fehlt else "  FEHLER  ") + "alle %d Eintraege da%s"
          % (2 * N, "" if not fehlt else " (%d fehlen)" % len(fehlt)))
    reste = [f for f in os.listdir(kern.DATEN) if f.endswith(".neu")]
    print(("  ok      " if not reste else "  FEHLER  ") + "keine Zwischendateien liegen geblieben")
    fehler = (not ok) or bool(fehlt) or bool(reste)
    print("Alles in Ordnung." if not fehler else "Es gab Fehler.")
    sys.exit(1 if fehler else 0)
