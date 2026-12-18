// boskoop: Scrollen in Firefox wie in den anderen Programmen (siehe programme/firefox-scrollen/LIESMICH.md)
// Nur Voreinstellungen: wer in about:config etwas aendert, behaelt seinen Wert.
// Nachscrollen macht boskoop fuer alle Programme gleich ("Schwung"). Firefox' eigenes
// Nachscrollen wuerde sonst zusaetzlich laufen und zu weit schiessen.
pref("apz.gtk.kinetic_scroll.enabled", false);
// Das virtuelle Mausrad von Schwung schickt 100 kleine Schritte pro Sekunde, der Bildschirm zeigt 60 Bilder.
// Ohne Weichzeichnen springt Firefox mal einen, mal zwei Schritte pro Bild: der Schwung zittert.
// Kurze, lineare Uebergaenge (ohne Federphysik) glaetten das, ohne dass sich Scrollen traege anfuehlt.
pref("general.smoothScroll", true);
pref("general.smoothScroll.msdPhysics.enabled", false);
pref("general.smoothScroll.mouseWheel.durationMinMS", 30);
pref("general.smoothScroll.mouseWheel.durationMaxMS", 80);
