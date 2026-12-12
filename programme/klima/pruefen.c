/* Prueft den Regler von boskoop-klima an einem nachgebildeten MacBook Pro 13" 2013 (MacBookPro11,1).
 * Das Modell stammt aus der Messung vom 11.12.2026 (leise-messen, 150 s Volllast, Zimmer rund 23 Grad):
 *    8 W  1300 U/min 67 C  ·  13 W  2600 U/min 77 C  ·  17 W  3680 U/min 80 C  ·  19 W  5670 U/min 79 C
 * Die erste Messung mit boskoop-klima auf dem Geraet (22.3.2+79) passt dazu: 13 W 2470 U/min 77 C, 19 W 6160 U/min 77 C.
 * Dort lief Power mit der Kurve von mbpfan (60 bis 80 Grad) auf vollem Luefter fest: lauter als noetig. Seither hat
 * boskoop-klima eigene Kurven; Power laesst rund 85 Grad zu und braucht dafuer deutlich weniger Drehzahl.
 * Daraus der Waermewiderstand je Drehzahl. Der Kuehler ist traege (Zeitkonstante rund 40 s), der Chip selbst
 * folgt der Leistung sofort.        cc -O2 -o /tmp/klima-pruefen pruefen.c && /tmp/klima-pruefen
 */
#include <stdio.h>
#include <string.h>
#include "regler.h"

#define U_MIN 1300.0
#define U_MAX 6200.0
static const double RU[] = {1300, 2600, 3680, 5670, 6200};
static const double RW[] = {5.57, 4.19, 3.41, 2.98, 2.90};      /* K/W gesamt (Chip bis Luft) */
#define R_CHIP 1.2                                               /* K/W Chip bis Kuehler (folgt sofort) */
#define C_KUEHLER 12.0                                           /* J/K */

static double r_gesamt(double u) {
    int i;
    if (u <= RU[0]) return RW[0];
    for (i = 1; i < 5; i++)
        if (u <= RU[i]) return RW[i-1] + (RW[i] - RW[i-1]) * (u - RU[i-1]) / (RU[i] - RU[i-1]);
    return RW[4];
}

typedef struct { double t_kuehler, u, zimmer; } mac;
typedef struct { double t_max, t_ende, u_max, u_ende, u_min_spaet, u_max_spaet, pl1_min, pl1_ende, t_roh_max; } ergebnis;

/* last(t): Leistung, die die Programme gerade verlangen (Watt). Der Prozessor nimmt hoechstens pl1
 * (kurze Spitzen duerfen darueber: die ersten "spitze" Sekunden einer Last). */
