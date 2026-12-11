# Mac-Gewohnheiten / Mac habits

Was Mac-Umsteiger sofort vermissen, sparsam nachgebaut (nichts davon braucht Speicher im Hintergrund, außer den aktiven Ecken mit rund 3 MB).

| Am Mac | in boskoop | Programm |
|---|---|---|
| **⌘ Leertaste** Spotlight | Suchfeld für Programme, Dateien im eigenen Ordner (plocate + Schreibtisch/Dokumente/Downloads live) und Rechnungen (`12*7`, `3,5+2`, `15%`). ⏎ öffnet, ⌘⏎ zeigt im Finder, esc schließt | `spotlight/boskoop-spotlight` |
| **Leertaste** im Finder (Übersicht) | Bilder, PDFs, Texte, Filme, Musik, sonst Symbol mit Größe und Datum. ← → blättert, Leertaste/esc schließt, ⏎ öffnet | `uebersicht/boskoop-uebersicht` + `../thunar-blass/uebersicht.patch` |
| **⇧⌘3 / ⇧⌘4** | ganzer Bildschirm / Bereich, als „Bildschirmfoto 2026-12-09 um 20.15.30.png“ auf dem Schreibtisch | `bildschirmfoto/boskoop-bildschirmfoto`, Tasten über Toshy (`toshy-bildschirmfoto.py`) |
| **⇧⌘5** | Leiste unten wie am Mac: Foto von Bildschirm, Fenster oder Bereich, **Video** vom ganzen Bildschirm oder einem Bereich (ffmpeg, 25 Bilder/s, sparsam), Optionen (Ort, Mikrofon, Zeiger). Stopp-Knopf in der Menüleiste oder nochmal ⇧⌘5; das Video landet als „Bildschirmaufnahme … .mp4“ auf dem Schreibtisch | `bildschirmfoto/boskoop-aufnahme` |
| **Markierungen** | Nach jedem Bildschirmfoto erscheint unten rechts ein Vorschaubild (ca. 5 s): klicken öffnet das Markieren (Stift, Textmarker, Rechteck, Oval, Pfeil, Text, Zuschneiden, Farben, ⌘Z), wegziehen legt die Datei woandershin. Abschaltbar: ⇧⌘5 → Optionen → „Schwebende Miniatur anzeigen“. Auch per Rechtsklick → Öffnen mit → Markieren | `bildschirmfoto/boskoop-markieren` |
| **Mission Control**: drei Finger nach oben, F3, ⌃↑ | alle Fenster gleiten in eine Übersicht und folgen beim Wischen den Fingern (Touchégg meldet den Fortschritt über D-Bus), drei Finger nach unten schließt wieder; Fensterinhalte bleiben live (XDamage). Hintergrund dunkel, oben die Schreibtische mit ihren Fenstern (der aktuelle live, die anderen wie zuletzt gesehen, sonst mit Programmsymbol). Wie am Mac: man startet mit einem Schreibtisch, „+“ rechts oben legt einen an, „×“ beim Drüberfahren (mit ⌥ an allen) entfernt ihn, ein Fenster auf einen Schreibtisch oder aufs „+“ ziehen verschiebt es. Schreibtische mit der Maus umsortieren, ⌥-Klick wechselt und bleibt in der Übersicht, Leertaste zeigt das Fenster unter der Maus groß, ⌃← ⌃→ / ⌃1–9 wechseln den Schreibtisch (auch außerhalb), ⌃↑ ⌃↓ schließt. Knöpfe und Rundungen sind selbst gezeichnet, keine Apple-Grafiken. Klick holt ein Fenster nach vorne, ← → ⏎ geht auch. Eigenes kleines C-Programm (XComposite + XRender), läuft nur, solange es offen ist. Ohne Fenstereffekte (Sparmodus) xfdashboard | `mission-control/boskoop-mission.c`, `boskoop-mission-control`, `touchegg.conf` |
| **Aktive Ecken** | Voreinstellung: unten links Mission Control, unten rechts Schreibtisch; ändern mit „Aktive Ecken“. Wie am Mac wirkt „Schreibtisch“ auch beim Ziehen (z. B. ein Bildschirmfoto vom Schreibtisch in ein Fenster) | `mission-control/boskoop-ecken(.c)`, `boskoop-ecken-einstellen` |
| **AirDrop** | LocalSend (Flatpak), Finder-Rechtsklick „Mit LocalSend senden“, Firewall-Port 53317 | `localsend-aktion.py` |
| **Time Machine** | Timeshift heißt im Menü „Time Machine“ | in `einrichten.sh` / `iso/im-chroot.sh` |
| **Finder-Tasten** Enter (umbenennen), ⌘⌫, ⌘↓, ⌘↑ | macht Toshy (Finder Mods, Enter-to-rename) | – |

Einrichten auf einem laufenden System (alle Konten, auch angemeldete): `sudo sh einrichten.sh`, rückgängig: `sudo sh zurueck.sh`. Ohne LocalSend: `OHNE_LOCALSEND=1 sudo sh einrichten.sh`. Im ISO ist alles schon drin; die Willkommenstour schaltet die Teile einzeln an und aus.

Die Leertaste im Finder braucht den boskoop-Thunar (Version `+blass4`, dazu Umbenennen direkt im Fenster und Infofenster, das der Auswahl folgt); die boskoop-Wache baut ihn nach jedem Thunar-Update neu (auch ältere `+blass1/2/3` werden nachgerüstet). Abschalten pro Konto: Datei `~/.config/Thunar/keine-uebersicht` anlegen.

**English:** Spotlight on ⌘Space, Quick Look on Space in the Finder, Mac screenshot keys saved to the Desktop, Mission Control (three fingers up, F3, ⌃↑), hot corners, LocalSend as AirDrop replacement and Timeshift shown as “Time Machine”. Set up with `sudo sh einrichten.sh`, undo with `sudo sh zurueck.sh`.
