#!/usr/bin/env python3
"""Prüft die Kalender-App ohne Mac und ohne echte Konten.

  python3 programme/kalender/pruefen.py [kern|daten|dienst|server|umzug|fenster ...]     (ohne Angabe: alles)

kern     Wiederholungen, Schnelleingabe, Feiertage, Anordnung überlappender Termine
daten    lesen, ändern, Serien (nur dieser / alle künftigen / alle), Widerrufen, Aufgaben, Import und Export
server   dasselbe gegen einen echten CalDAV-Server (Radicale, falls installiert): Konto finden, abgleichen, Passwort falsch
fenster  Ansichten, Ziehen, Editor, Einstellungen
umzug    Kalender aus einem nachgebauten Thunderbird-Profil übernehmen
dienst   Erinnerungen und die Datei für die Widgets
Startet sich selbst mit eigenem D-Bus, Schlüsselbund, Heimordner und Xvfb.
"""
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time

HIER = os.path.dirname(os.path.abspath(__file__))
if not os.environ.get("KALENDER_PRUEFUNG"):
    heim = tempfile.mkdtemp()
    os.makedirs(heim + "/run", mode=0o700)
    umgebung = dict(os.environ, KALENDER_PRUEFUNG="1", HOME=heim, XDG_RUNTIME_DIR=heim + "/run", LANGUAGE="de", TZ="Europe/Vienna",
                    LANG="C.UTF-8", GTK_USE_PORTAL="0", NO_AT_BRIDGE="1", GTK_MODULES="", PYTHONDONTWRITEBYTECODE="1",
                    GSETTINGS_BACKEND="memory", GDK_BACKEND="x11", no_proxy="127.0.0.1,localhost", NO_PROXY="127.0.0.1,localhost",
                    GIO_USE_VFS="local", G_MESSAGES_DEBUG="")
    for k in ("XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_CACHE_HOME", "DBUS_SESSION_BUS_ADDRESS"):
        umgebung.pop(k, None)
    for o in (".config", ".cache", ".local/share"):
        os.makedirs(os.path.join(heim, o))
    schluessel = 'printf "test\\n" | gnome-keyring-daemon --unlock --components=secrets >/dev/null 2>&1; exec "$@"'
    befehl = ["dbus-run-session", "--", "sh", "-c", schluessel, "_", sys.executable, os.path.abspath(__file__)] + sys.argv[1:]
    if not os.environ.get("DISPLAY") and shutil.which("xvfb-run"):
        befehl = ["xvfb-run", "-a", "-s", "-screen 0 1280x800x24"] + befehl
    try:
        sys.exit(subprocess.run(befehl, env=umgebung, stderr=None if os.environ.get("ZEIGEN") else subprocess.DEVNULL).returncode)
    finally:
        shutil.rmtree(heim, ignore_errors=True)

sys.path.insert(0, HIER)
TEILE = [a for a in sys.argv[1:] if not a.startswith("-")] or ["kern", "daten", "dienst", "server", "umzug", "fenster"]
FEHLER = []


def ok(bed, text, mehr=""):
    print(("  ok    " if bed else "  FEHLER ") + text + ("" if bed else "  " + str(mehr)[:1500]), flush=True)
    if not bed:
        FEHLER.append(text)


from gi.repository import GLib  # noqa: E402
from kalender import ical, regel  # noqa: E402
from kalender.ical import Entwurf  # noqa: E402
from kalender.regel import Regel  # noqa: E402

Z = ical.ortszone()
D = dt.date


def Z_(j, m, t, h=0, mi=0):
    return dt.datetime(j, m, t, h, mi, tzinfo=Z)


def warten(bis, sek=10):
    """Hauptschleife laufen lassen, bis die Bedingung stimmt"""
    c, ende = GLib.MainContext.default(), time.time() + sek
    while time.time() < ende:
        while c.pending():
            c.iteration(False)
        w = bis()
        if w:
            return w
        time.sleep(0.005)
    return bis()


def tun(fn, *a, **k):
    """ruft fn(..., fertig=...) und wartet auf (ergebnis, fehler)"""
    aus = []
    fn(*a, fertig=lambda *w: aus.append(w), **k)
    if not warten(lambda: aus, 15):
        raise SystemExit("keine Antwort von %s" % fn)
    return aus[0]


# ==================================================================== kern
def pruefe_kern():
    print("Wiederholungen:")
    for text, worte in (("FREQ=MONTHLY;BYDAY=TU;BYSETPOS=2", "Jeden Monat am zweiten Dienstag"),
                        ("FREQ=WEEKLY;BYDAY=MO,TU,WE,TH,FR", "Jeden Werktag"),
                        ("FREQ=WEEKLY;INTERVAL=2;BYDAY=MO,TH", "Alle 2 Wochen am Montag und Donnerstag"),
                        ("FREQ=YEARLY;BYMONTH=5;BYDAY=-1SU;COUNT=3", "Jedes Jahr am letzten Sonntag im Mai, 3 Mal"),
                        ("FREQ=MONTHLY;BYMONTHDAY=-1", "Jeden Monat am letzten Tag"),
                        ("FREQ=DAILY;INTERVAL=3;UNTIL=20270301", "Alle 3 Tage, bis 1. März 2027")):
        ok(Regel.lesen(text).worte() == worte, worte, Regel.lesen(text).worte())
    fremd = "FREQ=MONTHLY;BYDAY=MO,TU,WE,TH,FR;BYSETPOS=-1"
    ok(Regel.lesen(fremd).schreiben() == fremd and not Regel.lesen(fremd).einfach(), "unbekannte Regeln bleiben erhalten")
    ok(regel.wievielter(D(2026, 12, 29)) == 5 and regel.wievielter(D(2026, 12, 29), True) == -1, "der wievielte Dienstag")
    print("Einträge:")
    fremd = ("BEGIN:VEVENT\r\nUID:x\r\nSUMMARY:A\r\nDTSTART:20261230T100000Z\r\nDTEND:20261230T110000Z\r\nX-MEINS;X-P=1:bleibt\r\n"
             "ATTENDEE;CN=\"O, B\";PARTSTAT=ACCEPTED;X-NUM-GUESTS=2:mailto:b@x.at\r\nEND:VEVENT\r\n")
    c = ical.aus_text(fremd)
    e = ical.lesen(c)
    n = e.kopie()
    n.titel, n.ort = "B; mit, Zeichen\nund", "Wien"
    ical.anwenden(c, n, e)
    t = c.as_ical_string()
    ok("X-MEINS;X-P=1:bleibt" in t and "X-NUM-GUESTS=2" in t and ical.lesen(c).titel == "B; mit, Zeichen und"
       and "DTSTART:20261230T100000Z" in t, "nur Geändertes wird geschrieben, Fremdes bleibt", t)
    ok(ical.lesen(c).gaeste[0][:3] == ["O, B", "b@x.at", "ACCEPTED"], "Gäste lesen", ical.lesen(c).gaeste)
    böse = Entwurf(titel="x\r\nATTENDEE:mailto:b@x", ort="a\nb", beginn=Z_(2026, 1, 1, 9), ende=Z_(2026, 1, 1, 10),
                   gaeste=[["N\"\r\nX:1", "a@b.at", "", "", ""], ["Kein", "keine adresse", "", "", ""]])
    t = ical.neuer(böse, ("Ich\r\nY:2", "i@x.at")).as_ical_string()
    ok("\nATTENDEE:mailto:b@x" not in t and "\nX:1" not in t and "\nY:2" not in t and "keine adresse" not in t,
       "Zeilenumbrüche schmuggeln nichts hinein", t)
    for text, sek in (("-PT15M", -900), ("P1D", 86400), ("-P1W", -604800), ("PT1H30M", 5400), ("PT0S", 0)):
        ok(ical.dauer_lesen(text) == sek and ical.dauer_lesen(ical.dauer_schreiben(sek)) == sek, "Dauer " + text)
    for text, soll in (("Komm: https://zoom.us/j/123?pwd=a.b, bis dann", "https://zoom.us/j/123?pwd=a.b"),
                       ("https://teams.microsoft.com/l/meetup-join/19%3ax/0?c=1", "https://teams.microsoft.com/l/meetup-join/19%3ax/0?c=1"),
                       ("https://orf.at", ""), ("https://evil.at/?u=zoom.us/j/1", ""), ("https://evilzoom.us/j/1", "")):
        ok(ical.videolink(text) == soll, "Videotreffen: " + text[:40], ical.videolink(text))
    ok(ical.zone("/freeassociation.sourceforge.net/Europe/Vienna").key == "Europe/Vienna"
       and ical.zone("W. Europe Standard Time") is None, "Zeitzonen in fremder Schreibweise")
    pruefe_schnell()
    pruefe_feiertage()


SCHNELL = """Zahnarzt morgen 15 Uhr | Zahnarzt | 31.12.26 15:00-16:00
Mittagessen mit Anna Fr 12-13:30 im Café Central | Mittagessen mit Anna | 01.01.27 12:00-13:30 | @Café Central
jeden Dienstag 18h Yoga | Yoga | 05.01.27 18:00-19:00 | FREQ=WEEKLY;BYDAY=TU
Urlaub 3.-14.8. | Urlaub | 03.08.27-14.08.27
Urlaub in Italien 28.12.-4.1. | Urlaub in Italien | 28.12.26-04.01.27
Geburtstag Lena 5. März jährlich | Geburtstag Lena | 05.03.27-05.03.27 | FREQ=YEARLY
Kino heute Abend | Kino | 30.12.26 19:00-20:00
Besprechung nächsten Montag von 9 bis 11 @Büro 3 | Besprechung | 04.01.27 09:00-11:00 | @Büro 3
Anruf in 2 Wochen halb 9 | Anruf | 13.01.27 08:30-09:30
Weihnachten feiern am 24.12. um 20:00 für 2 Stunden | Weihnachten feiern | 24.12.27 20:00-22:00
Team call tomorrow 3pm #Arbeit | Team call | 31.12.26 15:00-16:00 | #Arbeit
Lunch with Bob every other Friday at 12:30 for 45 min | Lunch with Bob | 01.01.27 12:30-13:15 | FREQ=WEEKLY;INTERVAL=2;BYDAY=FR
Essen mit Oma Sonntag mittag | Essen mit Oma | 03.01.27 12:00-13:00
Bericht so machen wie immer | Bericht so machen wie immer | 30.12.26-30.12.26
Stammtisch jeden ersten Donnerstag im Monat 19 Uhr | Stammtisch | 07.01.27 19:00-20:00 | FREQ=MONTHLY;BYDAY=1TH
Elternabend 14.1. 18:30 Erinnerung 30 min vorher | Elternabend | 14.01.27 18:30-19:30 | !30
Flug nach Rom 12.02.2027 7.45 Uhr | Flug nach Rom | 12.02.27 07:45-08:45
Treffen um 9 Uhr | Treffen | 31.12.26 09:00-10:00
iPhone 15 abholen | iPhone 15 abholen | 30.12.26-30.12.26
Schwimmen Mo und Mi 17:00 | Schwimmen | 30.12.26 17:00-18:00 | FREQ=WEEKLY;BYDAY=MO,WE
Schwimmen jeden Mo und Mi 17:00 bis 30.6. | Schwimmen | 30.12.26 17:00-18:00 | FREQ=WEEKLY;BYDAY=MO,WE;UNTIL=20270630
Party Samstag 8 Uhr abends | Party | 02.01.27 20:00-21:00
Steuer 2026 abgeben Jan 31 | Steuer 2026 abgeben | 31.01.27-31.01.27
Konferenz 5. bis 7. Mai | Konferenz | 05.05.27-07.05.27
Projektwoche nächste Woche | Projektwoche | 04.01.27-10.01.27
Zug 17:05 bis 21:30 | Zug | 30.12.26 17:05-21:30
Nachtschicht Sa 22-6 Uhr | Nachtschicht | 02.01.27 22:00-06:00
Seminar 9:00 - 17:00 4.2. in Linz | Seminar | 04.02.27 09:00-17:00 | @Linz
Do 9 Uhr Physio | Physio | 31.12.26 09:00-10:00"""


