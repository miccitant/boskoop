# Auf welchen Macs läuft boskoop?

**Deutsch** · [English](MODELLE.en.md)

boskoop ist für alle Intel-Macs gedacht, die kein aktuelles macOS mehr bekommen. Hier steht jedes Modell einzeln: was getestet ist, was laufen sollte und wo es hakt.

| | Bedeutung |
|---|---|
| ✅ getestet | läuft auf einem echten Mac dieses Modells, siehe „Getestet von“ |
| 🟢 sollte laufen | noch ungetestet, aber gleiche Technik wie Macs, auf denen boskoop läuft |
| 🧪 experimentell | Macs von 2006 bis 2008: alte Technik, startet ab boskoop 22.3.2, noch kaum erprobt |
| ⚠️ mit Einschränkungen | startet, aber wichtige Teile fehlen (steht bei „Hinweise“) |
| ❌ geht nicht | boskoop läuft auf diesem Mac nicht |

**Ehrlich gesagt:** Getestet ist boskoop bisher auf drei Macs: einem MacBook Pro 13" von Ende 2013 (MacBookPro11,1), einem MacBook Pro 13" von Mitte 2012 (MacBookPro9,2) und einem weißen MacBook 13" von Anfang 2008 (MacBook4,1). Alles mit 🟢 ist eine begründete Einschätzung, keine Zusage.

