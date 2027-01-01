# boskoop-Pixel-Symbole: alle Motive als Zeichenbilder in Heidis Sprache. Erzeugen mit: python3 machen.py
# '#' ist die Figur, 'o' der Akzent, '.' ist leer. Die Regeln stehen in heidi.py.
import datetime
from heidi import (symbol, figur, mitte, apfel, M, ROST, ORANGE, GOLD, CREME, DUNKEL, VIOLETT, BLAU, HIMMEL,
                   PETROL, MINZE, TANNE, BEERE, NACHT, SCHIEFER, GRAU, STEIN, BRAUN)

S = {}  # Name -> SVG
B = {}  # Name -> (Bild, Zeichen), zum Nachmessen


def neu(name, kachel, bild, farben, **kw):
    B[name] = (bild, ''.join(farben))
    S[name] = symbol(name, kachel, bild, farben, **kw)


# ---------- Spuernase (Dateien): Sonnenbrille, Nase, schiefes Laecheln auf zweifarbiger Kachel ----------
neu('finder', GOLD, [
    "############",
    "#.###.#.###.",
    "#####.#####.",
    ".###....##..",
    ".....o......",
    ".....o......",
    "....oo......",
    "............",
    ".#.......#..",
    ".###...###..",
    "...#####....",
], {'#': DUNKEL, 'o': ROST}, rechts=ORANGE)

# ---------- Lupe (Suche) ----------
neu('suche', VIOLETT, [
    "..###.....",
    ".#####....",
    "##...##...",
    "##....#...",
    "##....##..",
    ".##..###..",
    ".######...",
    "...###.#..",
    "........##",
    "........##",
], {'#': CREME})

# ---------- Einstellungen: Zahnrad, die Zaehne sind Kerben ----------
neu('einstellungen', GRAU, [
    "....##.....",
    ".##.###.##.",
    ".#########.",
    "..#######..",
    "####...####",
    ".###...####",
    "####...###.",
    "..#######..",
    ".#########.",
    ".##.###.##.",
    ".....##....",
], {'#': CREME})

# ---------- Obstkorb (Programme): Heidis Apfel im Original, davor der Korb ----------
_korb = ["ooooooooooo", "ooooooooooo", ".ooooooooo.", "..ooo.ooo.."]
B['programme'] = (_korb, 'o')
S['programme'] = symbol('programme', PETROL, _korb, {'o': ORANGE}, dy=32, dahinter=apfel(23, 10))

# ---------- Brieftaube (Teilen) ----------
_taube = [
    ".###........",
    "..###...###.",
    "..####..#.#o",
    "...#######..",
    "##.#######..",
    ".########...",
    "..######....",
    "....#.#.....",
]
neu('teilen', BLAU, _taube, {'#': CREME, 'o': ORANGE})
neu('brieftaube-iphone', BLAU, _taube + [
    "..ooooooo...",
    "..o.ooo.o...",
    "..oo.o.oo...",
    "..ooooooo...",
], {'#': CREME, 'o': ORANGE})

# ---------- iPhone-Fotos: Telefon mit Bild, zwei Fotos fliegen heraus ----------
neu('iphone-fotos', TANNE, [
    ".#####.....",
    "##..###....",
    "#######.o..",
    "#######....",
    "#######..oo",
    "#######..oo",
    "#######....",
    "###.###....",
    ".#####.....",
], {'#': CREME, 'o': ORANGE})

# ---------- Browser: Kompass ----------
neu('browser', CREME, [
    "...#####...",
    ".#########.",
    ".#######o#.",
    "#######oo##",
    "######oo###",
    "#####oo####",
    "####..#####",
    "###..######",
    ".#..######.",
    ".#########.",
    "...#####...",
], {'#': BLAU, 'o': ROST})

# ---------- Mail: die Klappe ist ein V aus Kerben, das Siegel der Akzent ----------
neu('mail', BLAU, [
    ".#########.",
    "#.#######.#",
    "##.#####.##",
    "###.###.###",
    "####.#.####",
    "#####o#####",
    "###########",
    ".########..",
], {'#': CREME, 'o': ROST})

