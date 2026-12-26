# Studio 1810

Treiber für das PreSonus Studio 1810 (2016, USB `194f:0106`). Linux kennt nur das Schwestergerät 1810c richtig;
ohne Anpassung kracht das 1810, hängt sich bei 44,1/48 kHz auf und nimmt nicht auf.

- `boskoop-studio1810` (`/usr/local/sbin`): `status`, `sudo … einrichten`, `sudo … entfernen`. Baut den Treiber mit
  DKMS und tauscht ihn ein. Läuft von selbst beim Anstecken (udev-Regel, Dienst `boskoop-studio1810.service`) und
  nach jedem boskoop-Update: ist das Gerät dran, sofort; war der Treiber schon einmal eingerichtet, wird er auch ohne
  Gerät frisch gebaut (der Ton wird dann nicht neu gestartet, der neue Treiber wirkt beim nächsten Anstecken oder
  Neustart).
- `treiber-7.0/`: `snd-usb-audio` (`sound/usb`, GPL 2) aus dem Quelltext von **Ubuntus Kernel 7.0 für 24.04**
  (Quellpaket `linux-hwe-7.0`, das ist der Kernel von Mint 22.3) plus `studio1810.patch`. Welcher Stand, steht in
  `stand.txt`. Nur für Linux 7.0.
- `studio1810.patch`: die eigene Anpassung (vier Dateien): das 1810 in denselben Fällen wie das 1810c (Altset,
  Raten, Mixer-Start) und die Regler „Direct Monitor“.

## Auf dem Stand bleiben

Ubuntu pflegt den Kernel 7.0 weiter. Der eigene Treiber ersetzt auf Macs mit Studio 1810 Ubuntus Treiber für allen
USB-Ton; er darf deshalb nicht hinter Ubuntu zurückbleiben. Der Workflow Paketquelle sieht alle 6 Stunden nach
(`paket/fremd/neuer.py`, ruft `auffrischen.py --pruefen`) und öffnet ein Issue, wenn Ubuntu `sound/usb` geändert hat
oder Mint einen neueren Kernel als 7.0 bekommt. Dann:

```sh
python3 programme/studio1810/auffrischen.py        # lädt Ubuntus Quelltext (einmal rund 260 MB), legt den Patch darauf
sh programme/studio1810/pruefen.sh
python3 programme/studio1810/pruefen-auffrischen.py
```

und gegen die Kernel-Header bauen, mindestens gegen den neuesten und den ältesten Kernel 7.0 aus dem Archiv
(`linux-headers-7.0.0-NN-generic` und `linux-hwe-7.0-headers-7.0.0-NN` aus `pool/main/l/linux-hwe-7.0/`, mit
`dpkg-deb -x` in einen Ordner auspacken):

```sh
make -C ORDNER/usr/src/linux-headers-7.0.0-NN-generic M=$PWD/programme/studio1810/treiber-7.0 modules
make -C ORDNER/usr/src/linux-headers-7.0.0-NN-generic M=$PWD/programme/studio1810/treiber-7.0 clean
```

Passt `studio1810.patch` nicht mehr, ändert `auffrischen.py` nichts und sagt, woran es liegt: Patch von Hand
anpassen. `auffrischen.py` prüft alles Geladene (Ubuntus Signatur über die Liste der Quellpakete, Prüfsummen der
Dateien).

Stand 26.12.2026: Ubuntu 7.0.0-56, gebaut gegen 7.0.0-14, -44 und -56. Am Gerät selbst noch nicht ausprobiert.

## Tests

- `sh programme/studio1810/pruefen.sh`: Einrichten und Entfernen mit Attrappen (auch: von selbst nach einem Update).
- `python3 programme/studio1810/pruefen-auffrischen.py`: Auffrischen gegen ein nachgebautes Ubuntu-Archiv.
- `python3 programme/studio1810/pruefen-mithoeren.py`: Regler „Eingang direkt mithören“ in den Systemeinstellungen.

English: DKMS driver for the PreSonus Studio 1810: Ubuntu's `sound/usb` for kernel 7.0 plus a small patch. A
scheduled check opens an issue when Ubuntu changes that code, and `auffrischen.py` rebases the driver.
