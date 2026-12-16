# boskoop-Pixel-Symbole: alle Motive in Heidis Sprache. Erzeugen mit: python3 machen.py
import datetime
from heidi import (apfel, kachel, frei, ROST, ORANGE, GOLD, CREME, DUNKEL, VIOLETT, BLAU, HIMMEL, PETROL, MINZE,
                   TANNE, BEERE, NACHT, SCHIEFER, GRAU, STEIN, SAND, BRAUN)

S = {}  # name -> svg
C, O, R, G, D = CREME, ORANGE, ROST, GOLD, DUNKEL

# Ein achteckiger Ring aus acht ungleichen Balken (Lupe, Kompass, Uhr): nie ganz rund, nie ganz gleich
def ring(x, y, f, k=1.0):
    t = [(14, 0, 44, 11), (6, 5, 16, 15), (0, 13, 11, 42), (5, 39, 15, 49), (12, 44, 46, 55), (42, 38, 53, 48),
         (47, 10, 58, 40), (42, 3, 52, 13)]
    return [(x + a * k, y + b * k, x + c * k, y + d * k, f) for a, b, c, d in t]


# ---------- Spürnase (Dateien): Gesicht zweifarbig, Brille aus zwei ungleichen Gläsern ----------
S['finder'] = kachel(GOLD, [
    (22, 39, 107, 47, D),                                   # Bügel
    (26, 47, 59, 65, D), (31, 65, 55, 72, D),               # Glas links, groß
    (69, 47, 100, 62, D), (73, 62, 95, 68, D),              # Glas rechts, kleiner
    (33, 51, 38, 56, C), (39, 57, 43, 61, C), (76, 51, 81, 56, C),   # Glanz, schwebt
    (60, 65, 65, 85, R), (53, 81, 65, 86, R),               # Nase
    (32, 88, 40, 94, D), (38, 93, 55, 100, D), (53, 97, 79, 104, D), (77, 92, 91, 99, D), (89, 86, 97, 93, D),
], voll=[(64, 0, 128, 128, O)])

# ---------- Lupe (Suche): der Griff schwebt in zwei Blöcken wie der Stiel ----------
S['suche'] = kachel(VIOLETT, ring(27, 25, C) + [
    (46, 43, 52, 49, C), (53, 50, 57, 54, C),               # Glanz
    (82, 76, 92, 86, C), (93, 87, 106, 100, C),             # Griff
])

# ---------- Einstellungen: vier Zähne fest, vier schweben ----------
S['einstellungen'] = kachel(GRAU, [
    (46, 43, 84, 57, C), (43, 50, 57, 81, C), (72, 48, 87, 79, C), (48, 72, 83, 87, C),
    (58, 30, 71, 43, C), (56, 87, 68, 99, C), (30, 59, 43, 71, C), (87, 56, 99, 69, C),
    (35, 34, 45, 44, C), (85, 33, 94, 42, C), (34, 84, 44, 93, C), (86, 85, 96, 96, C),
])

# ---------- Obstkorb (Programme): Heidis Apfel und eine Birne in der Steige ----------
F = PETROL
S['programme'] = kachel(F, [
    (88, 29, 92, 34, C), (84, 36, 95, 48, C), (80, 47, 102, 68, C),            # Birne, Stiel schwebt
] + apfel(27, 20) + [
    (20, 66, 109, 76, O), (25, 78, 105, 92, O), (31, 92, 98, 102, O),
    (41, 78, 43, 102, F), (59, 78, 62, 102, F), (74, 78, 76, 102, F), (90, 78, 92, 102, F),
])

# ---------- Brieftaube (Teilen in der Nähe) und Brieftaube mit Brief (Mit dem iPhone teilen) ----------
def taube(dy, f):
    return [(40, 47 + dy, 85, 73 + dy, C), (80, 43 + dy, 93, 65 + dy, C), (82, 27 + dy, 98, 43 + dy, C),
            (46, 30 + dy, 70, 49 + dy, C), (36, 21 + dy, 57, 33 + dy, C),
            (26, 51 + dy, 42, 63 + dy, C), (17, 58 + dy, 30, 67 + dy, C), (20, 69 + dy, 27, 74 + dy, C),
            (57, 75 + dy, 61, 83 + dy, C), (69, 75 + dy, 73, 82 + dy, C),
            (89, 32 + dy, 93, 36 + dy, f), (100, 33 + dy, 107, 38 + dy, O)]


