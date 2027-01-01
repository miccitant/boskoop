#!/usr/bin/env python3
"""Prüft, ob die Lupe findet, was Mac-Umsteiger tippen: die Namen vom Mac (deutsch und englisch),
boskoops eigene Namen und Schreibweisen ohne Umlaute oder Leerzeichen.

  python3 programme/mac-gewohnheiten/spotlight/pruefen.py            beide Sprachen
  ECHT=/pfad/zu/usr/share/applications python3 .../pruefen.py        zusätzlich echte .desktop-Dateien darüberlegen

Baut dafür in einem Wegwerf-Ordner ein kleines boskoop nach: die .desktop-Dateien aus diesem Repository,
dazu die mitgelieferten Programme von Linux Mint mit ihren echten Namen (ohne die Suchwörter, die
boskoop-mac-namen ergänzt: die Lupe muss auch ohne sie auskommen). Braucht python3-gi und GTK 3, kein Fenster.
"""
import glob
import importlib.machinery
import importlib.util
import os
import shutil
import subprocess
import sys
import tempfile

HIER = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HIER, "..", "..", ".."))
E = "boskoop-einstellungen "

# Mitgelieferte Programme: (Datei, Name, deutscher Name, Gattung, Suchwörter), so wie die Pakete sie mitbringen
FREMDE = [
    ("thunar.desktop", "Sniffer", "Spürnase", "File Manager", "file manager;explorer;finder;browser;folders;"),
    ("firefox.desktop", "Firefox Web Browser", "Firefox-Webbrowser", "Web Browser", "Internet;WWW;Browser;Web;Explorer;"),
    ("thunderbird.desktop", "Thunderbird Mail", "Thunderbird-E-Mail", "Mail Client", "Email;E-mail;Newsgroup;Feed;RSS;"),
    ("org.x.editor.desktop", "Text Editor", "Textbearbeitung", "Text Editor", "Text;Editor;"),
    ("xreader.desktop", "Document Viewer", "Dokumentenbetrachter", "", ""),
    ("xviewer.desktop", "Image Viewer", "Bildbetrachter", "", ""),
    ("pix.desktop", "Pix", "Pix", "Image Viewer", ""),
    ("sticky.desktop", "Notes", "Notizen", "", ""),
    ("mintinstall.desktop", "Software Manager", "Anwendungsverwaltung", "", ""),
    ("mintupdate.desktop", "Update Manager", "Aktualisierungsverwaltung", "", ""),
    ("xfce4-terminal.desktop", "Xfce Terminal", "Xfce-Terminal", "Terminal Emulator",
     "terminal;command line;prompt;cli;cmd;xterm;bash;shell;dos;"),
    ("xfce4-taskmanager.desktop", "Task Manager", "Taskmanager", "Task Manager", ""),
    ("xfce4-screenshooter.desktop", "Screenshot", "Bildschirmfoto", "", ""),
    ("org.gnome.Calculator.desktop", "Calculator", "Taschenrechner", "", "calculation;arithmetic;scientific;financial;"),
    ("org.gnome.DiskUtility.desktop", "Disks", "Laufwerke", "", "disk;drive;volume;harddisk;hdd;disc;cdrom;dvd;partition;"),
    ("org.gnome.baobab.desktop", "Disk Usage Analyzer", "Festplattenbelegung analysieren", "", "storage;space;cleanup;"),
    ("libreoffice-writer.desktop", "LibreOffice Writer", "LibreOffice Writer", "Word Processor", "Text;Letter;Fax;Document;"),
    ("libreoffice-calc.desktop", "LibreOffice Calc", "LibreOffice Calc", "Spreadsheet", "Accounting;Stats;Chart;"),
    ("libreoffice-impress.desktop", "LibreOffice Impress", "LibreOffice Impress", "Presentation", "Slideshow;Slides;"),
    ("timeshift-gtk.desktop", "Timeshift", "Timeshift", "System Restore Utility", "backup;btrfs;rsync;"),
    ("org.gnome.Rhythmbox3.desktop", "Rhythmbox", "Rhythmbox", "Music Player", "Audio;Song;MP3;CD;Podcast;"),
    ("io.github.celluloid_player.Celluloid.desktop", "Celluloid", "Celluloid", "Multimedia Player", "Video;Movie;Film;"),
    ("org.gnome.Shotwell.desktop", "Shotwell", "Shotwell", "Photo Manager", "album;camera;cameras;crop;edit;"),
    ("org.gnome.FileRoller.desktop", "File Roller", "Archivverwaltung", "Archive Manager", "zip;tar;extract;unpack;"),
    ("org.gnome.font-viewer.desktop", "Fonts", "Schriften", "", "fonts;fontface;"),
    ("org.gnome.Logs.desktop", "Logs", "Protokolle", "Log Viewer", "log;journal;debug;error;"),
    ("org.keepassxc.KeePassXC.desktop", "KeePassXC", "KeePassXC", "Password Manager", ""),
    ("org.kde.kdeconnect.sms.desktop", "KDE Connect SMS", "KDE Connect-SMS", "SMS", "sms;messages;"),
    # LocalSend aus Flathub: kein einziges Suchwort
    ("org.localsend.localsend_app.desktop", "LocalSend", "LocalSend", "Local file sharing", ""),
]
BEFEHLE = ["boskoop-einstellungen", "boskoop-bildschirmfoto", "boskoop-mitteilungen", "boskoop-apfel", "thunar"]

