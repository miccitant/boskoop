// boskoop: Scrollen in Firefox wie in den anderen Programmen (siehe programme/firefox-scrollen/LIESMICH.md)
// Nur Voreinstellungen: wer in about:config etwas aendert, behaelt seinen Wert.
// Nachscrollen macht boskoop fuer alle Programme gleich ("Schwung"). Firefox' eigenes
// Nachscrollen wuerde sonst zusaetzlich laufen und zu weit schiessen.
pref("apz.gtk.kinetic_scroll.enabled", false);
// Schwungs Mausrad-Schritte direkt zeigen: eine Animation pro Schritt startet bei Tempo null
// und machte beim Abheben der Finger eine sichtbare Pause (am MacBook Pro 2012 getestet).
pref("general.smoothScroll.mouseWheel", false);
// Rollbalken erst beim Scrollen zeigen wie am Mac, nicht schon bei jeder Mausbewegung auf der Seite
// (Firefox nimmt am Mac selbst 0, unter Linux 1).
pref("ui.scrollbarDisplayOnMouseMove", 0);