# ---------- Kalender (Datum): Ziffern 5 x 7 Module ----------
ZIF = {
    '0': [".###.", "##.##", "##.##", "##.##", "##.##", "##.##", ".###."],
    '1': ["..##.", ".###.", "..##.", "..##.", "..##.", "..##.", ".####"],
    '2': [".###.", "##.##", "...##", "..##.", ".##..", "##...", "#####"],
    '3': ["####.", "...##", "...##", ".###.", "...##", "...##", "####."],
    '4': ["...##", "..###", ".#.##", "#..##", "#####", "...##", "...##"],
    '5': ["#####", "##...", "####.", "...##", "...##", "##.##", ".###."],
    '6': [".###.", "##...", "##...", "####.", "##.##", "##.##", ".###."],
    '7': ["#####", "...##", "..##.", "..##.", ".##..", ".##..", ".##.."],
    '8': [".###.", "##.##", "##.##", ".###.", "##.##", "##.##", ".###."],
    '9': [".###.", "##.##", "##.##", ".####", "...##", "...##", ".###."],
}


def kalender_voll(tag):
    t = str(tag)
    bild = [' '.join(ZIF[c][i] for c in t).replace(' ', '.') for i in range(7)]
    ringe = figur('kalender-ringe', ["#....#"], {'#': CREME}, 40, 17)
    return symbol('kalender' + t, CREME, bild, {'#': DUNKEL}, band=(ROST, 39), dy=15, davor=ringe)


S['kalender'] = kalender_voll(datetime.date.today().day)

# ---------- Kontakte: Kopf und Schultern, rechts die Reiter ----------
neu('kontakte', BRAUN, [
    "...###.....",
    "...####...o",
    "...###.....",
    "....##....o",
    ".######....",
    "########..o",
    "#########..",
    "#########..",
], {'#': CREME, 'o': ORANGE})

# ---------- Fotos: Windrad aus vier Blaettern ----------
neu('fotos', CREME, [
    "..###.....",
    "..###.....",
    "..###.####",
    "..###.####",
    "....oo####",
    "####oo....",
    "####.###..",
    "####.###..",
    ".....###..",
    ".....###..",
], {'#': BEERE, 'o': GOLD})

# ---------- App-Laden: Tasche, darauf Heidis Apfel (das Original, kleiner) ----------
_tasche = ["...####...", "..##..##..", "..#....#.."] + ["##########"] * 7 + [".#########"]
B['appladen'] = (_tasche, '#')
_x, _y = mitte(_tasche, '#')
S['appladen'] = symbol('appladen', HIMMEL, _tasche, {'#': CREME}, davor=apfel(_x + 15, _y + 29, ROST, k=1))

# ---------- Terminal ----------
neu('terminal', DUNKEL, [
    "##........",
    "###.......",
    ".###......",
    "..###.....",
    ".###......",
    "###.......",
    "##...ooooo",
], {'#': CREME, 'o': ORANGE})

# ---------- Vorschau: Bild mit Sonne und Bergen ----------
neu('vorschau', CREME, [
    ".#########.",
    "###########",
    "#######o###",
    "###########",
    "###.#######",
    "##...###.##",
    "#.....#...#",
    "###########",
], {'#': BLAU, 'o': GOLD})

# ---------- Rechner ----------
neu('rechner', DUNKEL, [
    ".########",
    "#########",
    "##.....##",
    "##.....##",
    "#########",
    "#.#.#.#o#",
    "#########",
    "#.#.#.#o#",
    "#########",
    "#.#.#.#o#",
    ".#######.",
], {'#': CREME, 'o': ORANGE})

# ---------- Notizen: Block mit Abreisskante ----------
neu('notizen', GOLD, [
    "#.#.#.#.#.",
    "##########",
    "##########",
    "#......###",
    "##########",
    "#....#####",
    "##########",
    "#.......##",
    "##########",
    ".########.",
], {'#': CREME})

# ---------- Zettelkasten: Karteikasten, eine Karte schaut heraus ----------
neu('zettel', PETROL, [
    "..######...",
    "..#...###..",
    "..#######..",
    "..#...###..",
    "ooo#######.",
    "ooooooooooo",
    "oooo..ooooo",
    ".oooooooooo",
    ".oooooooooo",
    ".ooooooooo.",
], {'#': CREME, 'o': ORANGE})

# ---------- Flaschenpost: Flasche mit Zettel auf den Wellen ----------
neu('flaschenpost', BLAU, [
    "....ooo....",
    "....###....",
    "....###....",
    "...#####...",
    "..#######..",
    "..#ooooo#..",
    "..#ooooo#..",
    "..#######..",
    "..#######..",
    "...........",
    "##..###..##",
    ".###...###.",
], {'#': CREME, 'o': ORANGE})

# ---------- Passwoerter: Schluessel ----------
neu('passwoerter', SCHIEFER, [
    ".####.......",
    "######......",
    "##..########",
    "##..###.#.##",
    "######..#..#",
    ".####.......",
], {'#': CREME})