# (was jemand tippt, was ganz oben stehen muss): .desktop-Datei oder Befehl
ERWARTET = [
    # die Namen vom Mac, deutsch und englisch
    ("airdrop", "org.localsend.localsend_app.desktop"), ("AirDrop", "org.localsend.localsend_app.desktop"),
    ("finder", "thunar.desktop"), ("spotlight", E + "spotlight"),
    ("mission control", "mission-control.desktop"), ("exposé", "mission-control.desktop"),
    ("launchpad", "boskoop-programme.desktop"), ("night shift", "boskoop-nachtmodus.desktop"),
    ("windowshade", E + "dock"), ("downloads sortieren", E + "allgemein/speicher"), ("dateifreigabe", E + "allgemein/freigaben"), ("dashboard", "boskoop-fensterbrett.desktop"), ("widgets", "boskoop-widgets.desktop"), ("weltuhr", "boskoop-widgets.desktop"), ("zeitplan", E + "batterie/zeitplan"), ("system 7", "boskoop-streuobstwiese.desktop"),
    ("time machine", "timeshift-gtk.desktop"), ("voiceover", E + "bedienungshilfen/voiceover"),
    ("systemeinstellungen", "boskoop-einstellungen.desktop"), ("system settings", "boskoop-einstellungen.desktop"),
    ("system preferences", "boskoop-einstellungen.desktop"),
    ("aktivitätsanzeige", "xfce4-taskmanager.desktop"), ("activity monitor", "xfce4-taskmanager.desktop"),
    ("app store", "boskoop-appstore.desktop"), ("vorschau", "boskoop-vorschau.desktop"), ("preview", "boskoop-vorschau.desktop"),
    ("schaukasten", "boskoop-vorschau.desktop"), ("showcase", "boskoop-vorschau.desktop"),
    ("photo booth", "boskoop-fotobox.desktop"), ("photobooth", "boskoop-fotobox.desktop"),
    ("sammelalbum", "boskoop-sammelalbum.desktop"), ("scrapbook", "boskoop-sammelalbum.desktop"),
    ("icon composer", "boskoop-knopfpresse.desktop"), ("icons ändern", "boskoop-knopfpresse.desktop"),
    ("knipskiste", "boskoop-fotobox.desktop"), ("snap box", "boskoop-fotobox.desktop"),
    ("front row", "boskoop-kino.desktop"), ("sofakino", "boskoop-kino.desktop"),
    ("couch cinema", "boskoop-kino.desktop"), ("fernbedienung", "boskoop-kino.desktop"),
    ("pages", "libreoffice-writer.desktop"), ("numbers", "libreoffice-calc.desktop"),
    ("keynote", "libreoffice-impress.desktop"), ("textedit", "org.x.editor.desktop"),
    ("rechner", "org.gnome.Calculator.desktop"), ("calculator", "org.gnome.Calculator.desktop"),
    ("bildschirmfoto", "boskoop-bildschirmfoto menue"), ("screenshot", "boskoop-bildschirmfoto menue"),
    ("terminal", "xfce4-terminal.desktop"),
    ("schlüsselbund", "org.keepassxc.KeePassXC.desktop"), ("schlüsselbundverwaltung", "org.keepassxc.KeePassXC.desktop"),
    ("keychain", "org.keepassxc.KeePassXC.desktop"), ("keychain access", "org.keepassxc.KeePassXC.desktop"),
    ("passwörter", "org.keepassxc.KeePassXC.desktop"), ("passwords", "org.keepassxc.KeePassXC.desktop"),
    ("kontrollzentrum", "boskoop-kontrollzentrum.desktop"), ("control center", "boskoop-kontrollzentrum.desktop"),
    ("mitteilungszentrale", "boskoop-mitteilungen"), ("notification center", "boskoop-mitteilungen"),
    ("festplattendienstprogramm", "org.gnome.DiskUtility.desktop"), ("disk utility", "org.gnome.DiskUtility.desktop"),
    ("digitale bilder", "boskoop-iphone-fotos.desktop"), ("image capture", "boskoop-iphone-fotos.desktop"),
    ("iphone fotos", "boskoop-iphone-fotos.desktop"), ("qr code", "boskoop-brieftaube-iphone.desktop"),
    ("migrationsassistent", "daten-uebernehmen.desktop"), ("migration assistant", "daten-uebernehmen.desktop"), ("umzugsassistent", "daten-uebernehmen.desktop"),
    ("umzug", "daten-uebernehmen.desktop"),
    ("safari", "firefox.desktop"), ("mail", "thunderbird.desktop"),
    ("kalender", "boskoop-kalender.desktop"), ("calendar", "boskoop-kalender.desktop"), ("ical", "boskoop-kalender.desktop"),
    ("fantastical", "boskoop-kalender.desktop"), ("google kalender", "boskoop-kalender.desktop"),
    ("kontakte", "boskoop-kontakte.desktop"), ("contacts", "boskoop-kontakte.desktop"),
    ("adressbuch", "boskoop-kontakte.desktop"), ("address book", "boskoop-kontakte.desktop"),
    ("erinnerungen", "boskoop-icloud-erinnerungen.desktop"), ("reminders", "boskoop-icloud-erinnerungen.desktop"),
    ("nachrichten", "boskoop-nachrichten.desktop"), ("messages", "boskoop-nachrichten.desktop"), ("imessage", "boskoop-nachrichten.desktop"),
    ("sms", "boskoop-nachrichten.desktop"), ("flaschenpost", "boskoop-nachrichten.desktop"), ("bottle post", "boskoop-nachrichten.desktop"),
    ("notizen", "boskoop-notizen.desktop"), ("notes", "boskoop-notizen.desktop"), ("zettelkasten", "boskoop-notizen.desktop"),
    ("slip box", "boskoop-notizen.desktop"), ("icloud notizen", "boskoop-icloud-notizen.desktop"),
    ("notizzettel", "sticky.desktop"), ("stickies", "sticky.desktop"),
    ("fotos", "org.gnome.Shotwell.desktop"), ("photos", "org.gnome.Shotwell.desktop"), ("iphoto", "org.gnome.Shotwell.desktop"),
    ("musik", "org.gnome.Rhythmbox3.desktop"), ("music", "org.gnome.Rhythmbox3.desktop"),
    ("itunes", "org.gnome.Rhythmbox3.desktop"), ("podcasts", "org.gnome.Rhythmbox3.desktop"),
    ("quicktime", "io.github.celluloid_player.Celluloid.desktop"),
    ("quicktime player", "io.github.celluloid_player.Celluloid.desktop"),
    ("schriftsammlung", "org.gnome.font-viewer.desktop"), ("font book", "org.gnome.font-viewer.desktop"),
    ("archivierungsprogramm", "org.gnome.FileRoller.desktop"), ("archive utility", "org.gnome.FileRoller.desktop"),
    ("konsole", "org.gnome.Logs.desktop"), ("console", "org.gnome.Logs.desktop"),
    ("über diesen mac", "boskoop-apfel ueber"), ("about this mac", "boskoop-apfel ueber"),
    ("systeminformationen", "boskoop-apfel ueber"), ("system information", "boskoop-apfel ueber"),
    ("sofort beenden", "boskoop-apfel beenden"), ("force quit", "boskoop-apfel beenden"),
    ("bildschirmzeit", E + "bildschirmzeit"), ("screen time", E + "bildschirmzeit"),
    ("softwareupdate", "boskoop-softwareupdate.desktop"), ("software update", "boskoop-softwareupdate.desktop"),
    ("diktat", "boskoop-diktat.desktop"), ("dictation", "boskoop-diktat.desktop"),
    ("zeichenübersicht", "boskoop-emoji.desktop"), ("character viewer", "boskoop-emoji.desktop"),
    ("papierkorb", "thunar trash:///"), ("trash", "thunar trash:///"),
    ("tipps", "willkommen.desktop"), ("tips", "willkommen.desktop"),
    ("energiesparmodus", "leise-power.desktop"), ("low power mode", "leise-power.desktop"),
    ("wlan", E + "wlan"), ("wi-fi", E + "wlan"), ("bluetooth", E + "bluetooth"), ("batterie", E + "batterie"),
    ("battery", E + "batterie"), ("bedienungshilfen", E + "bedienungshilfen"), ("accessibility", E + "bedienungshilfen"),
    ("dock", E + "dock"), ("hintergrundbild", E + "hintergrundbild"), ("wallpaper", E + "hintergrundbild"),
    ("bildschirmschoner", E + "bildschirmschoner"), ("screen saver", E + "bildschirmschoner"),
    ("startvolume", E + "allgemein/startvolume"), ("startup disk", E + "allgemein/startvolume"),
    ("lexikon", "boskoop-nachschlagen.desktop"), ("dictionary", "boskoop-nachschlagen.desktop"),
    ("textersetzung", E + "tastatur"), ("text replacement", E + "tastatur"), ("akzente", E + "tastatur"),
    ("nicht stören", E + "fokus"), ("do not disturb", E + "fokus"), ("trackpad", E + "trackpad"),
    ("drucker & scanner", E + "drucker"), ("users & groups", E + "benutzer"), ("anmeldeobjekte", E + "allgemein/anmeldeobjekte"),
    # boskoops eigene Namen
    ("brieftaube", "org.localsend.localsend_app.desktop"), ("carrier pigeon", "org.localsend.localsend_app.desktop"),
    ("spürnase", "thunar.desktop"), ("sniffer", "thunar.desktop"), ("vogelperspektive", "mission-control.desktop"),
    ("bird's eye", "mission-control.desktop"), ("obstkorb", "boskoop-programme.desktop"),
    ("fruit basket", "boskoop-programme.desktop"), ("kerzenlicht", "boskoop-nachtmodus.desktop"),
    ("candlelight", "boskoop-nachtmodus.desktop"), ("einmachglas", "timeshift-gtk.desktop"),
    ("preserves", "timeshift-gtk.desktop"), ("vorleser", E + "bedienungshilfen/voiceover"),
    ("screen reader", E + "bedienungshilfen/voiceover"),
    # halb getippt, ohne Umlaute, ohne Leerzeichen
    ("airdr", "org.localsend.localsend_app.desktop"), ("air", "org.localsend.localsend_app.desktop"),
    ("timemachine", "timeshift-gtk.desktop"), ("time m", "timeshift-gtk.desktop"), ("nightshift", "boskoop-nachtmodus.desktop"),
    ("missioncontrol", "mission-control.desktop"), ("appstore", "boskoop-appstore.desktop"),
    ("aktivitatsanzeige", "xfce4-taskmanager.desktop"), ("aktivitaetsanzeige", "xfce4-taskmanager.desktop"),
    ("aktivit", "xfce4-taskmanager.desktop"), ("schluesselbund", "org.keepassxc.KeePassXC.desktop"),
    ("schlusselbund", "org.keepassxc.KeePassXC.desktop"), ("uber diesen mac", "boskoop-apfel ueber"),
    ("spurnase", "thunar.desktop"), ("festplattendienst", "org.gnome.DiskUtility.desktop"),
    # wie bisher: was schon ging, geht weiter
    ("fire", "firefox.desktop"), ("libreoffice w", "libreoffice-writer.desktop"), ("thunderb", "thunderbird.desktop"),
    ("keepass", "org.keepassxc.KeePassXC.desktop"), ("localsend", "org.localsend.localsend_app.desktop"),
    ("emoji", "boskoop-emoji.desktop"), ("thun", "thunderbird.desktop"),
]
# Text unter dem Treffer: (Sprache, Eingabe, Titel, was in der kleinen Zeile stehen muss)
UNTERZEILEN = [
    ("de", "airdrop", "Brieftaube", "LocalSend · wie AirDrop am Mac"),
    ("en", "airdrop", "Carrier Pigeon", "LocalSend · like AirDrop on the Mac"),
    ("de", "brieftaube", "Brieftaube", "LocalSend"),
    ("de", "aktivitätsanzeige", "Taskmanager", "wie Aktivitätsanzeige am Mac"),
    ("en", "activity monitor", "Task Manager", "like Activity Monitor on the Mac"),
    ("de", "bildschirmzeit", "Bildschirmzeit", "Systemeinstellungen"),
    ("de", "voiceover", "Vorleser", "Systemeinstellungen · wie VoiceOver am Mac"),
    ("de", "launchpad", "Obstkorb", "wie Launchpad am Mac"),
    ("de", "imovie", "App Store", "Shotcut hier laden, statt iMovie"),
    ("en", "imovie", "App Store", "Get Shotcut here, instead of iMovie"),
    # gewöhnlicher Treffer über den Programmnamen: keine eigene Zeile, die Lupe zeigt die Beschreibung des Programms
    ("de", "akku", "Akku-Limit", None),
    ("en", "battery l", "Battery Limit", None),
]


