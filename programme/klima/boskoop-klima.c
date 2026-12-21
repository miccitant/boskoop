/* boskoop-klima: Luefter und Prozessorleistung in einem Regler (statt mbpfan neben "leise").
 *
 * Jeder Energiemodus verspricht eine Obergrenze fuer den Luefter. Bis dorthin folgt der Luefter ruhig der
 * geglaetteten Temperatur; reicht das nicht, nimmt boskoop-klima die Dauerleistung des Prozessors in kleinen
 * Schritten zurueck, statt lauter zu werden (Rechnung: regler.h, geprueft mit pruefen.c).
 *
 * Sicherheit: Der Luefter bleibt in Apples Automatik (SMC). boskoop-klima hebt nur dessen Mindestdrehzahl an
 * (fanN_min), wie macfanctld und smcFanControl. Haengt oder stirbt der Dienst, regelt der Mac selbst weiter
 * und kann jederzeit schneller drehen als verlangt. Beim Beenden stellt der Dienst Mindestdrehzahl und
 * Leistung wieder her. Liest er keine Temperatur oder folgt der Luefter nicht, endet er mit Fehler und
 * systemd startet mbpfan (OnFailure).
 *
 *   boskoop-klima            Dienst (root). Vorgaben des Modus: /run/leise/klima, geschrieben von "leise".
 *   boskoop-klima --zeigen   nur lesen: was gefunden wurde und was gerade gilt
 *
 * Umgebung fuer Tests: KLIMA_WURZEL (falsches /sys und /run), KLIMA_TAKT_MS (Standard 2000),
 * KLIMA_SCHRITTE (nach so vielen Schritten enden).
 *
 * Bauen: cc -O2 -o boskoop-klima boskoop-klima.c
 */
#define _GNU_SOURCE
#include <errno.h>
#include <glob.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <time.h>
#include <unistd.h>
#include "regler.h"

#define PFAD 320
static const char *W = "";
static volatile sig_atomic_t ende;

typedef struct { char min[PFAD], max[PFAD], ist[PFAD], hand[PFAD], werk[PFAD]; long werk_min, max_u; double zu_langsam; } luefter;
static luefter L[8];
static int nl;
static char T[32][PFAD];
static int nt;
static char RAPL[PFAD];          /* Datei mit der Dauerleistung in Mikrowatt, leer = keine */
static char ENERGIE[PFAD];       /* Zaehler der aufgenommenen Energie in Mikrojoule, leer = keiner */
static double energie_max;       /* der Zaehler laeuft bei diesem Wert ueber */
static double p_ist;             /* Verbrauch jetzt in Watt (siehe verbrauch), 0 = unbekannt */
static double t_krit = 100.0;
static int gedrosselt;
static long gedrosselt_auf;      /* eigene Drosselung in Mikrowatt, wie sie zuletzt in RAPL stand */
static char NETZ[PFAD], AKKU[PFAD];   /* Netzteil (.../online) und Akku (Ordner), leer = keins */
static klima_netz netz;
static int netz_laden = 1;           /* aus /run/leise/klima "laden=": 0 = Akku am Netzteil nicht schuetzen */

/* ------------------------------------------------------------------ Dateien */
static int lies(const char *pfad, long *wert) {
    FILE *f = fopen(pfad, "r");
    int ok;
    if (!f) return 0;
    ok = fscanf(f, "%ld", wert) == 1;
    fclose(f);
    return ok;
}

static int schreib(const char *pfad, long wert) {
    FILE *f = fopen(pfad, "w");
    int ok;
    if (!f) return 0;
    ok = fprintf(f, "%ld\n", wert) > 0;
    return fclose(f) == 0 && ok;
}

static void pfad(char *ziel, const char *fmt, const char *a, const char *b) {
    snprintf(ziel, PFAD, fmt, a, b);
}

