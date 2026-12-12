/* boskoop-klima, der Regler: reine Rechnung ohne Dateizugriffe, damit er sich mit einem nachgebildeten Mac
 * pruefen laesst (pruefen.c). Der Dienst boskoop-klima.c liest Fuehler und schreibt Luefter und Leistung.
 *
 * Gedanke: Jeder Energiemodus verspricht eine Obergrenze fuer den Luefter ("Deckel"). Bis dorthin folgt der
 * Luefter ruhig der geglaetteten Temperatur. Reicht das nicht, nimmt der Regler die Dauerleistung des Prozessors
 * in kleinen Schritten zurueck, statt lauter zu werden. Nur im Notfall (kurz vor der Grenze des Prozessors) gilt
 * kein Deckel.
 *
 * The controller, pure arithmetic: each energy mode promises a fan ceiling. Up to it the fan follows the smoothed
 * temperature; beyond it the sustained processor power is trimmed instead of getting louder.
 */
#ifndef BOSKOOP_KLIMA_REGLER_H
#define BOSKOOP_KLIMA_REGLER_H

typedef struct {
    double t_steigt;    /* Grad C: ab hier steigt der Luefter */
    double t_voll;      /* Grad C: hier waere er auf voller Drehzahl */
    double deckel;      /* 0..1: hoechster Anteil des Drehzahlbereichs in diesem Modus (1 = keiner) */
    double t_not;       /* Grad C: ab hier voller Luefter ohne Deckel */
    double pl1_modus;   /* Watt: Dauerleistung des Modus (0 = Leistung nicht regeln) */
    double pl1_boden;   /* Watt: tiefer geht der Regler nicht */
} klima_vorgabe;

typedef struct {
    int    bereit;
    double t_f;         /* geglaettete Temperatur */
    double anteil;      /* Luefter-Soll, 0..1 des Drehzahlbereichs */
    double pl1;         /* Dauerleistung, die gerade gelten soll (Watt) */
    double seit_pl1;    /* Sekunden seit der letzten Aenderung der Leistung */
    double boden;       /* Watt: tiefste Leistung, die gerade gilt (siehe klima_schritt) */
    int    not;         /* 1 = Notfall, Deckel aufgehoben */
    double seit_not;    /* Sekunden seit Beginn des Notfalls */
} klima_zustand;

#define KLIMA_GLAETTUNG_S   8.0     /* Zeitkonstante der Temperatur-Glaettung: kurze Spitzen bewegen den Luefter kaum */
#define KLIMA_HYSTERESE     3.0     /* Grad: so viel muss es kuehler werden, bevor der Luefter nachlaesst */
#define KLIMA_AUF_JE_S      0.06    /* hoechstens 6 % des Bereichs je Sekunde schneller (rund 300 U/min) */
#define KLIMA_AB_JE_S       0.015   /* hoechstens 1,5 % je Sekunde langsamer: kein Auf und Ab */
#define KLIMA_ABSTAND       4.0     /* Grad ueber der Deckel-Temperatur: ab da Leistung zuruecknehmen */
#define KLIMA_BAND          5.0     /* Grad darunter: Leistung wieder freigeben */
#define KLIMA_WARTEN_AB_S   15.0    /* zwischen zwei Schritten nach unten */
#define KLIMA_WARTEN_AUF_S  30.0    /* zwischen zwei Schritten nach oben */
#define KLIMA_NOT_HALTEN_S  20.0    /* ein Notfall dauert mindestens so lange: kein Aufheulen fuer zwei Sekunden */

static double klima_klemme(double x, double lo, double hi) { return x < lo ? lo : (x > hi ? hi : x); }

/* Kurve: 0 bis t_steigt, dann quadratisch (sanfter Anfang) bis 1 bei t_voll */
static double klima_kurve(const klima_vorgabe *v, double t) {
    double x = klima_klemme((t - v->t_steigt) / (v->t_voll - v->t_steigt), 0.0, 1.0);
    return x * x;
}

/* Temperatur, bei der die Kurve den Deckel erreicht; darueber + ABSTAND wird Leistung zurueckgenommen */
static double klima_t_grenze(const klima_vorgabe *v) {
    double d = klima_klemme(v->deckel, 0.0, 1.0), w = 0.0, lo = 0.0, hi = 1.0;
    int i;
    for (i = 0; i < 40; i++) { w = (lo + hi) / 2; if (w * w < d) lo = w; else hi = w; }   /* Wurzel ohne libm */
    w = v->t_steigt + w * (v->t_voll - v->t_steigt) + KLIMA_ABSTAND;
    return w > v->t_not - 3.0 ? v->t_not - 3.0 : w;
}

