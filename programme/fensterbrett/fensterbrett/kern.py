"""Gemeinsames: Sprache, Farben, Orte im Benutzerkonto, kleine Zeit- und Texthilfen."""
import gettext
import os
import sys
import time

import gi
gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("PangoCairo", "1.0")
from gi.repository import Gdk, Gio, GLib, Gtk  # noqa: E402


def _sprache():
    for v in ("LANGUAGE", "LC_ALL", "LC_MESSAGES", "LANG"):
        w = os.environ.get(v, "")
        if w:
            return w.split(":")[0].split(".")[0].split("@")[0].split("_")[0] or "en"
    return "en"


SPRACHE = _sprache()
DEUTSCH = SPRACHE == "de"
_T = gettext.NullTranslations() if DEUTSCH else gettext.translation(
    "boskoop", os.environ.get("BOSKOOP_LOCALEDIR", "/usr/share/locale"), [SPRACHE, "en"], fallback=True)
_ = _T.gettext
KOMMA = "," if DEUTSCH else "."

HEIM = os.path.expanduser("~")
KONF = os.path.join(os.environ.get("XDG_CONFIG_HOME") or os.path.join(HEIM, ".config"), "boskoop")
DATEN = os.path.join(os.environ.get("XDG_DATA_HOME") or os.path.join(HEIM, ".local", "share"), "boskoop")
CACHE = os.path.join(os.environ.get("XDG_CACHE_HOME") or os.path.join(HEIM, ".cache"), "boskoop")

# Größen: Breite, Höhe; Abstand zwischen zwei Widgets
GROESSEN = {"s": (164, 164), "m": (344, 164), "l": (344, 344), "xl": (704, 344)}
GROESSEN_NAMEN = {"s": _("Klein"), "m": _("Mittel"), "l": _("Groß"), "xl": _("Sehr groß")}
ABSTAND = 16
RAND = 18           # Platz rundum für den Schatten
RADIUS = 22

MONATE = [_("Jänner") if os.environ.get("LC_TIME", os.environ.get("LANG", "")).startswith("de_AT") else _("Januar"),
          _("Februar"), _("März"), _("April"), _("Mai"), _("Juni"), _("Juli"), _("August"), _("September"),
          _("Oktober"), _("November"), _("Dezember")]
TAGE = [_("Montag"), _("Dienstag"), _("Mittwoch"), _("Donnerstag"), _("Freitag"), _("Samstag"), _("Sonntag")]
TAGE_KURZ = [_("Mo"), _("Di"), _("Mi"), _("Do"), _("Fr"), _("Sa"), _("So")]


def rgb(hexfarbe, a=1.0):
    if isinstance(hexfarbe, tuple):
        return hexfarbe if len(hexfarbe) == 4 and a == 1.0 else (*hexfarbe[:3], a)
    h = hexfarbe.lstrip("#")
    return (int(h[0:2], 16) / 255, int(h[2:4], 16) / 255, int(h[4:6], 16) / 255, a)


def mischen(a, b, t):
    a, b = rgb(a), rgb(b)
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(4))


def helligkeit(f):
    f = rgb(f)
    return .299 * f[0] + .587 * f[1] + .114 * f[2]


# Farben für Diagramme und Symbole (auf Hell und Dunkel lesbar)
ROT, ORANGE, GELB, GRUEN, MINT, BLAU, INDIGO, LILA, PINK, BRAUN = (
    "#ff453a", "#ff9500", "#ffcc00", "#30c759", "#2ec4b6", "#0a84ff", "#5e5ce6", "#bf5af2", "#ff375f", "#a2845e")
AUSWAHLFARBEN = [("rot", ROT), ("orange", ORANGE), ("gelb", GELB), ("gruen", GRUEN), ("blau", BLAU), ("indigo", INDIGO),
                 ("lila", LILA), ("pink", PINK)]


def ruhig():
    """Bewegung reduzieren"""
    s = Gtk.Settings.get_default()
    return s is None or not s.props.gtk_enable_animations


def uhr24():
    """24-Stunden-Uhr? (nach der Regionseinstellung)"""
    try:
        return not time.strftime("%p", time.localtime(0)) or "%p" not in _zeitmuster() and "%r" not in _zeitmuster()
    except ValueError:
        return True


def _zeitmuster():
    import locale
    try:
        return locale.nl_langinfo(locale.T_FMT)
    except (AttributeError, ValueError):
        return ""


def uhrzeit(t, sekunden=False):
    """t: Unixzeit oder struct_time"""
    if not isinstance(t, time.struct_time):
        t = time.localtime(t)
    if uhr24():
        return time.strftime("%H:%M:%S" if sekunden else "%H:%M", t)
    return time.strftime("%I:%M:%S %p" if sekunden else "%I:%M %p", t).lstrip("0")


def datum_kurz(d):
    """d: datetime.date"""
    return _("{t}. {m}").format(t=d.day, m=MONATE[d.month - 1])