def pruefe_schnell():
    from kalender.schnell import verstehen
    print("Schnelleingabe (heute ist Mittwoch, 30. Dezember 2026, 10 Uhr):")
    for zeile in SCHNELL.split("\n"):
        text, *soll = zeile.split(" | ")
        f = verstehen(text, D(2026, 12, 30))
        a, b, ganz = f.zeiten(jetzt=Z_(2026, 12, 30, 10))
        ist = [f.titel, a.strftime("%d.%m.%y") + "-" + (b - dt.timedelta(days=1)).strftime("%d.%m.%y") if ganz else
               a.strftime("%d.%m.%y %H:%M") + b.strftime("-%H:%M")]
        ist += ["@" + f.ort] * bool(f.ort) + ["#" + f.kalender] * bool(f.kalender) + ["!%s" % f.wecker] * bool(f.wecker)
        ist += [f.regel.schreiben()] if f.regel else []
        ok(ist == soll, text, ist)
    import random
    rnd = random.Random(1)
    for _i in range(400):       # beliebiger Unsinn darf nie stolpern
        verstehen(" ".join(rnd.choice("bis 24.12. halb Mo und um 99 25:61 # @ jeden 31. Februar 2 Wochen in am 0. 30.2. für 1e9 -".split())
                           for _j in range(rnd.randint(0, 8))), D(2026, 12, 30)).zeiten()
    ok(True, "Unsinn stolpert nicht")


def pruefe_feiertage():
    from kalender import feiertage as F
    print("Feiertage:")
    ok(len(F.laender()) > 200 and dict(F.laender()).get("AT") == "Österreich", "Länder", F.laender()[:3])
    ok(F.land_hier() == "AT", "Land aus der Zeitzone", F.land_hier())
    e = {"feiertage": [["AT", ""], ["DE", "BY"]], "ferien": [["AT", "AT-WI"]]}
    f = F.Feiertage(e)
    ok({t.titel for t in f.termine((2027, 1))} >= {"Neujahr", "Heilige Drei Könige"} and f.feiertag(D(2027, 1, 1)) == "Neujahr"
       and not f.feiertag(D(2027, 1, 2)), "Jänner 2027", [t.titel for t in f.termine((2027, 1))])
    ok(len([t for t in f.termine((2027, 1)) if t.beginn == D(2027, 1, 1)]) == 1, "gleicher Feiertag in zwei Ländern nur einmal")
    ok(any(t.titel.startswith("Nationalfeiertag") for t in f.termine((2027, 10))), "Oktober", [t.titel for t in f.termine((2027, 10))])
    ok(any("Neujahr" in t.titel for t in f.suchen("neujahr")), "suchen")
    ok(len(F.regionen("DE")) == 16 or len(F.regionen("DE")) > 16, "Bundesländer", F.regionen("DE"))
    F._netz = lambda pfad, **k: [{"id": "1", "startDate": "2027-02-01", "endDate": "2027-02-06",
                                  "name": [{"language": "DE", "text": "Semesterferien"}]}] if k["validFrom"][:4] == "2027" else []
    f = F.Feiertage(e, lambda: da.append(1))
    da = []
    f.termine((2027, 2))
    warten(lambda: da)
    t = [t for t in f.termine((2027, 2)) if t.kal == "ferien"]
    ok(len(t) == 1 and t[0].letzter_tag == D(2027, 2, 6) and t[0].frei, "Schulferien", t)
    print("Anordnung:")
    from kalender import anordnen as O

    def T(a, b, n="x", tag=5):
        return ical.Termin(titel=n, uid=n, beginn=Z_(2027, 1, tag) + dt.timedelta(minutes=a), ende=Z_(2027, 1, tag) + dt.timedelta(minutes=b), ganztags=False)
    r = O.spalten([T(540, 600, "a"), T(570, 660, "b"), T(600, 660, "c"), T(700, 760, "d")], D(2027, 1, 5))
    ok([(t.titel, s, n, br) for t, _a, _b, s, n, br in r] == [("a", 0, 2, 1), ("b", 1, 2, 1), ("c", 0, 2, 1), ("d", 0, 1, 1)], "Spalten",
       [(t.titel, s, n, br) for t, _a, _b, s, n, br in r])
    u = ical.Termin(titel="u", uid="u", beginn=D(2027, 1, 3), ende=D(2027, 1, 7), ganztags=True)
    r = O.zeilen([u, T(540, 600, "a", 6), T(0, 60, "b", 9)], D(2027, 1, 4), 7)
    ok([(t.titel, a, b, z) for t, a, b, z in r] == [("u", 0, 2, 0), ("a", 2, 2, 1), ("b", 5, 5, 0)], "Zeilen",
       [(t.titel, a, b, z) for t, a, b, z in r])


# ==================================================================== daten
def neue_daten(einst=None):
    from kalender.daten import Daten
    d = Daten(einst)
    bereit = []
    d.connect("bereit", lambda *_a: bereit.append(1))
    d.start()
    warten(lambda: bereit)
    assert d.registry, getattr(d, "fehlt", "")
    return d


