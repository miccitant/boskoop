#!/usr/bin/env python3
"""Probelauf fuer den Vorab-Kanal (paket/freigabe.py + paket/quelle-bauen.sh), ganz ohne Netz:
eine Paketquelle in einem Ordner, eigener Wegwerf-Schluessel, die Uhr wird vorgestellt.
  python3 paket/pruefen-freigabe.py
Braucht dpkg-deb, apt-ftparchive (apt-utils), gpg, gpgv."""

import os
import shutil
import subprocess
import sys
import tempfile

C = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(C, "paket"))
import freigabe  # noqa: E402

T = tempfile.mkdtemp()
H = 3600
T0 = 1_800_000_000
fehler = []


def pruefe(bed, text):
    print(("ok    " if bed else "FEHLT ") + text)
    if not bed:
        fehler.append(text)


def deb(ordner, paket, version, quelle=None, inhalt="a"):
    d = tempfile.mkdtemp(dir=T)
    os.makedirs(f"{d}/DEBIAN")
    os.makedirs(f"{d}/usr/share/probe")
    with open(f"{d}/usr/share/probe/{paket}", "w") as f:
        f.write(inhalt)
    with open(f"{d}/DEBIAN/control", "w") as f:
        f.write(f"Package: {paket}\nVersion: {version}\nArchitecture: amd64\nMaintainer: x <x@x>\n"
                + (f"Source: {quelle}\n" if quelle else "")
                # wie neuigkeiten.py: Zeile aus Leerzeichen + geschuetztem Leerzeichen mitten im Feld
                + f"Description: probe {paket}\n Version 1:\n   \u2022 etwas\n \u00a0\n Version 0:\n   \u2022 mehr\n")
    os.makedirs(ordner, exist_ok=True)
    subprocess.run(["dpkg-deb", "-Zgzip", "-b", d, f"{ordner}/{paket}_{version}_amd64.deb"],
                   check=True, stdout=subprocess.DEVNULL)


def suite(seite, s):
    p = f"{seite}/apt/dists/{s}/main/binary-amd64/Packages"
    if not os.path.exists(p):
        return {}
    d = {}
    for _b, f in freigabe.stanzas(open(p).read()):
        d.setdefault(f["Package"], []).append(f["Version"])
    return {k: freigabe.sortiert(v) for k, v in d.items()}


# Wegwerf-Schluessel
G = f"{T}/gnupg"
os.makedirs(G, mode=0o700)
env = dict(os.environ, GNUPGHOME=G)
subprocess.run(["gpg", "--batch", "--passphrase", "", "--quick-gen-key", "probe@boskoop", "rsa2048", "sign", "never"],
               env=env, check=True, capture_output=True)
fpr = subprocess.run(["gpg", "--with-colons", "--list-keys"], env=env, capture_output=True, text=True).stdout
fpr = [z.split(":")[9] for z in fpr.splitlines() if z.startswith("fpr")][0]
subprocess.run(["gpg", "--batch", "--yes", "--export", "-o", f"{T}/schluessel.gpg", fpr], env=env, check=True)
LIVE = f"{T}/live"
REGELN = f"{T}/regeln"


def lauf(zeit, regeln, neu, erster=False, soll_klappen=True, xfwm="4.18+g1"):
    if xfwm:   # angepasstes Mint-Paket mit zwei Binaerpaketen, kommt bei jedem Bau mit (wie im Workflow)
        deb(neu, "xfwm4", xfwm); deb(neu, "xfwm4-daten", xfwm, "xfwm4")
    with open(REGELN, "w") as f:
        f.write(regeln)
    e = dict(env, SCHLUESSEL=fpr, BOSKOOP_QUELLE=f"file://{LIVE}/apt", BOSKOOP_QUELLE_SCHLUESSEL=f"{T}/schluessel.gpg",
             BOSKOOP_JETZT=str(zeit), BOSKOOP_FREIGABE=REGELN)
    e.pop("GITHUB_ACTIONS", None)
    if erster:
        e["BOSKOOP_ERSTER_LAUF"] = "1"
    s = f"{T}/seite"
    r = subprocess.run(["sh", f"{C}/paket/quelle-bauen.sh", s, neu], env=e, capture_output=True, text=True)
    if not soll_klappen:
        return r
    if r.returncode:
        print(r.stdout, r.stderr)
        raise SystemExit("quelle-bauen.sh scheiterte")
    shutil.rmtree(LIVE, ignore_errors=True)
    shutil.move(s, LIVE)
    shutil.rmtree(neu, ignore_errors=True)
    return r


def faellig(zeit, regeln):
    with open(REGELN, "w") as f:
        f.write(regeln)
    e = dict(env, BOSKOOP_QUELLE=f"file://{LIVE}/apt", BOSKOOP_QUELLE_SCHLUESSEL=f"{T}/schluessel.gpg",
             BOSKOOP_JETZT=str(zeit), BOSKOOP_FREIGABE=REGELN)
    return subprocess.run([sys.executable, f"{C}/paket/freigabe.py", "faellig"], env=e,
                          capture_output=True).returncode == 0