**Tester gesucht:** Probier boskoop vom USB-Stick aus, dabei ändert sich nichts am Mac. 📋 [Tester-Checkliste: in 15 Minuten testen](TESTEN.md) · [Ergebnis schicken](https://github.com/miccitant/boskoop/issues/new?template=4-modell.yml). Als Dankeschön stehst du unter „Getestet von“.

**Welches Modell habe ich?** Am Mac: Apfelmenü › „Über diesen Mac“ › „Weitere Infos“ oder „Systembericht“ (dort steht die „Modell-Identifizierung“, zum Beispiel MacBookPro11,1). Unter boskoop zeigt es der Befehl `boskoop-info`.

**Springe zu:** [MacBook Pro 13"](#macbook-pro-13) · [MacBook Pro 15" und 17"](#macbook-pro-15) · [MacBook Air](#macbook-air) · [MacBook](#macbook) · [iMac](#imac) · [Mac mini](#mac-mini) · [Mac Pro](#mac-pro)

<a id="macbook-pro-13"></a>

## MacBook Pro 13"

| Modell | Kennung | Status | Hinweise | Getestet von |
|---|---|---|---|---|
| Mitte 2009 | MacBookPro5,5 | 🟢 sollte laufen | NVIDIA 9400M. NVIDIA-Grafik: zeigt der Start nur Schwarz, im Startmenü „Kompatibilitätsmodus“ wählen. |  |
| Mitte 2010 | MacBookPro7,1 | 🟢 sollte laufen | NVIDIA 320M. NVIDIA-Grafik: zeigt der Start nur Schwarz, im Startmenü „Kompatibilitätsmodus“ wählen. |  |
| 2011 | MacBookPro8,1 | 🟢 sollte laufen | Intel HD 3000. Mit Festplatte: Sparmodus, eine SSD macht ihn viel schneller. |  |
| Mitte 2012 | MacBookPro9,2 | ✅ getestet | Intel HD 4000. Am echten Gerät installiert und im Alltag genutzt (Dezember 2026). Mit Festplatte: Sparmodus, eine SSD macht ihn viel schneller. | [@miccitant](https://github.com/miccitant) |
| Retina, Ende 2012 / Anfang 2013 | MacBookPro10,2 | 🟢 sollte laufen | Intel HD 4000, Retina wird automatisch scharf skaliert. |  |
| Retina, Ende 2013 / Mitte 2014 | MacBookPro11,1 | ✅ getestet | Referenzgerät, täglich im Einsatz. WLAN (Broadcom), Ton, Trackpad, Akku-Limit, Lüfter, Retina-Skalierung, Ruhezustand getestet. FaceTime-HD-Kamera nach [Kamera einrichten](KAMERA.md). | [@miccitant](https://github.com/miccitant) |
| Retina, Anfang 2015 | MacBookPro12,1 | 🟢 sollte laufen | WLAN über den Kernel-Treiber brcmfmac. Force-Touch-Trackpad: Klicken geht, Druckstufen nicht. FaceTime-HD-Kamera nach [Kamera einrichten](KAMERA.md). |  |
| 2016, ohne Touch Bar | MacBookPro13,1 | ⚠️ mit Einschränkungen | Nicht empfohlen. Tastatur und Trackpad über den Kernel-Treiber applespi. Ton fehlt ohne Zusatztreiber. Kamera noch ungeklärt. |  |
| 2016, mit Touch Bar | MacBookPro13,2 | ⚠️ mit Einschränkungen | Nicht empfohlen. Touch Bar bleibt dunkel: keine Esc- und F-Tasten. Tastatur und Trackpad über den Kernel-Treiber applespi. Ton fehlt ohne Zusatztreiber. Kamera noch ungeklärt. |  |
| 2017, ohne Touch Bar | MacBookPro14,1 | ⚠️ mit Einschränkungen | Nicht empfohlen. Tastatur und Trackpad über den Kernel-Treiber applespi. Ton fehlt ohne Zusatztreiber. Kamera noch ungeklärt. |  |
| 2017, mit Touch Bar | MacBookPro14,2 | ⚠️ mit Einschränkungen | Nicht empfohlen. Touch Bar bleibt dunkel: keine Esc- und F-Tasten. Tastatur und Trackpad über den Kernel-Treiber applespi. Ton fehlt ohne Zusatztreiber. Kamera noch ungeklärt. |  |
| ab 2018 | MacBookPro15,2 … | ❌ geht nicht | T2-Chip: Linux Mint startet nicht ohne Weiteres, Tastatur, Trackpad und Ton fehlen. |  |

<a id="macbook-pro-15"></a>

## MacBook Pro 15" und 17"

| Modell | Kennung | Status | Hinweise | Getestet von |
|---|---|---|---|---|
| 15" / 17", 2006 | MacBookPro1,1 · 1,2 | ❌ geht nicht | Core-Duo-Prozessor (32 Bit): Linux Mint läuft darauf nicht mehr. |  |
| 15" / 17", Ende 2006 | MacBookPro2,2 · 2,1 | 🧪 experimentell | ATI Radeon X1600. Startet über das eigene 32-Bit-Startprogramm. Sparmodus (schaltet sich selbst ein). |  |
| 15" / 17", Mitte 2007 | MacBookPro3,1 | 🧪 experimentell | Die NVIDIA-8600M-Grafik dieser Serie fällt oft aus (Hardwarefehler). NVIDIA-Grafik: zeigt der Start nur Schwarz, im Startmenü „Kompatibilitätsmodus“ wählen. Sparmodus (schaltet sich selbst ein). |  |
| 15" / 17", Anfang 2008 | MacBookPro4,1 | 🧪 experimentell | Die NVIDIA-8600M-Grafik dieser Serie fällt oft aus (Hardwarefehler). NVIDIA-Grafik: zeigt der Start nur Schwarz, im Startmenü „Kompatibilitätsmodus“ wählen. Sparmodus (schaltet sich selbst ein). |  |
| 15", Ende 2008 | MacBookPro5,1 | 🧪 experimentell | Technik wie die Modelle von 2009. Zwei Grafikchips: Linux nutzt immer den starken (wärmer, Akku hält kürzer). boskoop schaltet noch nicht auf die Intel-Grafik um. NVIDIA-Grafik: zeigt der Start nur Schwarz, im Startmenü „Kompatibilitätsmodus“ wählen. |  |
| 17", Anfang 2009 | MacBookPro5,2 | 🟢 sollte laufen | Zwei Grafikchips: Linux nutzt immer den starken (wärmer, Akku hält kürzer). boskoop schaltet noch nicht auf die Intel-Grafik um. NVIDIA-Grafik: zeigt der Start nur Schwarz, im Startmenü „Kompatibilitätsmodus“ wählen. |  |
| 15", Mitte 2009 (9400M + 9600M GT) | MacBookPro5,3 | 🟢 sollte laufen | Zwei Grafikchips: Linux nutzt immer den starken (wärmer, Akku hält kürzer). boskoop schaltet noch nicht auf die Intel-Grafik um. NVIDIA-Grafik: zeigt der Start nur Schwarz, im Startmenü „Kompatibilitätsmodus“ wählen. |  |
| 15", Mitte 2009 (nur 9400M) | MacBookPro5,4 | 🟢 sollte laufen | NVIDIA-Grafik: zeigt der Start nur Schwarz, im Startmenü „Kompatibilitätsmodus“ wählen. |  |
| 15" / 17", Mitte 2010 | MacBookPro6,2 · 6,1 | 🟢 sollte laufen | Zwei Grafikchips: Linux nutzt immer den starken (wärmer, Akku hält kürzer). boskoop schaltet noch nicht auf die Intel-Grafik um. NVIDIA-Grafik: zeigt der Start nur Schwarz, im Startmenü „Kompatibilitätsmodus“ wählen. |  |
| 15" / 17", 2011 | MacBookPro8,2 · 8,3 | ⚠️ mit Einschränkungen | Zwei Grafikchips: Linux nutzt immer den starken (wärmer, Akku hält kürzer). boskoop schaltet noch nicht auf die Intel-Grafik um. Die Radeon-Grafik dieser Serie fällt oft aus (Hardwarefehler, auch unter macOS). |  |
| 15", Mitte 2012 | MacBookPro9,1 | 🟢 sollte laufen | Zwei Grafikchips: Linux nutzt immer den starken (wärmer, Akku hält kürzer). boskoop schaltet noch nicht auf die Intel-Grafik um. NVIDIA-Grafik: zeigt der Start nur Schwarz, im Startmenü „Kompatibilitätsmodus“ wählen. Mit Festplatte: Sparmodus, eine SSD macht ihn viel schneller. |  |
| 15" Retina, Mitte 2012 / Anfang 2013 | MacBookPro10,1 | 🟢 sollte laufen | Zwei Grafikchips: Linux nutzt immer den starken (wärmer, Akku hält kürzer). boskoop schaltet noch nicht auf die Intel-Grafik um. NVIDIA-Grafik: zeigt der Start nur Schwarz, im Startmenü „Kompatibilitätsmodus“ wählen. |  |
| 15" Retina, Ende 2013 / 2014 (nur Intel) | MacBookPro11,2 | 🟢 sollte laufen | Technik fast wie das getestete MacBook Pro 13" 2013. FaceTime-HD-Kamera nach [Kamera einrichten](KAMERA.md). |  |
| 15" Retina, Ende 2013 / 2014 (mit NVIDIA) | MacBookPro11,3 | 🟢 sollte laufen | Zwei Grafikchips: Linux nutzt immer den starken (wärmer, Akku hält kürzer). boskoop schaltet noch nicht auf die Intel-Grafik um. NVIDIA-Grafik: zeigt der Start nur Schwarz, im Startmenü „Kompatibilitätsmodus“ wählen. FaceTime-HD-Kamera nach [Kamera einrichten](KAMERA.md). |  |
| 15" Retina, Mitte 2015 (nur Intel) | MacBookPro11,4 | 🟢 sollte laufen | WLAN über den Kernel-Treiber brcmfmac. Force-Touch-Trackpad: Klicken geht, Druckstufen nicht. FaceTime-HD-Kamera nach [Kamera einrichten](KAMERA.md). |  |
| 15" Retina, Mitte 2015 (mit AMD) | MacBookPro11,5 | 🟢 sollte laufen | Zwei Grafikchips: Linux nutzt immer den starken (wärmer, Akku hält kürzer). boskoop schaltet noch nicht auf die Intel-Grafik um. WLAN über den Kernel-Treiber brcmfmac. Force-Touch-Trackpad: Klicken geht, Druckstufen nicht. FaceTime-HD-Kamera nach [Kamera einrichten](KAMERA.md). |  |
| 15", 2016 / 2017 | MacBookPro13,3 · 14,3 | ⚠️ mit Einschränkungen | Nicht empfohlen. Touch Bar bleibt dunkel: keine Esc- und F-Tasten. Tastatur und Trackpad über den Kernel-Treiber applespi. Ton fehlt ohne Zusatztreiber. Zwei Grafikchips: Linux nutzt immer den starken (wärmer, Akku hält kürzer). boskoop schaltet noch nicht auf die Intel-Grafik um. Kamera noch ungeklärt. |  |
| ab 2018 | MacBookPro15,1 … | ❌ geht nicht | T2-Chip: Linux Mint startet nicht ohne Weiteres, Tastatur, Trackpad und Ton fehlen. |  |

<a id="macbook-air"></a>

## MacBook Air

| Modell | Kennung | Status | Hinweise | Getestet von |
|---|---|---|---|---|
| 13", Anfang 2008 | MacBookAir1,1 | 🧪 experimentell | Intel GMA X3100, langsame kleine Festplatte. Oft nur 2 GB Arbeitsspeicher: Sparmodus. |  |
| 13", Ende 2008 / Mitte 2009 | MacBookAir2,1 | 🟢 sollte laufen | NVIDIA 9400M. Oft nur 2 GB Arbeitsspeicher: Sparmodus. NVIDIA-Grafik: zeigt der Start nur Schwarz, im Startmenü „Kompatibilitätsmodus“ wählen. |  |
| 11" / 13", Ende 2010 | MacBookAir3,1 · 3,2 | 🟢 sollte laufen | NVIDIA 320M. Modelle mit 2 GB: Sparmodus. NVIDIA-Grafik: zeigt der Start nur Schwarz, im Startmenü „Kompatibilitätsmodus“ wählen. |  |
| 11" / 13", Mitte 2011 | MacBookAir4,1 · 4,2 | 🟢 sollte laufen | Intel HD 3000. Modelle mit 2 GB: Sparmodus. |  |
| 11" / 13", Mitte 2012 | MacBookAir5,1 · 5,2 | 🟢 sollte laufen | Intel HD 4000. |  |
| 11" / 13", 2013 / 2014 | MacBookAir6,1 · 6,2 | 🟢 sollte laufen | Technik fast wie das getestete MacBook Pro 13" 2013. FaceTime-HD-Kamera nach [Kamera einrichten](KAMERA.md). |  |
| 11", 2015 | MacBookAir7,1 | 🟢 sollte laufen | FaceTime-HD-Kamera nach [Kamera einrichten](KAMERA.md). |  |
| 13", 2015 / 2017 | MacBookAir7,2 | 🟢 sollte laufen | FaceTime-HD-Kamera nach [Kamera einrichten](KAMERA.md). |  |
| ab 2018 | MacBookAir8,1 … | ❌ geht nicht | T2-Chip: Linux Mint startet nicht ohne Weiteres, Tastatur, Trackpad und Ton fehlen. |  |

<a id="macbook"></a>

## MacBook

| Modell | Kennung | Status | Hinweise | Getestet von |
|---|---|---|---|---|
| 13" weiß, 2006 | MacBook1,1 | ❌ geht nicht | Core-Duo-Prozessor (32 Bit): Linux Mint läuft darauf nicht mehr. |  |
| 13", Ende 2006 | MacBook2,1 | 🧪 experimentell | Intel GMA 950. Startet über das eigene 32-Bit-Startprogramm. Sparmodus (schaltet sich selbst ein). |  |
| 13", Ende 2007 | MacBook3,1 | 🧪 experimentell | Intel GMA X3100. Startet über das eigene 32-Bit-Startprogramm. Sparmodus (schaltet sich selbst ein). |  |
| 13", Anfang 2008 | MacBook4,1 | ✅ getestet | Intel GMA X3100. Am echten Gerät installiert und im Alltag genutzt (Dezember 2026, mit 4 GB und SSD). 64-Bit-EFI, startet ganz normal; der erste Start vom Stick dauert rund 3 Minuten. WLAN (Broadcom BCM4321) geht ab boskoop 22.3.5 von selbst. Sparmodus (schaltet sich selbst ein). Akku: boskoop bringt einen reparierten Treiber mit, mit dem des Kernels friert der Akkustand ein. Ladelimit über den Akku-Bus (hält bei z. B. 80 % an, lädt unter 75 % weiter; am Gerät gemessen, ab dem Treiber 1.2). iSight braucht die Firmware von Apple (Knipskiste lädt sie). | [@miccitant](https://github.com/miccitant) |
| 13" Aluminium, Ende 2008 | MacBook5,1 | 🧪 experimentell | NVIDIA 9400M. Technik wie die Modelle von 2009. NVIDIA-Grafik: zeigt der Start nur Schwarz, im Startmenü „Kompatibilitätsmodus“ wählen. |  |
| 13" weiß, Anfang / Mitte 2009 | MacBook5,2 | 🟢 sollte laufen | NVIDIA 9400M. NVIDIA-Grafik: zeigt der Start nur Schwarz, im Startmenü „Kompatibilitätsmodus“ wählen. Sparmodus (schaltet sich selbst ein). |  |
| 13" Unibody weiß, Ende 2009 | MacBook6,1 | 🟢 sollte laufen | NVIDIA 9400M. NVIDIA-Grafik: zeigt der Start nur Schwarz, im Startmenü „Kompatibilitätsmodus“ wählen. Sparmodus (schaltet sich selbst ein). |  |
| 13" Unibody weiß, Mitte 2010 | MacBook7,1 | 🟢 sollte laufen | NVIDIA 320M. NVIDIA-Grafik: zeigt der Start nur Schwarz, im Startmenü „Kompatibilitätsmodus“ wählen. Sparmodus (schaltet sich selbst ein). |  |
| 12" Retina, 2015 | MacBook8,1 | ⚠️ mit Einschränkungen | Tastatur und Trackpad über den Kernel-Treiber applespi. Ton noch ungewiss. WLAN über den Kernel-Treiber brcmfmac. FaceTime-HD-Kamera nach [Kamera einrichten](KAMERA.md). |  |
| 12" Retina, 2016 / 2017 | MacBook9,1 · 10,1 | ⚠️ mit Einschränkungen | Tastatur und Trackpad über den Kernel-Treiber applespi. Ton noch ungewiss. WLAN über den Kernel-Treiber brcmfmac. FaceTime-HD-Kamera nach [Kamera einrichten](KAMERA.md). |  |

<a id="imac"></a>

## iMac

| Modell | Kennung | Status | Hinweise | Getestet von |
|---|---|---|---|---|
| 17" / 20", 2006 | iMac4,1 · 4,2 | ❌ geht nicht | Core-Duo-Prozessor (32 Bit): Linux Mint läuft darauf nicht mehr. |  |
| 17" / 20" / 24", Ende 2006 | iMac5,1 · 5,2 · 6,1 | 🧪 experimentell | Startet über das eigene 32-Bit-Startprogramm. Sparmodus (schaltet sich selbst ein). |  |
| 20" / 24" Aluminium, Mitte 2007 | iMac7,1 | 🧪 experimentell | ATI Radeon HD 2400 / 2600. Sparmodus (schaltet sich selbst ein). |  |
| 20" / 24", Anfang 2008 | iMac8,1 | 🧪 experimentell | ATI Radeon HD 2400 / 2600 oder NVIDIA 8800 GS. Sparmodus (schaltet sich selbst ein). |  |
| 20" / 24", Anfang 2009 | iMac9,1 | 🟢 sollte laufen | NVIDIA-Grafik: zeigt der Start nur Schwarz, im Startmenü „Kompatibilitätsmodus“ wählen. Mit Festplatte: Sparmodus, eine SSD macht ihn viel schneller. |  |
| 21,5" / 27", Ende 2009 | iMac10,1 · 11,1 | 🟢 sollte laufen | NVIDIA 9400M oder ATI Radeon HD 4000. Mit Festplatte: Sparmodus, eine SSD macht ihn viel schneller. |  |
| 21,5" / 27", Mitte 2010 | iMac11,2 · 11,3 | 🟢 sollte laufen | ATI Radeon HD 5000. Mit Festplatte: Sparmodus, eine SSD macht ihn viel schneller. |  |
| 21,5" / 27", Mitte 2011 | iMac12,1 · 12,2 | 🟢 sollte laufen | Die Radeon-Grafik dieser Serie fällt oft aus (Hardwarefehler, auch unter macOS). Mit Festplatte: Sparmodus, eine SSD macht ihn viel schneller. |  |
| 21,5" / 27", Ende 2012 / Anfang 2013 | iMac13,1 · 13,2 · 13,3 | 🟢 sollte laufen | NVIDIA-Grafik: zeigt der Start nur Schwarz, im Startmenü „Kompatibilitätsmodus“ wählen. Fusion Drive erscheint beim Installieren als zwei Laufwerke (SSD und Festplatte). |  |
| 21,5" / 27", Ende 2013 / Mitte 2014 | iMac14,1 · 14,2 · 14,3 · 14,4 | 🟢 sollte laufen | Intel- oder NVIDIA-Grafik. Fusion Drive erscheint beim Installieren als zwei Laufwerke (SSD und Festplatte). |  |
| 27" Retina 5K, Ende 2014 / Mitte 2015 | iMac15,1 | 🟢 sollte laufen | AMD-Radeon-Grafik. Volle 5K-Auflösung noch ungetestet. Fusion Drive erscheint beim Installieren als zwei Laufwerke (SSD und Festplatte). |  |
| 21,5" (auch Retina 4K), Ende 2015 | iMac16,1 · 16,2 | 🟢 sollte laufen | WLAN über den Kernel-Treiber brcmfmac. Fusion Drive erscheint beim Installieren als zwei Laufwerke (SSD und Festplatte). |  |
| 27" Retina 5K, Ende 2015 | iMac17,1 | 🟢 sollte laufen | Volle 5K-Auflösung noch ungetestet. WLAN über den Kernel-Treiber brcmfmac. Fusion Drive erscheint beim Installieren als zwei Laufwerke (SSD und Festplatte). |  |
| 21,5" / 27", 2017 | iMac18,1 · 18,2 · 18,3 | 🟢 sollte laufen | Volle 5K-Auflösung noch ungetestet. WLAN über den Kernel-Treiber brcmfmac. Fusion Drive erscheint beim Installieren als zwei Laufwerke (SSD und Festplatte). |  |
| iMac Pro, iMac ab 2020 | iMacPro1,1 · iMac20,1 … | ❌ geht nicht | T2-Chip: Linux Mint startet nicht ohne Weiteres, Tastatur, Trackpad und Ton fehlen. |  |

<a id="mac-mini"></a>

## Mac mini

| Modell | Kennung | Status | Hinweise | Getestet von |
|---|---|---|---|---|
| 2006 | Macmini1,1 | ❌ geht nicht | Core-Duo-Prozessor (32 Bit): Linux Mint läuft darauf nicht mehr. |  |
| Mitte 2007 | Macmini2,1 | 🧪 experimentell | Intel GMA 950. Startet über das eigene 32-Bit-Startprogramm. Sparmodus (schaltet sich selbst ein). |  |
| Anfang / Ende 2009 | Macmini3,1 | 🟢 sollte laufen | NVIDIA 9400M. NVIDIA-Grafik: zeigt der Start nur Schwarz, im Startmenü „Kompatibilitätsmodus“ wählen. Mit Festplatte: Sparmodus, eine SSD macht ihn viel schneller. |  |
| Mitte 2010 | Macmini4,1 | 🟢 sollte laufen | NVIDIA 320M. NVIDIA-Grafik: zeigt der Start nur Schwarz, im Startmenü „Kompatibilitätsmodus“ wählen. Mit Festplatte: Sparmodus, eine SSD macht ihn viel schneller. |  |
| Mitte 2011 | Macmini5,1 · 5,2 · 5,3 | 🟢 sollte laufen | Intel HD 3000 oder AMD Radeon HD 6630M. Mit Festplatte: Sparmodus, eine SSD macht ihn viel schneller. |  |
| Ende 2012 | Macmini6,1 · 6,2 | 🟢 sollte laufen | Intel HD 4000. Fusion Drive erscheint beim Installieren als zwei Laufwerke (SSD und Festplatte). |  |
| Ende 2014 | Macmini7,1 | 🟢 sollte laufen | Intel-Grafik. Fusion Drive erscheint beim Installieren als zwei Laufwerke (SSD und Festplatte). |  |
| ab 2018 | Macmini8,1 | ❌ geht nicht | T2-Chip: Linux Mint startet nicht ohne Weiteres, Tastatur, Trackpad und Ton fehlen. |  |

<a id="mac-pro"></a>

## Mac Pro

| Modell | Kennung | Status | Hinweise | Getestet von |
|---|---|---|---|---|
| 2006 / 2007 | MacPro1,1 · 2,1 | 🧪 experimentell | Startet über das eigene 32-Bit-Startprogramm. Grafik je nach eingebauter Karte. |  |
| Anfang 2008 | MacPro3,1 | 🧪 experimentell | Grafik je nach eingebauter Karte. |  |
| 2009 / 2010 / 2012 | MacPro4,1 · 5,1 | 🟢 sollte laufen | Viel Leistung für boskoop. Grafik je nach eingebauter Karte. |  |
| Ende 2013 (Zylinder) | MacPro6,1 | 🟢 sollte laufen | Zwei AMD-FirePro-Grafikkarten, freier Treiber. |  |
| 2019 | MacPro7,1 | ❌ geht nicht | T2-Chip: Linux Mint startet nicht ohne Weiteres, Tastatur, Trackpad und Ton fehlen. |  |

## Gut zu wissen

- **Sparmodus:** Beim ersten Start prüft boskoop Modell, Arbeitsspeicher und Festplatte. Macs vor 2012, mit weniger als 4 GB oder mit Festplatte statt SSD bekommen den Sparmodus (ohne Fenstereffekte, flotter). In der Willkommenstour lässt er sich umschalten.
- **Zwei Grafikchips** (manche MacBook Pro 15" und 17"): Startet ein Mac Linux, schaltet seine Firmware den Intel-Chip ab. Dann läuft immer die starke Grafik. Das geht, kostet aber Akku und macht den Mac wärmer. Daran arbeiten wir.
- **WLAN:** boskoop bringt den Broadcom-Treiber für die meisten Macs bis 2015 mit. Neuere Chips (BCM43602, ab 2015) nutzen den Treiber im Kernel.
- **Kamera:** Bis etwa 2012 geht die Kamera von selbst. Die FaceTime-HD-Kamera der MacBooks von 2013 bis 2017 richtest du einmal ein, siehe [Die eingebaute Kamera](KAMERA.md).
- **Macs ab 2016** (MacBook Pro mit und ohne Touch Bar, MacBook 12"): Tastatur und Trackpad hängen an einem neuen Anschluss, der Ton an einem Chip ohne fertigen Treiber. boskoop startet, ist aber kein Ersatz für macOS.
- **T2-Chip und Apple-Chip** (ab 2018, M1 und neuer): Hier läuft boskoop nicht. Viele dieser Macs bekommen ohnehin noch macOS-Updates.
- **Kein Modell passt?** Schreib uns trotzdem über das [Formular](https://github.com/miccitant/boskoop/issues/new?template=4-modell.yml).

**Danke an alle Tester!** Wer ein Modell testet, steht unter „Getestet von“. Eintragen geht auch selbst: diese Datei bearbeiten und als Pull Request schicken (die englische Fassung [MODELLE.en.md](MODELLE.en.md) gleich mit, oder wir machen das).
