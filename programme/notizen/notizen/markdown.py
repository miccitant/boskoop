"""Notiz <-> Markdown. Ohne GTK, damit es sich einzeln prüfen lässt.

Eine Notiz ist eine Liste von Absätzen (eine Zeile = ein Absatz). Was dieses Programm nicht kennt (Tabellen,
HTML, Codeblöcke mit Sprache, Kopfdaten), wird zu "roh": Es steht unverändert im Text und wird unverändert
gesichert. So geht in Dateien aus anderen Programmen nichts verloren.
"""
import re
import urllib.parse

LISTEN = ("punkt", "zahl", "haken")
STILE = ("unter", "durch", "fett", "kursiv", "code")       # von außen nach innen
MARKEN = {"unter": ("<u>", "</u>"), "durch": ("~~", "~~"), "fett": ("**", "**"), "kursiv": ("*", "*")}
ADRESSE = re.compile(r"\b(?:https?://|www\.)(?:(?!~~)[^\s<>\"*`\[\]\\])*[^\s<>\".,;:!?'()\[\]*_~`\\]")
SONDER = "\\`*_~[]<>()#+-.!|"
MAX_STUFE = 3


class Bild:
    __slots__ = ("pfad", "text")

    def __init__(self, pfad, text=""):
        self.pfad, self.text = pfad, text

    def __eq__(self, o):
        return isinstance(o, Bild) and (o.pfad, o.text) == (self.pfad, self.text)

    def __hash__(self):
        return hash((self.pfad, self.text))

    def __repr__(self):
        return "Bild(%r, %r)" % (self.pfad, self.text)


class Absatz:
    """art: titel kopf zwischen text punkt zahl haken zitat code roh;  teile: [(text, stile, url)] oder Bild"""
    __slots__ = ("art", "stufe", "erledigt", "teile")

    def __init__(self, art="text", teile=(), stufe=0, erledigt=False):
        self.art, self.stufe, self.erledigt = art, stufe, erledigt
        self.teile = [(t, frozenset(), None) if isinstance(t, str) else t for t in teile]

    def text(self):
        return "".join("" if isinstance(t, Bild) else t[0] for t in self.teile)

    def __eq__(self, o):
        return (self.art, self.stufe, self.erledigt, glatt(self.teile)) == \
               (o.art, o.stufe, o.erledigt, glatt(o.teile))

    def __repr__(self):
        return "Absatz(%r, %r, %r, %r)" % (self.art, self.teile, self.stufe, self.erledigt)


def glatt(teile):
    """Gleiche Nachbarn zusammenlegen; Leerraum am Rand einer Auszeichnung zählt nicht dazu (Markdown kann das nicht)"""
    zeichen = []
    for t in teile:
        if isinstance(t, Bild):
            zeichen.append(t)
        else:
            stile = t[1] if "code" not in t[1] else frozenset(["code"])
            if t[2] and "code" in stile and re.search(r"[\[\]\\]", t[0]):
                stile = frozenset()                     # Klammern im Code eines Links kann Markdown nicht
            zeichen.extend((z, stile, t[2]) for z in t[0])
    for stil in STILE[:4]:
        i = 0
        while i < len(zeichen):
            if isinstance(zeichen[i], Bild) or stil not in zeichen[i][1]:
                i += 1
                continue
            j = i
            while j < len(zeichen) and not isinstance(zeichen[j], Bild) and stil in zeichen[j][1] \
                    and zeichen[j][2] == zeichen[i][2]:
                j += 1
            for bereich in (range(i, j), range(j - 1, i - 1, -1)):
                for k in bereich:
                    if not zeichen[k][0].isspace():
                        break
                    zeichen[k] = (zeichen[k][0], zeichen[k][1] - {stil}, zeichen[k][2])
            i = j
    aus = []
    for z in zeichen:
        if not isinstance(z, Bild) and aus and not isinstance(aus[-1], Bild) and aus[-1][1:] == z[1:]:
            aus[-1] = (aus[-1][0] + z[0],) + z[1:]
        else:
            aus.append(z)
    return aus