def bauen(ordner):
    """Das kleine boskoop: Programmeinträge, Befehle, Standard-Browser."""
    apps = os.path.join(ordner, "share", "applications")
    os.makedirs(apps)
    for pfad in glob.glob(os.path.join(REPO, "programme", "**", "*.desktop"), recursive=True):
        if not os.path.basename(pfad).startswith("autostart-"):
            with open(pfad, encoding="utf-8") as f:              # feste Pfade (/usr/local/bin/...) gibt es hier nicht
                text = f.read().replace("Exec=/usr/local/bin/", "Exec=")
            with open(os.path.join(apps, os.path.basename(pfad)), "w", encoding="utf-8") as f:
                f.write(text)
    for datei, name, deutsch, gattung, such in FREMDE:
        with open(os.path.join(apps, datei), "w", encoding="utf-8") as f:
            f.write("[Desktop Entry]\nType=Application\nName=%s\nName[de]=%s\nExec=true\n" % (name, deutsch))
            if gattung:
                f.write("GenericName=%s\n" % gattung)
            if such:
                f.write("Keywords=%s\n" % such)
    echt = os.environ.get("ECHT")
    if echt:
        for pfad in glob.glob(os.path.join(echt, "*.desktop")):
            if os.path.basename(pfad) != "thunar.desktop":      # heißt in boskoop „Spürnase“
                shutil.copy(pfad, apps)
    os.makedirs(os.path.join(ordner, "bin"))
    befehle = set(BEFEHLE)
    for pfad in glob.glob(os.path.join(apps, "*.desktop")):     # GLib zeigt nur Programme, deren Befehl es gibt
        for zeile in open(pfad, encoding="utf-8", errors="replace"):
            if zeile.startswith(("Exec=", "TryExec=")) and zeile.split("=", 1)[1].split():
                befehle.add(os.path.basename(zeile.split("=", 1)[1].split()[0].strip('"')))
    for b in sorted(befehle):
        p = os.path.join(ordner, "bin", b)
        with open(p, "w") as f:
            f.write("#!/bin/sh\n")
        os.chmod(p, 0o755)
    os.makedirs(os.path.join(ordner, "config"))
    with open(os.path.join(ordner, "config", "mimeapps.list"), "w") as f:
        f.write("[Default Applications]\nx-scheme-handler/https=firefox.desktop\n")


