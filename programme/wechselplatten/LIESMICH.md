# Wechselplatten: ehrliches Kopieren

Linux meldet „kopiert“, sobald alles im Arbeitsspeicher liegt. Auf einen langsamen Stick schreibt es danach noch lange
weiter: Der Balken ist fertig, das Auswerfen hängt, im schlimmsten Fall steht der ganze Mac. Eine Einstellung dafür gibt
es in Linux Mint und Xfce nicht (nur die Option `sync` beim Einhängen: sehr langsam und schlecht für Sticks).

- `62-boskoop-wechselplatten.rules` → `/etc/udev/rules.d`: setzt beim Anstecken die Schreibgrenze des Kernels
  (`bdi/strict_limit`, `bdi/max_bytes`) nur für diese Platte.
- `boskoop-schreibgrenze` → `/usr/local/sbin`: 32 MB für Sticks und Speicherkarten, 128 MB für USB-Festplatten, **keine
  Grenze für die Platte, von der boskoop läuft** (auch wenn sie an USB hängt).

Idee von [CachyOS](https://github.com/CachyOS/CachyOS-Settings). Abschalten: `sudo touch /etc/boskoop/schreibgrenze-aus`
und neu anstecken. Prüfen: `sh programme/wechselplatten/pruefen.sh`.

English: caps the write cache per USB disk/stick, so copy progress is honest and ejecting does not hang. The disk boskoop
itself runs from is left alone.
