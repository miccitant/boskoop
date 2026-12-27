# Ruhiger Mauszeiger mit zweitem Bildschirm

Hängt neben dem Retina-Display ein Bildschirm mit Skalierung (zum Beispiel ein 4K-Bildschirm mit 1,5), zuckte der
Mauszeiger auf allen Bildschirmen. Der X-Server schaltet dann nämlich überall vom Zeiger der Grafikkarte auf einen
selbst gemalten um, und der verschwindet bei jedem Neuzeichnen kurz.

`boskoop-zeiger.c` ist ein kleines Modul für den X-Server. Es lässt den Zeiger der Grafikkarte an und rechnet Bild
und Position für die skalierten Bildschirme um. Gedrehte Bildschirme mit Skalierung, zweifarbige und zu große Zeiger
behandelt der X-Server wie bisher.

**Vorher geprüft:** Mint, Xfce und der Treiber "modesetting" haben dafür keine Einstellung, die Sperre steht fest im
X-Server (`xf86_use_hw_cursor`). Ohne Skalierung wäre der 4K-Bildschirm über HDMI am MacBook Pro 2013 entweder nur mit
30 Hz oder mit viel zu großer Schrift nutzbar.

- Paket: `/usr/lib/xorg/modules/extensions/libboskoopzeiger.so` und `/usr/share/X11/xorg.conf.d/20-boskoop-zeiger.conf`,
  wirksam ab dem nächsten Start des X-Servers (Neustart).
- Prüfen: `grep boskoop-zeiger /var/log/Xorg.0.log`
- Der X-Server prüft selbst, ob das Modul zu ihm passt. Passt es nicht, lässt er es weg.