S['teilen'] = kachel(BLAU, taube(10, BLAU))
S['brieftaube-iphone'] = kachel(BLAU, taube(0, BLAU) + [(47, 85, 84, 102, O), (62, 90, 69, 97, C)])

# ---------- Fotos vom iPhone: das Bild wandert aus dem Telefon ----------
F = TANNE
S['iphone-fotos'] = kachel(F, [
    (30, 20, 68, 105, C), (35, 28, 63, 92, F), (44, 96, 54, 100, F),
    (35, 74, 50, 92, O), (48, 81, 63, 92, O), (40, 66, 47, 75, O), (51, 36, 58, 43, C),
    (74, 43, 82, 51, C), (84, 52, 95, 63, C), (89, 65, 106, 82, C), (92, 74, 100, 79, O), (99, 69, 103, 73, O),
])

# ---------- Browser (Kompass) ----------
S['browser'] = kachel(CREME, ring(25, 26, BLAU, 1.35) + [
    (62, 52, 75, 66, R), (73, 41, 85, 54, R), (84, 33, 92, 43, R),             # Nadel nach Nordost
    (52, 64, 65, 77, D), (43, 75, 54, 88, D), (37, 86, 45, 94, D),             # Nadel nach Südwest
])

# ---------- Mail (Briefumschlag, das Siegel schwebt) ----------
F = BLAU
S['mail'] = kachel(F, [
    (20, 36, 106, 94, C), (104, 40, 109, 90, C),
    (26, 42, 39, 48, F), (37, 47, 49, 54, F), (47, 53, 58, 60, F), (69, 54, 80, 60, F), (78, 48, 91, 55, F),
    (89, 42, 101, 49, F),
    (58, 60, 70, 72, R),
])

# ---------- Kalender (Datum) ----------
ZIF = {
    '0': [(2, 0, 22, 9), (0, 6, 9, 38), (15, 5, 24, 39), (2, 35, 22, 44)],
    '1': [(8, 0, 17, 44), (2, 6, 10, 14), (3, 36, 22, 44)],
    '2': [(1, 0, 22, 9), (14, 5, 24, 24), (3, 18, 20, 27), (0, 22, 10, 40), (1, 35, 24, 44)],
    '3': [(1, 0, 22, 9), (14, 4, 24, 22), (6, 18, 21, 26), (15, 23, 24, 40), (0, 35, 22, 44)],
    '4': [(0, 0, 9, 26), (3, 18, 24, 27), (14, 0, 23, 44)],
    '5': [(1, 0, 24, 9), (0, 4, 10, 24), (2, 17, 21, 26), (14, 22, 24, 40), (0, 35, 22, 44)],
    '6': [(3, 0, 22, 9), (0, 5, 10, 40), (4, 18, 21, 26), (14, 22, 24, 40), (2, 35, 22, 44)],
    '7': [(0, 0, 24, 9), (14, 5, 23, 24), (9, 20, 18, 44)],
    '8': [(2, 0, 22, 9), (1, 5, 10, 21), (14, 4, 23, 21), (4, 17, 20, 26), (0, 23, 9, 40), (15, 23, 24, 40),
          (2, 35, 22, 44)],
    '9': [(2, 0, 22, 9), (0, 5, 10, 24), (14, 4, 24, 39), (3, 18, 20, 27), (2, 35, 21, 44)],
}


def kalender_voll(tag):
    t = str(tag)
    xs = [52] if len(t) == 1 else [37, 67]
    z = [(x + a, 50 + b, x + c, 50 + d, D) for x, ch in zip(xs, t) for a, b, c, d in ZIF[ch]]
    return kachel(CREME, [(38, 15, 45, 26, C), (84, 14, 91, 25, C)] + z, voll=[(0, 0, 128, 37, R)])


S['kalender'] = kalender_voll(datetime.date.today().day)

# ---------- Kontakte (Person, die Reiter schweben) ----------
S['kontakte'] = kachel(BRAUN, [
    (47, 26, 73, 52, C), (53, 52, 67, 62, C), (30, 62, 90, 98, C), (36, 58, 58, 64, C),
    (100, 28, 110, 42, G), (101, 48, 110, 61, O), (100, 67, 109, 80, C),
])

