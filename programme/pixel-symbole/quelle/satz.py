# boskoop-Pixel-Symbole: alle Motive. Erzeugen mit: python3 machen.py
from pixel import Bild, kachel, frei
import datetime

S = {}  # name -> svg

# ---------- Browser (Kompass) ----------
b = Bild()
b.kreis(8, 8, 6.6, '#1565c0')
b.kreis(8, 8, 5.6, '#42a5f5')
b.kreis(8, 8, 4.3, '#64b5f6')
for (x, y) in [(7, 2), (8, 2), (7, 13), (8, 13), (2, 7), (2, 8), (13, 7), (13, 8)]:
    b.set(x, y, '#ffffff')
# Nadel: rot nach oben rechts, weiss nach unten links
for i, (x, y) in enumerate([(11, 4), (10, 5), (9, 6), (8, 7)]):
    b.set(x, y, '#e53935'); b.set(x - 1, y, '#c62828') if i else None
for i, (x, y) in enumerate([(7, 8), (6, 9), (5, 10), (4, 11)]):
    b.set(x, y, '#ffffff'); b.set(x + 1, y, '#e0e0e0') if i < 3 else None
b.set(7, 7, '#c62828'); b.set(8, 8, '#e0e0e0')
S['browser'] = kachel(b, '#ffffff', '#dfe6ee')

# ---------- Mail (Briefumschlag) ----------
b = Bild()
b.ascii([
    "############",
    "W##......##W",
    "WWW##..##WWW",
    "WWWWW##WWWWW",
    "WWWWWWWWWWWW",
    "WWWWWWWWWWWW",
    "WWWWWWWWWWWW",
    "WWWWWWWWWWWW",
], {'#': '#ffffff', '.': '#e3ecf5', 'W': '#ffffff'}, 2, 4)
b.ascii(["############", ".##########.", "...######...", ".....##....."], {'#': '#dbe6f2'}, 2, 4)
for (x, y) in [(2, 4), (3, 5), (4, 5), (5, 6), (6, 6), (7, 7), (8, 7), (9, 6), (10, 6), (11, 5), (12, 5), (13, 4)]:
    b.set(x, y, '#9fb4cc')
S['mail'] = kachel(b, '#5ec4ff', '#1b6fd6', dy=0)

# ---------- Kalender (Datum) ----------
ZIF = {
    '0': ["#####", "#...#", "#...#", "#...#", "#...#", "#...#", "#####"],
    '1': ["..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."],
    '2': ["#####", "....#", "....#", "#####", "#....", "#....", "#####"],
    '3': ["#####", "....#", "....#", ".####", "....#", "....#", "#####"],
    '4': ["#...#", "#...#", "#...#", "#####", "....#", "....#", "....#"],
    '5': ["#####", "#....", "#....", "#####", "....#", "....#", "#####"],
    '6': ["#####", "#....", "#....", "#####", "#...#", "#...#", "#####"],
    '7': ["#####", "....#", "...#.", "..#..", "..#..", "..#..", "..#.."],
    '8': ["#####", "#...#", "#...#", "#####", "#...#", "#...#", "#####"],
    '9': ["#####", "#...#", "#...#", "#####", "....#", "....#", "#####"],
}


def kalender_voll(tag):
    rot = Bild(); rot.rect(0, 0, 16, 5, '#e8453c'); rot.rect(0, 4, 16, 1, '#c9302c')
    rot.set(4, 2, '#ffffff'); rot.set(11, 2, '#ffffff')
    z = Bild(); t = str(tag)
    if len(t) == 1:
        z.ascii(ZIF[t], {'#': '#333333'}, 5, 7)
    else:
        z.ascii(ZIF[t[0]], {'#': '#333333'}, 2, 7); z.ascii(ZIF[t[1]], {'#': '#333333'}, 8, 7)
    return kachel(z, '#ffffff', '#e9e9e9', dx=.5, schatten=False, voll=rot)


S['kalender'] = kalender_voll(datetime.date.today().day)

