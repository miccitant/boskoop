# Sofakino (Couch Cinema)

Filme, Musik und Fotos im Vollbild, groß genug fürs Sofa, wie früher Front Row am Mac (Apple hat es 2011 gestrichen).
In der Lupe auch unter „Front Row“, „Kino“ und „Fernbedienung“. Befehl und Symbolname: `boskoop-kino`.

## Bedienung

| Fernbedienung | Tastatur | in Listen | im Film | bei Musik | in der Diashow |
|---|---|---|---|---|---|
| + / − | ↑ / ↓ | blättern (halten: schnell) | Lautstärke | Lautstärke | Lautstärke |
| ▶▶ / ◀◀ | → / ← | öffnen / zurück | springen (halten: immer weiter) | Lied wechseln (halten: spulen) | nächstes / voriges Foto |
| ▶❚❚ | Leertaste | öffnen | Pause | Pause | Pause |
| Mitte (Alu-Modell) | ↩ | öffnen | Ton und Untertitel | Pause | Pause |
| Menü | esc | zurück, am Ende schließen | zurück in die Liste | zurück, Musik läuft weiter | zurück |

Weiße Fernbedienung ohne eigene Mitte: ▶❚❚ im Film gedrückt halten öffnet Ton und Untertitel. Maus geht auch: Klick öffnet,
Rechtsklick geht zurück, Klick in den Balken springt.

## Woher die Inhalte kommen

- **Filme:** Ordner „Videos“ und „Downloads“, angesteckte Platten und Sticks, verbundene Server. Bild daneben (`Film.jpg`)
  gewinnt, sonst rechnet ffmpeg eines aus dem Film. Angefangene Filme merken sich die Stelle („Weiterschauen“).
- **Musik:** die Mediathek von Rhythmbox (Interpreten, Alben, Wiedergabelisten), sonst der Ordner „Musik“. Dazu Platten.
- **Fotos:** Ordner „Bilder“ mit allem darin, Kamerakarten. Läuft Musik, begleitet sie die Diashow.

Mit Fernseher am Mac öffnet es sich auf dem größten Bildschirm.

## Die Apple-Fernbedienung

- Empfänger haben MacBook Pro bis Mitte 2012 (ohne Retina), MacBook und MacBook Air bis Mitte 2009, iMac bis Mitte 2011,
  Mac mini bis Ende 2014. Der Kern bringt den Treiber mit (`hid-appleir`).
- `70-boskoop-fernbedienung.rules`: das angemeldete Konto darf dieses eine Gerät lesen. Nur solange das Sofakino vorne ist,
  nimmt es die Tasten für sich (`EVIOCGRAB`).
- Sonst wirken sie über die ganz normalen Tastenkürzel von Xfce (`nachruesten/schritte/99-sofakino.sh`): Menü öffnet das
  Sofakino, ▶▶ / ◀◀ wechseln das Lied, in Impress und im Schaukasten (Vollbild) blättern sie. + / − und ▶❚❚ gehen ohnehin.
- Der Kern meldet ▶▶ / ◀◀ als „Browser vor/zurück“. Umbelegen per udev-hwdb geht nicht: hid-input lässt für dieses Gerät keine
  neuen Codes zu (in einer virtuellen Maschine probiert).
- `boskoop-fernbedienung an|aus`, Schalter unter Systemeinstellungen > Tastatur (nur mit Empfänger). Aus hilft, wenn die
  Fernbedienung eines Apple TV auch den Mac steuert: der Treiber unterscheidet Fernbedienungen nicht.

## Vorher geprüft, was es schon gibt

Kodi (im App Store von boskoop) kann all das und mehr, ist für die Macs von 2008 aber zu schwer und braucht Einrichtung.
Celluloid, Rhythmbox und Schaukasten haben keine Oberfläche fürs Sofa. Übernommen statt neu gebaut: der Filmspieler (libmpv,
kommt mit Celluloid), die Mediathek von Rhythmbox, Xfce-Tastenkürzel, die Lautstärke-Anzeige (`boskoop-hud`).

## Aufbau

| Datei | Zweck |
|---|---|
| `boskoop-kino` | Starter |
| `kino/app.py` | Fenster, Seiten, Bedienung |
| `kino/leinwand.py` | alles Gezeichnete, nur eine Fläche, malt nur bei Bewegung |
| `kino/bibliothek.py` | Ordner, Rhythmbox, Weiterschauen, Vorschaubilder (ohne GTK) |
| `kino/mpv.py` | libmpv über ctypes; Grafikkarte dekodiert, wenn sie kann, sonst der Prozessor |
| `kino/fernbedienung.py` | Infrarot-Empfänger lesen |
| `kino/mpris.py` | Wiedergabetasten und Kontrollzentrum, andere Player anhalten, Bildschirmschoner aufhalten |
| `pruefen.py` | Test ohne Mac: `python3 programme/kino/pruefen.py` (rund 15 Sekunden) |

Gemerkte Stellen: `~/.local/share/boskoop/kino.json`. Vorschaubilder: `~/.cache/boskoop/kino` (höchstens 400).
