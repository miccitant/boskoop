#!/usr/bin/python3 -I
"""Prueft boskoop-programm-entfernen-helfer ohne root und ohne echte Paketverwaltung:
der Probelauf wird nachgebildet, geloescht wird nie etwas.   python3 programme/obstkorb/pruefen.py"""
import importlib.machinery
import importlib.util
import os
import subprocess
import sys
import types

H = os.path.dirname(os.path.abspath(__file__))
lader = importlib.machinery.SourceFileLoader("helfer", os.path.join(H, "boskoop-programm-entfernen-helfer"))
spec = importlib.util.spec_from_loader("helfer", lader)
helfer = importlib.util.module_from_spec(spec)
lader.exec_module(helfer)

FEHLER = 0
aufrufe = []


def lauf(probe_ausgabe):
    """Ersetzt subprocess.run: der Probelauf (-s) liefert probe_ausgabe, der echte Lauf wird nur gemerkt."""
    def run(cmd, **kw):
        aufrufe.append(cmd)
        if "-s" in cmd:
            return subprocess.CompletedProcess(cmd, 0, probe_ausgabe, "")
        return subprocess.CompletedProcess(cmd, 0, "", "")
    return run


def pruef(name, argv, probe, soll_code, soll_echt):
    global FEHLER
    aufrufe.clear()
    helfer.subprocess = types.SimpleNamespace(run=lauf(probe))
    sys.argv = ["helfer"] + argv
    alt = sys.stderr
    sys.stderr = open(os.devnull, "w")
    try:
        code = helfer.main()
    finally:
        sys.stderr.close()
        sys.stderr = alt
    echt = any("-s" not in c for c in aufrufe)
    if code == soll_code and echt == soll_echt:
        print("  ok      " + name)
    else:
        print("  FEHLER  %s: Code %s, echter Lauf %s" % (name, code, echt))
        FEHLER = 1


# "sl+" heisst fuer den Loeschbefehl: sl dazuholen. Darf nie als root durchlaufen.
pruef("Plus am Ende holt nichts dazu", ["sl+"], "Inst sl (5.02-1 Ubuntu:24.04/noble [amd64])\nConf sl\n", 3, False)
pruef("gemischt loeschen und dazuholen", ["foo", "sl+"],
      "Remv foo [1.0]\nInst sl (5.02-1 Ubuntu:24.04/noble [amd64])\n", 3, False)
pruef("ungueltiger Name", ["../x"], "", 2, False)
pruef("zu viele Namen", ["a%d" % i for i in range(13)], "", 2, False)
pruef("zu viel faellt mit weg", ["foo"], "".join("Remv p%d [1]\n" % i for i in range(13)), 3, False)

# Grundpakete: was den Mac schuetzt oder zusammenhaelt, bietet "Programme entfernen" nicht zum Loeschen an
sys.path.insert(0, H)
from programme_entfernen import GRUNDPAKETE, geschuetzt  # noqa: E402
for paket, soll in (("ufw", True), ("apparmor", True), ("tuxsitter", True), ("boskoop", True), ("flatpak", True),
                    ("linux-image-7.0.0-56-generic", True), ("gufw", False), ("ufw-extras", False), ("sl", False)):
    if bool(GRUNDPAKETE.fullmatch(paket)) == soll:
        print("  ok      %s ist %sgeschuetzt" % (paket, "" if soll else "nicht "))
    else:
        print("  FEHLER  %s: geschuetzt sollte %s sein" % (paket, soll))
        FEHLER = 1
# Prioritaet: fremde .deb-Dateien geben oft gar keine an (0) und muessen sich trotzdem loeschen lassen
for prio, essential, soll in ((0, False, False), (1, False, True), (2, False, True), (3, False, False),
                              (4, False, False), (0, True, True)):
    paket = types.SimpleNamespace(name="fremd", essential=essential, current_ver=types.SimpleNamespace(priority=prio))
    if geschuetzt(paket) == soll:
        print("  ok      Prioritaet %d%s ist %sgeschuetzt" % (prio, " essential" if essential else "", "" if soll else "nicht "))
    else:
        print("  FEHLER  Prioritaet %d: geschuetzt sollte %s sein" % (prio, soll))
        FEHLER = 1
print("Alles in Ordnung." if not FEHLER else "Es gab Fehler.")
sys.exit(FEHLER)
