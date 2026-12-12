# Menüleiste oben auf Deutsch

Ist ein Fenster ohne eigenes Menü vorne (oder der Schreibtisch), zeigt das globale Menü oben
(`xfce4-appmenu-plugin`, vala-panel-appmenu 0.7.6) ein Ersatzmenü. Ubuntu liefert dafür nur eine
leere deutsche Übersetzung, darum stand dort „Desktop Files Documents Music Pictures Video“.

`vala-panel-appmenu.de.po` enthält die deutschen Texte (Begriffe wie am Mac: Schreibtisch,
Downloads, Dokumente, Musik, Bilder, Videos). Das Paket legt sie als
`/usr/share/locale-langpack/de/LC_MESSAGES/vala-panel-appmenu.mo` ab: Ubuntu sucht dort zuerst
(vor `/usr/share/locale`), die Datei gehört keinem anderen Paket und ein Update von
`vala-panel-appmenu-common` ändert nichts daran.

Wirkt, sobald die Leiste neu startet (spätestens nach dem nächsten Anmelden).

---

**English:** German texts for the global menu's fallback menu (Ubuntu ships an empty German
catalogue). Installed to the language-pack path, which glibc on Ubuntu searches first.