N = f"{T}/neu"
# Versionen vergleichen wie dpkg
for a, b in [("22.3.4+9", "22.3.4+10"), ("1.0~rc1", "1.0"), ("4.18.0-1build3+genie6", "4.18.0-1build3+genie10"),
             ("2.0", "1:0.1"), ("0.4.4", "0.4.4+boskoop1"), ("0.4.4+boskoop1", "0.4.5")]:
    pruefe(freigabe.vergleich(a, b) < 0 and freigabe.vergleich(b, a) > 0, f"Version {a} < {b}")

t = "Package: a\nVersion: 1\nDescription: x\n \u00a0\n y\u2028z\n\nPackage: b\nVersion: 2\n"
pruefe([f["Package"] for _b, f in freigabe.stanzas(t)] == ["a", "b"], "Packages lesen: Beschreibung mit Sonderzeichen")
# 0: allererster Lauf ohne Quelle, ohne Erlaubnis -> Abbruch statt leerer Quelle
deb(N, "boskoop", "1+1")
pruefe(lauf(T0, "tage 3\n", N, soll_klappen=False).returncode != 0, "ohne Quelle ohne BOSKOOP_ERSTER_LAUF: Abbruch")
# 1: erster Lauf, alles sofort
lauf(T0, "tage 3\nsofort boskoop\nsofort xfwm4\n", N, erster=True)
pruefe(suite(LIVE, "boskoop").get("boskoop") == ["1+1"], "erster Lauf: boskoop 1+1 an alle")
pruefe(suite(LIVE, "boskoop").get("xfwm4-daten") == ["4.18+g1"], "beide Pakete einer Quelle gehen zusammen")
pruefe(os.path.exists(f"{LIVE}/boskoop-updates-einschalten.deb"), "Doppelklick-Paket da")
# 2: neue Fassungen gehen nur in den Vorab-Kanal
deb(N, "boskoop", "1+2")
lauf(T0 + 1 * H, "tage 3\n", N, xfwm="4.18+g2")
pruefe(suite(LIVE, "boskoop")["boskoop"] == ["1+1"], "1+2: an alle bleibt 1+1")
pruefe(suite(LIVE, "boskoop-vorab")["boskoop"][-1] == "1+2", "1+2 im Vorab-Kanal")
pruefe(suite(LIVE, "boskoop")["xfwm4-daten"] == ["4.18+g1"] and suite(LIVE, "boskoop-vorab")["xfwm4-daten"][-1]
       == "4.18+g2", "neues angepasstes Paket (xfwm4 g2) auch erst im Vorab-Kanal")
for v in ("1+3", "1+4"):
    deb(N, "boskoop", v)
    lauf(T0 + {"1+3": 2, "1+4": 5}[v] * H, "tage 3\n", N)
pruefe(suite(LIVE, "boskoop-vorab")["boskoop"][-1] == "1+4", "Vorab hat immer das Neueste (1+4)")
deb(N, "boskoop", "1+5", inhalt="erste")
lauf(T0 + 26 * H, "tage 3\n", N)
import json  # noqa: E402
st = json.load(open(f"{LIVE}/apt/freigabe.json"))["fassungen"]["boskoop"]
pruefe(sorted(st) == ["1+2", "1+5"], f"behalten: erste Fassung je Tag + Neueste ({sorted(st)})")
# 3: Freigabe nach 3 Tagen (1+2 kam bei T0+1h)
pruefe(not faellig(T0 + 72 * H, "tage 3\n"), "nach 72 h: 1+2 noch nicht faellig")
pruefe(faellig(T0 + 74 * H, "tage 3\n"), "nach 73 h: 1+2 faellig")
pruefe(not faellig(T0 + 74 * H, "tage 3\nanhalten alles\n"), "angehalten: nicht faellig")
pruefe(faellig(T0 + 74 * H, "tage 3\nanhalten boskoop\n"), "nur boskoop angehalten: xfwm4 g2 trotzdem faellig")
deb(N, "boskoop", "1+5", inhalt="anders gebaut")        # gleicher Lauf nochmal: veroeffentlichte Datei bleibt
lauf(T0 + 74 * H, "tage 3\n", N)
pruefe(suite(LIVE, "boskoop")["boskoop"] == ["1+1", "1+2"], "1+2 an alle, 1+1 bleibt als vorige gelistet")
pruefe(suite(LIVE, "boskoop")["xfwm4"][-1] == "4.18+g2", "xfwm4 g2 nach 3 Tagen an alle")
out = subprocess.run(["dpkg-deb", "--fsys-tarfile", f"{LIVE}/apt/pool/main/boskoop_1+5_amd64.deb"],
                     capture_output=True).stdout