/* ------------------------------------------------------------------ was der Mac hat */
static void suchen(void) {
    glob_t g;
    size_t i;
    char p[PFAD], name[64];
    FILE *f;

    /* Prozessor-Fuehler (coretemp): alle Kerne und das Paket, der waermste zaehlt */
    snprintf(p, sizeof p, "%s/sys/class/hwmon/hwmon*/name", W);
    if (glob(p, 0, NULL, &g) == 0) {
        for (i = 0; i < g.gl_pathc && nt == 0; i++) {
            glob_t t;
            size_t k;
            long krit;
            name[0] = 0;
            if ((f = fopen(g.gl_pathv[i], "r"))) { if (fscanf(f, "%63s", name) != 1) name[0] = 0; fclose(f); }
            if (strcmp(name, "coretemp")) continue;
            g.gl_pathv[i][strlen(g.gl_pathv[i]) - 5] = 0;                 /* ohne "/name" */
            snprintf(p, sizeof p, "%s/temp*_input", g.gl_pathv[i]);
            if (glob(p, 0, NULL, &t) == 0) {
                for (k = 0; k < t.gl_pathc && nt < 32; k++) snprintf(T[nt++], PFAD, "%s", t.gl_pathv[k]);
                globfree(&t);
            }
            snprintf(p, sizeof p, "%s/temp*_crit", g.gl_pathv[i]);
            if (glob(p, 0, NULL, &t) == 0) {
                if (t.gl_pathc && lies(t.gl_pathv[0], &krit) && krit >= 70000 && krit <= 110000) t_krit = krit / 1000.0;
                globfree(&t);
            }
        }
        globfree(&g);
    }

    /* Luefter (applesmc) */
    snprintf(p, sizeof p, "%s/sys/devices/platform/applesmc.768/fan*_min", W);
    if (glob(p, 0, NULL, &g) == 0) {
        for (i = 0; i < g.gl_pathc && nl < 8; i++) {
            luefter *l = &L[nl];
            char stamm[PFAD], *kurz;
            long jetzt;
            snprintf(stamm, sizeof stamm, "%s", g.gl_pathv[i]);
            stamm[strlen(stamm) - 4] = 0;                                 /* ohne "_min" */
            kurz = strrchr(stamm, '/') + 1;                               /* fan1 */
            snprintf(l->min, PFAD, "%s_min", stamm);
            snprintf(l->max, PFAD, "%s_max", stamm);
            snprintf(l->ist, PFAD, "%s_input", stamm);
            snprintf(l->hand, PFAD, "%s_manual", stamm);
            pfad(l->werk, "%s/run/boskoop-klima/%s.werk", W, kurz);
            if (!lies(l->max, &l->max_u) || !lies(l->min, &jetzt)) continue;
            /* Mindestdrehzahl ab Werk: von einem frueheren Lauf gemerkt (falls der nicht aufraeumen konnte) */
            if (!lies(l->werk, &l->werk_min)) l->werk_min = jetzt;
            if (l->werk_min < 300 || l->max_u < l->werk_min + 1000 || l->max_u > 20000) continue;
            nl++;
        }
        globfree(&g);
    }

    /* Dauerleistung des Prozessors (RAPL, Paket 0, "long_term") */
    snprintf(p, sizeof p, "%s/sys/class/powercap/intel-rapl:0/constraint_*_name", W);
    if (glob(p, 0, NULL, &g) == 0) {
        for (i = 0; i < g.gl_pathc && !RAPL[0]; i++) {
            name[0] = 0;
            if ((f = fopen(g.gl_pathv[i], "r"))) { if (fscanf(f, "%63s", name) != 1) name[0] = 0; fclose(f); }
            if (strcmp(name, "long_term")) continue;
            g.gl_pathv[i][strlen(g.gl_pathv[i]) - 4] = 0;                 /* ohne "name" */
            snprintf(RAPL, PFAD, "%spower_limit_uw", g.gl_pathv[i]);
        }
        globfree(&g);
    }
    /* Netzteil und Akku */
    snprintf(p, sizeof p, "%s/sys/class/power_supply/*/type", W);
    if (glob(p, 0, NULL, &g) == 0) {
        for (i = 0; i < g.gl_pathc; i++) {
            name[0] = 0;
            if ((f = fopen(g.gl_pathv[i], "r"))) { if (fscanf(f, "%63s", name) != 1) name[0] = 0; fclose(f); }
            g.gl_pathv[i][strlen(g.gl_pathv[i]) - 5] = 0;                 /* ohne "/type" */
            if (!strcmp(name, "Mains") && !NETZ[0]) snprintf(NETZ, PFAD, "%s/online", g.gl_pathv[i]);
            if (!strcmp(name, "Battery") && !AKKU[0]) {
                snprintf(p, sizeof p, "%s/current_now", g.gl_pathv[i]);
                if (access(p, R_OK) == 0) snprintf(AKKU, PFAD, "%s", g.gl_pathv[i]);
            }
        }
        globfree(&g);
    }

    snprintf(p, sizeof p, "%s/sys/class/powercap/intel-rapl:0/energy_uj", W);
    if (access(p, R_OK) == 0) {
        snprintf(ENERGIE, PFAD, "%s", p);
        snprintf(p, sizeof p, "%s/sys/class/powercap/intel-rapl:0/max_energy_range_uj", W);
        if ((f = fopen(p, "r"))) { if (fscanf(f, "%lf", &energie_max) != 1) energie_max = 0; fclose(f); }
    }
}

