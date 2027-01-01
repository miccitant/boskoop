#!/usr/bin/python3
"""Prueft die Sicherung vor Updates mit einem nachgebauten timeshift.  python3 -I programme/softwareupdate/pruefen-sicherung.py"""
import importlib.machinery
import json
import os
import sys
import tempfile
import time

sys.dont_write_bytecode = True
H = os.path.dirname(os.path.abspath(__file__))
m = importlib.machinery.SourceFileLoader("aktualisieren", H + "/boskoop-aktualisieren").load_module()
T = tempfile.mkdtemp()
fehler, meldungen = 0, []
m.LOG, m.SICHERUNG_WAHL, m.TIMESHIFT = T + "/log", T + "/wahl", T + "/timeshift.json"
m.melde = lambda *t: meldungen.append(" ".join(t))
m.FREI_MINDESTENS = 0
m.system_groesse = lambda: 0
NACHBAU = r'''#!/usr/bin/python3
import os, sys, time
d, a = os.environ["TS"], sys.argv
open(d + "/aufrufe", "a").write(" ".join(a[1:]) + "\n")
if "--create" in a:
    if os.path.exists(d + "/kaputt"): print("E: rsync returned an error"); sys.exit(0)
    for p in (10, 50.5, 100): print("%6.2f%% complete (00:00:01 remaining)" % p, end="\r", flush=True)
    print(); open("%s/s/%s" % (d, time.strftime("%Y-%m-%d_%H-%M-%S")), "w").write("O  " + a[a.index("--comments") + 1])
elif "--delete" in a: os.remove(d + "/s/" + a[a.index("--snapshot") + 1])
else:
    print("Device : /dev/sda2\nNum     Name                 Tags  Description\n" + "-" * 60)
    for i, n in enumerate(sorted(os.listdir(d + "/s"))): print("%d    >  %s  %s" % (i, n, open(d + "/s/" + n).read()))
'''
os.makedirs(T + "/bin")
os.makedirs(T + "/s")
with open(T + "/bin/timeshift", "w") as f:
    f.write(NACHBAU)
os.chmod(T + "/bin/timeshift", 0o755)
os.environ.update(PATH=T + "/bin:" + os.environ["PATH"], TS=T)


def pruefe(was, gut, mehr=""):
    global fehler
    print("  ok     " if gut else "  FEHLER ", was, "" if gut else mehr)
    fehler += not gut


def stand(vor_tagen, text):
    n = time.strftime("%Y-%m-%d_%H-%M-%S", time.localtime(time.time() - vor_tagen * 86400))
    with open(T + "/s/" + n, "w") as f:
        f.write(text)
    return n


pruefe("Timeshift nicht eingerichtet: aus", not m.sicherung_an())
with open(m.TIMESHIFT, "w") as f:
    json.dump({"backup_device_uuid": "gibt-es-nicht"}, f)
pruefe("eingerichtet: an", m.sicherung_an())
pruefe("Backup-Platte nicht angesteckt: Update geht ohne", m.sichern_jetzt() == "weg")
os.remove(m.TIMESHIFT)
with open(m.SICHERUNG_WAHL, "w") as f:
    f.write("an\n")
pruefe("eigene Wahl zaehlt", m.sicherung_an())
eigene = [stand(t, "O  " + m.SICHERUNG_TEXT) for t in (9, 6, 3)]
fremde = [stand(8, "O  meine eigene"), stand(7, "D"), stand(5, "O")]
pruefe("sichert", m.sichern_jetzt() == "neu", open(m.LOG).read())
da = sorted(os.listdir(T + "/s"))
pruefe("behaelt die letzten zwei eigenen", eigene[2] in da and eigene[0] not in da and eigene[1] not in da, da)
pruefe("laesst fremde Sicherungen in Ruhe", all(x in da for x in fremde), da)
pruefe("meldet Fortschritt", "PROZENT 50.5 sichern" in meldungen, meldungen)
pruefe("zweites Update am selben Tag: keine neue", m.sichern_jetzt() == "schon")
for n in da:
    os.remove(T + "/s/" + n)
open(T + "/kaputt", "w").close()
pruefe("Fehler trotz Rueckgabe 0 erkannt", m.sichern_jetzt() == "fehler")
m.FREI_MINDESTENS = 10 ** 18
pruefe("zu wenig Platz", m.sichern_jetzt() == "platz")
print("Alles in Ordnung." if not fehler else "%d Fehler." % fehler)
sys.exit(bool(fehler))
