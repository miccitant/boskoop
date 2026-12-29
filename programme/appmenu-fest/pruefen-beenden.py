#!/usr/bin/env python3
"""Prueft "Beenden" im Programm-Menue oben (beenden-wie-am-mac.patch) mit Leiste, xfwm4 und bamfdaemon in Xvfb.

    python3 pruefen-beenden.py libappmenu-xfce.so [PROBE...]      NUR im Container, als root

Startet kleine Probe-Programme, klickt oben auf den Namen und dann auf "Beenden":
  aktion      GtkApplication mit eigenem app.quit                 -> beendet sich selbst
  stumm       zwei Fenster, eines minimiert, kein Menue oben      -> beide zu, Prozess weg (frueher grau)
  flatpak     Menue laeuft ueber einen fremden Prozess (Vermittler) -> Programm weg, Vermittler lebt noch
  taub        uebergeht SIGQUIT                                   -> trotzdem weg
  tablett     bleibt ohne Fenster im Hintergrund                  -> nach ein paar Sekunden weg
  ablage      minimiert sich beim Schliessen nur (KeePassXC)      -> nach ein paar Sekunden weg
  fragt       fragt vor dem Schliessen nach                       -> laeuft weiter, Dialog offen
"""
import os, shutil, signal, subprocess, sys, tempfile, time

PY = sys.executable
ICH = os.path.abspath(__file__)


def probe(art):
    import gi
    gi.require_version("Gtk", "3.0")
    gi.require_version("GdkX11", "3.0")
    from gi.repository import Gdk, GdkX11, Gio, GLib, Gtk  # noqa: F401
    signal.signal(signal.SIGQUIT, signal.SIG_IGN if art == "taub" else signal.SIG_DFL)
    GLib.set_prgname("probe-" + art)
    Gdk.set_program_class("probe-" + art)
    if art == "aktion":
        app = Gtk.Application(application_id="at.probe.aktion")

        def quit_(*_):
            open(os.environ["PROBE"] + "/quit", "w").close()
            app.quit()

        def an(a):
            q = Gio.SimpleAction.new("quit", None)
            q.connect("activate", quit_)
            a.add_action(q)
            m = Gio.Menu()
            u = Gio.Menu()
            u.append("Tu nichts", "app.nichts")
            m.append_submenu("Datei", u)
            a.set_menubar(m)
            w = Gtk.ApplicationWindow(application=a, title=art, default_width=300, default_height=200)
            w.show_all()
        app.connect("activate", an)
        app.run([])
        return

    def fenster(titel):
        w = Gtk.Window(title=titel, default_width=300, default_height=200)
        w.show_all()
        return w
    w = fenster(art)
    if art == "stumm":
        z = fenster("zweites")
        for f in (w, z):
            f.connect("destroy", lambda *_: None if any(x.get_visible() for x in Gtk.Window.list_toplevels()
                                                         if x.get_title()) else Gtk.main_quit())
        GLib.timeout_add(700, z.iconify)
    elif art == "tablett":
        w.connect("delete-event", lambda f, e: f.hide() or True)
    elif art == "ablage":
        signal.signal(signal.SIGTERM, signal.SIG_DFL)
        w.connect("delete-event", lambda f, e: f.iconify() or True)
    elif art == "fragt":
        def frage(f, e):
            d = Gtk.MessageDialog(transient_for=f, modal=True, text="Sichern?", buttons=Gtk.ButtonsType.CANCEL)
            d.set_title("sichern")
            d.show_all()
            return True
        w.connect("delete-event", frage)
    else:
        w.connect("destroy", Gtk.main_quit)
    if art == "flatpak":
        name = open(os.environ["PROBE"] + "/vermittler").read()
        xid = w.get_window().get_xid()
        for k, v in (("_GTK_UNIQUE_BUS_NAME", name), ("_GTK_MENUBAR_OBJECT_PATH", "/x"),
                     ("_GTK_APPLICATION_OBJECT_PATH", "/x")):
            subprocess.run(["xprop", "-id", str(xid), "-f", k, "8u", "-set", k, v], check=True)
    Gtk.main()


def vermittler():
    from gi.repository import Gio, GLib
    c = Gio.bus_get_sync(Gio.BusType.SESSION)
    open(os.environ["PROBE"] + "/vermittler", "w").write(c.get_unique_name())
    GLib.MainLoop().run()


def aus(*b):
    return subprocess.run(b, capture_output=True, text=True).stdout.strip()


def titel():
    ids = aus("xprop", "-root", "_NET_CLIENT_LIST").partition("#")[2].replace(",", " ").split()
    return [aus("xprop", "-id", i, "WM_NAME").partition("= ")[2].strip('"') for i in ids]


def lebt(p):
    return p.poll() is None