def faelle(d, kal, art):
    """Alle Änderungen an einem Kalender durchspielen"""
    def monat(j=2027, m=3):
        liste = lambda: d.termine(D(j, m, 1), D(j + m // 12, m % 12 + 1, 1))    # noqa: E731
        liste()
        warten(lambda: d.geladen(D(j, m, 1), D(j, m, 28)))
        ruht = threading.Event()
        d._reihen[kal].submit(ruht.set)
        ruht.wait(15)
        time.sleep(0.03)
        warten(lambda: not d._neu and not d._holt and not d._laeuft)
        return [t for t in liste() if t.kal == kal]

    def frisch(j=2027, m=3):
        return d.vorkommen(kal, D(j, m, 1), D(j + m // 12, m % 12 + 1, 1))

    def zeiten(ts):
        return [t.beginn.strftime("%d.%H:%M") if not t.ganztags else t.beginn.strftime("%d.") for t in sorted(ts, key=lambda t: t.ordnung)]
    e = Entwurf(titel="Eins", ort="Wien", beginn=Z_(2027, 3, 3, 9), ende=Z_(2027, 3, 3, 10), kal=kal, wecker=[("vor", 15, None)])
    s, f = tun(d.neu, e)
    ok(not f and zeiten(monat()) == ["03.09:00"], art + "neuer Termin", f)
    t = monat()[0]
    ok(t.titel == "Eins" and t.ort == "Wien" and t.wecker and not t.serie, art + "gelesen wie geschrieben")
    alt, f = tun(d.eintrag, t)
    neu = alt.kopie()
    neu.beginn, neu.ende, neu.titel = Z_(2027, 3, 4, 11), Z_(2027, 3, 4, 12, 30), "Zwei"
    d.aendern(t, neu, alt)
    ok([x.titel for x in d.termine(D(2027, 3, 4), D(2027, 3, 5)) if x.kal == kal] == ["Zwei"], art + "Änderung ist sofort zu sehen")
    warten(lambda: d.widerrufbar() == "Termin ändern")
    ok(zeiten(frisch()) == ["04.11:00"], art + "verschoben", zeiten(frisch()))
    tun(d.widerrufen)
    ok(zeiten(frisch()) == ["03.09:00"] and frisch()[0].titel == "Eins", art + "widerrufen")
    tun(d.wiederholen)
    ok(zeiten(frisch()) == ["04.11:00"], art + "wiederholt")
    tun(d.loeschen, [frisch()[0]])
    ok(not frisch(), art + "gelöscht")
    tun(d.widerrufen)
    ok(zeiten(frisch()) == ["04.11:00"], art + "Löschen widerrufen")
    tun(d.loeschen, [frisch()[0]])
    # ---- Serie: jeden Dienstag um 9, ab 2. März, über die Zeitumstellung am 28.
    e = Entwurf(titel="Serie", beginn=Z_(2027, 3, 2, 9), ende=Z_(2027, 3, 2, 10), kal=kal, regel=Regel("WEEKLY", tage=[(0, 1)]))
    tun(d.neu, e)
    grund = ["02.09:00", "09.09:00", "16.09:00", "23.09:00", "30.09:00"]
    ok(zeiten(frisch()) == grund, art + "Serie, auch nach der Zeitumstellung um 9", zeiten(frisch()))

    def nimm(tag):
        return next(x for x in frisch() if x.beginn.day == tag)

    def aendere(tag, umfang, **k):
        t = nimm(tag)
        alt, _f = tun(d.eintrag, t)
        neu = alt.kopie()
        for a, b in k.items():
            setattr(neu, a, b)
        s, f = tun(d.aendern, t, neu, alt, umfang)
        ok(not f, art + "ändern ohne Fehler (%s)" % umfang, f)
    aendere(9, "diese", beginn=Z_(2027, 3, 10, 14), ende=Z_(2027, 3, 10, 15), titel="Ausnahme")
    ok(zeiten(frisch()) == ["02.09:00", "10.14:00", "16.09:00", "23.09:00", "30.09:00"], art + "nur dieser", zeiten(frisch()))
    aendere(16, "alle", beginn=Z_(2027, 3, 17, 10), ende=Z_(2027, 3, 17, 11), ort="Graz")
    ok(zeiten(frisch()) == ["03.10:00", "11.15:00", "17.10:00", "24.10:00", "31.10:00"]
       or zeiten(frisch()) == ["03.10:00", "10.14:00", "17.10:00", "24.10:00", "31.10:00"],
       art + "alle: Mittwoch um 10, die Ausnahme bleibt eine", zeiten(frisch()))
    ok(all(x.ort == "Graz" for x in frisch()), art + "Ort gilt auch für die Ausnahme", [(x.titel, x.ort) for x in frisch()])
    tun(d.widerrufen)
    ok(zeiten(frisch()) == ["02.09:00", "10.14:00", "16.09:00", "23.09:00", "30.09:00"], art + "alle widerrufen", zeiten(frisch()))
    aendere(23, "kuenftige", beginn=Z_(2027, 3, 23, 16), ende=Z_(2027, 3, 23, 17), titel="Später")
    ok(zeiten(frisch()) == ["02.09:00", "10.14:00", "16.09:00", "23.16:00", "30.16:00"], art + "alle künftigen", zeiten(frisch()))
    ok(zeiten(frisch(2027, 4)) == ["06.16:00", "13.16:00", "20.16:00", "27.16:00"], art + "auch im nächsten Monat", zeiten(frisch(2027, 4)))
    tun(d.widerrufen)
    ok(zeiten(frisch()) == ["02.09:00", "10.14:00", "16.09:00", "23.09:00", "30.09:00"], art + "Teilen widerrufen", zeiten(frisch()))
    tun(d.loeschen, [nimm(16)], "diese")
    ok(zeiten(frisch()) == ["02.09:00", "10.14:00", "23.09:00", "30.09:00"], art + "ein Vorkommen gelöscht", zeiten(frisch()))
    tun(d.loeschen, [nimm(10)], "diese")
    ok(zeiten(frisch()) == ["02.09:00", "23.09:00", "30.09:00"], art + "die Ausnahme gelöscht", zeiten(frisch()))
    tun(d.widerrufen)
    ok(zeiten(frisch()) == ["02.09:00", "10.14:00", "23.09:00", "30.09:00"], art + "und wieder da", zeiten(frisch()))
    tun(d.loeschen, [nimm(23)], "kuenftige")
    ok(zeiten(frisch()) == ["02.09:00", "10.14:00"] and not frisch(2027, 4), art + "künftige gelöscht", zeiten(frisch()))
    tun(d.widerrufen)
    ok(len(frisch(2027, 4)) == 4, art + "künftige wieder da")
    tun(d.loeschen, [nimm(2)], "alle")
    ok(not frisch(), art + "ganze Serie gelöscht")
    # ---- begrenzte Serie teilen
    tun(d.neu, Entwurf(titel="Fünf", beginn=Z_(2027, 3, 1, 8), ende=Z_(2027, 3, 1, 9), kal=kal, regel=Regel("DAILY", anzahl=5)))
    aendere(3, "kuenftige", beginn=Z_(2027, 3, 3, 12), ende=Z_(2027, 3, 3, 13))
    ok(zeiten(frisch()) == ["01.08:00", "02.08:00", "03.12:00", "04.12:00", "05.12:00"], art + "Anzahl bleibt beim Teilen", zeiten(frisch()))
    for x in frisch():
        if frisch():
            d.vorgriff(x, None)
    while frisch():
        tun(d.loeschen, [frisch()[0]], "alle")
    # ---- ganztags, mehrtägig, ganztägige Serie
    tun(d.neu, Entwurf(titel="Urlaub", ganztags=True, beginn=D(2027, 3, 30), ende=D(2027, 4, 3), kal=kal))
    u = frisch()[0]
    ok(u.erster_tag == D(2027, 3, 30) and u.letzter_tag == D(2027, 4, 2) and len(frisch(2027, 4)) == 1, art + "mehrtägig über den Monat")
    alt, _f = tun(d.eintrag, u)
    neu = alt.kopie()
    neu.ganztags, neu.beginn, neu.ende = False, Z_(2027, 3, 30, 9), Z_(2027, 3, 30, 10)
    tun(d.aendern, u, neu, alt)
    ok(zeiten(frisch()) == ["30.09:00"], art + "ganztags wird Uhrzeit", zeiten(frisch()))
    tun(d.loeschen, [frisch()[0]])
    tun(d.neu, Entwurf(titel="Müll", ganztags=True, beginn=D(2027, 3, 1), ende=D(2027, 3, 2), kal=kal, regel=Regel("WEEKLY", 2)))
    ok(zeiten(frisch()) == ["01.", "15.", "29."], art + "ganztägige Serie", zeiten(frisch()))
    aendere(15, "alle", beginn=D(2027, 3, 16), ende=D(2027, 3, 17))
    ok(zeiten(frisch()) == ["02.", "16.", "30."], art + "ganztägige Serie rückt", zeiten(frisch()))
    aendere(16, "diese", titel="Papier")
    tun(d.loeschen, [nimm(16)], "diese")
    ok(zeiten(frisch()) == ["02.", "30."], art + "ganztägiges Vorkommen gelöscht", zeiten(frisch()))
    tun(d.loeschen, [nimm(2)], "alle")
    # ---- andere Zeitzone
    import zoneinfo
    ny = zoneinfo.ZoneInfo("America/New_York")
    tun(d.neu, Entwurf(titel="Anruf", beginn=dt.datetime(2027, 3, 8, 9, tzinfo=ny), ende=dt.datetime(2027, 3, 8, 10, tzinfo=ny), kal=kal,
                       regel=Regel("WEEKLY", anzahl=4)))
    ok(zeiten(frisch()) == ["08.15:00", "15.14:00", "22.14:00", "29.15:00"], art + "New York 9 Uhr, auch während der Umstellungen",
       zeiten(frisch()))
    tun(d.loeschen, [nimm(8)], "alle")
    ok(not frisch(), art + "alles aufgeräumt", zeiten(frisch()))


def pruefe_daten():
    print("Daten (Kalender auf diesem Mac):")
    d = neue_daten()
    from kalender.daten import leere_huelle
    ok([leere_huelle(*x) for x in (("Reminders ⚠️", "icloud"), ("Liste ⚠", "icloud"), ("Einkauf", "icloud"), ("Achtung ⚠️", "nextcloud"), (None, "icloud"))]
       == [True, True, False, False, False], "Apples leere Erinnerungslisten erkannt")
    ok(any(k.konto_art == "local" and not k.aufgaben for k in d.kalender.values()), "lokaler Kalender ist da")
    faelle(d, d.standard().uid, "")
    s, f = tun(d.kalender_neu, "Zweiter", "#ff9500")
    warten(lambda: s in d.kalender)
    ok(s in d.kalender and d.kalender[s].farbe == "#ff9500", "neuer Kalender", f)
    a = d.standard().uid
    tun(d.neu, Entwurf(titel="Umzug", beginn=Z_(2027, 5, 3, 9), ende=Z_(2027, 5, 3, 10), kal=a, regel=Regel("DAILY", anzahl=3)))
    t = d.vorkommen(a, D(2027, 5, 1), D(2027, 6, 1))[0]
    alt, _f = tun(d.eintrag, t)
    neu = alt.kopie()
    neu.kal = s
    _s, f = tun(d.aendern, t, neu, alt, "alle")
    ok(not f and not d.vorkommen(a, D(2027, 5, 1), D(2027, 6, 1)) and len(d.vorkommen(s, D(2027, 5, 1), D(2027, 6, 1))) == 3,
       "Serie in einen anderen Kalender", f)
    tun(d.widerrufen)
    ok(len(d.vorkommen(a, D(2027, 5, 1), D(2027, 6, 1))) == 3 and not d.vorkommen(s, D(2027, 5, 1), D(2027, 6, 1)), "und zurück")
    # ein Kalender, der hängt (iCloud beim ersten Abgleich), darf die anderen nicht aufhalten
    from kalender import daten
    auf, echt, echt_lesen, daten.GEDULD = threading.Event(), daten.Daten._verbinden, daten.Daten.vorkommen, 1
    ganzes = lambda: [t for t in h.termine(D(2027, 1, 1), D(2028, 1, 1)) if t.kal == a and t.titel == "Umzug"]     # noqa: E731
    da = lambda: h.geladen(D(2027, 1, 1), D(2028, 1, 1)) and s in h.laedt     # noqa: E731
    t0 = time.time()
    for wo in ("beim Öffnen", "beim Lesen"):
        auf.clear()
        haengt = lambda uid: uid == s and auf.wait(60)      # noqa: E731
        if wo == "beim Öffnen":
            daten.Daten._verbinden = lambda self, uid: (haengt(uid), echt(self, uid))[1]
        else:
            daten.Daten._verbinden = echt
            daten.Daten.vorkommen = lambda self, uid, *r: (haengt(uid), echt_lesen(self, uid, *r))[1]
        h = neue_daten()
        h.termine(D(2027, 1, 1), D(2028, 1, 1))
        ok(warten(lambda: len(ganzes()) == 3, 8), "ein Kalender hängt %s: das ganze Jahr der anderen ist trotzdem da" % wo, len(ganzes()))
        ok(warten(da, 8) and s not in h.nicht_erreichbar, "er heißt „wird noch geladen“")
        if wo == "beim Öffnen":
            _e, f = tun(h.neu, Entwurf(titel="Geht nicht", beginn=Z_(2027, 5, 4, 9), ende=Z_(2027, 5, 4, 10), kal=s))
            ok(f and "noch geladen" in f.message, "Schreiben dorthin meldet es", f)
        e, f = tun(h.eintrag, ganzes()[0])
        ok(e and not f, "ein Termin aus einem anderen Kalender geht zum Bearbeiten auf", f)
        auf.set()
        ok(warten(lambda: not h.laedt and s in h.clients and (2027, 5) in h.cache.get(s, {}), 8), "antwortet er doch noch, ist er da")
        h.ende()
    daten.Daten._verbinden, daten.Daten.vorkommen, daten.GEDULD = echt, echt_lesen, 12
    ok(time.time() - t0 < 25, "alles ohne langes Warten", time.time() - t0)
    d.sichtbar_setzen(a, False)
    ok(not [t for t in d.termine(D(2027, 5, 1), D(2027, 6, 1)) if t.kal == a], "ausgeblendeter Kalender")
    d.sichtbar_setzen(a, True)
    erg = []
    d.suchen("umz", erg.append)
    warten(lambda: erg)
    ok([x.titel for x in erg[0]] == ["Umzug"] and erg[0][0].beginn == Z_(2027, 5, 3, 9), "Suche findet die Serie", erg)
    texte = []
    d.text_von(t, lambda x, f: texte.append(x))
    warten(lambda: texte)
    es, _n, _m, _z = ical.eintraege(texte[0])
    ok(len(es) == 1 and "BEGIN:VTIMEZONE" in texte[0] and "X-EVOLUTION" not in texte[0], "Export als .ics", texte)
    tun(d.loeschen, [t], "alle")
    _s, f = tun(d.einfuegen, s, es)
    ok(not f and len(d.vorkommen(s, D(2027, 5, 1), D(2027, 6, 1))) == 3, "Import der exportierten Datei", f)
    tun(d.kalender_loeschen, s)
    warten(lambda: s not in d.kalender)
    ok(s not in d.kalender, "Kalender gelöscht")
    print("Aufgaben:")
    li = d.standard("Task List").uid
    tun(d.neu, Entwurf(art="aufgabe", titel="Milch", kal=li))
    tun(d.neu, Entwurf(art="aufgabe", titel="Blumen", kal=li, faellig=D(2026, 1, 5), regel=Regel("WEEKLY"), ganztags=True))
    warten(lambda: len(d.aufgaben()) == 2)
    ok([x.titel for x in d.aufgaben()] == ["Blumen", "Milch"], "Aufgaben nach Fälligkeit", [x.titel for x in d.aufgaben()])
    tun(d.abhaken, d.aufgaben()[1])
    warten(lambda: len(d.aufgaben()) == 1)
    ok(len(d.aufgaben()) == 1 and len(d.aufgaben(True)) == 2, "abgehakt")
    tun(d.abhaken, d.aufgaben()[0])
    warten(lambda: d.aufgaben()[0].faellig >= dt.date.today())
    f = d.aufgaben()[0].faellig
    ok(dt.date.today() < f <= dt.date.today() + dt.timedelta(days=7) and f.weekday() == 0, "wiederkehrende rückt aufs nächste Mal", f)
    d.ende()



# ==================================================================== server
RADICALE = """[server]
hosts=127.0.0.1:%d
[auth]
type=htpasswd
htpasswd_filename=%s/leute
htpasswd_encryption=plain
delay=0
[storage]
filesystem_folder=%s/daten
[logging]
level=error
"""


def radicale():
    """Eigener CalDAV-Server mit zwei Kalendern und einer Aufgabenliste: (Prozess, Adresse) oder None"""
    import socket
    import urllib.request
    if subprocess.run([sys.executable, "-c", "import radicale"], stderr=subprocess.DEVNULL).returncode:
        return None
    ordner = os.path.join(os.environ["HOME"], "radicale")
    os.makedirs(ordner, exist_ok=True)
    with socket.socket() as so:
        so.bind(("127.0.0.1", 0))
        tor = so.getsockname()[1]
    with open(ordner + "/leute", "w") as f:
        f.write("anna:geheim\n")
    with open(ordner + "/conf", "w") as f:
        f.write(RADICALE % (tor, ordner, ordner))
    p = subprocess.Popen([sys.executable, "-m", "radicale", "--config", ordner + "/conf"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    basis = "http://127.0.0.1:%d/" % tor
    import base64
    auf = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    for name, wort, farbe, art in (("familie", "Familie", "#ff9500ff", "VEVENT"), ("arbeit", "Arbeit", "#007affff", "VEVENT"), ("einkauf", "Einkauf", "#34c759ff", "VTODO")):
        leib = ("<?xml version='1.0'?><create xmlns='DAV:' xmlns:C='urn:ietf:params:xml:ns:caldav' xmlns:I='http://apple.com/ns/ical/'><set><prop>"
                "<resourcetype><collection/><C:calendar/></resourcetype><C:supported-calendar-component-set><C:comp name='%s'/>"
                "</C:supported-calendar-component-set><displayname>%s</displayname><I:calendar-color>%s</I:calendar-color></prop></set></create>" % (art, wort, farbe))
        r = urllib.request.Request(basis + "anna/%s/" % name, data=leib.encode(), method="MKCOL", headers={
            "Content-Type": "application/xml", "Authorization": "Basic " + base64.b64encode(b"anna:geheim").decode()})
        for _i in range(100):
            try:
                auf.open(r, timeout=5).close()
                break
            except OSError as f:
                if hasattr(f, "code"):
                    raise
                time.sleep(0.05)
    return p, basis


def wie_icloud(ziel):
    """Zwei Rechner auf dem üblichen Anschluss 80, wie bei Apple: der erste meldet an und schickt für die Kalender mit voller
    Adresse zum zweiten. Dahinter arbeitet Radicale. Ohne Recht auf Anschluss 80: None"""
    import http.server
    import urllib.request
    auf = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    class Weiter(http.server.BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def _tun(self):
            leib = self.rfile.read(int(self.headers.get("Content-Length") or 0))
            kopf = {k: v for k, v in self.headers.items() if k.lower() not in ("host", "connection", "accept-encoding", "content-length")}
            try:
                a = auf.open(urllib.request.Request(ziel + self.path.lstrip("/"), data=leib or None, headers=kopf, method=self.command), timeout=10)
            except OSError as f:
                if not hasattr(f, "code"):
                    raise
                a = f
            aus = a.read()
            aus = re.sub(rb"(calendar-home-set>\s*<(?:\w+:)?href>)/", rb"\1http://127.0.0.3/", aus)
            Weiter.wege.append((self.server.server_address[0], self.command))
            self.send_response(a.status)
            for k, v in a.headers.items():
                if k.lower() not in ("content-length", "transfer-encoding", "connection", "server", "date"):
                    self.send_header(k, v)
            self.send_header("Content-Length", str(len(aus)))
            self.end_headers()
            self.wfile.write(aus)
        do_GET = do_PUT = do_DELETE = do_PROPFIND = do_REPORT = do_OPTIONS = do_HEAD = do_PROPPATCH = _tun

        def log_message(self, *_a):
            pass
    Weiter.wege = []
    try:
        sr = [http.server.ThreadingHTTPServer((h, 80), Weiter) for h in ("127.0.0.2", "127.0.0.3")]
    except OSError:
        return None
    for s in sr:
        threading.Thread(target=s.serve_forever, daemon=True).start()
    return Weiter.wege


def im_faden(d, fn):
    """fn() im Nebenfaden, (Ergebnis, Fehler)"""
    aus = []
    d._los(fn, lambda *w: aus.append(w), still=True)
    warten(lambda: aus, 30)
    return aus[0] if aus else (None, "keine Antwort")


def pruefe_server():
    from kalender import zugang
    print("Server:")
    ok(zugang.bekannt("a@icloud.com") == zugang.ICLOUD and zugang.bekannt("a@gmail.com") == "google" and zugang.bekannt("a@outlook.de") == "microsoft" and
       zugang.bekannt("a@gmx.de")[0] == "https://caldav.gmx.de" and zugang.bekannt("a@gmx.at")[0] == "https://caldav.gmx.net" and
       zugang.bekannt("a@eigene.at") is None, "Anbieter an der Mailadresse erkannt")
    ok(zugang.sauber("webcal://a.at/x.ics") == "https://a.at/x.ics" and zugang.sauber(" cloud.a.at ") == "https://cloud.a.at", "Adressen vervollständigt")
    try:
        zugang.pruefen("http://beispiel.invalid/", "a", "b")
        ok(False, "unverschlüsselt abgelehnt")
    except zugang.Zugangsfehler as f:
        ok("https" in f.message, "Passwort geht nie unverschlüsselt ins Internet", f)
    sr = radicale()
    if not sr:
        print("  (Radicale fehlt: python3 -m pip install radicale; der Rest entfällt)")
        return
    p, basis = sr
    try:
        d = neue_daten({"abgleich": 15})
        w, f = im_faden(d, lambda: zugang.pruefen(basis, "anna", "falsch"))
        ok(getattr(f, "art", "") == "passwort", "falsches Passwort erkannt", f)
        w, f = im_faden(d, lambda: zugang.pruefen(basis[7:], "anna", "geheim"))
        ok(f is None and w["termine"] == 2 and w["aufgaben"] == 1, "Kalender gefunden, auch ohne http davor", (w, f))
        uid, f = im_faden(d, lambda: zugang.konto_anlegen(d.registry, "Zuhause", "anna", "geheim", basis))
        da = warten(lambda: len([k for k in d.kalender.values() if k.konto == "Zuhause"]) == 3, 20)
        ks = {k.name: k for k in d.kalender.values() if k.konto == "Zuhause"}
        ok(da and ks["Familie"].farbe == "#ff9500" and ks["Einkauf"].aufgaben, "Konto angelegt, Kalender mit Farbe da", (f, list(ks)))
        ok(zugang.vorhanden(d.registry, "Anna", basis) is not None, "doppeltes Konto wird erkannt")
        ok(warten(lambda: ks["Familie"].quelle.get_extension("Refresh").get_interval_minutes() == 15), "Abgleich im eingestellten Takt")
        faelle(d, ks["Familie"].uid, "auf dem Server: ")
        # ohne Anschluss in der Adresse und mit den Kalendern auf einem zweiten Rechner, wie bei iCloud
        wege = wie_icloud(basis)
        if wege is None:
            print("  (Anschluss 80 ist hier nicht frei: die Probe wie bei iCloud entfällt)")
        else:
            t0 = time.time()
            w, f = im_faden(d, lambda: zugang.pruefen("http://127.0.0.2/", "anna", "falsch"))
            ok(getattr(f, "art", "") == "passwort" and time.time() - t0 < 5, "wie iCloud: falsches Passwort sofort erkannt", f)
            w, f = im_faden(d, lambda: zugang.pruefen("http://127.0.0.2/", "anna", "geheim"))
            ok(f is None and w["termine"] == 2, "wie iCloud: Kalender gefunden", (w, f))
            im_faden(d, lambda: zugang.konto_anlegen(d.registry, "Wolke", "anna", "geheim", "http://127.0.0.2/"))
            da = warten(lambda: len([k for k in d.kalender.values() if k.konto == "Wolke"]) == 3, 20)
            ok(da, "wie iCloud: Konto angelegt, Kalender da", [k.name for k in d.kalender.values()])
            kal = next((k for k in d.kalender.values() if k.konto == "Wolke" and k.name == "Familie"), None)
            if kal:
                tun(d.neu, Entwurf(titel="In die Wolke", beginn=Z_(2027, 10, 6, 9), ende=Z_(2027, 10, 6, 10), kal=kal.uid))
            ok(warten(lambda: ("127.0.0.3", "PUT") in wege, 20), "wie iCloud: Termin geht an den zweiten Rechner")
        zeit, zugang.GEDULD = zugang.GEDULD, 1
        import socket
        with socket.create_server(("127.0.0.4", 0)) as stumm:
            t0 = time.time()
            w, f = im_faden(d, lambda: zugang.pruefen("http://127.0.0.4:%d/dav/" % stumm.getsockname()[1], "anna", "geheim"))
            ok(getattr(f, "art", "") == "netz" and time.time() - t0 < 5, "stummer Server: Anmeldung gibt auf", f)
        zugang.GEDULD = zeit
        # am Server von anderswo ändern
        tun(d.neu, Entwurf(titel="Vom Mac", beginn=Z_(2027, 9, 6, 9), ende=Z_(2027, 9, 6, 10), kal=ks["Arbeit"].uid))
        ordner = os.path.join(os.environ["HOME"], "radicale", "daten", "collection-root", "anna", "arbeit")
        datei = warten(lambda: [x for x in os.listdir(ordner) if x.endswith(".ics")])
        ok(bool(datei), "neuer Termin liegt auf dem Server")
        d.termine(D(2027, 9, 1), D(2027, 9, 30))
        warten(lambda: any(t.titel == "Vom Mac" for t in d.termine(D(2027, 9, 1), D(2027, 9, 30))))
        with open(os.path.join(ordner, datei[0]), encoding="utf-8", newline="") as x:
            text = x.read()
        import base64
        import urllib.request
        auf = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        auf.open(urllib.request.Request(basis + "anna/arbeit/" + datei[0], data=text.replace("Vom Mac", "Vom iPhone").encode(), method="PUT", headers={
            "Content-Type": "text/calendar", "Authorization": "Basic " + base64.b64encode(b"anna:geheim").decode()})).close()
        d.abgleichen()
        ok(warten(lambda: any(t.titel == "Vom iPhone" for t in d.termine(D(2027, 9, 1), D(2027, 9, 30))), 20), "Änderung vom iPhone kommt an")
        # Server weg: der letzte Stand bleibt
        p.terminate()
        p.wait()
        d.ende()
        d2 = neue_daten()
        ok(warten(lambda: any(t.titel == "Vom iPhone" for t in d2.termine(D(2027, 9, 1), D(2027, 9, 30))), 20), "ohne Verbindung bleibt der letzte Stand")
        q = d2.registry.ref_source(uid)
        fs = []
        d2.konto_entfernen(q, fs.append)
        ok(warten(lambda: not any(k.konto == "Zuhause" for k in d2.kalender.values())), "Konto entfernt", fs)
        d2.ende()
    finally:
        p.poll() is None and p.terminate()
    # ---- Abos
    import http.server

    class Netz(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            seite = {"/muell.ics": b"BEGIN:VCALENDAR\r\nVERSION:2.0\r\nX-WR-CALNAME:M\xc3\xbcll\r\nX-APPLE-CALENDAR-COLOR:#FF2D55\r\nBEGIN:VEVENT\r\nUID:1\r\n"
                                    b"SUMMARY:Restm\xc3\xbcll\r\nDTSTART;VALUE=DATE:20270104\r\nEND:VEVENT\r\nEND:VCALENDAR\r\n", "/": b"<html>nein</html>"}.get(self.path)
            self.send_response(200 if seite else 404)
            self.end_headers()
            self.wfile.write(seite or b"")

        def do_POST(self):
            ich = "http://127.0.0.1:%d" % self.server.server_port
            leib = self.rfile.read(int(self.headers.get("Content-Length") or 0))
            if self.path == "/index.php/login/v2":
                aus = {"poll": {"token": "abc", "endpoint": ich + "/poll"}, "login": ich + "/anmelden"}
            elif self.path == "/boese/index.php/login/v2":
                aus = {"poll": {"token": "abc", "endpoint": "http://woanders.invalid/poll"}, "login": ich + "/anmelden"}
            elif self.path == "/poll" and self.server.bereit and leib == b"token=abc":
                aus = {"server": ich, "loginName": "anna", "appPassword": "xyz"}
            else:
                self.send_response(404)
                self.end_headers()
                return
            self.send_response(200)
            self.end_headers()
            self.wfile.write(json.dumps(aus).encode())

        def log_message(self, *_a):
            pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Netz)
    srv.bereit = False
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    u = "http://127.0.0.1:%d" % srv.server_port
    d = neue_daten()
    w, f = im_faden(d, lambda: zugang.abo_lesen(u + "/"))
    ok("Webseite" in getattr(f, "message", ""), "Webseite statt Kalender erkannt", f)
    w, f = im_faden(d, lambda: zugang.abo_lesen(u + "/muell.ics"))
    ok(w and (w["name"], w["farbe"], w["termine"], w["naechster"][1]) == ("Müll", "#ff2d55", 1, "Restmüll"), "Abo gelesen", (w, f))
    uid, f = im_faden(d, lambda: zugang.abo_anlegen(d.registry, w["url"], w["name"], w["farbe"], 360))
    ok(warten(lambda: any(t.titel == "Restmüll" for t in d.termine(D(2027, 1, 1), D(2027, 2, 1))), 20), "Abo zeigt seine Termine", f)
    ok(not d.kalender[uid].schreibbar and d.kalender[uid].konto_art == "webcal", "Abo ist nur zum Lesen")
    w, f = im_faden(d, lambda: zugang.nextcloud_beginnen(u + "/index.php/apps/files"))
    ok(w and w[0] == u + "/anmelden", "Nextcloud: Anmeldung im Browser", (w, f))
    _w, f = im_faden(d, lambda: zugang.nextcloud_beginnen(u + "/boese"))
    ok("fremde Adresse" in getattr(f, "message", ""), "Nextcloud: fremde Adresse abgelehnt", f)
    ok(im_faden(d, lambda: zugang.nextcloud_fragen(w[1], w[2])) == (None, None), "Nextcloud: noch nicht bestätigt")
    srv.bereit = True
    ok(im_faden(d, lambda: zugang.nextcloud_fragen(w[1], w[2]))[0] == (u, "anna", "xyz"), "Nextcloud: App-Passwort abgeholt")
    srv.shutdown()
    d.ende()


# ==================================================================== umzug
def pruefe_umzug():
    import sqlite3
    from kalender import umzug
    print("Umzug aus Thunderbird:")
    ok(not umzug.gefunden(), "ohne Thunderbird nichts zu tun")
    p = os.path.join(os.environ["HOME"], ".thunderbird", "abc.default")
    os.makedirs(p + "/calendar-data")
    with open(os.path.join(os.path.dirname(p), "profiles.ini"), "w") as f:
        f.write("[Profile0]\nName=default\nIsRelative=1\nPath=abc.default\n")
    with open(p + "/prefs.js", "w", encoding="utf-8") as f:
        for k, werte in (("k1", {"type": "storage", "uri": "moz-storage-calendar://", "name": "Privat \\u00fc", "color": "#ff0000"}),
                         ("k2", {"type": "caldav", "uri": "https://caldav.icloud.com/1/calendars/x/", "name": "iCloud", "username": "a@icloud.com"}),
                         ("k3", {"type": "ics", "uri": "https://a.at/x.ics", "name": "Müll"})):
            for a, b in werte.items():
                f.write('user_pref("calendar.registry.%s.%s", "%s");\n' % (k, a, b))
    db = sqlite3.connect(p + "/calendar-data/local.sqlite")
    db.executescript("""
CREATE TABLE cal_events (cal_id TEXT, id TEXT, time_created INTEGER, last_modified INTEGER, title TEXT, priority INTEGER, privacy TEXT, ical_status TEXT, flags INTEGER,
 event_start INTEGER, event_end INTEGER, event_stamp INTEGER, event_start_tz TEXT, event_end_tz TEXT, recurrence_id INTEGER, recurrence_id_tz TEXT, alarm_last_ack INTEGER, offline_journal INTEGER);
CREATE TABLE cal_todos (cal_id TEXT, id TEXT, time_created INTEGER, last_modified INTEGER, title TEXT, priority INTEGER, privacy TEXT, ical_status TEXT, flags INTEGER,
 todo_entry INTEGER, todo_due INTEGER, todo_completed INTEGER, todo_complete INTEGER, todo_entry_tz TEXT, todo_due_tz TEXT, recurrence_id INTEGER, recurrence_id_tz TEXT, alarm_last_ack INTEGER, todo_stamp INTEGER, offline_journal INTEGER);
CREATE TABLE cal_recurrence (item_id TEXT, cal_id TEXT, icalString TEXT);
CREATE TABLE cal_alarms (cal_id TEXT, item_id TEXT, recurrence_id INTEGER, recurrence_id_tz TEXT, icalString TEXT);
CREATE TABLE cal_attendees (item_id TEXT, recurrence_id INTEGER, recurrence_id_tz TEXT, cal_id TEXT, icalString TEXT);
CREATE TABLE cal_properties (item_id TEXT, key TEXT, value BLOB, recurrence_id INTEGER, recurrence_id_tz TEXT, cal_id TEXT);
""")

    def us(t):
        return int(t.timestamp() * 1e6)
    ev = "INSERT INTO cal_events (cal_id,id,title,flags,event_start,event_end,event_start_tz,event_end_tz,recurrence_id,recurrence_id_tz) VALUES ('k1',?,?,?,?,?,?,?,?,?)"
    db.execute(ev, ("e1", "Zahnarzt", 0, us(Z_(2027, 2, 1, 9)), us(Z_(2027, 2, 1, 10)), "Europe/Vienna", "Europe/Vienna", None, None))
    utc = dt.timezone.utc
    db.execute(ev, ("e2", "Urlaub", 8, us(dt.datetime(2027, 2, 3, tzinfo=utc)), us(dt.datetime(2027, 2, 6, tzinfo=utc)), "floating", "floating", None, None))
    db.execute(ev, ("e3", "Turnen", 16, us(Z_(2027, 2, 2, 18)), us(Z_(2027, 2, 2, 19)), "Europe/Vienna", "Europe/Vienna", None, None))
    db.execute(ev, ("e3", "Turnen später", 0, us(Z_(2027, 2, 9, 19)), us(Z_(2027, 2, 9, 20)), "Europe/Vienna", "Europe/Vienna", us(Z_(2027, 2, 9, 18)), "Europe/Vienna"))
    db.execute("INSERT INTO cal_recurrence VALUES ('e3','k1','RRULE:FREQ=WEEKLY;COUNT=3\r\n')")
    db.execute("INSERT INTO cal_alarms VALUES ('k1','e1',NULL,NULL,'BEGIN:VALARM\r\nACTION:DISPLAY\r\nTRIGGER:-PT15M\r\nEND:VALARM\r\n')")
    db.execute("INSERT INTO cal_properties VALUES ('e1','LOCATION','Wien, Ring 1',NULL,NULL,'k1')")
    db.execute("INSERT INTO cal_todos (cal_id,id,title,flags,todo_due,todo_due_tz) VALUES ('k1','t1','Milch',0,?,'Europe/Vienna')", (us(Z_(2027, 2, 4, 12)),))
    db.commit()
    db.close()
    funde = {f.art: f for f in umzug.alle()}
    ok(umzug.gefunden() and set(funde) == {"lokal", "konto", "abo"} and funde["lokal"].name == "Privat ü" and funde["lokal"].anzahl == 4, "Kalender gefunden",
       [(f.art, f.name, f.anzahl) for f in funde.values()])
    ok(funde["konto"].host == "caldav.icloud.com" and funde["konto"].nutzer == "a@icloud.com", "Konto erkannt")
    es = umzug.termine(funde["lokal"])
    d = neue_daten()
    n, f = im_faden(d, lambda: d.uebernehmen("Privat", "#ff0000", es))
    ok(f is None and n == 4, "alles übernommen", (n, f))
    warten(lambda: any(k.name == "Privat" and not k.aufgaben for k in d.kalender.values()))
    k = next(k for k in d.kalender.values() if k.name == "Privat" and not k.aufgaben)
    ts = d.vorkommen(k.uid, D(2027, 2, 1), D(2027, 3, 1))
    wann = sorted((t.titel, str(t.beginn)[:16]) for t in ts)
    ok(wann == [("Turnen", "2027-02-02 18:00"), ("Turnen", "2027-02-16 18:00"), ("Turnen später", "2027-02-09 19:00"), ("Urlaub", "2027-02-03"),
                ("Zahnarzt", "2027-02-01 09:00")], "Zeiten, Serie und Ausnahme stimmen", wann)
    t = next(t for t in ts if t.titel == "Zahnarzt")
    u = next(t for t in ts if t.titel == "Urlaub")
    ok(t.ort == "Wien, Ring 1" and t.wecker and u.ganztags and u.ende == D(2027, 2, 6), "Ort, Erinnerung und Ganztägiges", (t, u))
    d.ende()


# ==================================================================== dienst
def pruefe_dienst():
    import stat
    from gi.repository import Gio
    print("Hintergrunddienst:")
    heim = os.environ["HOME"]
    dienst = os.path.join(HIER, "boskoop-kalender-dienst")
    if not os.listdir(os.path.join(heim, ".config")):
        t = time.time()
        ok(subprocess.run([sys.executable, dienst, "--anmeldung"]).returncode == 0 and time.time() - t < 3, "ohne Kalender endet er sofort")
    gerufen = os.path.join(heim, "gerufen")
    starter = os.path.join(heim, "starter")
    with open(starter, "w") as f:
        f.write('#!/bin/sh\necho "$@" >> "%s"\n' % gerufen)
    os.chmod(starter, 0o755)
    os.makedirs(os.path.join(heim, ".config", "boskoop"), exist_ok=True)
    einst = os.path.join(heim, ".config", "boskoop", "kalender.json")
    with open(einst, "w") as f:
        json.dump({"spaeter": 0, "feiertage": [["AT", ""]]}, f)
    # ---- eigener Mitteilungsdienst
    bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
    info = Gio.DBusNodeInfo.new_for_xml("""<node><interface name="org.freedesktop.Notifications">
<method name="Notify"><arg type="s" direction="in"/><arg type="u" direction="in"/><arg type="s" direction="in"/><arg type="s" direction="in"/>
<arg type="s" direction="in"/><arg type="as" direction="in"/><arg type="a{sv}" direction="in"/><arg type="i" direction="in"/><arg type="u" direction="out"/></method>
<method name="CloseNotification"><arg type="u" direction="in"/></method></interface></node>""")
    da, zu = [], []

    def ruf(_c, _s, _p, _i, was, w, inv):
        w = w.unpack()
        if was == "Notify":
            da.append(w)
            inv.return_value(GLib.Variant("(u)", (len(da),)))
        else:
            zu.append(w[0])
            inv.return_value(None)
    bus.register_object("/org/freedesktop/Notifications", info.interfaces[0], ruf, None, None)
    Gio.bus_own_name_on_connection(bus, "org.freedesktop.Notifications", 0, None, None)

    def sag(signal_, *w):
        bus.emit_signal(None, "/org/freedesktop/Notifications", "org.freedesktop.Notifications", signal_, GLib.Variant("(us)" if isinstance(w[1], str) else "(uu)", w))
    p = subprocess.Popen([sys.executable, dienst], env=dict(os.environ, BOSKOOP_KALENDER=starter))
    try:
        d = neue_daten()
        k = d.standard().uid
        jetzt = dt.datetime.now(Z).replace(microsecond=0)
        in10 = jetzt + dt.timedelta(minutes=10, seconds=4)
        tun(d.neu, Entwurf(titel="Kino <3", ort="Saal 2", beginn=in10, ende=in10 + dt.timedelta(hours=2), kal=k, wecker=[("vor", 10, None)],
                           notiz="https://meet.google.com/abc-defg-hij"))
        tun(d.neu, Entwurf(art="aufgabe", titel="Milch", kal=d.standard("Task List").uid, faellig=jetzt.date(), ganztags=True))
        ziel = os.path.join(heim, ".cache", "boskoop", "kalender", "termine.json")

        def lesen():
            try:
                with open(ziel) as f:
                    return json.load(f)
            except (OSError, ValueError):
                return {}
        w = warten(lambda: [t for t in lesen().get("termine", []) if t["titel"] == "Kino <3"] and lesen().get("aufgaben") and lesen(), 25) or {}
        t = next((t for t in w.get("termine", []) if t["titel"] == "Kino <3"), {})
        ok(w.get("fassung") == 1 and dt.datetime.fromisoformat(t["beginn"]) == in10 and t["kalender"] == k and "meet.google" in t["link"] and
           {"id", "titel", "beginn", "ende", "ganztags", "farbe", "kalender", "ort", "link", "status", "wiederholt"} == set(t), "Datei für die Widgets", t or w)
        ok(stat.S_IMODE(os.stat(ziel).st_mode) == 0o600, "nur für einen selbst lesbar")
        ok([a["titel"] for a in w["aufgaben"]] == ["Milch"] and w["aufgaben"][0]["faellig"] == str(jetzt.date()), "Aufgabe in der Datei", w["aufgaben"])
        ok({"termine", "aufgaben", "feiertage"} <= {x["art"] for x in w["kalender"]}, "Kalender in der Datei", w["kalender"])
        ok(warten(lambda: da, 25), "Erinnerung kommt")
        if da:
            _app, _alt, _bild, titel, text, knoepfe, hin, _z = da[0]
            ok(titel == "Kino <3" and "Heute, " in text and "Saal 2" in text and knoepfe[::2] == ["default", "beitreten", "spaeter"] and "sound-name" in hin,
               "Titel, Zeit, Ort und Knöpfe", da[0])
            sag("ActionInvoked", 1, "spaeter")
            ok(warten(lambda: len(da) > 1, 15), "„Später“ erinnert noch einmal", (da, zu))
            sag("ActionInvoked", len(da), "default")
            warten(lambda: os.path.exists(gerufen))
            with open(gerufen) as f:
                r = f.read().strip()
            ok(r == "--termin " + t["id"], "Klick öffnet den Termin", r)
        tun(d.neu, Entwurf(titel="Leise", beginn=jetzt + dt.timedelta(minutes=5), ende=jetzt + dt.timedelta(minutes=6), kal=k))
        ok(warten(lambda: any(t["titel"] == "Leise" for t in lesen().get("termine", []))), "Datei zieht nach")
        with open(einst, "w") as f:
            json.dump({"feiertage": []}, f)
        ok(warten(lambda: not any(x["art"] == "feiertage" for x in lesen()["kalender"])), "Einstellungen wirken ohne Neustart")
        ok(subprocess.run([sys.executable, dienst], timeout=10).returncode == 0, "ein zweiter Dienst endet gleich")
        with open("/proc/%d/smaps_rollup" % p.pid) as f:
            pss = next(int(z.split()[1]) for z in f if z.startswith("Pss:"))
        ok(pss < 60000, "Speicher des Dienstes: %d MB" % (pss // 1024), pss)
        d.ende()
    finally:
        p.terminate()
        ok(p.wait(10) == 0, "endet sauber")


# ==================================================================== fenster
def pruefe_fenster():
    """Mit echten Mausereignissen (XTest), so wie es ein Mensch bedient"""
    if not os.environ.get("DISPLAY"):
        print("  (kein Bildschirm und kein xvfb-run: Fenster nicht geprüft)")
        return
    os.environ["BOSKOOP_KALENDER_OHNE_DIENST"] = "1"
    import gi
    gi.require_version("Gtk", "3.0")
    gi.require_version("Gdk", "3.0")
    from gi.repository import Gdk, Gio, Gtk
    from kalender import app as app_, drucken
    kritisch = []
    alt = sys.excepthook
    sys.excepthook = lambda *w: (kritisch.append(str(w[1])), alt(*w))
    os.makedirs(os.path.join(os.environ["HOME"], ".config", "boskoop"), exist_ok=True)
    with open(os.path.join(os.environ["HOME"], ".config", "boskoop", "kalender.json"), "w") as f:
        json.dump({"feiertage": [["AT", ""]], "ansicht": "woche", "breite": 1240, "hoehe": 780}, f)
    Gtk.Settings.get_default().set_property("gtk-enable-animations", False)
    a = app_.App()
    a.set_flags(a.get_flags() | Gio.ApplicationFlags.NON_UNIQUE)
    a.register(None)
    a.activate()
    h = a.fenster
    d = a.daten
    print("Fenster:")
    ok(warten(lambda: d.registry and h.get_mapped() and d.standard(), 20), "Fenster da, Kalender bereit")
    ok(warten(lambda: h.ansicht.get_mapped() and h.ansicht.get_allocated_width() > 500), "Wochenansicht")
    ruhe = lambda: warten(lambda: not d._laeuft and not d._neu and not d._holt) and warte(60)   # noqa: E731

    def warte(ms):
        ende = time.time() + ms / 1000
        warten(lambda: time.time() > ende)
        return True
    import ctypes
    x11, xtst = ctypes.CDLL("libX11.so.6"), ctypes.CDLL("libXtst.so.6")
    x11.XOpenDisplay.restype = ctypes.c_void_p
    x11.XOpenDisplay.argtypes = [ctypes.c_char_p]
    x11.XFlush.argtypes = [ctypes.c_void_p]
    xtst.XTestFakeButtonEvent.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_int, ctypes.c_ulong]
    xtst.XTestFakeMotionEvent.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_ulong]
    schirm = x11.XOpenDisplay(None)

    def zur(w, x, y):
        _o, ox, oy = w.get_window().get_origin()
        al = w.get_allocation()
        if not w.get_has_window():
            ox, oy = ox + al.x, oy + al.y
        xtst.XTestFakeMotionEvent(schirm, -1, int(ox + x), int(oy + y), 0)
        x11.XFlush(schirm)
        warte(30)

    def knopf(runter, nr=1):
        xtst.XTestFakeButtonEvent(schirm, nr, int(runter), 0)
        x11.XFlush(schirm)
        warte(30)

    def klick(w, x, y, nr=1, mal=1):
        zur(w, x, y)
        for _i in range(mal):
            knopf(True, nr)
            knopf(False, nr)

    def ziehen(w, x0, y0, x1, y1):
        zur(w, x0, y0)
        knopf(True)
        for i in range(1, 6):
            zur(w, x0 + (x1 - x0) * i / 5, y0 + (y1 - y0) * i / 5)
        knopf(False)
        warte(60)

    def taste(k, mods=0):
        ev = Gdk.Event.new(Gdk.EventType.KEY_PRESS)
        ev.window, ev.keyval, ev.state, ev.time = h.get_window(), k, Gdk.ModifierType(mods), Gdk.CURRENT_TIME
        ev.set_device(Gdk.Display.get_default().get_default_seat().get_keyboard())
        ok_, ks = Gdk.Keymap.get_for_display(Gdk.Display.get_default()).get_entries_for_keyval(k)
        ev.hardware_keycode = ks[0].keycode if ok_ and ks else 0
        h.event(ev)
        warte(60)
    montag = D(2027, 3, 1)
    fund = lambda text, von=montag, bis=D(2027, 4, 1): [t for t in h.eintraege(von, bis) if t.titel == text and t.art == "termin"]     # noqa: E731
    h.zeigen(montag, "woche")
    warte(400)
    ruhe()
    v = h.ansicht
    v._rolle_setzen(v._begrenzt(7.5 * v.stunde))
    warte(60)

    def stelle(tag, stunde):
        """Punkt in der Wochenansicht zu Tag und Uhrzeit: einmal von der Ansicht selbst abgelesen"""
        b, hoch = v.get_allocated_width(), v.get_allocated_height()
        soll = Z_(tag.year, tag.month, tag.day, int(stunde), int(stunde % 1 * 60))
        xs = [x for x in range(30, b, 8) if (w := v.zeit_bei(x, hoch - 60)) and (w.date() if isinstance(w, dt.datetime) else w) == tag]
        x = xs[len(xs) // 2]
        ys = [y for y in range(0, hoch) if isinstance(w := v.zeit_bei(x, y), dt.datetime) and w == soll]
        return x, ys[0] + 1
    # ---- Ziehen im Leeren legt an, der Editor geht auf
    x, y = stelle(D(2027, 3, 2), 9)
    x1, y1 = stelle(D(2027, 3, 2), 11)
    ziehen(v, x, y, x1, y1)
    ok(warten(lambda: h.blase and type(h.blase).__name__ == "Editor"), "Aufziehen öffnet den Editor", h.blase)
    e = h.blase
    ok(e and (e.e.beginn, e.e.ende) == (Z_(2027, 3, 2, 9), Z_(2027, 3, 2, 11)), "mit der aufgezogenen Zeit", e and (e.e.beginn, e.e.ende))
    e.titel.set_text("Zahnarzt")
    e.sichern()
    ok(warten(lambda: fund("Zahnarzt")), "Termin steht im Kalender")
    ruhe()

    def bei(t, wo=0.5):
        r = warten(lambda: h.ansicht.rect_von(t), 3)
        return r.x + r.width / 2, r.y + r.height * wo
    # ---- verschieben, verlängern, kopieren, widerrufen
    t = fund("Zahnarzt")[0]
    x, y = bei(t)
    x1, y1 = stelle(D(2027, 3, 4), 14)
    _x, y0 = stelle(D(2027, 3, 2), 10)
    ziehen(v, x, y0, x1, y1)
    warten(lambda: fund("Zahnarzt") and fund("Zahnarzt")[0].beginn.day == 4)
    ruhe()
    t = fund("Zahnarzt")[0]
    ok((t.beginn, t.ende) == (Z_(2027, 3, 4, 13), Z_(2027, 3, 4, 15)), "verschieben auf einen anderen Tag", (t.beginn, t.ende))
    r = v.rect_von(t)
    ziehen(v, r.x + r.width / 2, r.y + r.height - 2, r.x + r.width / 2, stelle(D(2027, 3, 4), 16.5)[1])
    warten(lambda: fund("Zahnarzt")[0].ende.hour == 16)
    ruhe()
    t = fund("Zahnarzt")[0]
    ok((t.beginn, t.ende) == (Z_(2027, 3, 4, 13), Z_(2027, 3, 4, 16, 30)), "am unteren Rand verlängern", (t.beginn, t.ende))
    h.widerrufen()
    ok(warten(lambda: fund("Zahnarzt")[0].ende == Z_(2027, 3, 4, 15)), "⌘Z macht es rückgängig")
    ruhe()
    h.wiederholen()
    ok(warten(lambda: fund("Zahnarzt")[0].ende == Z_(2027, 3, 4, 16, 30)), "⇧⌘Z wieder her")
    ruhe()
    # ---- Karte, Doppelklick, Löschen mit der Taste
    klick(v, *bei(fund("Zahnarzt")[0]))
    ok(warten(lambda: type(h.blase).__name__ == "Karte"), "Klick zeigt die Karte", h.blase)

    def knopf_mit(w, text):
        if isinstance(w, Gtk.Button) and w.get_label() == text:
            return w
        return next((k for c in (w.get_children() if isinstance(w, Gtk.Container) else ()) for k in [knopf_mit(c, text)] if k), None)
    warte(400)
    b = knopf_mit(h.blase, "Bearbeiten")
    al, (_da, bx, by) = b.get_allocation(), b.get_window().get_origin()
    _da, wx, wy = h.get_window().get_origin()
    klick(h, bx + al.x + al.width / 2 - wx, by + al.y + al.height / 2 - wy)
    ok(warten(lambda: type(h.blase).__name__ == "Editor" and h.blase.get_mapped()), "„Bearbeiten“ auf der Karte öffnet den Editor", h.blase)
    warte(300)
    ok(type(h.blase).__name__ == "Editor" and h.blase.get_mapped() and h.blase.get_allocated_height() > 200, "und er bleibt offen", h.blase)
    h.karten_zu()
    warte(100)
    h.auswaehlen(fund("Zahnarzt"))
    v.grab_focus()
    h.duplizieren()
    ok(warten(lambda: len(fund("Zahnarzt")) == 2), "Duplizieren")
    h.karten_zu()
    ruhe()
    h.auswaehlen(fund("Zahnarzt")[1:])
    v.grab_focus()
    taste(Gdk.KEY_Delete)
    ok(warten(lambda: len(fund("Zahnarzt")) == 1), "Löschen mit der Taste")
    ruhe()
    v.grab_focus()
    h.auswaehlen(fund("Zahnarzt"))
    taste(Gdk.KEY_Left, int(Gdk.ModifierType.MOD1_MASK))
    ok(warten(lambda: fund("Zahnarzt")[0].beginn == Z_(2027, 3, 3, 13)), "⌥← rückt einen Tag", fund("Zahnarzt"))
    ruhe()
    h.kopieren(fund("Zahnarzt"), None)
    warte(150)
    h.einsetzen(Z_(2027, 3, 5, 8))
    ok(warten(lambda: [t for t in fund("Zahnarzt") if t.beginn == Z_(2027, 3, 5, 8)]), "Kopieren und Einsetzen", fund("Zahnarzt"))
    ruhe()
    # ---- Schnelleingabe
    h.schnell("Yoga jeden Mittwoch 18:30-20 Uhr ab 3. März 2027")
    b = h.blase
    ok(b and "18:30" in b.wann.get_text() and b.was.get_text() == "Yoga", "Schnelleingabe zeigt, was sie versteht", b and b.wann.get_text())
    b._fertig()
    ok(warten(lambda: len(fund("Yoga")) == 5, 6), "Serie aus der Schnelleingabe", fund("Yoga"))
    h.zeigen(montag, "woche")
    warte(300)
    ruhe()
    # ---- Serie ziehen: Rückfrage
    fragen = lambda: [w for w in Gtk.Window.list_toplevels() if isinstance(w, Gtk.MessageDialog) and w.get_visible()]      # noqa: E731
    t = fund("Yoga", montag, D(2027, 3, 8))[0]
    if not v.rect_von(t):
        v.hin(t)
        warte(400)
    x, y = bei(t, 0.5)
    ziehen(v, x, y, stelle(D(2027, 3, 5), 15)[0], y)
    ok(warten(fragen), "Serie: es wird gefragt")
    if fragen():
        fragen()[0].response(0)
    ok(warten(lambda: sorted(t.beginn.day for t in fund("Yoga")) == [5, 10, 17, 24, 31]), "nur dieser Termin wandert", sorted(t.beginn.day for t in fund("Yoga")))
    ruhe()
    t = next(t for t in fund("Yoga") if t.beginn.day == 17)
    h.loeschen([t])
    fragen()[0].response(1)
    ok(warten(lambda: sorted(t.beginn.day for t in fund("Yoga")) == [5, 10]), "alle künftigen gelöscht", sorted(t.beginn.day for t in fund("Yoga")))
    ruhe()
    h.loeschen([next(t for t in fund("Yoga") if t.beginn.day == 10)])
    fragen()[0].response(Gtk.ResponseType.CANCEL)
    ruhe()
    ok(len(fund("Yoga")) == 2, "Abbrechen lässt alles, wie es ist")
    # ---- Monat: Termin ziehen, Uhrzeit bleibt
    h.wechseln("monat", montag)
    warte(400)
    ruhe()
    m = h.ansicht
    t = next(t for t in fund("Zahnarzt") if t.beginn.day == 3)
    x, y = bei(t)
    ziel = next((x_, y_) for y_ in range(60, m.get_allocated_height(), 15) for x_ in range(20, m.get_allocated_width(), 30) if m.zeit_bei(x_, y_) == D(2027, 3, 18))
    ziehen(m, x, y, ziel[0] + 40, ziel[1] + 30)
    ok(warten(lambda: [t for t in fund("Zahnarzt") if t.beginn == Z_(2027, 3, 18, 13)]), "im Monat gezogen, die Uhrzeit bleibt", fund("Zahnarzt"))
    ruhe()
    # ---- alle Ansichten malen ohne Fehler, blättern, zoomen
    for art in ("tag", "tage", "jahr", "liste", "aufgaben", "monat", "woche"):
        h.wechseln(art, montag)
        warte(150)
        h.ansicht.blaettern(1) if art != "aufgaben" else None
        warte(200)
        h.ansicht.zoomen(1.15) if hasattr(h.ansicht, "zoomen") else None
        warte(50)
        ok(h.art == art and h.stapel.get_visible_child_name() == art, "Ansicht %s" % art)
    # ---- Karte, Bearbeiten, Abbrechen, immer wieder: hier stürzte GTK ab (Standardknopf einer Blase, die es nicht mehr gab)
    Gtk.Settings.get_default().set_property("gtk-enable-animations", True)
    n = 0
    for i in range(10):
        t = fund("Zahnarzt")[0]
        h.karte_zeigen(t, h.karten_ort, h.ansicht.rect_von(t) or h._mitte(h.karten_ort))
        warte(30 if i % 2 else 300)
        if i % 3 == 2:
            ev = Gdk.Event.new(Gdk.EventType.KEY_PRESS)
            ev.window, ev.keyval, ev.time = h.get_window(), Gdk.KEY_Return, Gdk.CURRENT_TIME
            ev.set_device(Gdk.Display.get_default().get_default_seat().get_keyboard())
            h.blase.event(ev)
        else:
            knopf_mit(h.blase, "Bearbeiten").clicked()
        n += bool(warten(lambda: type(h.blase).__name__ == "Editor" and h.blase.get_mapped(), 5))
        warte(30 if i % 2 else 300)
        h.blase.verwerfen()
        warte(300 if i % 2 else 30)
    warte(300)
    Gtk.Settings.get_default().set_property("gtk-enable-animations", False)
    ok(n == 10 and h.get_default_widget() is None, "zehnmal Karte und Bearbeiten, mit Klick und Eingabetaste", n)
    # ---- zwei Finger spreizen
    def kneif(w, x, y, faktoren):
        for phase, f in [(Gdk.TouchpadGesturePhase.BEGIN, 1.0)] + [(Gdk.TouchpadGesturePhase.UPDATE, f) for f in faktoren] + [
                (Gdk.TouchpadGesturePhase.END, faktoren[-1])]:
            ev = Gdk.Event.new(Gdk.EventType.TOUCHPAD_PINCH)
            p = ev.touchpad_pinch
            p.window, p.phase, p.n_fingers, p.x, p.y, p.scale, p.time = w.get_window(), phase, 2, x, y, f, Gdk.CURRENT_TIME
            ev.set_device(Gdk.Display.get_default().get_default_seat().get_pointer())
            w.event(ev)
            if phase == Gdk.TouchpadGesturePhase.UPDATE:
                warte(20)
    v = h.ansicht
    h.einst["stunde"] = 52
    warte(400)
    m0 = v._minute(300)
    kneif(v, 200, 300, [1.1, 1.3, 1.5])
    ok(h.einst["stunde"] == 78 and abs(v._minute(300) - m0) < 2 and v._hoehe is None, "zwei Finger spreizen: Stunden werden höher, die Stelle bleibt",
       (h.einst["stunde"], v._minute(300) - m0))
    h.activate_action("groesser", None)
    ok(h.einst["stunde"] == 78, "die Tasten, die Touchégg dazu schickt, zählen nicht doppelt", h.einst["stunde"])
    warte(450)
    h.activate_action("groesser", None)
    ok(h.einst["stunde"] == 90, "⌘+ geht weiter", h.einst["stunde"])
    kneif(v, 200, 300, [0.8, 0.1])
    ok(h.einst["stunde"] == 24, "zusammenziehen bis zur kleinsten Höhe", h.einst["stunde"])
    h.einst["stunde"] = 52
    h.wechseln("monat", montag)
    warte(100)
    g0 = h.einst["groesse"]
    kneif(h.ansicht, 200, 300, [1.05, 1.2])
    ok(h.einst["groesse"] > g0, "im Monat wird die Schrift größer", h.einst["groesse"])
    h.einst["groesse"] = g0
    h.alles_neu()
    # ---- Mini-Monat links oben: die Wochen laufen mit den Fingern mit
    def rollt(w, dy, halt=False):
        ev = Gdk.Event.new(Gdk.EventType.SCROLL)
        s = ev.scroll
        s.window, s.direction, s.delta_y, s.is_stop, s.x, s.y, s.time = w.get_window(), Gdk.ScrollDirection.SMOOTH, dy, halt, 80, 100, Gdk.CURRENT_TIME
        ev.set_device(Gdk.Display.get_default().get_default_seat().get_pointer())
        w.event(ev)
    h.wechseln("woche", montag)
    mini = h.seite.monate[0]
    warte(400)
    p0, tag0 = mini.pos, h.ansicht.tag
    ok(p0 == mini._woche_von(D(2027, 3, 1)) and mini.monat == D(2027, 3, 1), "Mini-Monat zeigt den März", (p0, mini.monat))
    rollt(mini, 0.3)
    ok(p0 < mini.pos < p0 + 1, "er folgt den Fingern stufenlos", mini.pos - p0)
    for _i in range(6):
        rollt(mini, 0.3)
    rollt(mini, 0, True)
    ok(warten(lambda: mini.pos == round(mini.pos), 2) and mini.pos > p0 + 1, "und rastet an einer Woche ein", mini.pos - p0)
    ok(mini.monat > D(2027, 3, 1) and h.ansicht.tag == tag0, "der Monatsname geht mit, die Ansicht bleibt", mini.monat)
    zb, oben, zh = mini._raster()
    ok(mini._tag_bei(zb / 2, oben + 17 + zh / 2) == mini._tag_der(int(mini.pos)), "ein Klick trifft den gezeigten Tag")
    mini.blaettern(-1)
    ok(warten(lambda: mini.pos == mini._woche_von(mini.monat), 2), "die Pfeile gleiten zum Monat")
    # ---- Suche
    h.zeigen(montag, "woche")
    h.suche.set_text("zahn")
    ok(warten(lambda: h.stapel.get_visible_child_name() == "suche"), "Suche zeigt Treffer")
    ruhe()
    h._suche_aus()
    ok(h.stapel.get_visible_child_name() == "woche", "und geht wieder weg")
    # ---- Aufgaben
    h.aufgabe_neu("Milch kaufen morgen 9 Uhr")
    morgen = dt.date.today() + dt.timedelta(days=1)
    auf = lambda: [t for li in d.liste_aufgaben.values() for t in li if t.titel == "Milch kaufen"]      # noqa: E731
    ok(warten(lambda: auf() and auf()[0].faellig.date() == morgen), "Aufgabe mit Datum aus dem Text", auf())
    ruhe()
    h.abhaken(auf()[0])
    ok(warten(lambda: auf()[0].erledigt), "abgehakt")
    ruhe()
    # ---- Befehlszeile (Widgets, Erinnerungen)
    a.activate_action("heute", None)
    warte(200)
    t = next(t for t in fund("Zahnarzt") if t.beginn.day == 18)

    class Zeile:
        def __init__(self, *w):
            self.w = ["boskoop-kalender"] + list(w)

        def get_arguments(self):
            return self.w

        def create_file_for_arg(self, w):
            return Gio.File.new_for_path(w)
    a.do_command_line(Zeile("--termin", t.id))
    ok(warten(lambda: h.ansicht.tag <= D(2027, 3, 18) and t.id in h.auswahl and type(h.blase).__name__ == "Karte", 5), "--termin zeigt den Termin", (h.ansicht.tag, h.blase))
    h.karten_zu()
    a.do_command_line(Zeile("--tag", "2027-05-06"))
    ok(warten(lambda: h.ansicht.tag.month == 5), "--tag", h.ansicht.tag)
    a.do_command_line(Zeile("--neu", "2027-05-06T10:00"))
    ok(warten(lambda: type(h.blase).__name__ == "Editor" and h.blase.e.beginn == Z_(2027, 5, 6, 10)), "--neu", h.blase)
    h.blase.verwerfen()
    warte(100)
    a.do_command_line(Zeile("--schnell", "Oma anrufen"))
    ok(warten(lambda: type(h.blase).__name__ == "Schnell" and h.blase.eingabe.get_text() == "Oma anrufen"), "--schnell")
    h.blase._weg()
    a.do_command_line(Zeile("--erledigt", auf()[0].id))
    ok(warten(lambda: not auf()[0].erledigt), "--erledigt schaltet um")
    ruhe()
    # ---- Kalenderdatei öffnen
    datei = os.path.join(os.environ["HOME"], "fest.ics")
    with open(datei, "w") as f:
        f.write("BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:x\r\nBEGIN:VEVENT\r\nUID:fest1\r\nDTSTAMP:20270101T000000Z\r\nDTSTART;VALUE=DATE:20270320\r\n"
                "SUMMARY:Frühlingsfest\r\nEND:VEVENT\r\nEND:VCALENDAR\r\n")
    a.do_command_line(Zeile(datei))
    fenster = lambda name: next((w for w in Gtk.Window.list_toplevels() if type(w).__name__ == name and w.get_visible()), None)     # noqa: E731
    ok(warten(lambda: fenster("Hinein")), ".ics öffnet das Fenster zum Hinzufügen")
    fenster("Hinein")._los()
    ok(warten(lambda: fund("Frühlingsfest")), "und landet im Kalender")
    ruhe()
    # ---- Einstellungen, Konten, Drucken
    for seite in ("allgemein", "aussehen", "termine", "erinnerungen", "konten", "feiertage"):
        h.einstellungen(seite)
        warte(80)
    ef = fenster("Einstellfenster")
    ok(bool(ef), "Einstellungen, alle sechs Seiten")
    ef.destroy()
    for art in (None, "icloud", "nextcloud", "caldav", "abo", "thunderbird"):
        h.konto_neu(art)
        warte(80)
        k = fenster("Kontofenster")
        ok(bool(k), "Konto hinzufügen: %s" % (art or "Auswahl"))
        if k:
            k.destroy()
            warte(30)
    for art in ("tag", "woche", "monat", "jahr", "liste"):
        h.wechseln(art, montag)
        warte(120)
        ruhe()
        ziel = os.path.join(os.environ["HOME"], art + ".pdf")
        drucken.drucken(h, ziel)
        warten(lambda: os.path.exists(ziel) and os.path.getsize(ziel) > 3000, 5)
        ok(os.path.exists(ziel) and os.path.getsize(ziel) > 3000, "Drucken: %s" % art)
    ok(not kritisch, "keine Fehler nebenbei", kritisch)
    sys.excepthook = alt
    with open("/proc/self/smaps_rollup") as f:
        print("  Speicher nach allem: %d MB" % (next(int(z.split()[1]) for z in f if z.startswith("Pss:")) // 1024))
    h.schliessen()
    warte(100)
    ok(a.fenster is None, "Fenster zu")


for _name in ("kern", "daten", "server", "umzug", "dienst", "fenster"):
    if _name in TEILE:
        globals()["pruefe_" + _name]()
print("\n%s" % ("Alles in Ordnung." if not FEHLER else "%d Fehler:\n  " % len(FEHLER) + "\n  ".join(FEHLER)))
os._exit(1 if FEHLER else 0)