# ---------- Musik ----------
neu('musik', BEERE, [
    ".....#####",
    "...#######",
    "...###...#",
    "...#.....#",
    "...#.....#",
    ".###...###",
    "####..####",
    ".##....##.",
], {'#': CREME})

# ---------- Videos: Filmstreifen ----------
neu('videos', NACHT, [
    "###########",
    "#.#.#.#.#.#",
    "###########",
    "####oo#####",
    "####oooo###",
    "####ooooo##",
    "####oooo###",
    "####oo#####",
    "###########",
    "#.#.#.#.#.#",
    "###########",
], {'#': CREME, 'o': ORANGE})

# ---------- Aktivitaet: Puls ----------
neu('aktivitaet', DUNKEL, [
    "...#####....",
    "...#####....",
    "...##.##....",
    "...##.##....",
    "#####.##.###",
    "#####.##.###",
    "......##.##.",
    "......#####.",
    "......#####.",
], {'#': MINZE})

# ---------- Einmachglas (Zeitmaschine): Glas mit Deckel, darin Heidis Apfel (das Original, kleiner) ----------
_glas = ["..oooooo..", "..oooooo..", "...####...", ".########."] + ["##########"] * 7 + [".########."]
B['zeitmaschine'] = (_glas, '#o')
_x, _y = mitte(_glas, '#o')
S['zeitmaschine'] = symbol('zeitmaschine', MINZE, _glas, {'#': CREME, 'o': ROST}, davor=apfel(_x + 15, _y + 34, ROST, k=1))

# ---------- Bildschirmfoto: Kamera ----------
neu('bildschirmfoto', SCHIEFER, [
    "...###.....",
    ".##########",
    "###########",
    "####...##o#",
    "###.....###",
    "###.....###",
    "####...####",
    "###########",
    ".#########.",
], {'#': CREME, 'o': ORANGE})

# ---------- Knipskiste (Fotos mit Effekten): Fotostreifen aus dem Automaten, drei Grinsegesichter, Blitz ----------
neu('fotobox', BEERE, [
    ".......o..",
    "#######.o.",
    "##.#.##o..",
    "#.###.#...",
    "##...##...",
    "#######...",
    "##.#.##...",
    "#.###.#...",
    "##...##...",
    "#######...",
    "##.#.##...",
    "#.###.#...",
    "##...##...",
    "#######...",
], {'#': CREME, 'o': GOLD})

# ---------- Sofakino: das Sofa, von vorn, mit einem Kissen ----------
neu('kino', PETROL, [
    "..########..",
    ".##########.",
    ".#####.####.",
    "..####.####.",
    "##.######.##",
    "##.###oo#.##",
    "##.###oo#.##",
    "##........##",
    "############",
    "############",
    ".##.......#.",
], {'#': CREME, 'o': ORANGE})

# ---------- Sammelalbum: Album mit Ringen, darin ein eingeklebtes Bild (Berg und Sonne) ----------
neu('sammelalbum', PETROL, [
    "..#########.",
    "############",
    "..##......##",
    "..#.....o.##",
    "####..o...##",
    "..#..ooo..##",
    "..#.oooooo##",
    "####......##",
    "..##########",
    "..##########",
    "############",
    "..########..",
], {'#': CREME, 'o': ORANGE})

# ---------- Knopfpresse: ein Knopf mit vier Loechern, eines davon ist das frisch gesetzte Pixel ----------
neu('knopfpresse', ROST, [
    "...######...",
    ".##########.",
    ".##########.",
    "###..##..###",
    "###..##..###",
    "############",
    "############",
    "###..##oo###",
    "###..##oo###",
    ".##########.",
    ".##########.",
    "...######...",
], {'#': CREME, 'o': GOLD})

# ---------- Text: Blatt und Stift ----------
neu('text', STEIN, [
    ".#######...",
    "#########..",
    "#.....###oo",
    "########ooo",
    "#...###ooo.",
    "######ooo##",
    "#####ooo###",
    "####.o#####",
    "###########",
    ".########..",
], {'#': CREME, 'o': ORANGE})

# ---------- Pfluecker: Apfelbaum, ein Apfel faellt ----------
neu('pfluecker', TANNE, [
    "...####....",
    ".########..",
    ".###o#####.",
    "#######o###",
    "###########",
    ".##o######.",
    "..#######..",
    "....###..o.",
    "....##.....",
    "...####....",
], {'#': CREME, 'o': ROST})