/* Was der Prozessor (mit Grafik) gerade aufnimmt: aus dem Energiezaehler, geglaettet, und der hoechste Wert der
 * letzten rund halben Minute haelt nach. 0 = unbekannt. Nur so weiss der Regler, wo eine Ruecknahme ansetzen muss,
 * wenn die erlaubte Leistung weit ueber dem Verbrauch liegt. */
static double verbrauch(double dt) {
    static double e_davor = -1, p_glatt = 0, p_halte = 0;
    double e, p;
    FILE *f;
    if (getenv("KLIMA_TEST_WATT")) return atof(getenv("KLIMA_TEST_WATT"));     /* nur fuer pruefen.sh */
    if (!ENERGIE[0] || !(f = fopen(ENERGIE, "r"))) return 0;
    if (fscanf(f, "%lf", &e) != 1) { fclose(f); return 0; }
    fclose(f);
    if (e_davor < 0 || dt <= 0) { e_davor = e; return 0; }
    p = e - e_davor;
    if (p < 0 && energie_max > 0) p += energie_max;        /* Ueberlauf des Zaehlers */
    e_davor = e;
    if (p < 0) return p_halte;
    p = p / 1e6 / dt;
    if (p > 300) return p_halte;                           /* Unsinn nach dem Aufwachen */
    p_glatt += (dt / (KLIMA_GLAETTUNG_S + dt)) * (p - p_glatt);
    p_halte -= 0.02 * dt * p_halte;
    if (p_glatt > p_halte) p_halte = p_glatt;
    return p_halte;
}

/* 1 = Netzteil steckt und der Akku ist unter dem Ladelimit (soll also laden). *strom: Akkustrom in A, + laedt.
 * Der Kernel meldet den Strom ohne Vorzeichen, die Richtung steht in "status". */
static int netz_lesen(double *strom) {
    char p[PFAD + 16], st[32] = "";
    long an = 0, ua = 0, pz = 0, limit = 100;
    FILE *f;
    *strom = 0;
    if (!NETZ[0] || !AKKU[0] || !lies(NETZ, &an) || an != 1) return 0;
    snprintf(p, sizeof p, "%s/status", AKKU);
    if ((f = fopen(p, "r"))) { if (fscanf(f, "%31s", st) != 1) st[0] = 0; fclose(f); }
    snprintf(p, sizeof p, "%s/current_now", AKKU);
    lies(p, &ua);
    if (ua < 0) ua = -ua;
    if (!strcmp(st, "Charging")) *strom = ua / 1e6;
    else if (!strcmp(st, "Discharging")) *strom = -ua / 1e6;
    snprintf(p, sizeof p, "%s/capacity", AKKU);
    if (!lies(p, &pz)) return 0;
    snprintf(p, sizeof p, "%s/etc/akku-limit.conf", W);
    if (!lies(p, &limit) || limit < 50 || limit > 100) limit = 100;
    /* Am Limit haelt der Mac die Ladung an (Strom 0, "Full"/"Not charging"), darueber darf er absichtlich entladen.
     * Darunter ist Entladen am Netzteil immer Mangel: auch 1 % unter dem Limit (MintBook 12.12.2026: 89 von 90 %). */
    return pz < limit;
}

static int temperatur(double *t) {
    int i, n = 0;
    long w, hoch = -1000000;
    for (i = 0; i < nt; i++)
        if (lies(T[i], &w) && w > -40000 && w < 130000) { if (w > hoch) hoch = w; n++; }
    *t = hoch / 1000.0;
    return n > 0;
}

/* ------------------------------------------------------------------ Vorgaben von "leise" */
typedef struct { char modus[32]; klima_vorgabe v; time_t geaendert; long groesse; } vorgaben;

