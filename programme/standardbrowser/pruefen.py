#!/usr/bin/python3
"""Öffnen GTK-Programme (Kalender, Lupe, Widgets, Thunderbird …) Links im Browser, der in Xfce eingestellt ist?
Startet mit nachgemachten Browsern in einem leeren Ordner.  python3 programme/standardbrowser/pruefen.py
Braucht exo-utils, xfce4-settings, xdg-utils, xvfb, dbus."""
import importlib.machinery
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

HIER = os.path.dirname(os.path.abspath(__file__))
PROG = os.path.dirname(HIER)
sys.dont_write_bytecode = True

if "INNEN" not in os.environ:
    t = tempfile.mkdtemp()
    try:
        sys.exit(subprocess.run(["dbus-run-session", "--", "xvfb-run", "-a", sys.executable, os.path.abspath(__file__)], env={
            **os.environ, "INNEN": t, "HOME": t + "/heim", "XDG_CONFIG_HOME": t + "/heim/.config", "XDG_DATA_HOME": t + "/heim/.local/share",
            "XDG_CONFIG_DIRS": t + "/etc", "XDG_DATA_DIRS": t + "/share:/usr/share", "XDG_CURRENT_DESKTOP": "XFCE",
            "PATH": t + "/bin:" + os.environ["PATH"], "NO_AT_BRIDGE": "1"}).returncode)
    finally:
        shutil.rmtree(t, ignore_errors=True)

T, HEIM = os.environ["INNEN"], os.environ["HOME"]
LOG = T + "/log"
fehler = 0


def schreib(pfad, text, rechte=0o644):
    os.makedirs(os.path.dirname(pfad), exist_ok=True)
    with open(pfad, "w") as f:
        f.write(text)
    os.chmod(pfad, rechte)


def pruefe(was, ist, soll):
    global fehler
    fehler |= ist != soll
    print("  %s  %s%s" % ("ok    " if ist == soll else "FEHLER", was, "" if ist == soll else ": %r statt %r" % (ist, soll)))


def oeffnet():
    """Welcher Browser geht auf, wenn ein GTK-Programm einen Link öffnet?"""
    if os.path.exists(LOG):
        os.remove(LOG)
    subprocess.run([sys.executable, "-c", "from gi.repository import Gio; Gio.AppInfo.launch_default_for_uri('https://example.org/x', None)"])
    for _ in range(60):
        if os.path.exists(LOG) and os.path.getsize(LOG):
            return open(LOG).read().split()[0]
        time.sleep(.1)


for name, art in (("firefox", "Firefox"), ("brave-browser", "Brave")):
    schreib(T + "/bin/" + name, '#!/bin/sh\necho "%s $*" >> %s\n' % (name, LOG), 0o755)
    schreib(T + "/share/applications/%s.desktop" % name, "[Desktop Entry]\nType=Application\nName=%s\nExec=%s %%U\n"
            "Icon=x\nMimeType=x-scheme-handler/http;x-scheme-handler/https;\n" % (art, name))
schreib(T + "/share/applications/mimeapps.list", "[Default Applications]\nx-scheme-handler/http=firefox.desktop\nx-scheme-handler/https=firefox.desktop\n")
subprocess.run(["update-desktop-database", T + "/share/applications"], check=True)
schreib(HEIM + "/.config/xfce4/helpers.rc", "WebBrowser=firefox\n")

e = importlib.machinery.SourceFileLoader("einstellungen", PROG + "/systemeinstellungen/boskoop-einstellungen").load_module()
subprocess.run(["xdg-settings", "set", "default-web-browser", "brave-browser.desktop"], check=True)
pruefe("ohne die Zuordnung kommt Firefox (der Fehler)", oeffnet(), "firefox")

# Zuordnung so eintragen, wie es das Paket tut
postinst = open(os.path.join(PROG, "..", "paket", "postinst")).read()
teil = re.search(r"^M=/etc/xdg/mimeapps\.list\n.*?^done\n", postinst, re.S | re.M).group(0) + \
    re.search(r"^if \[ -f \$M \] && \[ -f \S+standardbrowser\.list \]; then\n.*?^fi\n", postinst, re.S | re.M).group(0)
teil = teil.replace("/etc/xdg", T + "/etc").replace("/usr/share/boskoop", T + "/share/boskoop")
schreib(T + "/share/boskoop/mimeapps/standardbrowser.list", open(HIER + "/mimeapps.list").read())
for vorher in ("", "[Default Applications]\nx-scheme-handler/https=firefox.desktop\ntext/plain=xed.desktop\n"):
    schreib(T + "/etc/mimeapps.list", vorher)
    subprocess.run(["sh", "-ec", teil], check=True)
    d = open(T + "/etc/mimeapps.list").read()
    pruefe("Paket trägt http und https ein", re.findall(r"^x-scheme-handler/https?=(.*)$", d, re.M), ["xfce4-web-browser.desktop"] * 2)
pruefe("Brave eingestellt, Brave geht auf", oeffnet(), "brave-browser")

schreib(HEIM + "/.config/mimeapps.list", "[Default Applications]\nx-scheme-handler/http=firefox.desktop\n"
        "x-scheme-handler/https=firefox.desktop\nx-scheme-handler/xyz=a.desktop\n\n[Added Associations]\ntext/x-python3=b.desktop;\n")
pruefe("Firefox hat sich selbst zum Standard gemacht", oeffnet(), "firefox")
liste, jetzt = e.browser_liste()
pruefe("Systemeinstellungen zeigen das auch", jetzt, "firefox.desktop")
pruefe("Auswahl ohne Xfces Platzhalter", sorted(i for i, _n in liste if "xfce" in i), [])
e.browser_setzen("brave-browser.desktop")
pruefe("Brave dort gewählt, Brave geht auf", oeffnet(), "brave-browser")
pruefe("Anzeige danach", e.browser_liste()[1], "brave-browser.desktop")
d = open(HEIM + "/.config/mimeapps.list").read()
pruefe("andere eigene Zuordnungen bleiben", "xyz=a.desktop" in d and "text/x-python3=b.desktop;" in d, True)

lupe = importlib.machinery.SourceFileLoader("lupe", PROG + "/mac-gewohnheiten/spotlight/boskoop-spotlight").load_module()
pruefe("Lupe: „Safari“ meint Brave", lupe.standardprogramm("x-scheme-handler/https").get_id(), "brave-browser.desktop")
sys.path.insert(0, PROG + "/obstkorb")
import programme_entfernen  # noqa: E402
pruefe("Obstkorb schützt den Standardbrowser", programme_entfernen._standard_browser(), "brave-browser.desktop")
e.browser_setzen("firefox.desktop")
pruefe("zurück auf Firefox", oeffnet(), "firefox")
print("Alles in Ordnung." if not fehler else "Es gab Fehler.")
sys.exit(int(fehler))