# ---------------------------------------------------------------- Lesen
_LISTE = re.compile(r"^([ \t]*)(?:([-*+])|(\d{1,9})[.)])(?:[ \t]+(.*)|)$")
_HAKEN = re.compile(r"^\[([ xX])\](?:[ \t]+(.*)|)$")
_LINK = re.compile(r"(!?)\[((?:\\.|[^\[\]\\])*)\]\((?:<([^<>]*)>|([^()\s]*))(?:\s+\"[^\"]*\")?\)")
_LINIE = re.compile(r"^ {0,3}([-*_])(?:[ \t]*\1){2,}[ \t]*$")


def _breite(leer):
    n = 0
    for z in leer:
        n += 4 - n % 4 if z == "\t" else 1
    return n


def lesen(text):
    zeilen = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    if zeilen and zeilen[-1] == "":
        zeilen.pop()
    doc, zaun, einzug = [], None, []
    if zeilen and zeilen[0].strip() == "---":           # Kopfdaten (YAML) unverändert lassen
        for i, z in enumerate(zeilen[1:60], 1):
            if z.strip() in ("---", "..."):
                doc = [Absatz("roh", [z] if z else []) for z in zeilen[:i + 1]]
                zeilen = zeilen[i + 1:]
                break
    i = 0
    while i < len(zeilen):
        z = zeilen[i]
        i += 1
        if zaun:
            if z.strip() == zaun[0]:
                if zaun[1] == "roh":
                    doc.append(Absatz("roh", [z]))
                zaun = None
            else:
                doc.append(Absatz(zaun[1], [z] if z else []))
            continue
        m = re.match(r"^ {0,3}(`{3,}|~{3,})(.*)$", z)
        if m and "`" not in m.group(2):
            schluss = next((j for j in range(i, len(zeilen)) if zeilen[j].strip() == m.group(1)), None)
            if schluss is not None:
                einfach = z == "```" and schluss > i and zeilen[schluss] == "```"
                zaun = (m.group(1), "code" if einfach else "roh")
                if not einfach:
                    doc.append(Absatz("roh", [z]))
                continue
        a = _absatz(z, einzug)
        doc.append(a)
    return doc


def _absatz(z, einzug):
    m = _LISTE.match(z)
    if m and not _LINIE.match(z):
        b = _breite(m.group(1))
        while einzug and einzug[-1] > b:
            einzug.pop()
        if not einzug or einzug[-1] < b:
            einzug.append(b)
        stufe = min(len(einzug) - 1, MAX_STUFE)
        rest = m.group(4) or ""
        if m.group(2):
            h = _HAKEN.match(rest)
            if h:
                return Absatz("haken", zeile_lesen(h.group(2) or ""), stufe, h.group(1) != " ")
            return Absatz("punkt", zeile_lesen(rest), stufe)
        return Absatz("zahl", zeile_lesen(rest), stufe)
    if z.strip() and not z[0].isspace():
        del einzug[:]
    m = re.match(r"^(#{1,6})(?:[ \t]+(.*)|)$", z)
    if m:
        if len(m.group(1)) > 3:
            return Absatz("roh", [z])
        rest = re.sub(r"[ \t]+#+[ \t]*$", "", m.group(2) or "")
        return Absatz(("titel", "kopf", "zwischen")[len(m.group(1)) - 1], zeile_lesen(rest))
    m = re.match(r"^> ?(?![ >])(.*)$", z)
    if m:
        return Absatz("zitat", zeile_lesen(m.group(1)))
    if _LINIE.match(z) or re.match(r"^\s*(\||>|<(?!u>|https?://))", z):
        return Absatz("roh", [z])
    return Absatz("text", zeile_lesen(z))