static const klima_vorgabe *wechsel_zu; static double wechsel_bei;    /* Moduswechsel mitten im Lauf */
static int mit_verbrauch = 1;                                         /* 0 = Mac ohne Energiezaehler */
static ergebnis lauf(const klima_vorgabe *v, double (*last)(double), double dauer, double zimmer, double stoer_t, double stoer_bei) {
    mac m = { zimmer + 3.0 * 4.0, U_MIN, zimmer };
    klima_zustand z; ergebnis e; double t, dt = 2.0, p, t_chip, soll_u, schritt, p_glatt = 0, p_halte = 0;
    int n;
    memset(&z, 0, sizeof z); memset(&e, 0, sizeof e);
    e.pl1_min = v->pl1_modus; e.u_min_spaet = 1e9;
    for (t = 0; t < dauer; t += dt) {
        if (wechsel_zu && t >= wechsel_bei && v != wechsel_zu) { v = wechsel_zu; klima_neue_vorgabe(v, &z); e.u_max = 0; }
        p = last(t);
        if (z.bereit && v->pl1_modus > 0 && p > z.pl1) p = z.pl1;
        else if (!z.bereit && v->pl1_modus > 0 && p > v->pl1_modus) p = v->pl1_modus;
        /* Kuehler in kleinen Schritten rechnen */
        for (n = 0; n < 20; n++) {
            double ra = r_gesamt(m.u) - R_CHIP;
            m.t_kuehler += (dt / 20) * (p - (m.t_kuehler - m.zimmer) / ra) / C_KUEHLER;
        }
        t_chip = m.t_kuehler + p * R_CHIP;
        if (stoer_bei > 0 && t >= stoer_bei && t < stoer_bei + dt) t_chip = stoer_t;     /* ein einzelner Ausreisser */
        /* Verbrauch wie im Dienst: geglaettet, der hoechste Wert haelt eine Weile nach */
        p_glatt += (dt / (KLIMA_GLAETTUNG_S + dt)) * (p - p_glatt);
        p_halte -= 0.02 * dt * p_halte; if (p_glatt > p_halte) p_halte = p_glatt;
        klima_schritt(v, &z, t_chip, dt, mit_verbrauch ? p_halte : 0.0);
        soll_u = U_MIN + z.anteil * (U_MAX - U_MIN);
        schritt = 800.0 * dt;                                                           /* Luefter folgt mit 800 U/min je s */
        m.u += klima_klemme(soll_u - m.u, -schritt, schritt);
        if (t_chip > e.t_roh_max) e.t_roh_max = t_chip;
        if (z.t_f > e.t_max) e.t_max = z.t_f;
        if (m.u > e.u_max) e.u_max = m.u;
        if (z.pl1 < e.pl1_min) e.pl1_min = z.pl1;
        if (t >= dauer - 120) { if (m.u < e.u_min_spaet) e.u_min_spaet = m.u; if (m.u > e.u_max_spaet) e.u_max_spaet = m.u; }
        e.t_ende = z.t_f; e.u_ende = m.u; e.pl1_ende = z.pl1;
    }
    return e;
}

static double voll(double t) { (void)t; return 19.0; }
static double ruhe(double t) { (void)t; return 3.0; }
static double spitze(double t) { return (t >= 120 && t < 130) ? 19.0 : 3.0; }      /* 10 s Programmstart */
static double grafik(double t) { (void)t; return 24.0; }                           /* Prozessor und Grafik zusammen */

static int fehler = 0;
static void pruef(const char *name, int ok, ergebnis e) {
    printf("%-6s %-46s Ende %4.1f C %4.0f U/min %4.1f W | max %4.1f C %4.0f U/min, min %4.1f W, Schwankung %3.0f U/min\n",
           ok ? "ok" : "FEHLER", name, e.t_ende, e.u_ende, e.pl1_ende, e.t_max, e.u_max, e.pl1_min, e.u_max_spaet - e.u_min_spaet);
    if (!ok) fehler = 1;
}

/* Netzteil reicht nicht: das Netzteil liefert dem Mac "netz_w" Watt, ausser dem Prozessor braucht er "rest_w"
 * (Bildschirm, Luefter, SSD, WLAN). Was fehlt, kommt aus dem Akku (11,4 V). Der gemeldete Strom springt wie auf
 * dem MintBook (12.12.2026) um bis zu 0,5 A hin und her. Gibt die Grenze am Ende zurueck, *a_ende den mittleren
 * Akkustrom der letzten 5 Minuten, *g_min die tiefste Grenze. */
