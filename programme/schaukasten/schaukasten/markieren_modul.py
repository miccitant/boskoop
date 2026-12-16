"""Lädt den Markieren-Editor (boskoop-markieren) als Modul: der Schaukasten benutzt dieselben Werkzeuge.
Reihenfolge: BOSKOOP_MARKIEREN, vorab übersetzte Fassung des Pakets, Programm im PATH, Repo daneben."""
import importlib.machinery
import importlib.util
import os
import shutil
import sys


def _finden():
    hier = os.path.dirname(os.path.abspath(__file__))
    kandidaten = [os.environ.get("BOSKOOP_MARKIEREN", ""),
                  "/usr/lib/boskoop/py/boskoop-markieren.py",
                  shutil.which("boskoop-markieren") or "",
                  os.path.join(hier, "..", "..", "mac-gewohnheiten", "bildschirmfoto", "boskoop-markieren")]
    for k in kandidaten:
        if not k or not os.path.isfile(k):
            continue
        try:
            with open(k, encoding="utf-8") as d:
                kopf = d.read(4000)
        except OSError:
            continue
        if "SourceFileLoader(" not in kopf:     # nicht der Zweizeiler, der nur die .py startet
            return k
    raise ImportError("boskoop-markieren nicht gefunden")


def _laden():
    pfad = _finden()
    lader = importlib.machinery.SourceFileLoader("boskoop_markieren", pfad)
    spec = importlib.util.spec_from_loader("boskoop_markieren", lader)
    modul = importlib.util.module_from_spec(spec)
    sys.modules["boskoop_markieren"] = modul
    lader.exec_module(modul)
    return modul


mk = _laden()
