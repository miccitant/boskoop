# Mit dem iPhone teilen (Brieftaube und iPhone)

Fotos und Dateien drahtlos mit dem iPhone tauschen, so einfach wie AirDrop. Ein kleines Fenster mit drei Wegen:

| Weg | So geht's | Braucht am iPhone |
|---|---|---|
| **Vom iPhone empfangen** | QR-Code mit der iPhone-Kamera scannen, in Safari „Fotos oder Dateien auswählen“. Kommt in **Downloads** an, mit Fortschritt im Fenster. iOS liefert Fotos dabei als JPEG. | nichts |
| **Zum iPhone schicken** | Dateien wählen (oder in der Spürnase Rechtsklick „An iPhone schicken (QR-Code)“), QR-Code scannen. Bilder lange drücken → „Zu Fotos hinzufügen“, andere Dateien „Laden“. | nichts |
| **Brieftaube aufs iPhone holen** | QR-Code zu LocalSend im App Store, vier Schritte, Name dieses Macs in LocalSend, Knopf „Brieftaube öffnen“. | LocalSend (gratis) |

Technik: `boskoop-brieftaube-iphone` startet nur solange das Fenster offen ist einen kleinen Webserver (Python, Port **53318**) mit einem zufälligen Schlüssel in der Adresse. Die Firewall lässt den Port nur aus privaten Netzen durch (`paket/postinst`). Nichts geht ins Internet. Symbol `boskoop-brieftaube-iphone` aus der Pixel-Symbol-Reihe (programme/pixel-symbole). QR-Codes mit der Bibliothek von Project Nayuki (`qrcodegen.py`, MIT, siehe THIRD-PARTY.md).

- Start: Lupe („airdrop“, „iphone“, „qr“), Systemeinstellungen → Freigaben, Spürnase-Rechtsklick.
- `boskoop-brieftaube-iphone --senden DATEI…`, `--empfangen`, `--app` öffnen gleich die passende Seite.
- Test ohne Fenster: `boskoop-brieftaube-iphone --test-server ZIELORDNER [DATEI…]` zeigt die beiden Adressen.
- „Bewegung reduzieren“ schaltet den Seitenwechsel ohne Animation.