static double klima_schrittweite(const klima_vorgabe *v) {
    double s = 0.04 * v->pl1_modus;
    return s < 0.5 ? 0.5 : s;
}

/* Modus gewechselt: Leistung wieder auf den Wert des Modus, Luefter bleibt, wo er ist */
static void klima_neue_vorgabe(const klima_vorgabe *v, klima_zustand *z) {
    z->pl1 = v->pl1_modus;
    z->boden = v->pl1_boden;
    z->seit_pl1 = 0.0;
}

/* Ein Regelschritt. t_roh: waermster Fuehler jetzt (Grad C), dt: Sekunden seit dem letzten Schritt,
 * p_ist: was der Prozessor gerade wirklich aufnimmt (Watt, geglaettet; 0 = unbekannt). Liegt die erlaubte
 * Leistung ueber dem Verbrauch (viele Macs lassen sie ab Werk offen), setzt die Ruecknahme beim Verbrauch an:
 * sonst vergingen Minuten, bis ein Schritt ueberhaupt etwas bewirkt. */
static void klima_schritt(const klima_vorgabe *v, klima_zustand *z, double t_roh, double dt, double p_ist) {
    double ziel, auf, ab, grenze, d, s;
    if (!z->bereit) {
        z->bereit = 1; z->t_f = t_roh; z->anteil = klima_klemme(klima_kurve(v, t_roh), 0.0, v->deckel);
        z->pl1 = v->pl1_modus; z->boden = v->pl1_boden; z->seit_pl1 = 0.0; z->not = 0; z->seit_not = 0.0;
    }
    if (dt <= 0.0) dt = 0.001;
    z->t_f += (dt / (KLIMA_GLAETTUNG_S + dt)) * (t_roh - z->t_f);

    /* Notfall: ein einzelner Messwert an der Grenze genuegt. Zurueck erst nach einer Mindestzeit und wenn es
       deutlich kuehler ist, geglaettet und im Augenblick. */
    if (t_roh >= v->t_not || z->t_f >= v->t_not - 3.0) {
        if (!z->not) z->seit_not = 0.0;
        z->not = 1;
    } else if (z->not && z->seit_not >= KLIMA_NOT_HALTEN_S && z->t_f < v->t_not - 8.0 && t_roh < v->t_not - 5.0)
        z->not = 0;
    if (z->not) z->seit_not += dt;

    ziel = z->anteil;
    if (klima_kurve(v, z->t_f) > z->anteil) ziel = klima_kurve(v, z->t_f);
    else if (klima_kurve(v, z->t_f + KLIMA_HYSTERESE) < z->anteil) ziel = klima_kurve(v, z->t_f + KLIMA_HYSTERESE);
    d = klima_klemme(v->deckel, 0.0, 1.0);
    if (z->not) { z->anteil = 1.0; }
    else {
        if (ziel > d) ziel = d;
        auf = KLIMA_AUF_JE_S * dt; ab = KLIMA_AB_JE_S * dt;
        z->anteil += klima_klemme(ziel - z->anteil, -ab, auf);
    }

    /* Leistung: nur wenn der Luefter am Deckel (oder im Notfall) nicht mehr reicht */
    if (v->pl1_modus > 0.0) {
        if (z->pl1 <= 0.0 || z->pl1 > v->pl1_modus) z->pl1 = v->pl1_modus;
        z->seit_pl1 += dt;
        grenze = klima_t_grenze(v);
        if ((z->not || (z->t_f > grenze && z->anteil >= d - 0.02)) && z->seit_pl1 >= KLIMA_WARTEN_AB_S) {
            if (p_ist >= 3.0 && p_ist < z->pl1) {
                z->pl1 = p_ist;
                if (p_ist * 0.62 < z->boden) z->boden = p_ist * 0.62 < 4.0 ? 4.0 : p_ist * 0.62;
            }
            if (z->pl1 > z->boden) {
                s = klima_schrittweite(v);
                if (p_ist >= 3.0 && 0.04 * p_ist < s) s = 0.04 * p_ist < 0.5 ? 0.5 : 0.04 * p_ist;   /* Schritt passend zum Verbrauch */
                z->pl1 -= s * (z->not ? 2.0 : 1.0);
                if (z->pl1 < z->boden) z->pl1 = z->boden;
                z->seit_pl1 = 0.0;
            }
        } else if (!z->not && z->pl1 < v->pl1_modus && z->seit_pl1 >= KLIMA_WARTEN_AUF_S &&
                   (z->t_f < grenze - KLIMA_BAND || (z->anteil < d - 0.05 && z->t_f < grenze - 1.0))) {
            /* kuehl genug, oder der Luefter hat noch Luft bis zum Deckel: Leistung geht vor */
            s = klima_schrittweite(v);
            if (p_ist >= 3.0 && 0.04 * p_ist < s) s = 0.04 * p_ist < 0.5 ? 0.5 : 0.04 * p_ist;
            z->pl1 += s;
            if (z->pl1 > v->pl1_modus) z->pl1 = v->pl1_modus;
            z->seit_pl1 = 0.0;
        }
    }
}
/* ------------------------------------------------------------------ Netzteil reicht nicht
 * Am Netzteil soll der Akku laden, solange er unter dem Ladelimit ist. Unter Volllast im Modus Power braucht
 * ein MacBook aber manchmal mehr, als das Netzteil liefert: Dann entlaedt der Akku trotz Netzteil, die LED am
 * Stecker bleibt orange ("will laden") und der Bildschirm meldet "entlaedt". Dieser Teil nimmt dann die
 * Dauerleistung in kleinen Schritten zurueck, bis wieder Strom in den Akku fliesst, und gibt sie langsam frei.
 *
 * Power supply too weak: on AC below the charge limit, trim sustained power until the battery charges again. */