def lupe_laden():
    pfad = os.path.join(HIER, "boskoop-spotlight")
    lader = importlib.machinery.SourceFileLoader("lupe", pfad)
    spec = importlib.util.spec_from_loader("lupe", lader)
    modul = importlib.util.module_from_spec(spec)
    sys.dont_write_bytecode = True
    lader.exec_module(modul)
    return modul


def kennung(t):
    return t.app.get_id() or t.app.get_commandline().replace(" %f", "")


def pruefen(sprache):
    lupe = lupe_laden()
    programme, mac = lupe.programme_laden(), lupe.mac_laden()
    fehler = 0
    for frage, soll in ERWARTET:
        treffer = lupe.programme_suchen(programme, frage, mac)
        ist = kennung(treffer[0]) if treffer else None
        if ist != soll:
            fehler += 1
            print("  FEHLER [%s] „%s“: oben steht %s, erwartet %s" % (sprache, frage, ist, soll))
    for spr, frage, titel, unter in UNTERZEILEN:
        if spr != sprache:
            continue
        t = lupe.programme_suchen(programme, frage, mac)
        if not t or t[0].name() != titel or t[0].unter != unter:
            fehler += 1
            print("  FEHLER [%s] „%s“: %s / %s, erwartet %s / %s" % (
                sprache, frage, t[0].name() if t else None, t[0].unter if t else None, titel, unter))
    # ohne die Mac-Begriffe darf nichts anders sein als früher
    for frage in ("fire", "libre", "term", "xyzxyz"):
        alt = [kennung(t) for t in lupe.programme_suchen(programme, frage)]
        neu = [kennung(t) for t in lupe.programme_suchen(programme, frage, [])]
        if alt != neu:
            fehler += 1
            print("  FEHLER [%s] „%s“ ohne Mac-Begriffe: %s / %s" % (sprache, frage, alt, neu))
    if lupe.programme_suchen(programme, "xyzxyz", mac) or lupe.mac_suchen(mac, "a"):
        fehler += 1
        print("  FEHLER [%s]: Treffer, wo keiner sein darf" % sprache)
    print("%s: %d Eingaben geprüft, %d Fehler" % (sprache, len(ERWARTET) + sum(1 for u in UNTERZEILEN if u[0] == sprache), fehler))
    return fehler