def haupt(so, *arten):
    ziel = "/usr/lib/x86_64-linux-gnu/xfce4/panel/plugins/libappmenu-xfce.so"
    shutil.copy(so, ziel)
    with open("/usr/share/xfce4/panel/plugins/appmenu.desktop", "w") as f:
        f.write("[Xfce Panel]\nType=X-XFCE-PanelPlugin\nName=AppMenu\nComment=Menue\nIcon=start-here\n"
                "X-XFCE-Module=appmenu-xfce\nX-XFCE-Internal=false\nX-XFCE-API=2.0\n")
    d = os.environ["PROBE"]
    arten = arten or ("aktion", "stumm", "flatpak", "taub", "tablett", "ablage", "fragt")
    for a in arten:
        with open(f"/usr/share/applications/probe-{a}.desktop", "w") as f:
            f.write(f"[Desktop Entry]\nType=Application\nName=Probe{a}\nExec={PY} {ICH} --probe {a}\n"
                    f"StartupWMClass=probe-{a}\n")
    los = lambda *b: subprocess.Popen(b, stdout=subprocess.DEVNULL, stderr=open(d + "/" + os.path.basename(b[0]), "w"))
    dienste = [los("xfwm4", "--compositor=off"), los("/usr/lib/x86_64-linux-gnu/bamf/bamfdaemon")]
    time.sleep(2)
    q = lambda *b: subprocess.run(["xfconf-query", "-c", "xfce4-panel", *b], check=True)
    q("-p", "/panels", "-n", "-a", "-t", "int", "-s", "1")
    q("-p", "/panels/panel-1/position", "-n", "-t", "string", "-s", "p=6;x=0;y=0")
    q("-p", "/panels/panel-1/length", "-n", "-t", "uint", "-s", "100")
    q("-p", "/panels/panel-1/size", "-n", "-t", "uint", "-s", "30")
    q("-p", "/panels/panel-1/plugin-ids", "-n", "-a", "-t", "int", "-s", "1")
    q("-p", "/plugins/plugin-1", "-n", "-t", "string", "-s", "appmenu")
    dienste += [los("xfce4-panel"), los(PY, ICH, "--vermittler")]
    vermittler_p = dienste[-1]
    time.sleep(3)
    fehler = 0
    for a in arten:
        os.environ["BAMF_DESKTOP_FILE_HINT"] = f"/usr/share/applications/probe-{a}.desktop"
        p = los(PY, ICH, "--probe", a)
        time.sleep(3)
        subprocess.run(["xdotool", "mousemove", "30", "15", "click", "1"])
        time.sleep(1)
        subprocess.run(["import", "-window", "root", f"{d}/{a}.png"])
        # "Beenden" ist der letzte Eintrag
        subprocess.run(["xdotool", "key", "Up"])
        time.sleep(.2)
        subprocess.run(["xdotool", "key", "Return"])
        t0 = time.time()
        while lebt(p) and time.time() - t0 < 9:
            time.sleep(.1)
        dauer = time.time() - t0
        if a == "fragt":
            gut = lebt(p) and "sichern" in titel()
        else:
            gut = not lebt(p)
        if a == "aktion":
            gut = gut and os.path.exists(d + "/quit")
        if a == "flatpak":
            gut = gut and lebt(vermittler_p)
        if a in ("tablett", "ablage"):
            gut = gut and p.returncode == -signal.SIGTERM
        elif a != "fragt":
            gut = gut and p.returncode == 0
        print(f"  {'ok    ' if gut else 'FEHLER'}  {a}: " + (f"beendet nach {dauer:.1f} s (Ergebnis {p.returncode})"
              if not lebt(p) else f"laeuft noch, Fenster: {titel()}"), flush=True)
        fehler += not gut
        subprocess.run(["xdotool", "key", "Escape"])
        if lebt(p):
            p.kill()
        time.sleep(1)
    for p in dienste:
        p.terminate()
    for a in arten:
        os.remove(f"/usr/share/applications/probe-{a}.desktop")
    print("Alles in Ordnung." if not fehler else f"{fehler} Fehler.")
    return 1 if fehler else 0


if __name__ == "__main__":
    if sys.argv[1] == "--probe":
        probe(sys.argv[2])
    elif sys.argv[1] == "--vermittler":
        vermittler()
    elif "PROBE" not in os.environ:
        d = tempfile.mkdtemp()
        os.environ.update(PROBE=d, HOME=d, XDG_CONFIG_HOME=d + "/c", GTK_MODULES="", NO_AT_BRIDGE="1", LANG="C.UTF-8",
                          XDG_CURRENT_DESKTOP="XFCE", GDK_BACKEND="x11")
        print("Bilder und Protokolle:", d)
        sys.exit(subprocess.call(["xvfb-run", "-a", "-s", "-screen 0 1000x700x24", "dbus-run-session", "--",
                                  PY, ICH, os.path.abspath(sys.argv[1]), *sys.argv[2:]]))
    else:
        sys.exit(haupt(*sys.argv[1:]))