typedef struct {
    double strom;       /* geglaetteter Akkustrom in A: + laedt, - entlaedt */
    double deckel;      /* Watt: hoechste Dauerleistung wegen des Netzteils, 0 = keine Grenze */
    double seit;        /* Sekunden seit der letzten Aenderung */
    double seit_minus;  /* Sekunden seit der Akku zuletzt entladen hat */
} klima_netz;

#define NETZ_GLAETTUNG_S   20.0     /* der Status des Akkus springt alle paar Sekunden: ruhig mitteln */
#define NETZ_ZU_WENIG_A    0.10     /* darunter (geglaettet), und zuletzt entladen: das Netzteil reicht nicht */
#define NETZ_MINUS_S      60.0      /* "zuletzt entladen": in der letzten Minute */
#define NETZ_REICHT_A      0.50     /* darueber laedt er mit Reserve: Leistung darf wieder steigen */
#define NETZ_WARTEN_AB_S   20.0
#define NETZ_WARTEN_AUF_S  45.0

/* netz: 1 = Netzteil steckt und der Akku soll laden (unter dem Limit), strom: Akkustrom jetzt (A, + laedt),
 * p_ist: Verbrauch des Prozessors (W, 0 = unbekannt). Gibt die Grenze in Watt zurueck, 0 = keine. */
static double klima_netz_schritt(const klima_vorgabe *v, klima_netz *n, int netz, double strom, double dt, double p_ist) {
    double s, boden;
    if (v->pl1_modus <= 0.0 || !netz) { n->deckel = 0.0; n->strom = strom; n->seit = 0.0; n->seit_minus = 1e9; return 0.0; }
    if (dt <= 0.0) dt = 0.001;
    n->strom += (dt / (NETZ_GLAETTUNG_S + dt)) * (strom - n->strom);
    n->seit += dt;
    /* Haelt der Mac die Ladung absichtlich an (Akku zu warm, Limit), fliesst nichts, entladen wird aber nicht */
    n->seit_minus = strom < -0.05 ? 0.0 : n->seit_minus + dt;
    boden = v->pl1_modus * 0.4 < 4.0 ? 4.0 : v->pl1_modus * 0.4;
    s = klima_schrittweite(v);
    if (p_ist >= 3.0 && 0.06 * p_ist < s) s = 0.06 * p_ist < 0.5 ? 0.5 : 0.06 * p_ist;
    if (n->strom < NETZ_ZU_WENIG_A && n->seit_minus < NETZ_MINUS_S && n->seit >= NETZ_WARTEN_AB_S) {
        if (n->deckel <= 0.0) n->deckel = (p_ist >= 3.0 && p_ist < v->pl1_modus) ? p_ist : v->pl1_modus;
        if (n->deckel > boden) {
            n->deckel -= s * (n->strom < -0.3 ? 2.0 : 1.0);     /* entlaedt er kraeftig, groessere Schritte */
            if (n->deckel < boden) n->deckel = boden;
        }
        n->seit = 0.0;
    } else if (n->deckel > 0.0 && n->strom > NETZ_REICHT_A && n->seit >= NETZ_WARTEN_AUF_S) {
        n->deckel += s;
        if (n->deckel >= v->pl1_modus) n->deckel = 0.0;
        n->seit = 0.0;
    }
    return n->deckel;
}
#endif