# ---------- Erinnerungen: Liste, der erste Punkt ist erledigt ----------
neu('erinnerungen', ROST, [
    ".#########",
    "##########",
    "#o#.....##",
    "##########",
    "#.#....###",
    "##########",
    "#.#......#",
    "##########",
    ".########.",
], {'#': CREME, 'o': ORANGE})

# ---------- Aktualisierung: Pfeil im Kreis ----------
neu('aktualisierung', HIMMEL, [
    ".......#...",
    "...######..",
    ".#########.",
    ".##....##..",
    "##.....#...",
    "##.......##",
    "##.......##",
    "##.......##",
    ".##.....##.",
    "..#######..",
    "...#####...",
], {'#': CREME})

# ---------- Laufwerke ----------
neu('festplatten', SCHIEFER, [
    ".#########.",
    "###########",
    "###########",
    "#.....###o#",
    "###########",
    "###########",
    ".##.....##.",
], {'#': CREME, 'o': ORANGE})

# ---------- Archiv: Schachtel mit Griff ----------
neu('archiv', BRAUN, [
    "###########",
    "###########",
    ".#########.",
    ".#########.",
    ".###ooo###.",
    ".#########.",
    ".#########.",
    ".########..",
], {'#': CREME, 'o': ORANGE})

# ---------- iCloud: Wolke ----------
neu('wolke', HIMMEL, [
    ".....###...",
    "..##.####..",
    ".#########.",
    "###########",
    "###########",
    ".####.####.",
], {'#': CREME})

# ---------- Vogelperspektive: Fenster von oben ----------
neu('missioncontrol', SCHIEFER, [
    "######.####",
    "######.####",
    "######.####",
    "######.....",
    "######.oooo",
    ".......oooo",
    "####.######",
    "####.######",
    "####.######",
], {'#': CREME, 'o': ORANGE})

# ---------- Drucker ----------
neu('drucker', GRAU, [
    "...#####...",
    "...#####...",
    ".#########.",
    "###########",
    "########o##",
    "###########",
    "##.......##",
    "###.....###",
    "..#######..",
], {'#': CREME, 'o': ORANGE})

# ---------- Schreiben: Blatt mit Eselsohr ----------
neu('schreiben', ORANGE, [
    "######....",
    "#######...",
    "########..",
    "#.....###.",
    "#########.",
    "#.......#.",
    "#########.",
    "#....####.",
    "#########.",
    "#.......#.",
    "########..",
], {'#': CREME})

# ---------- Tabellen: Saeulen, die Luecken sind Kerben ----------
neu('tabellen', TANNE, [
    ".......##.",
    ".......##.",
    "....##.##.",
    "....##.##.",
    ".##.##.##.",
    ".##.##.##.",
    "###.##.###",
    "##########",
], {'#': CREME})

# ---------- Praesentation: Tafel auf Staender ----------
neu('praesentation', BLAU, [
    "###########",
    "###########",
    "##.....o###",
    "##...ooo###",
    "##.ooooo###",
    "###########",
    ".....#.....",
    "....###....",
    "...##.##...",
    "..##...##..",
], {'#': CREME, 'o': ORANGE})


# ---------- Ordner (ohne Kachel), mit und ohne Zeichen ----------
def ordner(name, zeichen=()):
    bild = [".#####.......", "#######......"] + ["#############"] * 7 + [".###########."]
    x = (13 - max((len(r) for r in zeichen), default=0)) // 2
    y = 3 + (6 - len(zeichen)) // 2
    for i, r in enumerate(zeichen):
        z = bild[y + i]
        bild[y + i] = ''.join('o' if j - x in range(len(r)) and r[j - x] == 'o' else c for j, c in enumerate(z))
    neu(name, None, bild, {'#': HIMMEL, 'o': CREME})


ordner('ordner')
ordner('ordner-downloads', ["..ooo..", "..ooo..", "ooooooo", ".ooooo.", "..ooo..", "...o..."])
ordner('ordner-dokumente', ["oooo..", "ooooo.", "o...oo", "oooooo", "o..ooo", "oooooo"])
ordner('ordner-bilder', ["......o", ".......", "..o....", ".ooo.o.", "ooooooo", "ooooooo"])
ordner('ordner-musik', ["...oooo", "..ooooo", "..o...o", "..o...o", "ooo.ooo", "oo..oo."])
ordner('ordner-videos', ["oo....", "oooo..", "oooooo", "oooo..", "oo...."])
ordner('ordner-schreibtisch', ["ooooooo", "o.....o", "o.....o", "ooooooo", "...o...", ".ooooo."])
ordner('ordner-start', ["...o...", "..ooo..", ".ooooo.", "ooooooo", ".o.ooo.", ".o.ooo."])
ordner('ordner-oeffentlich', ["..ooo..", "..ooo..", "...o...", ".ooooo.", "ooooooo", "ooooooo"])
ordner('ordner-vorlagen', ["oooo..", "ooooo.", "oooooo", "o...oo", "o...oo", "oooooo"])
ordner('ordner-netz', ["..ooo..", "...o...", ".ooooo.", ".o...o.", "oo...oo", "oo...oo"])

