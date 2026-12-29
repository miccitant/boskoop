"""Beispieldaten für die Vorschauen in der Bibliothek (kein Netz, nichts Persönliches)"""
import math
from datetime import date, datetime, timedelta

from .kern import _

H = date(2026, 5, 14)
T0 = 1778745600                         # 14. Mai 2026, 10 Uhr in Mitteleuropa


def wetter():
    codes = [1, 1, 2, 2, 2, 3, 61, 61, 80, 2, 1, 0]
    st = [{"zeit": T0 + i * 3600, "temp": 19 + 5 * math.sin((i - 1) / 24 * 2 * math.pi), "code": codes[i % 12],
           "regen": [0, 0, 5, 10, 10, 25, 60, 70, 45, 10, 0, 0][i % 12], "menge": [0, 0, 0, 0, 0, 0, .8, 1.4, .5, 0, 0, 0][i % 12],
           "tag": 6 <= (10 + i) % 24 < 21, "uv": max(0, 6 * math.sin((i + 4) / 14 * math.pi)) if i < 10 else 0} for i in range(72)]
    tage = [(2, 23, 12, 60), (61, 18, 11, 85), (3, 19, 9, 20), (1, 22, 10, 5), (0, 26, 13, 0), (0, 28, 15, 0), (95, 25, 16, 70), (2, 22, 12, 15)]
    return {"abstand": 7200, "jetzt": {"temp": 21, "gefuehlt": 20, "code": 1, "tag": True, "feuchte": 48, "wind": 14, "richtung": 290,
                                       "boeen": 28, "druck": 1016}, "stunden": st,
            "tage": [{"zeit": T0 - 36000 + i * 86400, "code": c, "hoch": h, "tief": t, "regen": r, "auf": T0 - 36000 + i * 86400 + 19000,
                      "unter": T0 - 36000 + i * 86400 + 73200, "uv": 6} for i, (c, h, t, r) in enumerate(tage)]}


def system():
    k = lambda a, b, f, p: [a + b * (math.sin(i / f + p) * .5 + math.sin(i / 2.3 + p) * .22 + .5) for i in range(60)]     # noqa: E731
    return {"cpu": .23, "ram": .54, "ram_gesamt": 8e9, "ram_frei": 3.7e9, "auslagerung": 0, "rein": 2.4e6, "raus": 3.1e5, "temp": 52,
            "luefter": [2160], "last": ["0.42"], "verlauf": {"cpu": k(.08, .4, 7, 0), "ram": k(.5, .06, 14, 1), "rein": k(1e5, 3e6, 5, 2),
                                                             "raus": k(5e4, 5e5, 6, 4), "temp": k(46, 9, 11, 1)}}


def kalender():
    def t(tag, h, mi, dauer, titel, farbe, ort="", ganz=False, art="termine", link=""):
        v = datetime(2026, 5, 14 + tag, h, mi)
        return {"id": titel, "titel": titel, "von": v, "bis": v + timedelta(minutes=dauer), "ganztags": ganz, "ort": ort, "farbe": farbe,
                "link": link, "art": art, "kalender": "a"}
    return {"namen": {"a": _("Familie")},
            "termine": [t(0, 0, 0, 1440, _("Biotonne rausstellen"), "#30c759", ganz=True),
                        t(0, 11, 30, 45, _("Zahnarzt"), "#0a84ff", _("Hauptstraße 12")),
                        t(0, 15, 0, 60, _("Kaffee mit Anna"), "#ff9500", _("Café am Eck")),
                        t(0, 19, 0, 120, _("Chorprobe"), "#bf5af2", _("Pfarrsaal")),
                        t(1, 9, 0, 60, _("Elternabend"), "#0a84ff", _("Schule")),
                        t(2, 0, 0, 1440, _("Oma hat Geburtstag"), "#ff375f", ganz=True, art="geburtstage"),
                        t(4, 14, 0, 90, _("Fahrrad zum Service"), "#2ec4b6")],
            "aufgaben": [{"id": "1", "titel": _("Blumen gießen"), "erledigt": False, "faellig": H, "farbe": "#30c759"},
                         {"id": "2", "titel": _("Rechnung bezahlen"), "erledigt": False, "faellig": H + timedelta(days=1), "farbe": "#ff9500"},
                         {"id": "3", "titel": _("Geschenk besorgen"), "erledigt": False, "faellig": None, "farbe": "#ff375f"},
                         {"id": "4", "titel": _("Fotos sortieren"), "erledigt": True, "faellig": None, "farbe": "#0a84ff"}]}


