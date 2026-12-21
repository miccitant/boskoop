#!/usr/bin/python3 -I
"""Prueft boskoop-altlasten mit eigenen Attrappen: falscher cgroup-Baum, falsches loginctl, harmlose Prozesse mit
den Namen der Dienste. Es kann nur Prozesse treffen, die dieser Test selbst gestartet und eingetragen hat."""
import os, shutil, signal, subprocess, sys, tempfile, time

HIER = os.path.dirname(os.path.abspath(__file__))
T = tempfile.mkdtemp()
alle, fehler = [], 0


def skript(name, text):
    p = os.path.join(T, "bin", name)
    with open(p, "w") as f:
        f.write(text)
    os.chmod(p, 0o755)
    return p


def start(*cmd):
    p = subprocess.Popen(cmd, start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    alle.append(p)
    return p


def kinder(p):
    ende = time.time() + 5
    while time.time() < ende:
        k = open("/proc/%d/task/%d/children" % (p.pid, p.pid)).read().split()
        if len(k) >= 1:
            return [int(x) for x in k]
        time.sleep(0.05)
    return []


def lebt(pid):
    try:
        return open("/proc/%d/stat" % pid).read().rpartition(")")[2].split()[0] != "Z"
    except OSError:
        return False


def pruefe(ok, text):
    global fehler
    print(("ok: " if ok else "FEHLER: ") + text)
    fehler += not ok


try:
    os.mkdir(os.path.join(T, "bin"))
    skript("loginctl", '#!/bin/sh\ncase "$2" in alt) echo State=closing;; *) echo State=active;; esac\necho Type=x11\n')
    SCHLAF = "#!/usr/bin/python3 -I\nimport time\ntime.sleep(60)\n"
    schwung = skript("schwung", SCHLAF)
    fremd = skript("mein-programm", SCHLAF)
    einst = skript("boskoop-einstellungen", SCHLAF)
    ton = skript("boskoop-ton", "#!/bin/sh\nsleep 60 |\nwhile read -r z; do :; done\n")
    melder = skript("boskoop-softwareupdate", "#!/usr/bin/python3 -I\nimport subprocess\nsubprocess.run([%r])\n" % einst)
    # beendet sich erst nach einem Moment (wie der Ausschaltknopf, der seine Einstellung zurueckstellt)
    spur = os.path.join(T, "zurueckgestellt")
    knopf = skript("ausschaltknopf", "#!/usr/bin/python3 -I\nimport signal, time, sys\ndef e(*_):\n    time.sleep(0.5)\n"
                   "    open(%r, 'w').close(); sys.exit()\nsignal.signal(signal.SIGTERM, e)\ntime.sleep(60)\n" % spur)
    stur = skript("touchegg", "#!/usr/bin/python3 -I\nimport signal, time\n"
                  "signal.signal(signal.SIGTERM, signal.SIG_IGN)\ntime.sleep(60)\n")

    a_schwung, a_ton, a_melder = start(schwung), start(ton, "--strom"), start(melder, "--melder")
    a_knopf, a_stur, a_fremd = start(knopf), start(stur), start(fremd)
    a_update = start(melder)                       # ohne --melder: nicht anfassen
    n_schwung = start(schwung)
    time.sleep(1)
    k_ton, k_melder = kinder(a_ton), kinder(a_melder)
    k_update = kinder(a_update)
    alt = [p.pid for p in (a_schwung, a_ton, a_melder, a_knopf, a_stur, a_fremd, a_update)] + k_ton + k_melder + k_update
    for n, pids in (("alt", alt), ("neu", [n_schwung.pid])):
        d = os.path.join(T, "cg", "session-%s.scope" % n)
        os.makedirs(d)
        with open(os.path.join(d, "cgroup.procs"), "w") as f:
            f.write("\n".join(map(str, pids)) + "\n")

    prog = os.path.join(HIER, "boskoop-altlasten")
    if os.path.exists(prog):
        r = subprocess.run([prog], env={"PATH": T + "/bin:/usr/bin:/bin", "BOSKOOP_CGROUP": T + "/cg"}, timeout=20)
        pruefe(r.returncode == 0, "laeuft ohne Fehler")
    pruefe(os.path.exists(spur), "Ausschaltknopf hat vor dem Weitermachen seine Einstellung zurueckgestellt")
    time.sleep(0.2)
    pruefe(not lebt(a_schwung.pid), "alter Schwung beendet (nicht doppelt)")
    pruefe(not lebt(a_ton.pid) and not any(map(lebt, k_ton)), "alter Ladeton samt Zuhoerer beendet")
    pruefe(not lebt(a_melder.pid), "alter Update-Melder beendet")
    pruefe(not lebt(a_stur.pid), "haengendes Touchegg beendet")
    pruefe(k_melder and all(map(lebt, k_melder)), "vom Melder geoeffnete Einstellungen laufen weiter")
    pruefe(lebt(a_update.pid), "Softwareupdate ohne --melder laeuft weiter")
    pruefe(lebt(a_fremd.pid), "fremdes Programm laeuft weiter")
    pruefe(lebt(n_schwung.pid), "Schwung der neuen Sitzung laeuft weiter")
finally:
    for p in alle:
        for z in (lambda: os.killpg(p.pid, signal.SIGKILL), p.wait):
            try:
                z()
            except OSError:
                pass
    shutil.rmtree(T, ignore_errors=True)
print("alles gut" if not fehler else "%d Fehler" % fehler)
sys.exit(1 if fehler else 0)