/* 1 = gelesen (neu oder unveraendert), 0 = Datei fehlt: Klima ist abgeschaltet */
static int vorgaben_lesen(vorgaben *g, int *neu) {
    char p[PFAD], zeile[128], schluessel[32];
    struct stat st;
    FILE *f;
    double wert, steigt = 60, voll = 80, deckel = 100, pl1 = 0, boden = 0;
    snprintf(p, sizeof p, "%s/run/leise/klima", W);
    *neu = 0;
    if (stat(p, &st) != 0) return 0;
    if (st.st_mtime == g->geaendert && st.st_size == g->groesse && g->v.t_voll > 0) return 1;
    if (!(f = fopen(p, "r"))) return 0;
    g->modus[0] = 0;
    netz_laden = 1;
    while (fgets(zeile, sizeof zeile, f)) {
        if (sscanf(zeile, "modus=%31s", g->modus) == 1) continue;
        if (sscanf(zeile, "%31[a-z_0-9]=%lf", schluessel, &wert) != 2) continue;
        if (!strcmp(schluessel, "t_steigt")) steigt = wert;
        else if (!strcmp(schluessel, "t_voll")) voll = wert;
        else if (!strcmp(schluessel, "deckel")) deckel = wert;
        else if (!strcmp(schluessel, "pl1")) pl1 = wert;
        else if (!strcmp(schluessel, "boden")) boden = wert;
        else if (!strcmp(schluessel, "laden")) netz_laden = wert != 0;
    }
    fclose(f);
    /* Unsinnige Werte: lieber laut und sicher (Kurve wie Power, kein Deckel) */
    if (steigt < 40 || steigt > 95 || voll < steigt + 5 || voll > 100) { steigt = 60; voll = 80; deckel = 100; }
    if (deckel < 5 || deckel > 100) deckel = 100;
    if (pl1 < 3 || pl1 > 200 || !RAPL[0]) pl1 = 0;
    if (boden < 3 || boden > pl1) boden = pl1 > 0 ? (pl1 * 0.6 < 4 ? 4 : pl1 * 0.6) : 0;
    g->v.t_steigt = steigt; g->v.t_voll = voll; g->v.deckel = deckel / 100.0;
    /* Not: 8 Grad vor der Grenze des Prozessors; ohne Deckel (Power) erst 5 Grad davor, dort geht Leistung vor */
    g->v.t_not = t_krit - (deckel >= 99.5 ? 5.0 : 8.0);
    g->v.pl1_modus = pl1; g->v.pl1_boden = boden;
    g->geaendert = st.st_mtime; g->groesse = st.st_size;
    *neu = 1;
    return 1;
}

/* ------------------------------------------------------------------ stellen */
static long soll_drehzahl(const luefter *l, double anteil) {
    long u = l->werk_min + (long)(anteil * (l->max_u - l->werk_min) + 0.5);
    u = (u + 5) / 10 * 10;
    return u < l->werk_min ? l->werk_min : (u > l->max_u ? l->max_u : u);
}

/* 0 = ein Luefter folgt seit laengerem nicht */
static int luefter_stellen(double anteil, double dt) {
    int i, ok = 1;
    for (i = 0; i < nl; i++) {
        luefter *l = &L[i];
        long soll = soll_drehzahl(l, anteil), ist_min, hand, ist;
        if (lies(l->hand, &hand) && hand != 0) schreib(l->hand, 0);       /* Apples Automatik bleibt an */
        /* zuruecklesen: nach dem Aufwachen setzt der SMC die Mindestdrehzahl selbst zurueck */
        if (!lies(l->min, &ist_min) || labs(ist_min - soll) >= 40) schreib(l->min, soll);
        if (soll >= l->werk_min + 500 && lies(l->ist, &ist) && ist < soll - 400) l->zu_langsam += dt;
        else l->zu_langsam = 0;
        if (l->zu_langsam > 45) ok = 0;
    }
    return ok;
}