def zeile_lesen(s, stile=frozenset(), url=None):
    """Auszeichnungen in einer Zeile. Was sich nicht schließt, bleibt als normaler Text stehen."""
    aus, offen, i, n = [], [], 0, len(s)        # offen: [stil, Stelle in aus, Zeichen]

    def dazu(t, extra=()):
        aus.append([t, set(stile) | {o[0] for o in offen} | set(extra), url])

    def auf(stil, marke):
        aus.append(["", set(), url])            # Platzhalter: hier steht die Marke, falls sie offen bleibt
        offen.append([stil, len(aus) - 1, marke])

    def zu(stil):
        while offen:
            o = offen.pop()
            if o[0] == stil:
                return
            _verwerfen(o)

    def _verwerfen(o):
        aus[o[1]] = [o[2], set(stile) | {p[0] for p in offen}, url]
        for t in aus[o[1] + 1:]:
            if not isinstance(t, Bild):
                t[1].discard(o[0])

    def ist_offen(stil):
        return any(o[0] == stil for o in offen)

    while i < n:
        z = s[i]
        if z == "\\" and i + 1 < n and s[i + 1] in SONDER:
            dazu(s[i + 1])
            i += 2
            continue
        if z == "`":
            lang = len(s[i:]) - len(s[i:].lstrip("`"))
            ende = re.compile(r"(?<!`)`{%d}(?!`)" % lang).search(s, i + lang)
            if ende and ende.start() > i + lang:
                t = s[i + lang:ende.start()]
                if len(t) > 2 and t[0] == t[-1] == " " and t.strip():
                    t = t[1:-1]
                aus.append([t, {"code"}, url])
                i = ende.end()
            else:
                dazu("`" * lang)
                i += lang
            continue
        if z in "![" and url is None:
            m = _LINK.match(s, i)
            if m:
                ziel = m.group(3) if m.group(3) is not None else m.group(4)
                if m.group(1):
                    aus.append(Bild(urllib.parse.unquote(ziel), re.sub(r"\\(.)", r"\1", m.group(2))))
                elif ziel and m.group(2):
                    for t in zeile_lesen(m.group(2), frozenset(stile) | {o[0] for o in offen}, ziel):
                        aus.append([t[0], set(t[1]), t[2]])
                else:
                    dazu(m.group(0))
                i = m.end()
                continue
        if z == "<":
            m = re.match(r"<(https?://[^<>\s]+|[^<>\s@]+@[^<>\s@]+\.[^<>\s@]+)>", s[i:])
            if m and url is None:
                ziel = m.group(1)
                aus.append([ziel, set(stile) | {o[0] for o in offen}, ziel if "://" in ziel else "mailto:" + ziel])
                i += m.end()
                continue
            if s.startswith("<u>", i) and not ist_offen("unter"):
                auf("unter", "<u>")
                i += 3
                continue
            if s.startswith("</u>", i) and ist_offen("unter"):
                zu("unter")
                i += 4
                continue
        if z in "hw" and url is None:
            m = ADRESSE.match(s, i)
            if m:
                dazu(m.group(0))
                i = m.end()
                continue
        if z == "~" and s.startswith("~~", i) and not s.startswith("~~~", i):
            if ist_offen("durch") and i and not s[i - 1].isspace():
                zu("durch")
                i += 2
                continue
            if i + 2 < n and not s[i + 2].isspace() and not ist_offen("durch"):
                auf("durch", "~~")
                i += 2
                continue
        if z in "*_":
            lang = 1
            while i + lang < n and s[i + lang] == z:
                lang += 1
            vor, nach = s[i - 1] if i else " ", s[i + lang] if i + lang < n else " "
            kann_auf, kann_zu = not nach.isspace(), not vor.isspace()
            if z == "_":
                kann_auf, kann_zu = kann_auf and not vor.isalnum(), kann_zu and not nach.isalnum()
            if lang <= 3:
                rest = lang
                # erst schließen, was offen ist (innen zuerst), dann öffnen
                while kann_zu and rest:
                    art = next((o[0] for o in reversed(offen) if o[2][0] == z and
                                (o[0] == "kursiv" and rest != 2 or o[0] == "fett" and rest >= 2)), None)
                    if not art:
                        break
                    if art == "fett" and len(offen) > 1 and offen[-1][0] == "kursiv" and offen[-2][0] == "fett" \
                            and offen[-1][1] == offen[-2][1] + 1:       # ***a** b*: doch erst kursiv, dann fett
                        offen[-2], offen[-1] = ["kursiv", offen[-2][1], z], ["fett", offen[-1][1], z * 2]
                    zu(art)
                    rest -= 1 if art == "kursiv" else 2
                if kann_auf and rest >= 2 and not ist_offen("fett"):
                    auf("fett", z * 2)
                    rest -= 2
                if kann_auf and rest == 1 and not ist_offen("kursiv"):
                    auf("kursiv", z)
                    rest -= 1
                if rest:
                    dazu(z * rest)
            else:
                dazu(z * lang)
            i += lang
            continue
        dazu(z)
        i += 1
    while offen:
        _verwerfen(offen.pop())
    fertig = []
    for t in aus:
        if isinstance(t, Bild):
            fertig.append(t)
        elif t[0]:
            t = (t[0], frozenset(t[1]), t[2])
            if fertig and not isinstance(fertig[-1], Bild) and fertig[-1][1:] == t[1:]:
                fertig[-1] = (fertig[-1][0] + t[0],) + t[1:]
            else:
                fertig.append(t)
    return fertig