def main():
    if len(sys.argv) == 3 and sys.argv[1] == "--sprache":
        sys.exit(1 if pruefen(sys.argv[2]) else 0)
    fehler = 0
    with tempfile.TemporaryDirectory() as ordner:
        bauen(ordner)
        for sprache, lang in (("de", "de_AT.UTF-8"), ("en", "en_GB.UTF-8")):
            umgebung = dict(os.environ, LANG=lang, LANGUAGE=sprache, LC_ALL="C.UTF-8", HOME=ordner,
                            XDG_DATA_DIRS=os.path.join(ordner, "share"), XDG_DATA_HOME=os.path.join(ordner, "leer"),
                            XDG_CONFIG_HOME=os.path.join(ordner, "config"), XDG_CONFIG_DIRS=os.path.join(ordner, "leer"),
                            XDG_CURRENT_DESKTOP="XFCE", PATH=os.path.join(ordner, "bin") + ":/usr/bin:/bin",
                            BOSKOOP_LOCALEDIR=os.path.join(ordner, "leer"))
            fehler += subprocess.call([sys.executable, os.path.abspath(__file__), "--sprache", sprache], env=umgebung)
    print("Alles gefunden." if not fehler else "Es gibt Fehler.")
    sys.exit(1 if fehler else 0)


if __name__ == "__main__":
    main()