pruefe(b"erste" in out, "schon veroeffentlichte Datei wird nicht ersetzt (Pruefsumme bleibt)")
# 4: anhalten ab einer Fassung, sofort, Notbremse
deb(N, "boskoop", "1+5")
lauf(T0 + 99 * H, "tage 3\nanhalten boskoop 1+5\n", N)
pruefe(suite(LIVE, "boskoop")["boskoop"][-1] == "1+2", "anhalten ab 1+5: bleibt 1+2")
deb(N, "boskoop", "1+6")
lauf(T0 + 100 * H, "tage 3\nanhalten alles\nsofort boskoop\n", N)
pruefe(suite(LIVE, "boskoop")["boskoop"][-1] == "1+6", "sofort boskoop: die neueste (1+6) gleich an alle")
pool = sorted(os.listdir(f"{LIVE}/apt/pool/main"))
pruefe("boskoop_1+3_amd64.deb" not in pool, f"Zwischenfassung 1+3 nicht mehr im Pool ({len(pool)} Dateien)")
deb(N, "boskoop", "1+7")
lauf(T0 + 101 * H, "tage 3\nsofort boskoop\n", N)
pruefe(suite(LIVE, "boskoop")["boskoop"][-1] == "1+6", "stehengebliebene sofort-Zeile gibt nicht noch mehr frei")
pruefe(suite(LIVE, "boskoop-vorab")["boskoop"][-1] == "1+7", "Vorab hat 1+7")
deb(N, "boskoop", "1+7")
lauf(T0 + 102 * H, "tage 3\nsofort boskoop 1+7\n", N)
pruefe(suite(LIVE, "boskoop")["boskoop"][-1] == "1+7", "sofort mit Version")
# 4b: ein Paket, das nicht mehr gebaut wird, verschwindet (wie frueher)
deb(N, "boskoop", "1+7")
lauf(T0 + 102 * H, "tage 3\n", N, xfwm=None)
pruefe("xfwm4" not in suite(LIVE, "boskoop") and "xfwm4" not in suite(LIVE, "boskoop-vorab"),
       "nicht mehr gebaute Quelle (xfwm4) aus beiden Suites genommen")
# 4c: eine Fassung auslassen, die naechste geht zu ihrer Zeit an alle (Zeiten wie in der echten Quelle)
regel = freigabe.regeln_lesen(REGELN)[0]
regel["auslassen"] = {("b", "1+4")}
tag = {"b": {"1+3": T0, "1+4": T0 + 24 * H, "1+7": T0 + 48 * H - 900}}
def planen(zeit, r, seit=tag, mehr=()):  # noqa: E302
    f = lambda v: {"Package": "b", "Version": v, "Source": "b"}  # noqa: E731
    return freigabe.planen([f("1+2")], [f(v) for v in ("1+2", "1+3", "1+4", "1+7", *mehr)], {}, seit, r, zeit)
s, _v, seit, _b, _g = planen(T0 + 50 * H, regel, mehr=["1+8"])
pruefe(s["b"] == ["1+2"] and sorted(seit["b"]) == ["1+3", "1+7", "1+8"], f"ausgelassen: 1+7 rueckt nach ({sorted(seit['b'])})")
pruefe(planen(T0 + 97 * H, regel)[0]["b"][-1] == "1+3", "ausgelassen: 1+4 geht auch nach 3 Tagen nicht an alle")
pruefe(planen(T0 + 120 * H, regel)[0]["b"][-1] == "1+7", "ausgelassen: 1+7 geht zu seiner Zeit an alle")
pruefe(planen(T0 + 97 * H, dict(regel, auslassen=set()))[0]["b"][-1] == "1+4", "ohne die Zeile ginge 1+4 an alle")
# 5: Regeln, die keiner versteht
with open(REGELN, "w") as f:
    f.write("tage drei\nfreigeben alles\n")
pruefe(len(freigabe.regeln_lesen(REGELN)[1]) == 2, "falsche Zeilen werden gemeldet")
pruefe(freigabe.regeln_lesen(os.path.join(C, "paket", "freigabe"))[1] == [], "paket/freigabe ist richtig geschrieben")
# 6: Unterschrift oder Packages veraendert -> Abbruch
deb(N, "boskoop", "1+8")
ir = f"{LIVE}/apt/dists/boskoop/InRelease"
echt = open(ir).read()
open(ir, "w").write(echt.replace("Codename: boskoop", "Codename: boskoqp"))
pruefe(lauf(T0 + 103 * H, "tage 3\n", N, soll_klappen=False).returncode != 0, "veraenderte Unterschrift: Abbruch")
open(ir, "w").write(echt)
with open(f"{LIVE}/apt/dists/boskoop-vorab/main/binary-amd64/Packages", "a") as f:
    f.write("\n")
pruefe(lauf(T0 + 103 * H, "tage 3\n", N, soll_klappen=False).returncode != 0, "veraenderte Packages: Abbruch")
shutil.rmtree(T, ignore_errors=True)
print("\nAlles in Ordnung." if not fehler else f"\n{len(fehler)} Fehler.")
sys.exit(1 if fehler else 0)