# ---------- Fotos (Blüte aus acht ungleichen Blättern) ----------
S['fotos'] = kachel(CREME, [
    (56, 19, 72, 44, G), (76, 30, 96, 48, O), (84, 54, 109, 70, R), (76, 76, 94, 96, BEERE),
    (54, 84, 70, 109, VIOLETT), (32, 78, 50, 98, BLAU), (19, 56, 44, 72, PETROL), (33, 32, 52, 50, TANNE),
])

# ---------- App-Laden (Tasche mit dem Apfel) ----------
F = HIMMEL
S['appladen'] = kachel(F, [
    (26, 46, 102, 108, C), (46, 20, 82, 29, C), (44, 25, 53, 48, C), (75, 23, 84, 48, C),
] + apfel(46, 55, .75, F))

# ---------- Terminal ----------
S['terminal'] = kachel(DUNKEL, [
    (26, 36, 39, 47, C), (37, 46, 51, 57, C), (49, 55, 63, 67, C), (37, 65, 51, 76, C), (26, 75, 39, 86, C),
    (68, 78, 100, 89, O),
])

# ---------- Vorschau (Bild und Lupe) ----------
S['vorschau'] = kachel(CREME, [
    (20, 22, 92, 82, HIMMEL), (20, 60, 54, 82, TANNE), (46, 68, 92, 82, TANNE), (30, 52, 46, 62, TANNE),
    (68, 32, 80, 44, G),
] + ring(60, 58, D, .75) + [(102, 98, 110, 106, D), (109, 105, 114, 110, D)])

# ---------- Rechner ----------
S['rechner'] = kachel(DUNKEL, [
    (25, 22, 103, 43, C), (80, 29, 96, 36, D),
    (25, 52, 42, 64, STEIN), (46, 51, 62, 64, STEIN), (66, 52, 83, 63, STEIN), (87, 51, 103, 64, O),
    (26, 69, 42, 81, C), (46, 69, 63, 82, C), (67, 68, 83, 81, C), (87, 69, 102, 82, O),
    (25, 86, 43, 99, C), (47, 87, 62, 99, C), (66, 86, 83, 100, C), (87, 87, 103, 99, O),
])

# ---------- Notizen ----------
S['notizen'] = kachel(CREME, [
    (24, 50, 98, 56, SAND), (24, 64, 105, 70, SAND), (24, 78, 88, 84, SAND), (24, 92, 70, 98, SAND),
], voll=[(0, 0, 128, 36, G)])

# ---------- Passwörter (Schlüssel) ----------
S['passwoerter'] = kachel(SCHIEFER, ring(16, 40, C, .82) + [
    (62, 58, 110, 68, C), (86, 68, 94, 80, C), (100, 68, 108, 85, C),
])

# ---------- Musik ----------
S['musik'] = kachel(BEERE, [
    (41, 24, 94, 37, C), (41, 30, 50, 84, C), (85, 26, 94, 76, C),
    (26, 78, 50, 98, C), (70, 71, 94, 91, C),
])

# ---------- Videos (Klappe) ----------
F = NACHT
S['videos'] = kachel(F, [
    (22, 34, 107, 47, C), (33, 34, 43, 47, F), (57, 34, 66, 47, F), (81, 34, 89, 47, F),
    (24, 54, 104, 100, C),
    (54, 64, 63, 92, R), (63, 68, 71, 88, R), (71, 73, 78, 83, R),
])

# ---------- Aktivitätsanzeige (Pulslinie) ----------
S['aktivitaet'] = kachel(DUNKEL, [
    (17, 62, 40, 69, MINZE), (38, 48, 45, 69, MINZE), (43, 48, 55, 55, MINZE), (52, 48, 59, 93, MINZE),
    (57, 86, 69, 93, MINZE), (66, 29, 73, 93, MINZE), (71, 29, 83, 36, MINZE), (80, 29, 87, 69, MINZE),
    (85, 62, 111, 69, MINZE),
])

# ---------- Einmachglas (Sicherungen): der Apfel ist eingekocht, der Bügel schwebt ----------
F = MINZE
S['zeitmaschine'] = kachel(F, [
    (40, 20, 88, 31, O), (45, 31, 83, 38, C), (31, 38, 97, 106, C), (99, 46, 104, 62, C),
] + apfel(46, 50, .75, R))