# ---------------------------------------------------------------- Schreiben
def pfad_ziel(pfad):
    """Dateiname im Verweis: Leerzeichen und Klammern umschreiben, Umlaute bleiben lesbar"""
    return re.sub(r"[\s()<>%\"\\]", lambda m: urllib.parse.quote(m.group(0)), pfad)


def _ziel(url):
    url = url.replace("<", "%3C").replace(">", "%3E")
    return "<%s>" % url if re.search(r"[\s()]", url) else url


def _schuetzen(t, streng, im_link):
    def einer(s):
        if streng:
            return re.sub(r"([\\`*_~\[\]<>])", r"\\\1", s)
        s = re.sub(r"\\(?=[%s])" % re.escape(SONDER), r"\\\\", s)
        s = re.sub(r"([`*])", r"\\\1", s)
        s = re.sub(r"(?<![^\W_])_|_(?![^\W_])", r"\\_", s)
        return s
    if im_link:
        return re.sub(r"([\[\]])", r"\\\1", einer(t)) if not streng else einer(t)
    aus, i = "", 0
    for m in ADRESSE.finditer(t):
        aus += einer(t[i:m.start()]) + m.group(0)
        i = m.end()
    return aus + einer(t[i:])


def zeile_schreiben(teile, streng=False):
    aus, offen = "", []
    url_jetzt = None
    stuecke = glatt(teile)

    def reicht(stil, i):
        j = i
        while j < len(stuecke) and not isinstance(stuecke[j], Bild) and stil in stuecke[j][1] \
                and stuecke[j][2] == stuecke[i][2]:
            j += 1
        return j

    def wechseln(stile, i=0):
        nonlocal aus
        gleich = 0
        while gleich < len(offen) and offen[gleich] in stile:
            gleich += 1
        while len(offen) > gleich:
            aus += MARKEN[offen.pop()][1]
        # was am weitesten reicht, kommt nach außen: sonst müsste es mittendrin zu und gleich wieder auf
        for s in sorted((s for s in STILE[:4] if s in stile and s not in offen), key=lambda s: -reicht(s, i)):
            aus += MARKEN[s][0]
            offen.append(s)
    for i, t in enumerate(stuecke):
        if isinstance(t, Bild) or t[2] != url_jetzt:
            if url_jetzt:
                wechseln(())
                aus += "](%s)" % _ziel(url_jetzt)
                url_jetzt = None
        if isinstance(t, Bild):
            wechseln(())
            aus += "![%s](%s)" % (re.sub(r"([\\\[\]])", r"\\\1", t.text), pfad_ziel(t.pfad))
            continue
        text, stile, url = t
        if url and url != url_jetzt:
            wechseln(())
            aus += "["
            url_jetzt = url
        if "code" in stile:
            wechseln(())
            zaun = "`" * (max([len(x) for x in re.findall(r"`+", text)] or [0]) + 1)
            rand = " " if text.strip() and (text[0] in "` " or text[-1] in "` ") else ""
            aus += zaun + rand + text + rand + zaun
        else:
            wechseln(stile, i)
            aus += _schuetzen(text, streng, bool(url))
    if url_jetzt:
        wechseln(())
        aus += "](%s)" % _ziel(url_jetzt)
    wechseln(())
    return aus