static double netz_lauf(const klima_vorgabe *v, double netz_w, double rest_w, double (*last)(double), double dauer,
                        double ab_steckt_nicht, double *a_ende, double *g_min) {
    klima_netz n; double t, dt = 2.0, p, a, grenze = 0, summe = 0, anzahl = 0, wackeln[] = {0.45, -0.3, 0.1, -0.5, 0.25};
    int i = 0;
    memset(&n, 0, sizeof n); *g_min = v->pl1_modus;
    for (t = 0; t < dauer; t += dt, i++) {
        int steckt = ab_steckt_nicht <= 0 || t < ab_steckt_nicht;
        p = last(t);
        if (p > v->pl1_modus) p = v->pl1_modus;
        if (grenze > 0 && p > grenze) p = grenze;
        a = steckt ? (netz_w - p - rest_w) / 11.4 : -(p + rest_w) / 11.4;
        if (a > 3.0) a = 3.0;
        a += wackeln[i % 5];
        grenze = klima_netz_schritt(v, &n, steckt, a, dt, p);
        if (grenze > 0 && grenze < *g_min) *g_min = grenze;
        if (t >= dauer - 300) { summe += a; anzahl++; }
    }
    *a_ende = anzahl ? summe / anzahl : 0;
    return grenze;
}
static double voll_dann_ruhe(double t) { return t < 1200 ? 28.0 : 5.0; }
static double schwer(double t) { (void)t; return 28.0; }
static void pruef_netz(const char *name, int ok, double grenze, double a, double g_min) {
    printf("%-6s %-46s Grenze am Ende %4.1f W, tiefste %4.1f W, Akku %+5.2f A\n", ok ? "ok" : "FEHLER", name, grenze, g_min, a);
    if (!ok) fehler = 1;
}

