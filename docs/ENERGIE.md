# Energie und Lüfter · Energy and fans

**Deutsch** · [English](#english)

boskoop passt Leistung, Wärme und Arbeitsspeicher an den Mac an, auf dem es läuft. Nichts davon muss man
einstellen. Diese Seite erklärt, was passiert und was man ändern kann.

## Die drei Energiemodi

Tacho-Symbol oben rechts oder Systemeinstellungen → Batterie.

| Modus | Für | Prozessor | Lüfter (MacBooks) |
|---|---|---|---|
| **Leise** | Surfen, Schreiben, Filme, möglichst still | kein Turbo, Dauerleistung 40 %, Grafik-Takt 60 % | ab 68 °C, voll ab 88 °C |
| **Ausgewogen** (Standard) | Alltag: schnell, ohne lauten Lüfter | Turbo für kurze Spitzen (bis 10 s), Dauerleistung 60 % | ab 62 °C, voll ab 86 °C |
| **Power** | Spiele, Video-Export, große Aufgaben | volle Nennleistung des Prozessors, Turbo frei | ab 55 °C, voll ab 80 °C |

Die Idee hinter **Ausgewogen**: Ein Programm starten oder eine Seite laden dauert Sekunden, dafür gibt es volle
Kraft. Laut wird ein Mac erst, wenn er minutenlang viel Leistung zieht (Videokonferenz, viele Tabs, Spiel). Nur
diese Dauerlast wird gedeckelt, auf einen Wert, den der Kühler bei mittlerer Drehzahl schafft.

Gemessen am MacBook Pro 13" Ende 2013 (MacBookPro11,1, i5 mit 28 Watt, ein Lüfter mit 1300 bis 6200 U/min),
150 Sekunden volle Last auf allen Kernen:

| Modus | Dauerleistung | Tempo | Lüfter | Temperatur |
|---|---|---|---|---|
| Leise | 8 W | 47 % | 1300 U/min (Minimum) | 67 °C |
| Ausgewogen | 13 W | 78 % | 2600 U/min | 77 °C |
| Power | offen, der Prozessor nimmt 19 W | 100 % | 5670 U/min | 79 °C |

Ausgewogen läuft dort also mit knapp vier Fünfteln des Tempos bei weniger als halber Drehzahl. Kurze Aufgaben
(bis 10 Sekunden) laufen mit voller Kraft. Zum Vergleich: 15 W bringen 86 %, 17 W bringen 93 % Tempo bei
3680 U/min.

- **Im Akkubetrieb** kann ein eigener Modus gelten (Systemeinstellungen → Batterie → „Im Akkubetrieb“), zum
  Beispiel Leise unterwegs und Ausgewogen am Netzteil. Beim Ein- und Ausstecken schaltet boskoop selbst um.
- **Display im Akkubetrieb leicht abdunkeln** (wie die gleichnamige Option in macOS): Beim Abziehen des Netzteils
  wird das Display um ein Viertel dunkler, beim Anstecken wieder so hell wie vorher. Das Display ist im Leerlauf
  der größte Verbraucher. Wer unterwegs selbst nachstellt, behält seine Helligkeit, und dunkler als 15 % stellt
  boskoop nie. Aus- und einschalten: Systemeinstellungen → Batterie.
- **Deckel zu = Ruhezustand**, wie am Mac, auch am Netzteil. Ohne diese Einstellung sperrt Xfce beim Zuklappen nur
  den Bildschirm, und der Mac läuft zugeklappt weiter (gemessen am MacBook Pro 13" 2013: 81 °C im Power-Modus).
  Wer den Mac zugeklappt an einem externen Bildschirm nutzt, schaltet das ab: Systemeinstellungen → Batterie →
  „Beim Zuklappen am Netzteil in den Ruhezustand“.
- **Sperrbild nach dem Aufklappen sichtbar:** boskoop schaltet im Fenstermanager das direkte Anzeigen von
  Vollbild-Fenstern ab (`unredirect_overlays`). Mit der Xfce-Vorgabe kann das Sperrbild nach Deckel auf unsichtbar
  bleiben: Man sieht den Schreibtisch, aber nichts reagiert (alter Xfce-Fehler, Launchpad 1881387). Falls es doch
  einmal passiert: Esc drücken, Passwort blind tippen, Enter.
- **Spiele:** Startet ein Spiel über GameMode (z. B. Minecraft im Prism Launcher), gilt solange Power. Danach
  kommt der gewählte Modus zurück.

## Was auf welchem Mac geregelt wird

boskoop fragt nicht das Modell ab, sondern was der Prozessor kann. So passt es auch auf Macs, die noch niemand
getestet hat.

| Baujahre | Prozessor | Macs (Kennung) | Leise | Ausgewogen | Power |
|---|---|---|---|---|---|
| Ende 2006 – 2010 | Core 2 Duo, Xeon 5000 | MacBook2,1–7,1 · MacBookPro2,1–5,5 und 7,1 · MacBookAir1,1–3,2 · iMac5,1–10,1 · Macmini2,1–4,1 · MacPro1,1–3,1 | höchster Takt 70 % | voller Takt, Lüfter mittel | voller Takt, Lüfter früh |
| 2009 – 2010 | erste Core i, Xeon | MacBookPro6,1 und 6,2 · iMac11,1–11,3 · MacPro4,1 und 5,1 | Takt 70 %, kein Turbo | voller Grundtakt, kein Turbo | mit Turbo |
| 2011 – 2015 | Core i 2. bis 5. Generation | MacBookPro8,1–12,1 · MacBookAir4,1–7,2 · MacBook8,1 · iMac12,1–16,2 · Macmini5,1–7,1 · MacPro6,1 | Dauerleistung 40 % in Watt, kein Turbo, Grafik 60 % | Turbo kurz, Dauerleistung 60 % | Nennleistung auf Dauer (Werte ab Werk, wenn sie darunter liegen) |
| 2016 – 2017 | Core i 6. und 7. Generation | MacBookPro13,1–14,3 · MacBook9,1 und 10,1 · iMac17,1–18,3 | wie oben, dazu Energie-Vorliebe „sparsam“ | wie oben, Vorliebe „ausgewogen“ | Vorliebe „Leistung“ |

Technik dahinter: ab 2011 die Leistungsgrenze des Prozessors (RAPL: Dauer, Spitze, Zeitfenster) und der Turbo-Schalter;
ab 2016 zusätzlich die Energie-Vorliebe (HWP/EPP, über `power-profiles-daemon`, falls vorhanden); davor der höchste
Takt über `cpufreq`. Die Intel-Grafik wird im Leise-Modus im Takt begrenzt.

**Lüfter:** Auf MacBooks regelt `mbpfan` nach der Prozessor-Temperatur, mit der Kurve des gewählten Modus. Hat der
Prozessor eine niedrigere Höchsttemperatur als 100 °C, rutscht die Kurve um den Unterschied nach unten. iMac,
Mac mini und Mac Pro regeln ihre Lüfter selbst (Apple-SMC, wie unter macOS), weil dort die Lüfter auch Grafik,
Festplatte und Netzteil kühlen. Die Energiemodi wirken dort über die Leistung des Prozessors.

## Arbeitsspeicher

- **Komprimierter Arbeitsspeicher (zram):** Größe nach eingebautem Speicher: bis 3 GB 150 %, bis 6 GB 100 %,
  bis 12 GB 60 %, darüber 30 %. Gemessen am MacBook Pro 13" 2013 mit 4 GB: 1,6 GB ausgelagerte Daten belegen
  komprimiert nur 350 MB.
- **Passende Kernel-Einstellungen:** früh in den schnellen zram auslagern, seitenweise zurückholen
  (`boskoop-speicher`).
- **Ruckelschutz:** Was in der letzten Sekunde benutzt wurde, lagert der Kernel nicht aus (`min_ttl_ms` 1000).
  So bleibt der Schreibtisch bedienbar, auch wenn der Speicher knapp wird.
- **Schutz vor Einfrieren:** Ist der Speicher wirklich voll, beendet `earlyoom` das größte Programm, zuerst
  Browser-Tabs. Schreibtisch, Leiste, Dock und Ton bleiben. Eine Mitteilung sagt, was beendet wurde.
- **Firefox:** Bei weniger als 6 GB weniger Prozesse; Tabs im Hintergrund werden bei Speichermangel entladen.
- **Chrome, Chromium, Brave:** Der Arbeitsspeicher-Sparmodus ist an (bei weniger als 6 GB auf „Maximal“), und nach
  dem Schließen läuft der Browser nicht im Hintergrund weiter. Das sind Vorgaben, in den Einstellungen des Browsers
  unter „Leistung“ und „System“ änderbar.
- **Weniger Hintergrunddienste:** boskoop schaltet einmal ab, was auf einem Mac nichts tut: `ModemManager`
  (startet von selbst, wenn ein Mobilfunk-Stick angesteckt wird), `irqbalance` (für Server), `kerneloops`
  (Fehlerberichte an Dritte), `rsyslog` (zweites Protokoll neben dem Journal) und das Warten aufs Netzwerk beim
  Start. Zurück: Systemeinstellungen → Allgemein → Tempo.
  Die Leisten-Helfer `hp-systray` und `mintreport-tray` starten nicht mehr mit (zurück unter Anmeldeobjekte).
- **Keine Dauerabfragen:** Die Uhr oben rechts und Toshys Sitzungswächter (Mac-Kürzel beim Benutzerwechsel)
  fragten alle 2 Sekunden mit eigenen kleinen Programmen nach, zusammen fast 10 % eines Prozessorkerns, den
  ganzen Tag. Die Uhr ist jetzt ein winziges Programm ohne GTK, der Wächter wartet auf die Meldung des Systems.
- **Sofort offen:** Kontrollzentrum und Mitteilungen stehen ab 3 GB Arbeitsspeicher im Hintergrund bereit
  (zusammen rund 25 MB). Am MacBook Pro 13" 2013 öffnen sie in 0,2 statt 1,0 Sekunden.
  Abschalten: Datei `~/.config/boskoop/zentrale-nicht-bereithalten` anlegen.

## Videos

Kann die Grafik das Videoformat nicht selbst abspielen, rechnet der Prozessor: heiß und laut. Macs vor 2016 können
H.264, aber nicht VP9 oder AV1, die YouTube sonst liefert. Auf MacBooks ohne VP9 verlangt Firefox deshalb H.264
(bis 1080p). Schreibtisch-Macs ab 2011 behalten VP9, damit 4K möglich bleibt. Umstellen: `about:config` →
`media.mediasource.vp9.enabled`.

Chrome, Chromium und Brave rechnen unter Linux jedes Video im Prozessor. H.264 kostet dabei am wenigsten. Auf
MacBooks und auf Macs vor 2011 richtet boskoop dort deshalb die Erweiterung „enhanced-h264ify“ ein, die auf
YouTube H.264 verlangt. Sie darf nur auf YouTube arbeiten. Ausschalten: im Browser unter Erweiterungen.

## Selbst einstellen (für Profis)

`/etc/leise.conf` (mit `sudo` bearbeiten, danach den Modus neu wählen):

```
PL1=8                  # Leise: Dauerleistung fest in Watt
AUSGEWOGEN_PL1=17      # Ausgewogen: Dauerleistung fest in Watt
AUSGEWOGEN_FENSTER=10  # so lange darf eine Spitze dauern (Sekunden)
POWER_PL1=0            # Power: 0 = Grenze wie ab Werk (oft offen), sonst fest in Watt
AUSGEWOGEN_LUEFTER="62 70 86"   # Lüfter ab / steigt ab / voll ab (°C)
STANDARD=ausgewogen    # Modus, solange niemand einen gewählt hat
SPIEL_MODUS=power      # Modus während eines Spiels (leer = keiner)
AKKU_DUNKLER=25        # im Akkubetrieb das Display um so viele Prozent abdunkeln (0 = aus)
```

Im Terminal: `leise status` zeigt den Stand, `sudo leise leise|ausgewogen|power` schaltet um.

**Power und die Grenze ab Werk:** Viele Macs lassen die Leistungsgrenze ab Werk offen (gemessen am MacBook Pro 13"
2013: 100 W bei einem 28-W-Prozessor), weil macOS selbst regelt. Unter Linux liefe Dauerlast von Prozessor und
Grafik dann bis an die Temperaturgrenze. Power setzt deshalb auf Dauer die Nennleistung des Prozessors und kurz ein
Viertel mehr. Liegt der Wert ab Werk darunter, bleibt er. `POWER_PL1=0` lässt alles wie ab Werk.

## boskoop-klima: Lüfter und Leistung in einem Regler

Bisher regeln zwei Programme nebeneinander: `leise` begrenzt die Leistung, `mbpfan` den Lüfter. Keines weiß vom
anderen. `mbpfan` dreht bei steigender Temperatur schnell hoch und erst spät wieder herunter, und wie laut ein
Modus wird, hängt vom Wetter ab.

`boskoop-klima` macht beides in einem Regler:

- Jeder Modus hat eine **Obergrenze für den Lüfter** (Leise 15 %, Ausgewogen 40 %, Power 100 % des Drehzahlbereichs).
- Bis dorthin folgt der Lüfter ruhig der geglätteten Temperatur. Kurze Spitzen (Programmstart) bewegen ihn nicht.
- Reicht die Obergrenze nicht (heißes Zimmer, Grafiklast), nimmt der Regler die Dauerleistung in kleinen Schritten
  zurück, statt lauter zu werden, und gibt sie wieder frei, wenn es kühler ist.
- Kurz vor der Grenze des Prozessors gilt keine Obergrenze: voller Lüfter.

Sicherheit: Der Lüfter bleibt in Apples Automatik. boskoop-klima hebt nur die Mindestdrehzahl an, der Mac kann
jederzeit von sich aus schneller drehen. Hängt der Dienst, regelt der Mac weiter. Endet er mit einem Fehler,
übernimmt wieder `mbpfan`.

Von selbst an ist der Regler nur auf Modellen, auf denen er gemessen wurde. Bisher ist das das **MacBook Pro 13"
Ende 2013 / Mitte 2014** (MacBookPro11,1). Gemessen am 12.12.2026, je 150 s Volllast, davor zwei Lastspitzen von 8 s:

| | boskoop-klima | mbpfan |
|---|---|---|
| Power, Volllast | 19,5 W, 4620 U/min, 84 °C | 19,3 W, 6180 U/min, 79 °C |
| Power, kurze Lastspitzen | höchstens 2060 U/min | höchstens 6180 U/min |
| Ausgewogen, Volllast (13 W) | 2580 U/min, 77 °C | 2600 bis 2900 U/min, 75 bis 77 °C |
| Leise, Volllast (8 W) | 1300 U/min, 69 °C | 1300 bis 1350 U/min, 67 bis 70 °C |

Der Gewinn liegt in Power und bei kurzen Lastspitzen: gleiche Leistung, deutlich weniger Drehzahl, dafür etwa
5 °C wärmer. Leise und Ausgewogen sind unter Dauerlast gleich laut wie bisher.

Auf allen anderen Macs mit Apple-Lüfter schaltest du ihn mit einem Klick ein und wieder aus:
**Systemeinstellungen → Batterie → Strom sparen & Lüfter → Neue Lüftersteuerung (Klima)**.

Zum Vergleichen: Dort unter „Für Tester“ auf **Energiemodi vergleichen → Messen …** klicken, einmal mit und einmal
ohne Klima (je etwa 13 Minuten: kurze Lastspitzen und volle Last in allen drei Modi). Mit **An boskoop schicken**
landen beide Ergebnisse bei uns, und wir können den Regler für dein Modell freigeben.

Erste Messung auf einem MacBook Pro 13" 2013 (11.12.2026): Der Regler lief sauber, Leise und Ausgewogen wie mit
`mbpfan` (1300 und 2470 U/min), Power aber mit vollem Lüfter. Seither hat boskoop-klima eigene Kurven
(`LEISE_KLIMA="75 88"`, `AUSGEWOGEN_KLIMA="70 86"`, `POWER_KLIMA="64 90"`, jeweils „steigt ab“ und „voll bei“ in
Grad): Power darf rund 85 statt 78 Grad warm werden und braucht dafür deutlich weniger Drehzahl.

**Am Netzteil lädt der Akku.** Unter Volllast im Modus Power braucht ein MacBook manchmal mehr, als das Netzteil
liefert (gemessen am MacBook Pro 13" 2013: 28 W für den Prozessor, der Akku verlor dabei 1 bis 8 W). Dann bleibt
die LED am Stecker orange („will laden“), am Bildschirm steht aber „entlädt“. boskoop-klima merkt das am
Akkustrom und nimmt die Dauerleistung in kleinen Schritten zurück, bis der Akku wieder lädt (nicht unter 40 %
des Modus), und gibt sie frei, sobald genug übrig ist. Am Ladelimit und ohne Netzteil greift das
nicht. Wer lieber die volle Leistung will: `AKKU_LADEN=0` in `/etc/leise.conf`. `leise status` zeigt, wenn das
Netzteil gerade nicht reicht.

Tests ohne Mac: `sh programme/klima/pruefen.sh` (Regler an einem nachgebildeten MacBook Pro 2013, Dienst mit
falschem `/sys`).

## Stromsparen im Leerlauf: boskoop-sparsam

Die Energiemodi regeln, was der Mac unter Last darf. Wie lange der Akku hält, entscheidet aber meist der Leerlauf:
Lesen, Schreiben, ein Video. Dort verbraucht ein MacBook unter Linux oft etwas mehr als unter macOS, weil Linux
einige Stromspar-Funktionen der Hardware vorsichtshalber nicht nutzt. `boskoop-sparsam` schaltet fünf davon ein,
jede einzeln und jede zurücknehmbar. Langsamer wird dadurch nichts.

| Schalter | Was er tut |
|---|---|
| `platte` | Die Verbindung zur SSD darf schlafen, wenn nichts gelesen oder geschrieben wird (`med_power_with_dipm`; die riskante Stufe `min_power` nutzt boskoop nie). |
| `waechter` | Schaltet den NMI-Wächter des Kernels ab, der den Prozessor sonst regelmäßig weckt. Er hilft nur beim Suchen nach Kernel-Fehlern. |
| `kartenleser` | Der eingebaute SD-Kartenleser schläft, solange keine Karte steckt. |
| `ungenutzt` | Geräte ohne Treiber dürfen abschalten (zum Beispiel die FaceTime-HD-Kamera, für die Linux keinen Treiber mitbringt). |
| `funk` | Stromsparen auf den Verbindungen zu WLAN-Karte und SSD (ASPM `powersave`), wo der Mac es zulässt. |

**Von selbst ist nur an, was an genau diesem Modell gemessen etwas bringt.** Wie viel ein Schalter spart, hängt vom
Mac ab, und manche bringen auf manchen Macs nichts. Bisher gemessen:

| Mac | von selbst an | gemessen |
|---|---|---|
| MacBook Pro 13" Ende 2013 / Mitte 2014 (`MacBookPro11,1`) | `funk` | im Leerlauf 0,8 W weniger am Akku (von 13,2 W bei voller Helligkeit), davon 0,5 W am Prozessor; in fünf von fünf Runden. `platte` geht dort nicht, die anderen Schalter waren nicht messbar. |

Alle Schalter, die es auf deinem Mac gibt, findest du unter **Systemeinstellungen → Batterie → Strom sparen & Lüfter**. Dort steht bei
den gemessenen „Auf deinem Mac-Modell gemessen“. Ausschalten bleibt auch nach dem Neustart so.

Auf allen anderen Macs misst boskoop zuerst: Am selben Ort auf **Auf diesem Mac messen …** klicken. Das geht nur
am Akku (Netzteil abziehen, das Fenster wartet darauf) und dauert rund 10 Minuten. Den Mac in der Zeit nicht anfassen. Zwischen
zwei Stufen misst boskoop jedes Mal den Verbrauch ohne Schalter und vergleicht jede Stufe mit den beiden
Vergleichsstufen direkt davor und danach. So fällt heraus, dass der Verbrauch von selbst langsam wandert, und man
sieht, wie stark die Zahlen ohnehin schwanken: Kleinere Unterschiede als das sind Zufall. Der Bildschirm bleibt
währenddessen an (boskoop hält ihn für die Messung wach), danach ist alles wie vorher.

Am Ende klickst du auf **An boskoop schicken**: Schalter, die auf einem Modell messbar etwas bringen, schalten wir
dort für alle ein. Am besten misst es sich, wenn sonst nichts offen ist.

Sollte mit einem Schalter etwas haken (zum Beispiel das WLAN mit „WLAN- und SSD-Verbindung sparsam“), schaltest du
ihn am selben Ort einfach wieder aus. Die Messung selbst merkt sich nichts: Danach ist alles wie vorher.

Tests ohne Mac: `sh programme/sparsam/pruefen.sh`.

## Hilf mit: Bericht von deinem Mac

Im **Apfelmenü → Hilfe & Feedback → Diesen Mac in die Modell-Liste eintragen** (oder unter
„Für Tester“ in den Systemeinstellungen → **Diesen Mac melden**) öffnet sich das
[Modell-Formular](https://github.com/miccitant/boskoop/issues/new?template=4-modell.yml) im Browser. Modell und
Energie-Bericht (Prozessor, Grenzen, Lüfter, Speicher, ohne persönliche Daten) sind schon eingetragen. Besonders hilfreich:
Wie laut ist der Lüfter in „Ausgewogen“ nach 10 Minuten Video oder Videokonferenz?

Wer eine Viertelstunde Zeit hat: **Systemeinstellungen → Batterie → Strom sparen & Lüfter → Energiemodi vergleichen** misst die drei Modi bei kurzen Lastspitzen
und unter voller Last (Leistung, Takt, Temperatur, Lüfter; der Lüfter wird dabei laut). Mit diesen Zahlen stimmen
wir die Vorgaben für dein Modell ab.

Gemessene Werte stehen je Modell in
[`leise-modelle.conf`](../programme/leise/leise-modelle.conf). Fehlt dein Mac dort, rechnet boskoop aus der
Nennleistung des Prozessors (Leise 40 %, Ausgewogen 60 %). Das trifft nicht jeden Mac gleich gut: Beim MacBook
Pro 13" 2013 stehen 28 W auf dem Prozessor, unter Volllast nimmt er aber nur 19 W.

## Für Profis: dasselbe im Terminal

Brauchst du nicht, alles oben geht mit der Maus. Wer trotzdem tippen mag:

    leise status                       # Stand der Energiemodi (mit Zeile „Klima“)
    sudo leise klima an|aus            # neue Lüftersteuerung
    boskoop-klima --zeigen             # alles, was der Regler sieht
    boskoop-sparsam status             # Stromspar-Schalter
    sudo boskoop-sparsam an|aus [SCHALTER]
    sudo boskoop-sparsam messen [SCHALTER]   # mit Schalter: fünf Runden nur dieser (rund 8 Minuten)
    sudo leise-messen [klima] [SEKUNDEN] [MODUS[:WATT] ...]
    leise bericht                      # Energie-Bericht zum Einfügen

Ergebnisse: `/var/log/boskoop-sparsam.txt`, `/var/log/leise-messen.txt`. Eigene Obergrenzen für Klima in
`/etc/leise.conf`: `LEISE_DECKEL=15`, `AUSGEWOGEN_DECKEL=40`, `POWER_DECKEL=100`.

## Bekannte Grenzen

- **MacBook Pro 15"/17" mit zwei Grafikkarten (2010 – 2015):** Die zweite Grafik (NVIDIA/AMD) bleibt an und heizt
  mit. Sie abzuschalten ist geplant und braucht Tester.
- **Macs bis 2010 mit NVIDIA-Grafik:** Der freie Treiber kann den Grafik-Takt nicht senken und keine Videos beschleunigen.
- **Macs von Anfang 2006 (Core Duo, Core Solo):** 32-Bit-Prozessor, boskoop startet dort nicht.
- **Macs mit T2-Chip (ab 2018):** nicht unterstützt.

Tests: `sh programme/leise/pruefen.sh` prüft die Modi ohne Mac für fünf Prozessor-Generationen.

---

## English

boskoop adapts performance, heat and memory to the Mac it runs on. Nothing needs to be configured. This page
explains what happens and what you can change.

### The three energy modes

Speedometer icon at the top right, or System Settings → Battery.

| Mode | For | Processor | Fan (MacBooks) |
|---|---|---|---|
| **Quiet** | browsing, writing, movies, as silent as possible | no turbo, 40 % sustained power, graphics clock 60 % | from 68 °C, full at 88 °C |
| **Balanced** (default) | everyday use: fast without a loud fan | turbo for short bursts (up to 10 s), 60 % sustained power | from 62 °C, full at 86 °C |
| **Power** | games, video export, big tasks | the processor's full rated power, turbo free | from 55 °C, full at 80 °C |

The idea behind **Balanced**: launching an app or loading a page takes seconds, and gets full power. A Mac only
becomes loud when it draws a lot of power for minutes (video call, many tabs, a game). Only that sustained load is
capped, at a level the cooler handles at medium fan speed.

Measured on a MacBook Pro 13" late 2013 (MacBookPro11,1, 28 W i5, one fan, 1300 to 6200 rpm), 150 seconds of
full load on all cores:

| Mode | Sustained power | Speed | Fan | Temperature |
|---|---|---|---|---|
| Quiet | 8 W | 47 % | 1300 rpm (minimum) | 67 °C |
| Balanced | 13 W | 78 % | 2600 rpm | 77 °C |
| Power | open, the processor draws 19 W | 100 % | 5670 rpm | 79 °C |

So Balanced runs at almost four fifths of the speed with less than half the fan speed. Short tasks (up to
10 seconds) run at full power. For comparison: 15 W gives 86 %, 17 W gives 93 % speed at 3680 rpm.

- **On battery** a separate mode can apply (System Settings → Battery → "On battery"). boskoop switches by itself
  when you plug or unplug the charger.
- **Slightly dim the display on battery** (like the macOS option of the same name): unplugging the charger makes the
  display a quarter dimmer, plugging it in restores the previous brightness. The display is the biggest consumer at
  idle. If you adjust the brightness yourself on battery, it stays as you set it, and boskoop never goes below 15 %.
  Turn it off or on in System Settings → Battery. The amount is
  `AKKU_DUNKLER=25` (percent, 0 = off) in `/etc/leise.conf`.
- **Closing the lid = sleep**, like on a Mac, also on the charger. Without this setting Xfce only locks the screen
  and the Mac keeps running with the lid closed (measured on the MacBook Pro 13" 2013: 81 °C in Power mode). If you
  use the Mac closed with an external display, turn it off in System Settings → Battery → "Sleep when the lid is
  closed on the charger".
- **Lock screen visible after opening the lid:** boskoop turns off direct display of fullscreen windows in the
  window manager (`unredirect_overlays`). With the Xfce default the lock screen can stay invisible after opening
  the lid: you see the desktop but nothing responds (old Xfce bug, Launchpad 1881387). If it ever happens anyway:
  press Esc, type your password blind, press Enter.
- **Games:** while a game runs through GameMode (for example Minecraft in Prism Launcher), Power applies.
  Afterwards the chosen mode returns.

### What is controlled on which Mac

boskoop does not look up the model but what the processor can do, so it also fits Macs nobody has tested yet.

| Years | Processor | Macs (identifier) | Quiet | Balanced | Power |
|---|---|---|---|---|---|
| late 2006 – 2010 | Core 2 Duo, Xeon 5000 | MacBook2,1–7,1 · MacBookPro2,1–5,5 and 7,1 · MacBookAir1,1–3,2 · iMac5,1–10,1 · Macmini2,1–4,1 · MacPro1,1–3,1 | highest clock 70 % | full clock, medium fan curve | full clock, early fan |
| 2009 – 2010 | first Core i, Xeon | MacBookPro6,1 and 6,2 · iMac11,1–11,3 · MacPro4,1 and 5,1 | clock 70 %, no turbo | full base clock, no turbo | with turbo |
| 2011 – 2015 | Core i 2nd to 5th generation | MacBookPro8,1–12,1 · MacBookAir4,1–7,2 · MacBook8,1 · iMac12,1–16,2 · Macmini5,1–7,1 · MacPro6,1 | 40 % sustained power in watts, no turbo, graphics 60 % | turbo for bursts, 60 % sustained | rated power sustained (factory values if they are lower) |
| 2016 – 2017 | Core i 6th and 7th generation | MacBookPro13,1–14,3 · MacBook9,1 and 10,1 · iMac17,1–18,3 | as above plus energy preference "power saving" | as above, preference "balanced" | preference "performance" |

Under the hood: from 2011 the processor's power limit (RAPL: sustained, burst, time window) and the turbo switch;
from 2016 also the energy preference (HWP/EPP, through `power-profiles-daemon` when present); before that the
highest clock through `cpufreq`. The Intel graphics clock is limited in Quiet mode.

**Fans:** on MacBooks `mbpfan` follows the processor temperature with the curve of the chosen mode. If the
processor's maximum temperature is below 100 °C, the curve moves down by the difference. iMac, Mac mini and Mac Pro
control their fans themselves (Apple SMC, as under macOS), because their fans also cool graphics, disk and power
supply. There the energy modes act through processor power.

### Memory

- **Compressed memory (zram):** sized by installed RAM: up to 3 GB 150 %, up to 6 GB 100 %, up to 12 GB 60 %,
  above 30 %. Measured on a MacBook Pro 13" 2013 with 4 GB: 1.6 GB of swapped-out data take only 350 MB compressed.
- **Matching kernel settings:** swap early into fast zram, read back page by page (`boskoop-speicher`).
- **Jank protection:** the kernel does not swap out what was used during the last second (`min_ttl_ms` 1000), so
  the desktop stays usable when memory gets tight.
- **Protection against freezing:** when memory is really full, `earlyoom` ends the largest program, browser tabs
  first. Desktop, panel, dock and sound stay. A notification says what was ended.
- **Firefox:** fewer processes below 6 GB; background tabs are unloaded when memory runs low.
- **Chrome, Chromium, Brave:** Memory Saver is on (set to "Maximum" below 6 GB) and the browser does not keep
  running in the background after you close it. These are defaults; change them in the browser settings under
  "Performance" and "System".
- **Fewer background services:** boskoop turns off, once, what does nothing on a Mac: `ModemManager` (starts by
  itself when a mobile broadband stick is plugged in), `irqbalance` (for servers), `kerneloops` (error reports to
  third parties), `rsyslog` (a second log next to the journal) and waiting for the network at boot. To undo:
  System Settings → General → Speed. The tray helpers `hp-systray`
  and `mintreport-tray` no longer start at login (undo under Login Items).

### Videos

If the graphics chip cannot decode a video format itself, the processor does the work: hot and loud. Macs before
2016 decode H.264 but not VP9 or AV1, which YouTube serves otherwise. On MacBooks without VP9, Firefox therefore
asks for H.264 (up to 1080p). Desktop Macs from 2011 keep VP9 so 4K stays possible. To change it: `about:config` →
`media.mediasource.vp9.enabled`.

Chrome, Chromium and Brave decode every video on the processor under Linux. H.264 costs the least. On MacBooks and
on Macs before 2011, boskoop therefore sets up the extension "enhanced-h264ify" there, which asks YouTube for
H.264. It is only allowed to work on YouTube. To turn it off: in the browser under Extensions.

### Tune it yourself

`/etc/leise.conf` (edit with `sudo`, then pick the mode again). The keys are shown in the German section above.
Many Macs leave the power limit open at the factory (measured on a MacBook Pro 13" 2013: 100 W for a 28 W
processor) because macOS manages power itself. Power therefore sets the processor's rated power for sustained load
and a quarter more for bursts; a lower factory value is kept. `POWER_PL1=0` keeps the factory setting.
In the terminal: `leise status` shows the state, `sudo leise leise|ausgewogen|power` switches (quiet, balanced, power).

### boskoop-klima: fan and power in one controller

So far two programs work side by side: `leise` limits power, `mbpfan` drives the fan, and neither knows about
the other. `boskoop-klima` does both in one controller. Each mode has a **fan ceiling** (Quiet 15 %, Balanced 40 %,
Power 100 % of the speed range). Up to it the fan calmly follows the smoothed temperature; short bursts do not
move it. If the ceiling is not enough (hot room, graphics load), the controller trims sustained power in small
steps instead of getting louder. Close to the processor's limit there is no ceiling.

Safety: the fan stays in Apple's automatic mode. boskoop-klima only raises the minimum speed, so the Mac can
always spin faster on its own and keeps regulating if the service hangs; if the service fails, `mbpfan` takes over.

It is on by default only on models where it has been measured. So far that is the **MacBook Pro 13" late 2013 /
mid 2014** (MacBookPro11,1): in Power under full load 4620 rpm at 84 °C instead of 6180 rpm at 79 °C with the same
19 W, and at most 2060 instead of 6180 rpm during short load spikes; Quiet and Balanced are as loud as before.
On every other Mac with an Apple fan you switch it on and off with one click: **System Settings → Battery → Power Saving & Fan → New fan control
(Klima)**. To compare, click **Compare energy modes → Measure …** under "For testers" there, once with and once
without Klima (about 13 minutes each). **Send to boskoop** gets both results to us so we can enable it for your
model. boskoop-klima has its own curves
(`LEISE_KLIMA="75 88"`, `AUSGEWOGEN_KLIMA="70 86"`, `POWER_KLIMA="64 90"`: "rises from" and "full at" in °C);
Power may run at about 85 °C instead of 78 °C and needs far less fan speed for it.

**On the charger the battery charges.** Under full load in Power a MacBook sometimes needs more than its adapter
delivers (MacBook Pro 13" 2013: 28 W for the processor, the battery lost 1 to 8 W). The LED on the plug then stays
orange ("wants to charge") while the screen says "discharging". boskoop-klima notices this from the battery current
and trims sustained power in small steps until the battery charges again (never below 40 % of the mode), and gives
it back once there is enough headroom. It does nothing at the charge limit or without the adapter. To keep
full power instead: `AKKU_LADEN=0` in `/etc/leise.conf`. `leise status` shows when the adapter is not enough.

### Saving power at idle: boskoop-sparsam

The energy modes control what the Mac may do under load. Battery life, however, is mostly decided at idle. There a
MacBook often draws a bit more under Linux than under macOS, because Linux leaves some hardware power saving unused
to be on the safe side. `boskoop-sparsam` switches on five of them, each one separately and each one reversible.
Nothing gets slower.

| Switch | What it does |
|---|---|
| `platte` | The link to the SSD may sleep when nothing is read or written (`med_power_with_dipm`; boskoop never uses the risky `min_power`). |
| `waechter` | Turns off the kernel's NMI watchdog, which otherwise wakes the processor regularly. |
| `kartenleser` | The built-in SD card reader sleeps while no card is inserted. |
| `ungenutzt` | Devices without a driver may power down (for example the FaceTime HD camera). |
| `funk` | Power saving on the links to the Wi-Fi card and SSD (ASPM `powersave`), where the Mac allows it. |

**On by default is only what was measured to help on that very model.** So far: on the MacBook Pro 13" late 2013 /
mid 2014 (`MacBookPro11,1`) `funk` is on (0.8 W less at idle on battery, 0.5 W of it in the processor, in five of
five rounds); all switches available on your Mac are in **System Settings → Battery → Power Saving & Fan**, and turning one off sticks. On every other Mac
boskoop measures first: click **Measure on this Mac …** there (on battery only, about 10 minutes, do not touch the Mac). Between any two stages it
measures without switches and compares each stage with the two reference stages right before and after it, so slow
drift cancels out and the noise becomes visible. Click **Send to boskoop** at the end and we enable the switches
that measurably help on your model. If a switch causes trouble (for example Wi-Fi with "Thrifty Wi-Fi and SSD
links"), just turn it off in the same place. The measurement itself saves nothing.

### Help out: a report from your Mac

**Apple menu → Help & Feedback → Add this Mac to the model list** (or **Report this Mac** under "For testers" in
System Settings) opens the [model form](https://github.com/miccitant/boskoop/issues/new?template=4-modell.yml) with
your model and the energy report (processor, limits, fans, memory, no personal data) already filled in.
Most helpful: how loud is the fan in "Balanced" after 10 minutes of video or a video call?

If you have a quarter of an hour: **System Settings → Battery → Power Saving & Fan → Compare energy modes** measures the three modes with short load
spikes and under full load (the fan gets loud). With these numbers we tune the defaults for your model. Terminal
commands for all of this are listed in the German section "Für Profis" above.

Measured values per model live in [`leise-modelle.conf`](../programme/leise/leise-modelle.conf). If your Mac is
not listed, boskoop derives the limits from the processor's rated power (Quiet 40 %, Balanced 60 %). That does not
fit every Mac equally well: the MacBook Pro 13" 2013 has a 28 W processor that only draws 19 W under full load.

### Known limits

- **MacBook Pro 15"/17" with two graphics chips (2010 – 2015):** the second chip (NVIDIA/AMD) stays on and adds
  heat. Switching it off is planned and needs testers.
- **Macs up to 2010 with NVIDIA graphics:** the free driver cannot lower the graphics clock or accelerate video.
- **Macs from early 2006 (Core Duo, Core Solo):** 32-bit processor, boskoop does not start there.
- **Macs with the T2 chip (from 2018):** not supported.