def fuer(name):
    if name == "Wetter":
        return wetter()
    if name == "System":
        return system()
    if name == "Kalenderdaten":
        return kalender()
    return {
        "Luft": lambda: {"index": 32, "pm25": 7.4, "pm10": 13, "ozon": 84, "no2": 11, "pollen": [0, 12, 48, 0, 0, 0]},
        "Kurse": lambda: {"tag": "2026-05-14", "kurse": {"EUR": 1, "USD": 1.12, "CHF": .95, "GBP": .86, "CZK": 24.6, "HUF": 388, "PLN": 4.25,
                                                         "JPY": 171.0, "SEK": 11.1, "TRY": 52.0}},
        "KursVerlauf": lambda: {"werte": [("", 1.08 + .03 * math.sin(i / 9) + .012 * math.sin(i / 2.7) + i * .0004) for i in range(64)]},
        "HeuteVor": lambda: {"tag": "05/14", "ereignisse": [
            {"jahr": 1796, "text": _("Der Arzt Edward Jenner impft zum ersten Mal einen Menschen gegen die Pocken."), "link": "", "bild": ""},
            {"jahr": 1973, "text": _("Skylab, die erste Raumstation der USA, startet ins All."), "link": "", "bild": ""},
            {"jahr": 1955, "text": _("Acht Staaten unterzeichnen den Warschauer Pakt."), "link": "", "bild": ""}]},
        "BildDesTages": lambda: {"tag": "", "datei": "", "text": _("Ein Bild, jeden Tag ein neues"), "von": "Wikimedia Commons", "link": ""},
        "Nachrichten": lambda: {"name": _("Nachrichten"), "meldungen": [
            {"titel": _("Alte Computer sind wieder gefragt: Warum Reparieren sich lohnt"), "link": "", "zeit": 0},
            {"titel": _("Mehr Nachtzüge ab Sommer: Diese Strecken kommen dazu"), "link": "", "zeit": 0},
            {"titel": _("Apfelblüte heuer zwei Wochen früher als üblich"), "link": "", "zeit": 0},
            {"titel": _("Bibliotheken öffnen am Wochenende länger"), "link": "", "zeit": 0},
            {"titel": _("Rezept der Woche: Strudel, der wirklich knusprig bleibt"), "link": "", "zeit": 0},
            {"titel": _("Forscher zählen Schmetterlinge und alle dürfen mitmachen"), "link": "", "zeit": 0}]},
        "Prozesse": lambda: [("firefox", .18, 9.1e8), ("Xorg", .06, 1.2e8), ("thunar", .02, 6.4e7), ("xfwm4", .02, 5.1e7), ("plank", .01, 4.4e7),
                             ("spotify", .01, 3.1e8)],
        "Platten": lambda: [{"name": _("Mac"), "ort": "/", "gesamt": 251e9, "frei": 148e9},
                            {"name": "TRESOR", "ort": "/media/t", "gesamt": 32e9, "frei": 21e9}],
        "WlanName": lambda: {"art": "wlan", "name": _("Zuhause")},
        "Batterien": lambda: [{"art": 2, "name": _("Mac"), "prozent": 82, "laedt": False, "strom": False, "rest": 15600, "watt": 9.4, "voll": 60,
                               "neu": 71.8, "symbol": "laptop"},
                              {"art": 5, "name": _("Maus"), "prozent": 64, "laedt": False, "strom": False, "rest": 0, "watt": 0, "voll": 0, "neu": 0,
                               "symbol": "mouse"},
                              {"art": 6, "name": _("Tastatur"), "prozent": 18, "laedt": False, "strom": False, "rest": 0, "watt": 0, "voll": 0,
                               "neu": 0, "symbol": "keyboard"},
                              {"art": 17, "name": _("Kopfhörer"), "prozent": 95, "laedt": True, "strom": True, "rest": 0, "watt": 0, "voll": 0,
                               "neu": 0, "symbol": "headphones"}],
        "Musik": lambda: {"titel": _("Sommer im Obstgarten"), "von": "Die Mostbirnen", "album": "Streuobst", "bild": "", "laenge": 214, "spielt": True,
                          "stelle": 87, "seit": 0, "spur": "", "tempo": 1, "springen": True},
        "Erinnerungen": lambda: [_("Blumen gießen"), _("Rechnung bezahlen"), _("Geschenk besorgen"), _("Fotos sortieren"), _("Rad aufpumpen")],
        "Notizen": lambda: [{"titel": _("Apfelstrudel von Oma"), "text": [_("6 säuerliche Äpfel, 80 g Zucker"), _("Rosinen, Zimt, Brösel"),
                                                                     _("Teig hauchdünn ausziehen!"), _("40 Minuten bei 190 Grad")], "datei": "", "zeit": T0},
                            {"titel": _("Packliste"), "text": [_("Sonnencreme"), _("Ladegerät")], "datei": "", "zeit": T0 - 90000},
                            {"titel": _("Ideen für den Garten"), "text": [_("Boskoop-Baum pflanzen")], "datei": "", "zeit": T0 - 290000},
                            {"titel": _("Bücher"), "text": [_("Der Steppenwolf")], "datei": "", "zeit": T0 - 490000}],
        "Zuletzt": lambda: [{"name": n, "pfad": "", "art": a, "zeit": T0 - i * 7000} for i, (n, a) in enumerate((
            (_("Reiseplan.pdf"), "application/pdf"), (_("Garten.jpg"), "image/jpeg"), (_("Haushalt.ods"), "application/vnd.oasis.opendocument.spreadsheet"),
            (_("Brief.odt"), "application/vnd.oasis.opendocument.text"), (_("Lied.mp3"), "audio/mpeg"), (_("Film.mp4"), "video/mp4"),
            (_("Notizen.txt"), "text/plain"), (_("Archiv.zip"), "application/zip")))],
        "Ordnerinhalt": lambda: [],
        "Bildschirmzeit": lambda: [185, 240, 95, 310, 205, 150, 128],
    }[name]()