static void leistung_stellen(const klima_vorgabe *v, double pl1) {
    long jetzt, soll;
    int gelesen;
    if (!RAPL[0] || v->pl1_modus <= 0) return;
    gelesen = lies(RAPL, &jetzt);
    /* Steht nicht mehr die eigene Drosselung drin, hat "leise" eben einen neuen Modus gesetzt: Die Grenze gehoert
       ihm, die neue Vorgabe (oder das Ende) folgt sofort. Nicht ueberschreiben und spaeter nicht den alten Wert
       des Modus "zuruecklegen", sonst gilt nach dem Wechsel die Leistung des alten Modus. */
    if (gedrosselt && gelesen && labs(jetzt - gedrosselt_auf) > 200000) { gedrosselt = 0; return; }
    if (pl1 >= v->pl1_modus - 0.01) {
        if (gedrosselt) { schreib(RAPL, (long)(v->pl1_modus * 1e6)); gedrosselt = 0; }   /* wieder der Wert des Modus */
        return;                                                                          /* sonst gehoert er "leise" */
    }
    soll = (long)(pl1 * 1e6);
    if (!gelesen || labs(jetzt - soll) > 200000) { schreib(RAPL, soll); gedrosselt_auf = soll; }
    else gedrosselt_auf = jetzt;
    gedrosselt = 1;
}

static void stand_schreiben(const vorgaben *g, const klima_zustand *z, double t) {
    char p[PFAD], neu[PFAD + 8];
    FILE *f;
    long ist = 0;
    snprintf(p, sizeof p, "%s/run/boskoop-klima/stand", W);
    snprintf(neu, sizeof neu, "%s.neu", p);
    if (!(f = fopen(neu, "w"))) return;
    if (nl) lies(L[0].ist, &ist);
    fprintf(f, "modus=%s\ntemperatur=%.1f\ngeglaettet=%.1f\nluefter_soll=%ld\nluefter_ist=%ld\ndeckel=%ld\n"
               "leistung=%.1f\nleistung_modus=%.1f\nverbrauch=%.1f\nnotfall=%d\nnetzteil_grenze=%.1f\nakku_strom=%.2f\n",
            g->modus, t, z->t_f, nl ? soll_drehzahl(&L[0], z->anteil) : 0, ist,
            nl ? soll_drehzahl(&L[0], g->v.deckel) : 0,
            netz.deckel > 0 && netz.deckel < z->pl1 ? netz.deckel : z->pl1, g->v.pl1_modus, p_ist, z->not,
            netz.deckel, netz.strom);
    fclose(f);
    rename(neu, p);
}

static void aufraeumen(const vorgaben *g) {
    char p[PFAD];
    int i;
    for (i = 0; i < nl; i++) {
        schreib(L[i].min, L[i].werk_min);
        unlink(L[i].werk);
    }
    if (gedrosselt && RAPL[0] && g->v.pl1_modus > 0) {
        long jetzt;   /* nur die eigene Drosselung zuruecknehmen (siehe leistung_stellen) */
        if (!lies(RAPL, &jetzt) || labs(jetzt - gedrosselt_auf) <= 200000) schreib(RAPL, (long)(g->v.pl1_modus * 1e6));
    }
    snprintf(p, sizeof p, "%s/run/boskoop-klima/stand", W);
    unlink(p);
}

static void signal_da(int s) { (void)s; ende = 1; }

static double sekunden(void) {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return ts.tv_sec + ts.tv_nsec / 1e9;
}

