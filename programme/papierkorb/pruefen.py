#!/usr/bin/python3 -I
"""Prueft boskoop-papierkorb-leeren mit einem falschen "gio" und eigenem HOME: der echte Papierkorb wird nicht
angefasst. Fall: geloeschte Dateien liegen nur auf einem USB-Stick (nicht in ~/.local/share/Trash)."""
import os
import subprocess
import sys
import tempfile

HIER = os.path.dirname(os.path.abspath(__file__))
fehler = 0
with tempfile.TemporaryDirectory() as t:
    os.makedirs(t + "/bin")
    for name, text in (("gio", '#!/bin/sh\necho "$*" >> "%s/aufrufe"\n[ "$1" = list ] && { [ -e "%s/kaputt" ] && exit 1; '
                               'cat "%s/inhalt"; }\nexit 0\n' % (t, t, t)),
                       ("boskoop-ton", "#!/bin/sh\n")):
        with open(t + "/bin/" + name, "w") as f:
            f.write(text)
        os.chmod(t + "/bin/" + name, 0o755)
    umgebung = {"PATH": t + "/bin:/usr/bin:/bin", "HOME": t, "XDG_DATA_HOME": t + "/daten", "LANG": "de_DE.UTF-8"}

    def geleert(inhalt, eigene=0, kaputt=False):
        open(t + "/inhalt", "w").write(inhalt)
        open(t + "/aufrufe", "w").close()
        os.makedirs(t + "/daten/Trash/files", exist_ok=True)
        for f in os.listdir(t + "/daten/Trash/files"):
            os.unlink(t + "/daten/Trash/files/" + f)
        for i in range(eigene):
            open(t + "/daten/Trash/files/%d" % i, "w").close()
        if kaputt:
            open(t + "/kaputt", "w").close()
        elif os.path.exists(t + "/kaputt"):
            os.unlink(t + "/kaputt")
        subprocess.run([sys.executable, "-I", HIER + "/boskoop-papierkorb-leeren", "--gleich"], env=umgebung, timeout=20)
        return "trash --empty" in open(t + "/aufrufe").read()

    for text, ist, soll in (
            ("nur auf dem USB-Stick etwas geloescht: wird geleert", geleert("\\media\\stick\\.Trash-1000\\files\\a.txt\n"), True),
            ("alles leer: nichts zu tun", geleert(""), False),
            ("gio list geht nicht: eigener Papierkorb zaehlt", geleert("", eigene=2, kaputt=True), True)):
        print(("  ok      " if ist == soll else "  FEHLER  ") + text)
        fehler += ist != soll
print("Alles in Ordnung." if not fehler else "Es gab Fehler.")
sys.exit(1 if fehler else 0)