int main(void) {
    /* Vorgaben wie "leise" sie schreibt: Kurve "steigt voll", Deckel, Not = Grenze des Prozessors (100) - 8 */
    klima_vorgabe leise      = { 75, 88, 0.15, 92,  8,  5 };
    klima_vorgabe ausgewogen = { 70, 86, 0.40, 92, 13,  8 };
    klima_vorgabe ausg17     = { 70, 86, 0.40, 92, 17, 10 };
    klima_vorgabe power      = { 64, 90, 1.00, 95, 28, 17 };     /* ohne Deckel: Not erst 5 Grad vor der Grenze */
    klima_vorgabe offen      = { 64, 90, 1.00, 95, 100, 62 };    /* Grenze ab Werk offen, Boden waere 62 W */
    klima_vorgabe power_alt  = { 60, 80, 1.00, 92, 28, 17 };     /* Kurve von mbpfan: laeuft auf vollem Luefter fest */
    double deckel_a = U_MIN + 0.40 * (U_MAX - U_MIN), deckel_l = U_MIN + 0.15 * (U_MAX - U_MIN);
    ergebnis e;

    e = lauf(&leise, voll, 900, 23, 0, 0);
    pruef("Leise, Volllast: Luefter bleibt am Minimum", e.u_max < 1400 && e.t_ende > 62 && e.t_ende < 72 && e.pl1_min == 8, e);
    e = lauf(&ausgewogen, voll, 900, 23, 0, 0);
    pruef("Ausgewogen 13 W, Volllast: Mitte, ruhig", e.u_ende > 2200 && e.u_ende < 3000 && e.t_ende < 82 && e.pl1_min == 13 && e.u_max_spaet - e.u_min_spaet < 120, e);
    e = lauf(&ausg17, voll, 1500, 23, 0, 0);
    pruef("Ausgewogen 17 W: Deckel haelt, Leistung gibt nach", e.u_max <= deckel_a + 30 && e.pl1_ende < 17 && e.pl1_ende >= 14 && e.t_max < 89 && e.u_max_spaet - e.u_min_spaet < 120, e);
    e = lauf(&power, voll, 900, 23, 0, 0);
    pruef("Power, Volllast: volle Leistung, Luefter nicht voll", e.u_ende > 3800 && e.u_ende < 4900 && e.t_ende < 87 && e.pl1_min == 28 && e.u_max_spaet - e.u_min_spaet < 120, e);
    e = lauf(&power_alt, voll, 900, 23, 0, 0);
    pruef("(zum Vergleich) Power mit der mbpfan-Kurve", e.u_ende > 5600, e);
    e = lauf(&power, grafik, 1500, 23, 0, 0);
    pruef("Power, Grafiklast 24 W: bleibt unter der Grenze", e.t_roh_max < 97 && e.pl1_ende >= 22 && e.u_ende > 6000, e);
    e = lauf(&ausgewogen, spitze, 400, 23, 0, 0);
    pruef("Ausgewogen, 10 s Spitze: Luefter bleibt unten", e.u_max < 1800 && e.u_ende < 1350, e);
    e = lauf(&ausgewogen, ruhe, 300, 23, 0, 0);
    pruef("Ausgewogen, Ruhe: Minimum", e.u_max < 1350, e);
    e = lauf(&leise, voll, 1500, 35, 0, 0);
    pruef("Leise im heissen Zimmer (35 C): Deckel haelt", e.u_max <= deckel_l + 30 && e.t_max < 90 && e.pl1_ende >= 5, e);
    e = lauf(&ausgewogen, grafik, 1500, 30, 0, 0);
    pruef("Ausgewogen, warm (30 C), Grafiklast: Deckel haelt", e.u_max <= deckel_a + 30 && e.t_max < 90 && e.u_max_spaet - e.u_min_spaet < 120, e);
    e = lauf(&leise, ruhe, 200, 23, 97.0, 100);
    pruef("Notfall (ein Messwert 97 C): Luefter sofort voll", e.u_max > 6000, e);
    e = lauf(&power, voll, 1500, 40, 0, 0);
    pruef("Power bei 40 C im Zimmer: bleibt unter der Grenze", e.t_roh_max < 97, e);
    /* Viele Macs lassen die Leistung ab Werk offen (hier 100 W bei 19 W Verbrauch). Dann muss die Ruecknahme
       beim Verbrauch ansetzen, sonst greift sie nie. */
    e = lauf(&offen, voll, 1500, 40, 0, 0);
    pruef("Power offen (100 W) bei 40 C: Ruecknahme greift", e.t_roh_max < 97 && e.pl1_ende < 19 && e.pl1_ende >= 11.5 && e.t_ende < 93, e);
    mit_verbrauch = 0;
    e = lauf(&ausg17, voll, 1500, 23, 0, 0);
    pruef("ohne Energiezaehler: Deckel haelt wie bisher", e.u_max <= deckel_a + 30 && e.pl1_ende < 17 && e.pl1_ende >= 14 && e.t_max < 89, e);
    mit_verbrauch = 1;
    wechsel_zu = &leise; wechsel_bei = 600;
    e = lauf(&power, voll, 1500, 23, 0, 0);
    pruef("Power -> Leise unter Last: wird leise, 8 W", e.pl1_ende == 8 && e.u_ende < deckel_l + 30 && e.t_max < 90, e);
    wechsel_zu = NULL;
    {
        double g, a, gm;
        /* MintBook 12.12.2026: Power, 28 W Last, Akku entlaedt 0,1 bis 0,8 A am Netzteil */
        g = netz_lauf(&power, 44, 18, schwer, 1500, 0, &a, &gm);
        pruef_netz("Netzteil zu schwach: Akku laedt wieder", g > 0 && g < 26.5 && g >= 11.2 && a > -0.05, g, a, gm);
        g = netz_lauf(&power, 44, 18, voll_dann_ruhe, 2400, 0, &a, &gm);
        pruef_netz("... danach Ruhe: Grenze wieder weg", g == 0 && a > 0.5, g, a, gm);
        g = netz_lauf(&power, 60, 18, schwer, 1500, 0, &a, &gm);
        pruef_netz("Netzteil reicht: keine Grenze", g == 0 && gm == 28, g, a, gm);
        g = netz_lauf(&power, 44, 18, schwer, 1500, 900, &a, &gm);
        pruef_netz("Netzteil abgezogen: Grenze sofort weg", g == 0, g, a, gm);
        g = netz_lauf(&power, 20, 18, schwer, 1500, 0, &a, &gm);
        pruef_netz("viel zu schwaches Netzteil: nie unter den Boden", g >= 11.2 - 0.01, g, a, gm);
    }
    printf(fehler ? "FEHLER im Regler\n" : "Regler in Ordnung.\n");
    return fehler;
}