# ---------- Bildschirmfoto ----------
F = SCHIEFER
S['bildschirmfoto'] = kachel(F, [
    (24, 24, 50, 32, C), (24, 24, 32, 48, C), (80, 26, 104, 34, C), (96, 26, 104, 51, C),
    (24, 80, 32, 104, C), (24, 96, 47, 104, C), (98, 79, 106, 104, C), (82, 96, 106, 104, C),
    (50, 50, 79, 77, C), (58, 57, 71, 70, F), (56, 44, 67, 50, C),
])

# ---------- Textbearbeitung (Blatt und Stift) ----------
S['text'] = kachel(STEIN, [
    (28, 18, 86, 110, C), (36, 32, 78, 38, SAND), (36, 46, 72, 52, SAND), (36, 60, 78, 66, SAND),
    (36, 74, 60, 80, SAND),
    (90, 50, 102, 62, O), (80, 61, 92, 73, O), (70, 72, 82, 84, O), (63, 84, 71, 92, D),
])

# ---------- Pflücker (Programme von GitHub holen): der Apfel fällt in den Korb ----------
F = TANNE
S['pfluecker'] = kachel(F, apfel(24, 18, .75) + [
    (82, 30, 92, 62, C), (72, 56, 102, 66, C), (77, 66, 97, 73, C), (82, 73, 91, 79, C),
    (22, 88, 107, 97, O), (28, 99, 101, 108, O),
])

# ---------- Erinnerungen ----------
S['erinnerungen'] = kachel(CREME, [
    (24, 25, 42, 43, R), (30, 31, 36, 37, C), (50, 30, 104, 38, SAND),
    (25, 54, 42, 72, O), (50, 59, 92, 67, SAND),
    (24, 84, 41, 101, BLAU), (50, 88, 100, 96, SAND),
])

# ---------- Aktualisierung (Pfeil im Kreis) ----------
S['aktualisierung'] = kachel(HIMMEL, [
    (43, 27, 70, 38, C), (32, 33, 45, 45, C), (24, 43, 35, 84, C), (31, 82, 45, 95, C), (43, 92, 85, 103, C),
    (83, 82, 96, 95, C), (93, 58, 104, 84, C),
    (68, 14, 78, 51, C), (78, 20, 87, 45, C), (87, 26, 95, 39, C),
])

# ---------- Festplatten ----------
F = SCHIEFER
S['festplatten'] = kachel(F, [
    (20, 42, 108, 88, C), (27, 36, 100, 42, C), (30, 70, 70, 77, F), (88, 68, 97, 77, O),
])

# ---------- Archiv (Kiste mit Reißverschluss) ----------
S['archiv'] = kachel(BRAUN, [
    (18, 30, 110, 48, C), (24, 50, 104, 102, C),
    (60, 30, 66, 38, D), (64, 40, 70, 48, D), (60, 50, 66, 58, D), (64, 60, 70, 68, D), (59, 70, 71, 85, O),
])

# ---------- Wolke (iCloud) ----------
S['wolke'] = kachel(HIMMEL, [
    (28, 62, 106, 92, C), (38, 47, 74, 64, C), (58, 35, 90, 62, C), (20, 70, 32, 88, C), (98, 42, 106, 50, C),
])

# ---------- Vogelperspektive (alle Fenster) ----------
S['missioncontrol'] = kachel(SCHIEFER, [
    (22, 24, 58, 54, G), (22, 24, 58, 31, C), (66, 28, 106, 50, MINZE), (66, 28, 106, 34, C),
    (24, 62, 54, 102, R), (24, 62, 54, 69, C), (62, 58, 104, 100, HIMMEL), (62, 58, 104, 65, C),
])

# ---------- Drucker ----------
S['drucker'] = kachel(GRAU, [
    (40, 20, 88, 46, C), (20, 46, 108, 84, SAND), (92, 54, 101, 61, O),
    (36, 76, 92, 106, C), (44, 86, 82, 91, SAND), (44, 96, 72, 101, SAND),
])