def dauer(sek):
    """3725 -> 1:02:05"""
    sek = max(0, int(sek))
    h, m, s = sek // 3600, sek // 60 % 60, sek % 60
    return "%d:%02d:%02d" % (h, m, s) if h else "%d:%02d" % (m, s)


def dauer_wort(minuten):
    m = int(round(minuten))
    if m < 60:
        return _("{m} Min.").format(m=m)
    return _("{h} Std. {m} Min.").format(h=m // 60, m=m % 60) if m % 60 else _("{h} Std.").format(h=m // 60)


def bytes_text(b, stellen=None):
    for e in ("B", "KB", "MB", "GB", "TB"):
        if b < 1000 or e == "TB":
            n = stellen if stellen is not None else (0 if b >= 100 or e in ("B", "KB") else 1)
            return ("%.*f" % (n, b)).replace(".", KOMMA) + " " + e
        b /= 1000


def zahl(z, stellen=1):
    return ("%.*f" % (stellen, z)).replace(".", KOMMA)


def starten(*befehl):
    """Programm starten, ohne darauf zu warten"""
    try:
        Gio.Subprocess.new(list(befehl), Gio.SubprocessFlags.STDOUT_SILENCE | Gio.SubprocessFlags.STDERR_SILENCE)
        return True
    except GLib.Error:
        return False


def oeffnen(ziel):
    """Datei, Ordner oder Webadresse öffnen (nur https und Dateien)"""
    if ziel.startswith("/"):
        ziel = GLib.filename_to_uri(ziel)
    if ziel.startswith(("https://", "http://", "file://")):
        try:
            Gio.AppInfo.launch_default_for_uri(ziel, Gdk.Display.get_default().get_app_launch_context())
        except GLib.Error as e:
            print("fensterbrett: %s" % e.message, file=sys.stderr)


def hat(programm):
    return bool(GLib.find_program_in_path(programm))


def app_info(*kennungen):
    for k in kennungen:
        try:
            a = Gio.DesktopAppInfo.new(k)
        except TypeError:
            a = None
        if a:
            return a
    return None


def ausgabe(befehl, fertig, eingabe=None, grenze=3_000_000):
    """Befehl im Hintergrund, fertig(text oder None)"""
    try:
        p = Gio.Subprocess.new(list(befehl), Gio.SubprocessFlags.STDOUT_PIPE | Gio.SubprocessFlags.STDERR_SILENCE)
    except GLib.Error:
        GLib.idle_add(lambda: (fertig(None), False)[1])
        return

    def da(pr, erg):
        try:
            _ok, raus, _err = pr.communicate_finish(erg)
            text = raus.get_data()[:grenze].decode("utf-8", "replace") if raus and raus.get_size() else ""
            fertig(text if pr.get_successful() else None)
        except GLib.Error:
            fertig(None)
    p.communicate_async(None, None, da)


def netz(url, fertig, art="json"):
    """https holen (curl, wie im übrigen boskoop); fertig(daten oder None). Mit https auch nach Umleitungen."""
    if not url.startswith("https://"):
        GLib.idle_add(lambda: (fertig(None), False)[1])
        return

    def da(text):
        if text and art == "json":
            import json
            try:
                text = json.loads(text)
            except ValueError:
                text = None
        fertig(text or None)
    ausgabe(["curl", "-sfL", "-m", "15", "--proto", "=https", "--proto-redir", "=https", "--compressed",
             "--max-filesize", "3000000", "-A", "boskoop-widgets/1 (https://github.com/miccitant/boskoop)", "--", url], da)


def json_lesen(pfad, vorgabe=None):
    import json
    try:
        with open(pfad, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return vorgabe


def json_schreiben(pfad, daten):
    import json
    try:
        os.makedirs(os.path.dirname(pfad), mode=0o700, exist_ok=True)
        neu = "%s.%d.neu" % (pfad, os.getpid())
        with open(os.open(neu, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as f:
            json.dump(daten, f, ensure_ascii=False, indent=1)
        os.replace(neu, pfad)
        return True
    except OSError as e:
        print("fensterbrett: %s" % e, file=sys.stderr)
        return False


def zeitlupe(widget):
    """Wie am Mac: mit gedrückter ⇧ geht es langsam auf und zu (Faktor für die Dauer)"""
    m = Gdk.Keymap.get_for_display(widget.get_display()).get_modifier_state()
    return 10 if m & Gdk.ModifierType.SHIFT_MASK else 1


def animieren(widget, sek, schritt, ende=None):
    """schritt(0..1, weich) je Bild; ohne Animationen sofort fertig"""
    if ruhig() or not widget.get_mapped():
        schritt(1.0)
        if ende:
            ende()
        return 0
    start = time.monotonic()

    def bild(*_a):
        t = min(1.0, (time.monotonic() - start) / sek)
        schritt(1 - (1 - t) ** 3)
        if t < 1:
            return True
        if ende:
            ende()
        return False
    return widget.add_tick_callback(bild)