# ---------- Computer (aufgeklappter Laptop, ohne Kachel) ----------
neu('computer', None, [
    "..##########..",
    "..#oooooooo#..",
    "..#oooooooo#..",
    "..#oooooooo#..",
    "..#oooooooo#..",
    "..#oooooooo#..",
    "..##########..",
    "##############",
    ".######.#####.",
], {'#': DUNKEL, 'o': HIMMEL})

# ---------- Streuobstwiese (alte Macs im Browser): alter Rechner, auf dem Schirm ein Apfelbaum ----------
neu('streuobstwiese', PETROL, [
    ".#########.",
    "###########",
    "##.......##",
    "##..ooo..##",
    "##.ooooo.##",
    "##.ooooo.##",
    "##...o...##",
    "##.......##",
    "###########",
    "###########",
    "######...##",
    "###########",
    ".#########.",
], {'#': CREME, 'o': ORANGE})

# ---------- Fensterbrett: Blumentopf und Klebezettel auf dem Brett ----------
neu('fensterbrett', NACHT, [
    "..o........",
    ".ooo.......",
    "..o........",
    "..#...####.",
    ".##...####.",
    "..##..####.",
    "ooooo.####.",
    ".ooo.......",
    ".ooo.......",
    "###########",
    "###########",
], {'#': CREME, 'o': ORANGE})

# ---------- Ausschalt-Fenster: Abmelden, Neustart, Ausschalten, Ruhezustand, Benutzer wechseln ----------
neu('abmelden', ORANGE, [
    ".#####.....",
    "######.....",
    "####...#...",
    "###....##..",
    "###.######.",
    "###.#######",
    "###....##..",
    "####...#...",
    "######.....",
    "######.....",
    ".####......",
], {'#': CREME})

neu('neustart', TANNE, [
    "...####..##",
    ".#######.##",
    ".###..#####",
    "###....####",
    "##...######",
    "##.........",
    "##.......##",
    "###......##",
    ".###...###.",
    "..#######..",
    "...####....",
], {'#': CREME})

neu('ausschalten', ROST, [
    ".....##....",
    ".....##....",
    ".##..##.##.",
    "###..##.###",
    "##...##..##",
    "##...##..##",
    "##.......##",
    "###......##",
    ".###...###.",
    "..#######..",
    "...####....",
], {'#': CREME})

neu('ruhezustand', NACHT, [
    "...###.....",
    "..###...o..",
    ".###...ooo.",
    ".###....o..",
    "####.......",
    "####.......",
    "#####.....#",
    ".######.###",
    ".#########.",
    "..#######..",
    "....###....",
], {'#': CREME, 'o': ORANGE})

neu('benutzer', VIOLETT, [
    ".......oo..",
    "..###.oooo.",
    ".#####.ooo.",
    ".#####.oo..",
    ".#####.....",
    "..###......",
    "......ooo..",
    "..####.ooo.",
    ".######.ooo",
    "########.oo",
    "########.oo",
], {'#': CREME, 'o': ORANGE})

# ---------- Zuletzt benutzt (Uhr, ohne Kachel) ----------
neu('zuletzt', None, [
    "...#####...",
    ".#########.",
    ".####o####.",
    "#####o#####",
    "#####o#####",
    "#####ooo###",
    "###########",
    "###########",
    ".#########.",
    ".#########.",
    "...#####...",
], {'#': BLAU, 'o': CREME})

# ---------- Papierkorb (leer und voll, ohne Kachel) ----------
_tonne = [
    "###########",
    "###########",
    ".#########.",
    ".#.##.##.#.",
    ".#.##.##.#.",
    ".#.##.##.#.",
    ".#.##.##.#.",
    ".#########.",
    "..#######..",
]
neu('papierkorb', None, ["....###...."] + _tonne, {'#': STEIN})
neu('papierkorb-voll', None, ["...oo......", "..oooo.oo..", ".ooooooooo."] + _tonne, {'#': STEIN, 'o': CREME})