# ---------- Kontakte (Buch mit Person) ----------
voll = Bild(); voll.rect(0, 0, 3, 16, '#8d5a34'); voll.rect(3, 0, 1, 16, '#6e4426')
for y in (3, 6, 9, 12):
    voll.rect(14, y, 2, 2, ['#e8453c', '#f4bd45', '#4caf50', '#2196f3'][(y // 3) - 1])
b = Bild()
b.kreis(9, 6.5, 2.6, '#9e8a76')
b.ascii(["..######..", ".########.", "##########", "##########"], {'#': '#9e8a76'}, 4, 10)
S['kontakte'] = kachel(b, '#f6ead8', '#e3cfb3', schatten=False, voll=voll)

# ---------- Fotos (Pixel-Windrad) ----------
import math
b = Bild()
F = ['#f4bd45', '#ff9800', '#e8453c', '#d81b60', '#8e44ad', '#3f7be0', '#22a7c4', '#5cb85c']
for x in range(16):
    for y in range(16):
        dx, dy = x + .5 - 8, y + .5 - 8
        r = math.hypot(dx, dy)
        if 1.5 < r <= 6.4:
            w = (math.degrees(math.atan2(dx, -dy)) + r * 9 + 360) % 360
            b.set(x, y, F[int(w // 45) % 8])
S['fotos'] = kachel(b, '#ffffff', '#ececec', schatten=False)

# ---------- App-Laden (Einkaufstasche) ----------
b = Bild()
b.ascii([
    "....####....",
    "...#....#...",
    "...#....#...",
    "############",
    "############",
    "#####..#####",
    "#####..#####",
    "###......###",
    "####....####",
    "#####..#####",
    "############",
], {'#': '#ffffff'}, 2, 3)
S['appladen'] = kachel(b, '#3fb7ff', '#1560e0')

# ---------- Terminal ----------
voll = Bild(); voll.rect(0, 0, 16, 3, '#d8d8d8'); voll.rect(0, 3, 16, 1, '#9a9a9a')
for x, c in ((2, '#ff5f57'), (4, '#febc2e'), (6, '#28c840')):
    voll.set(x, 1, c)
b = Bild()
b.ascii(["#..", ".#.", "..#", ".#.", "#.."], {'#': '#e8e8e8'}, 3, 6)
b.rect(7, 10, 4, 1, '#e8e8e8')
S['terminal'] = kachel(b, '#3a3a3a', '#141414', schatten=False, voll=voll)

# ---------- Programme (Raster bunter Kacheln) ----------
b = Bild()
farben = ['#e8453c', '#f4bd45', '#5cb85c', '#3f7be0', '#ff9800', '#8e44ad', '#22a7c4', '#d81b60', '#9ccc65']
for i, c in enumerate(farben):
    x = 2 + (i % 3) * 4; y = 2 + (i // 3) * 4
    b.rect(x, y, 3, 3, c)
S['programme'] = kachel(b, '#5b5b66', '#2f2f37', dx=.5, dy=.5)

# ---------- Vorschau (Bild + Lupe) ----------
b = Bild()
b.rect(2, 3, 10, 8, '#ffffff')
b.rect(3, 4, 8, 6, '#7cc4ff')
b.set(9, 5, '#ffd54f'); b.set(10, 5, '#ffd54f'); b.set(9, 6, '#ffd54f'); b.set(10, 6, '#ffd54f')
b.ascii(["....#...", "...###..", "..#####.", ".#######", "########"], {'#': '#43a047'}, 3, 5)
b.rect(3, 9, 8, 1, '#2e7d32')
b.kreis(10.5, 9.5, 3.2, '#5d6b78', innen=2.1)
b.kreis(10.5, 9.5, 2.1, '#cfe8ff')
b.set(13, 12, '#5d6b78'); b.set(13, 13, '#3e4a55'); b.set(14, 13, '#3e4a55'); b.set(14, 14, '#3e4a55'); b.set(12, 13, '#5d6b78')
S['vorschau'] = kachel(b, '#fdfdfd', '#e4e8ee')

# ---------- Rechner ----------
b = Bild()
b.rect(2, 2, 12, 3, '#1f1f1f')
b.rect(9, 3, 4, 1, '#e8e8e8')
for r in range(3):
    for c in range(4):
        col = '#ff9f0a' if c == 3 else ('#a5a5a5' if r == 0 else '#5a5a5a')
        b.rect(2 + c * 3, 6 + r * 3, 2, 2, col)
S['rechner'] = kachel(b, '#3d3d3d', '#1c1c1c', dx=.5, schatten=False)

# ---------- Notizen ----------
voll = Bild(); voll.rect(0, 0, 16, 4, '#ffd54f'); voll.rect(0, 4, 16, 1, '#e8b923')
for y in (7, 9, 11, 13):
    voll.rect(2, y, 12 if y != 13 else 7, 1, '#d6d6d6')
S['notizen'] = kachel(Bild(), '#ffffff', '#f1f1f1', voll=voll, schatten=False)

# ---------- Schluesselbund (Passwoerter) ----------
b = Bild()
b.kreis(5.5, 6.5, 3.4, '#f4bd45', innen=1.6)
b.rect(8, 6, 6, 1, '#f4bd45'); b.rect(8, 7, 6, 1, '#d99a2b')
b.rect(11, 8, 1, 2, '#d99a2b'); b.rect(13, 8, 1, 3, '#d99a2b')
b.set(5, 10, '#d99a2b'); b.set(6, 10, '#d99a2b'); b.set(4, 9, '#d99a2b'); b.set(7, 9, '#d99a2b')
S['passwoerter'] = kachel(b, '#6c7a89', '#3a4552', dy=.5)

# ---------- Ordner (ohne Kachel, Mac-blau) ----------
def ordner(zeichen=None):
    b = Bild()
    b.rect(1, 3, 6, 2, '#3d8fe0')
    b.rect(1, 4, 14, 10, '#3d8fe0')
    b.rect(1, 5, 14, 9, '#5aaaf0')
    b.rect(1, 5, 14, 1, '#7cc0f8')
    b.rect(1, 13, 14, 1, '#4596e2')
    if zeichen:
        b.ascii(zeichen, {'#': '#3a86d4'}, 5, 7)
    return frei(b)


S['ordner'] = ordner()
S['ordner-downloads'] = ordner(["..##..", "..##..", "######", ".####.", "..##.."])
S['ordner-dokumente'] = ordner(["####.", "#..##", "#...#", "#.#.#", "#####"])

# ---------- Papierkorb (leer / voll) ----------
def korb(voll_):
    b = Bild()
    b.rect(3, 3, 10, 1, '#9aa3ae')
    b.rect(4, 4, 8, 10, '#c3c9d1')
    for x in (5, 7, 9, 11):
        b.rect(x, 5, 1, 9, '#8d96a2')
    for y in (7, 10):
        b.rect(4, y, 8, 1, '#8d96a2')
    b.rect(4, 14, 8, 1, '#737d8a')
    if voll_:
        b.ascii(["..##.##..", ".#######.", "#########"], {'#': '#ffffff'}, 3, 0)
        b.set(5, 1, '#f4bd45'); b.set(9, 1, '#7cc4ff'); b.set(7, 2, '#e8e8e8')
    return frei(b)


S['papierkorb'] = korb(False)
S['papierkorb-voll'] = korb(True)


# ================= Zweite Reihe =================
def zeichen(b, rows, c, ox, oy):
    b.ascii(rows, {'#': c}, ox, oy)


# ---------- Musik ----------
b = Bild()
zeichen(b, ["....######", "....######", "....#....#", "....#....#", "....#....#", "....#....#",
            "..###..###", ".####.####", ".####.####", "..##...##."], '#ffffff', 2, 3)
S['musik'] = kachel(b, '#ff5f7e', '#e0244b', dx=.5)

# ---------- Videos (Klappe) ----------
b = Bild()
zeichen(b, ["##..##..##..", "############"], '#ffffff', 2, 4)
b.rect(2, 7, 12, 6, '#ffffff')
zeichen(b, ["#...", "###.", "####", "###.", "#..."], '#2a2a40', 7, 8)
S['videos'] = kachel(b, '#4a4a6a', '#1e1e30')

# ---------- Aktivitaetsanzeige ----------
voll = Bild(); voll.rect(1, 2, 14, 12, '#0b1a10')
for y in (5, 8, 11):
    voll.rect(1, y, 14, 1, '#16331f')
b = Bild()
for x, y in [(2, 11), (3, 11), (4, 10), (5, 9), (6, 10), (7, 7), (8, 5), (9, 8), (10, 9), (11, 6), (12, 4), (13, 5)]:
    b.set(x, y, '#3ee66b')
    for yy in range(y + 1, 13):
        b.set(x, yy, '#1f7a3a')
S['aktivitaet'] = kachel(b, '#3c3c3c', '#1a1a1a', schatten=False, voll=voll)

# ---------- Time Machine (Uhr) ----------
b = Bild()
b.kreis(8, 8, 5.8, '#ffffff', innen=4.6)
b.kreis(8, 8, 4.6, '#e3f4ef')
b.rect(7, 4, 2, 5, '#2b3a40'); b.rect(9, 7, 2, 2, '#2b3a40')
for (x, y) in [(3, 3), (4, 3), (3, 4)]:
    b.set(x, y, None)
zeichen(b, ["#..", "##.", "###"], '#ffffff', 2, 2)
S['zeitmaschine'] = kachel(b, '#35b39a', '#147a68')

# ---------- Bildschirmfoto ----------
b = Bild()
for i in range(2, 14, 2):
    b.set(i, 2, '#ffffff'); b.set(i, 13, '#ffffff'); b.set(2, i, '#ffffff'); b.set(13, i, '#ffffff')
b.rect(5, 6, 6, 5, '#ffffff'); b.rect(6, 5, 2, 1, '#ffffff')
b.kreis(8, 8.5, 1.6, '#4a5560')
S['bildschirmfoto'] = kachel(b, '#8d99a6', '#56616d')

# ---------- Textbearbeitung (Blatt + Stift) ----------
b = Bild()
b.rect(3, 2, 9, 12, '#ffffff')
for y in (4, 6, 8, 10):
    b.rect(4, y, 7 if y != 10 else 4, 1, '#c5ccd4')
for i in range(6):
    b.set(8 + i, 12 - i, '#f4bd45'); b.set(9 + i, 12 - i, '#e09a1e')
b.set(7, 13, '#3a3a3a'); b.set(8, 13, '#e8c48a')
S['text'] = kachel(b, '#cfd8e3', '#93a2b4')

# ---------- Suche (Lupe) ----------
b = Bild()
b.kreis(6.5, 6.5, 4.6, '#ffffff', innen=3.2)
for i in range(4):
    b.set(9 + i, 10 + i, '#ffffff'); b.set(10 + i, 10 + i, '#ffffff'); b.set(10 + i, 9 + i, '#ffffff')
S['suche'] = kachel(b, '#a36bff', '#5a2fd6')

# ---------- Erinnerungen ----------
b = Bild()
for i, c in enumerate(['#e8453c', '#ff9f0a', '#3f7be0']):
    y = 3 + i * 4
    b.rect(2, y, 3, 3, c); b.set(3, y + 1, '#ffffff')
    b.rect(6, y + 1, 7 if i != 1 else 5, 1, '#c8c8c8')
S['erinnerungen'] = kachel(b, '#ffffff', '#ececec', schatten=False, dy=.5)

# ---------- Aktualisierung (Pfeil im Kreis) ----------
import math as _m
b = Bild()
b.kreis(8, 8, 5.4, '#ffffff', innen=3.5)
for x in range(16):
    for y in range(16):
        w = _m.degrees(_m.atan2(-(y + .5 - 8), x + .5 - 8))
        if 8 <= w <= 80:
            b.set(x, y, None)
zeichen(b, ["...#...", "..###..", ".#####."], '#ffffff', 9, 4)
S['aktualisierung'] = kachel(b, '#6aa8ff', '#2a5fd0')

# ---------- Festplatten ----------
b = Bild()
b.rect(2, 4, 12, 8, '#d7dde3'); b.rect(2, 4, 12, 1, '#f1f4f7'); b.rect(2, 11, 12, 1, '#a7b0ba')
b.rect(3, 9, 6, 1, '#8a95a1'); b.set(12, 9, '#3ee66b')
S['festplatten'] = kachel(b, '#5d6873', '#2f3740')

# ---------- Archiv (Kiste mit Reissverschluss) ----------
b = Bild()
b.rect(2, 5, 12, 9, '#c8955c'); b.rect(1, 3, 14, 3, '#dcae73'); b.rect(1, 5, 14, 1, '#a8773f')
for y in range(3, 14):
    b.set(7 + (y % 2), y, '#5c5c5c')
b.rect(7, 9, 2, 2, '#9a9a9a')
S['archiv'] = kachel(b, '#eef1f4', '#c9d0d8')

# ---------- Teilen in der Naehe (Funkwellen) ----------
b = Bild()
b.kreis(8, 11, 6.6, '#ffffff', innen=5.4)
b.kreis(8, 11, 4.2, '#ffffff', innen=3.0)
b.kreis(8, 11, 1.8, '#ffffff')
for x in range(16):
    for y in range(12, 16):
        b.set(x, y, None)
S['teilen'] = kachel(b, '#5ecbff', '#1677e0', dy=-.5)

# ---------- iCloud / Wolke ----------
b = Bild()
zeichen(b, ["....####....", "..########..", ".##########.", "############", "############", ".##########."], '#ffffff', 2, 5)
S['wolke'] = kachel(b, '#8fd0ff', '#3c8ee8')


# ---------- Mission Control (Fenster) ----------
b = Bild()
for (x, y, w, h, c) in [(2, 3, 5, 4, '#f4bd45'), (9, 3, 5, 4, '#5cb85c'), (2, 9, 5, 4, '#e8453c'), (9, 9, 5, 4, '#3f7be0')]:
    b.rect(x, y, w, h, c); b.rect(x, y, w, 1, '#ffffff')
S['missioncontrol'] = kachel(b, '#5b5b66', '#2f2f37')

# ---------- Drucker / Scanner ----------
b = Bild()
b.rect(4, 2, 8, 4, '#ffffff')
b.rect(2, 6, 12, 6, '#d7dde3'); b.rect(2, 6, 12, 1, '#f1f4f7'); b.set(12, 8, '#3ee66b')
b.rect(4, 10, 8, 4, '#ffffff'); b.rect(5, 11, 5, 1, '#c5ccd4'); b.rect(5, 12, 4, 1, '#c5ccd4')
S['drucker'] = kachel(b, '#7d8894', '#46505b')

# ---------- Office: Schreiben / Tabellen / Praesentation ----------
b = Bild()
b.rect(4, 2, 8, 12, '#ffffff')
for y in (4, 6, 8, 10, 12):
    b.rect(5, y, 6 if y != 12 else 3, 1, '#f0b183')
S['schreiben'] = kachel(b, '#ffa24c', '#e0661a')
b = Bild()
for i, (h, c) in enumerate([(4, '#ffffff'), (7, '#ffffff'), (5, '#ffffff'), (10, '#ffffff')]):
    b.rect(3 + i * 3, 13 - h, 2, h, c)
b.rect(2, 13, 12, 1, '#d6f5dd')
S['tabellen'] = kachel(b, '#4cd06b', '#17913a')
b = Bild()
b.rect(2, 3, 12, 7, '#ffffff'); b.rect(3, 4, 10, 5, '#ffcf5c'); b.rect(3, 8, 10, 1, '#f39c32')
b.rect(7, 10, 2, 3, '#ffffff'); b.rect(5, 13, 6, 1, '#ffffff')
S['praesentation'] = kachel(b, '#4f9cff', '#1b5fd6')

# ---------- weitere Ordner ----------
S["ordner-bilder"] = ordner(["....#.", "......", "..#...", ".###..", "#####."])
S['ordner-musik'] = ordner(["..####", "..#..#", "..#..#", "###.##", "##.###"])
S['ordner-videos'] = ordner(["#.##.#", "######", "#....#", "######", "#.##.#"])
S['ordner-schreibtisch'] = ordner(["######", "#....#", "######", "..##..", ".####."])
S['ordner-start'] = ordner(["..##..", ".####.", "######", ".#..#.", ".#..#."])
S['ordner-oeffentlich'] = ordner(["..##..", "..##..", "......", ".####.", "######"])
S['ordner-vorlagen'] = ordner(["######", "#.#.#.", "#.....", "#.....", "#....."])
S['ordner-netz'] = ordner(["..##..", "..##..", "######", "#.##.#", "#....#"])

# ---------- Computer (aufgeklappter Laptop, ohne Kachel) ----------
b = Bild()
b.rect(3, 3, 10, 7, '#4a4f57'); b.rect(4, 4, 8, 5, '#7cc4ff'); b.rect(4, 8, 8, 1, '#5aa9ee')
b.rect(1, 10, 14, 2, '#c9ced5'); b.rect(1, 11, 14, 1, '#9aa2ad'); b.rect(6, 10, 4, 1, '#aeb5be')
S['computer'] = frei(b, dy=.5)

# ---------- Zuletzt benutzt (Uhr, ohne Kachel) ----------
b = Bild()
b.kreis(8, 8, 6.2, '#3f7be0', innen=4.9)
b.kreis(8, 8, 4.9, '#ffffff')
b.rect(7, 4, 2, 5, '#2b3a40'); b.rect(9, 7, 2, 2, '#2b3a40')
S['zuletzt'] = frei(b)

# ---------- Pflücker (Programme von GitHub holen: ein Apfel am Zweig, darunter ein Pfeil in den Korb) ----------
b = Bild()
b.rect(0, 2, 16, 1, '#7a4a24')
b.rect(9, 1, 3, 1, '#7a4a24')
b.set(6, 3, '#7a4a24'); b.set(6, 4, '#7a4a24')
b.ascii(["##.", "###", ".#."], {'#': '#7ee081'}, 7, 3)
b.kreis(6.5, 8.6, 3.6, '#e8453c')
b.set(5, 6, '#ff8a80'); b.set(4, 7, '#ff8a80')
b.ascii(["..#..", "..#..", "..#..", "#####", ".###.", "..#.."], {'#': '#ffffff'}, 10, 8)
b.rect(2, 14, 12, 1, '#c98a3f')
b.rect(3, 15, 10, 1, '#a86f2c')
S['pfluecker'] = kachel(b, '#5fd3a0', '#178f6a')