int main(int argc, char **argv) {
    vorgaben g;
    klima_zustand z;
    char p[PFAD];
    double t, davor, jetzt, dt, pl1_jetzt;
    long takt = 2000, schritte = 0, n = 0;
    int i, neu, blind = 0;
    struct timespec pause;

    if (getenv("KLIMA_WURZEL")) W = getenv("KLIMA_WURZEL");
    if (getenv("KLIMA_TAKT_MS")) takt = atol(getenv("KLIMA_TAKT_MS"));
    if (getenv("KLIMA_SCHRITTE")) schritte = atol(getenv("KLIMA_SCHRITTE"));
    if (takt < 1) takt = 1;
    memset(&g, 0, sizeof g);
    memset(&z, 0, sizeof z);
    suchen();

    if (argc > 1 && !strcmp(argv[1], "--zeigen")) {
        printf("Fuehler (coretemp): %d, Grenze des Prozessors %.0f C", nt, t_krit);
        if (temperatur(&t)) printf(", jetzt %.1f C", t);
        printf("\n");
        for (i = 0; i < nl; i++) {
            long ist = 0, mn = 0, hand = -1;
            lies(L[i].ist, &ist); lies(L[i].min, &mn); lies(L[i].hand, &hand);
            printf("Luefter %d: %ld bis %ld U/min ab Werk, jetzt %ld, Mindestdrehzahl %ld, %s\n", i + 1, L[i].werk_min, L[i].max_u,
                   ist, mn, hand == 0 ? "Automatik" : hand == 1 ? "von Hand (mbpfan)" : "?");
        }
        if (!nl) printf("Luefter: keiner (kein applesmc)\n");
        if (RAPL[0] && lies(RAPL, &schritte)) printf("Dauerleistung: %.1f W\n", schritte / 1e6);
        else printf("Dauerleistung: nicht regelbar\n");
        if (vorgaben_lesen(&g, &neu))
            printf("Vorgabe %s: steigt ab %.0f C, voll bei %.0f C, Deckel %.0f %%, Not ab %.0f C, %.1f W (Boden %.1f W)\n", g.modus,
                   g.v.t_steigt, g.v.t_voll, g.v.deckel * 100, g.v.t_not, g.v.pl1_modus, g.v.pl1_boden);
        else printf("Vorgabe: keine (/run/leise/klima fehlt)\n");
        snprintf(p, sizeof p, "%s/run/boskoop-klima/stand", W);
        if (access(p, R_OK) == 0) printf("Dienst laeuft (Stand: %s)\n", p);
        return nt && nl ? 0 : 1;
    }

    if (!nt || !nl) {
        fprintf(stderr, "boskoop-klima: %s gefunden, ohne geht es nicht\n", !nt ? "keinen Prozessor-Fuehler" : "keinen Luefter");
        return 2;
    }
    if (!vorgaben_lesen(&g, &neu)) {
        fprintf(stderr, "boskoop-klima: /run/leise/klima fehlt (Klima ist fuer diesen Mac nicht eingeschaltet)\n");
        return 0;
    }
    snprintf(p, sizeof p, "%s/run/boskoop-klima", W);
    mkdir(p, 0755);
    for (i = 0; i < nl; i++) schreib(L[i].werk, L[i].werk_min);
    signal(SIGTERM, signal_da);
    signal(SIGINT, signal_da);
    fprintf(stderr, "boskoop-klima: %d Fuehler, %d Luefter (%ld bis %ld U/min), Leistung %s, Modus %s\n", nt, nl, L[0].werk_min,
            L[0].max_u, RAPL[0] ? "regelbar" : "nicht regelbar", g.modus);

    pause.tv_sec = takt / 1000;
    pause.tv_nsec = (takt % 1000) * 1000000L;
    davor = sekunden() - takt / 1000.0;
    while (!ende) {
        int da = vorgaben_lesen(&g, &neu);
        if (!da) break;                                   /* "leise" hat Klima abgeschaltet */
        if (neu && z.bereit) { klima_neue_vorgabe(&g.v, &z); memset(&netz, 0, sizeof netz); }
        jetzt = sekunden();
        dt = getenv("KLIMA_SCHRITTE") ? 2.0 : jetzt - davor;        /* im Test: feste Schrittweite */
        if (dt > 10) dt = 10;                             /* nach dem Aufwachen nicht alles auf einmal */
        davor = jetzt;
        if (!temperatur(&t)) {
            if (++blind >= 5) { fprintf(stderr, "boskoop-klima: keine Temperatur lesbar\n"); aufraeumen(&g); return 3; }
        } else {
            blind = 0;
            p_ist = verbrauch(dt);
            klima_schritt(&g.v, &z, t, dt, p_ist);
            {
                double strom, grenze;
                int soll_laden = netz_lesen(&strom) && netz_laden;
                grenze = klima_netz_schritt(&g.v, &netz, soll_laden, strom, dt, p_ist);
                if (grenze > 0 && grenze < z.pl1) pl1_jetzt = grenze;
                else pl1_jetzt = z.pl1;
            }
            if (!luefter_stellen(z.anteil, dt)) {
                fprintf(stderr, "boskoop-klima: der Luefter folgt nicht\n");
                aufraeumen(&g);
                return 4;
            }
            leistung_stellen(&g.v, pl1_jetzt);
            stand_schreiben(&g, &z, t);
        }
        if (schritte && ++n >= schritte) break;
        nanosleep(&pause, NULL);
    }
    aufraeumen(&g);
    return 0;
}