def _zeile(a):
    """Eine Zeile; geprüft, dass beim Lesen wieder dasselbe herauskommt, sonst wird mehr geschützt."""
    vor = {"titel": "# ", "kopf": "## ", "zwischen": "### ", "zitat": "> ", "punkt": "- ", "zahl": "1. ",
           "haken": "- [x] " if a.erledigt else "- [ ] "}.get(a.art, "")
    erste = None
    for streng in (False, True):
        inhalt = zeile_schreiben(a.teile, streng)
        z = (vor + inhalt).rstrip(" ") if not inhalt else vor + inhalt
        erste = erste or z
        proben = [z]
        if a.art in ("text", "zitat", "punkt", "titel", "kopf", "zwischen"):
            k = len(inhalt) - len(inhalt.lstrip())
            nr = re.match(r"\d+", inhalt[k:])
            k += nr.end() if nr else 0
            if inhalt[k:k + 1] in tuple(SONDER):
                proben.append(vor + inhalt[:k] + "\\" + inhalt[k:])
            if inhalt.endswith("#"):
                proben.append(vor + inhalt[:-1] + "\\#")
        for p in proben:
            b = _absatz(p, [])
            b.stufe = a.stufe
            if b == a and not re.match(r"^ {0,3}(```|~~~)", p):
                return p
    return erste


def schreiben(doc):
    aus, i, zaehler = [], 0, {}
    while i < len(doc):
        a = doc[i]
        if a.art == "code":
            j = i
            while j < len(doc) and doc[j].art == "code":
                j += 1
            zeilen = [d.text() for d in doc[i:j]]
            aus += ["```"] + zeilen + ["```"]
            i = j
            continue
        i += 1
        if a.art == "roh":
            aus.append(a.text())
            continue
        z = _zeile(a)
        if a.art in LISTEN:
            for s in [s for s in zaehler if s > a.stufe or (s == a.stufe and a.art != "zahl")]:
                del zaehler[s]
            if a.art == "zahl":
                zaehler[a.stufe] = zaehler.get(a.stufe, 0) + 1
                z = "%d." % zaehler[a.stufe] + z[2:]
            z = "    " * a.stufe + z
        else:
            zaehler.clear()
        aus.append(z)
    return "\n".join(aus) + "\n" if aus else ""


# ---------------------------------------------------------------- Kurzfassung für die Liste
def _lesbar(a):
    return a.text().replace("\t", " ").strip()


def kurz(text, laenge=160):
    """(Titel, Auszug, erstes Bild) aus dem Anfang der Notiz"""
    anfang = lesen(text[:6000])
    kopf = anfang[0].art == "roh" and anfang[0].text().strip() == "---" if anfang else False
    if kopf:
        ende = next((i for i, a in enumerate(anfang[1:], 1) if a.text().strip() in ("---", "...")), 0)
        anfang = anfang[ende + 1:]
    titel, rest, bild = "", [], None
    for a in anfang:
        bild = bild or next((t.pfad for t in a.teile if isinstance(t, Bild)), None)
        t = _lesbar(a)
        if not t:
            continue
        if not titel:
            titel = t[:200]
        elif sum(map(len, rest)) < laenge:
            rest.append(t)
    return titel, " ".join(rest)[:laenge], bild


def nur_text(doc):
    """Zum Kopieren in andere Programme: ohne Markdown-Zeichen"""
    aus, zaehler = [], {}
    for a in doc:
        t = a.text()
        if a.art in LISTEN:
            for s in [s for s in zaehler if s > a.stufe or (s == a.stufe and a.art != "zahl")]:
                del zaehler[s]
            if a.art == "zahl":
                zaehler[a.stufe] = zaehler.get(a.stufe, 0) + 1
            t = "\t" * a.stufe + {"punkt": "• ", "haken": "☑ " if a.erledigt else "☐ ",
                                  "zahl": "%d. " % zaehler.get(a.stufe, 1)}[a.art] + t
        else:
            zaehler.clear()
        aus.append(t)
    return "\n".join(aus)