# ---------- Büro: Schreiben, Tabellen, Präsentation ----------
F = ORANGE
S['schreiben'] = kachel(F, [
    (34, 18, 94, 110, C), (90, 18, 94, 24, F),
    (42, 32, 86, 38, F), (42, 46, 80, 52, F), (42, 60, 86, 66, F), (42, 74, 72, 80, F), (42, 88, 82, 94, F),
])
S['tabellen'] = kachel(TANNE, [
    (24, 74, 38, 100, C), (44, 52, 58, 100, C), (64, 64, 77, 100, C), (83, 30, 98, 100, C),
    (20, 104, 106, 109, C),
])
S['praesentation'] = kachel(BLAU, [
    (20, 24, 108, 76, C), (30, 52, 44, 68, O), (50, 40, 63, 68, O), (69, 46, 82, 68, O), (88, 32, 100, 68, O),
    (59, 76, 69, 98, C), (44, 96, 86, 104, C),
])


# ---------- Ordner (ohne Kachel) ----------
def ordner(zeichen=()):
    return frei([(16, 24, 58, 40, HIMMEL), (12, 36, 116, 100, HIMMEL), (16, 100, 113, 106, HIMMEL)] + list(zeichen))


S['ordner'] = ordner()
S['ordner-downloads'] = ordner([(58, 48, 70, 76, C), (46, 70, 83, 80, C), (52, 80, 76, 87, C), (59, 87, 69, 93, C)])
S['ordner-dokumente'] = ordner([(48, 46, 80, 94, C), (54, 56, 74, 61, HIMMEL), (54, 67, 70, 72, HIMMEL),
                                (54, 78, 74, 83, HIMMEL)])
S['ordner-bilder'] = ordner([(40, 78, 90, 94, C), (50, 68, 68, 80, C), (76, 50, 86, 60, C)])
S['ordner-musik'] = ordner([(54, 46, 84, 55, C), (54, 50, 61, 84, C), (77, 48, 84, 78, C), (44, 78, 61, 92, C),
                            (67, 73, 84, 86, C)])
S['ordner-videos'] = ordner([(50, 48, 60, 94, C), (60, 54, 70, 88, C), (70, 60, 79, 82, C), (79, 66, 86, 76, C)])
S['ordner-schreibtisch'] = ordner([(40, 48, 90, 80, C), (46, 54, 84, 74, HIMMEL), (60, 80, 70, 89, C),
                                   (50, 88, 81, 94, C)])
S['ordner-start'] = ordner([(57, 46, 71, 55, C), (49, 53, 80, 63, C), (41, 61, 89, 71, C), (47, 71, 83, 94, C),
                            (60, 79, 70, 94, HIMMEL)])
S['ordner-oeffentlich'] = ordner([(56, 46, 72, 62, C), (44, 68, 86, 94, C), (50, 64, 66, 70, C)])
S['ordner-vorlagen'] = ordner([(42, 48, 88, 58, C), (42, 48, 52, 94, C), (60, 66, 72, 72, C), (60, 80, 82, 86, C)])
S['ordner-netz'] = ordner([(57, 46, 72, 59, C), (61, 59, 67, 72, C), (46, 68, 84, 74, C), (40, 78, 56, 92, C),
                           (74, 79, 89, 93, C)])

# ---------- Computer (aufgeklappter Laptop, ohne Kachel) ----------
S['computer'] = frei([(24, 24, 104, 82, D), (31, 31, 97, 75, HIMMEL), (10, 84, 118, 96, STEIN),
                      (18, 96, 110, 101, STEIN), (54, 84, 76, 88, GRAU)])

# ---------- Zuletzt benutzt (Uhr, ohne Kachel) ----------
S['zuletzt'] = frei(ring(14, 18, BLAU, 1.72) + [(30, 34, 98, 98, C), (60, 40, 68, 68, D), (66, 61, 86, 69, D)])


# ---------- Papierkorb (leer und voll, ohne Kachel) ----------
def korb(voll_):
    t = [(52, 12, 76, 19, STEIN), (24, 22, 104, 32, STEIN), (31, 36, 97, 44, STEIN), (33, 100, 95, 108, STEIN),
         (31, 36, 43, 108, STEIN), (48, 36, 60, 106, STEIN), (65, 36, 78, 108, STEIN), (83, 36, 97, 107, STEIN)]
    if voll_:
        t = t[1:] + [(34, 6, 56, 22, C), (58, 2, 84, 20, C), (80, 10, 96, 22, C), (64, 8, 72, 14, O)]
    return frei(t)


S['papierkorb'] = korb(False)
S['papierkorb-voll'] = korb(True)
