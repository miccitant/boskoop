/* boskoop-Bildschirmschoner "Alte Sorten": alte Linux-Fenster von ungefaehr 1996, jedes in den Farben einer alten
   Apfelsorte, gefilmt wie im Kino: erst eine Nahaufnahme mit riesigen Pixeln, dann das ganze Fenster.

   Regeln (Michael, 29. und 30.12.2026): Pixel sind quadratisch und exakt, kein Hintergrund, sparsam, ruhige Bewegung,
   Mauszeiger auf das Pixel genau; dabei so edel wie moeglich.

   - Jedes alte Pixel ist ein Quadrat aus genau M x M echten Pixeln (Totale: M = N, Nahaufnahme: M = 3 N). Nichts wird
     gedreht, gekippt oder geglaettet; jede Farbe ist einer von zwoelf festen Toenen der Sorte.
   - Die Kamera faehrt in Schritten von genau einem echten Pixel, im Takt des Bildschirms (Present-Erweiterung). In der
     Totale rollt sie aus und bleibt stehen; dann wird fast nichts mehr uebertragen.
   - Der Ausschnitt liegt fertig vergroessert als Pixmap beim X-Server. Ein Kameraschritt ist eine einzige Kopie
     (XCopyArea); steht die Kamera, wird nur das Stueck kopiert, das sich geaendert hat. Dazwischen schlaeft das Programm,
     bis wirklich etwas geschieht. Kein OpenGL, kein GTK, kein Python.

   xfce4-screensaver startet das Programm mit XSCREENSAVER_WINDOW=<Fenster>. Zum Ausprobieren:
       boskoop-alte-sorten --fenster [--vollbild] [--nur NAME] [--standbild] [--keim N] [--nacht] [--zeigen]
       boskoop-alte-sorten --bild aus.ppm [--groesse 1280x800] [--nur NAME] [--nah|--totale] [--sekunde 8] [--bilder 1]
   Aufbau: zeichnen.h (Leinwand), farben.h (Apfelsorten), fenster.h (die Fenster), schrift.h (Schriften). */
#define _GNU_SOURCE
#include <fcntl.h>
#include <poll.h>
#include <signal.h>
#include <sys/prctl.h>
#include <time.h>
#include <unistd.h>

#include <X11/Xatom.h>
#include <X11/Xlib.h>
#include <X11/Xutil.h>
#include <X11/extensions/Xpresent.h>
#include <X11/extensions/Xrandr.h>
#include <X11/extensions/dpms.h>

#include "zeichnen.h"
#include "farben.h"
#include "fenster.h"

#define TAKT 60                         /* kleinste Zeiteinheit: ein Tick = 1/60 s */
#define AUFBAU 1.7f                     /* Sekunden, in denen ein Bild Pixel fuer Pixel entsteht */
#define ABBAU 1.3f                      /* und vergeht */
#define LEER 0.35f                      /* Schwarz dazwischen */
#define NAH_DAUER 12.5f
#define TOTALE_DAUER 23.0f
#define STANDBILD 36                    /* Sekunden je Bild bei "Bewegung reduzieren" */

static Display *dpy;
static Window win;
static Pixmap lager;                    /* der fertig vergroesserte Ausschnitt */
static GC gc;
static int breite = 1280, hoehe = 800, N = 4;
static uint8_t *foto;                   /* statt lager, wenn in eine Datei gemalt wird */

/* ---- Der Ausschnitt der Leinwand, der im Lager liegt, und die Kamera ---- */
static struct {
    int nah, M;                         /* Nahaufnahme?, echte Pixel je Feld */
    int x, y, b, h;                     /* Ausschnitt in Feldern; darf ueber die Leinwand hinausragen (dort Schwarz) */
    int sx, sy, sx0, sy0, rx, ry;       /* wo das Lager am Bildschirm liegt (echte Pixel), Anfang, Richtung */
    int ticks, q, gerade, ausrollen;    /* vergangene Ticks; Ticks je Pixel; Pixel mit vollem Tempo, danach ausrollend */
    float dauer;
} blick;

/* ---- Rechtecke sammeln und auf einmal abschicken ---- */
static XRectangle sammel[ANZ(farbe)][256];
static int gesammelt[ANZ(farbe)];
static int sx0, sy0, sx1, sy1;          /* was sich im Lager geaendert hat */
static void abschicken(int c)
{
    if (foto) {
        int pb = blick.b * blick.M, ph = blick.h * blick.M;
        for (int i = 0; i < gesammelt[c]; i++) {
            XRectangle r = sammel[c][i];
            for (int y = GROESSER(r.y, 0); y < r.y + r.height && y < ph; y++)
                for (int x = GROESSER(r.x, 0); x < r.x + r.width && x < pb; x++)
                    for (int k = 0; k < 3; k++) foto[(y * pb + x) * 3 + k] = farbe[c] >> (16 - 8 * k) & 255;
        }
    } else if (gesammelt[c]) {
        XSetForeground(dpy, gc, farbe[c]);
        XFillRectangles(dpy, lager, gc, sammel[c], gesammelt[c]);
    }
    gesammelt[c] = 0;
}
static void alles_abschicken(void) { for (int c = 0; c < ANZ(farbe); c++) if (gesammelt[c]) abschicken(c); }
static void kasten(int x, int y, int b, int h, int c)           /* in echten Pixeln der Leinwand */
{
    x -= blick.x * blick.M, y -= blick.y * blick.M;
    if (x + b <= 0 || y + h <= 0 || x >= blick.b * blick.M || y >= blick.h * blick.M) return;
    sx0 = KLEINER(sx0, x), sy0 = KLEINER(sy0, y), sx1 = GROESSER(sx1, x + b), sy1 = GROESSER(sy1, y + h);
    sammel[c][gesammelt[c]++] = (XRectangle){x, y, b, h};
    if (gesammelt[c] == ANZ(sammel[0])) abschicken(c);
}

/* ---- Was gerade zu sehen ist ---- */
static const Fenster *F;
static uint8_t gezeigt[MAXH][MAXB];
static uint16_t schwelle[MAXH][MAXB];
static Leinwand anhang = {.ox = 32, .oy = 32};      /* Zeiger und was er zieht; Spitze liegt bei ox, oy */
enum { kasten_x0 = 0, kasten_x1 = 64, kasten_y0 = 0, kasten_y1 = 64 };     /* mehr Platz braucht keiner (Spielkarte: 25 x 36) */
static int anhang_x, anhang_y, anhang_da;
static int felder_b, felder_h;                                  /* Leinwand dieses Fensters samt Rand, in Feldern */

/* Ueberblendung: eine gerasterte Front laeuft ueber das Bild. Ihre Kante glueht: erst der tiefe, dann der leuchtende
   Akzent der Sorte, dann das fertige Pixel. */
enum { FRONT = 1000, GLUT1 = 70, GLUT2 = 150 };
static float bau;                                               /* 0 leer .. 1 fertig */
static int baut_ab, front;
static int stufe(int x, int y)                                  /* 0 schwarz, 1 tief, 2 leuchtend, 3 fertig */
{
    int d = baut_ab ? schwelle[y][x] - (FRONT + GLUT2 - front) + GLUT2 : front - schwelle[y][x];
    return d <= 0 ? 0 : d <= GLUT1 ? 1 : d <= GLUT2 ? 2 : 3;
}
static inline int ton(int x, int y)
{
    int c = flaeche.z[y][x];
    if (!c || front >= FRONT + GLUT2) return c;
    static const uint8_t T[] = {0, TIEF, AKZENT};
    int s = stufe(x, y);
    return s == 3 ? c : s ? (c - 1) / TOENE * TOENE + T[s] : NICHTS;
}

static void schwellen(void)                                     /* Reihenfolge, in der die Pixel kommen und gehen */
{
    int art = zuf(6), x0 = GROESSER(blick.x, 0), y0 = GROESSER(blick.y, 0), x1 = KLEINER(blick.x + blick.b, felder_b),
        y1 = KLEINER(blick.y + blick.h, felder_h), b = x1 - x0, h = y1 - y0;
    float weit = hypotf(b, h) / 2;
    memset(schwelle, 0, sizeof schwelle);
    for (int y = y0; y < y1; y++) for (int x = x0; x < x1; x++) {
        int l = x - x0, r = x1 - 1 - x, o = y - y0;
        float u = art == 0 ? l / (float)b : art == 1 ? r / (float)b : art == 2 ? (l + o) / (float)(b + h) : art == 3 ? (r + o) / (float)(b + h)
                : hypotf(l - b / 2.0f, o - h / 2.0f) / weit;
        schwelle[y][x] = 1 + (int)(u * 620 + bayer(x, y) * 5.9f);
    }
}

/* Leinwand mit dem vergleichen, was schon gezeigt wird, und nur den Unterschied malen. Liefert, ob etwas neu ist. */
static int auffrischen(void)
{
    int neu = 0, M = blick.M;
    static Leinwand frisch;
    int ax = 0, ay = 0, da = buehne.da && F->dreh;

    if (da) {                                                   /* Zeiger zusammensetzen */
        ax = (int)lroundf((buehne.x + RAND) * M), ay = (int)lroundf((buehne.y + RAND) * M);
        frisch.ox = anhang.ox, frisch.oy = anhang.oy;
        memset(frisch.z, 0, kasten_y1 * sizeof frisch.z[0]);
        ziel = &frisch;
        if (last) {
            ziel->ox -= last_dx, ziel->oy -= last_dy;
            last();
            ziel->ox += last_dx, ziel->oy += last_dy;
        }
        bild(-buehne.form->sx, -buehne.form->sy, buehne.form->bild);
        ziel = &flaeche;
    }
    int bewegt = da != anhang_da || (da && (ax != anhang_x || ay != anhang_y || memcmp(frisch.z, anhang.z, kasten_y1 * sizeof frisch.z[0])));
    static int war = -1;
    if (front * 2 + baut_ab != war) bewegt = 1;
    war = front * 2 + baut_ab;

    /* Felder unter dem alten Zeiger gelten als unbekannt, wenn er sich bewegt oder darunter etwas neu ist */
#define UNTER(tun) for (int j = kasten_y0; j < kasten_y1; j++) for (int i = kasten_x0; i < kasten_x1; i++) if (anhang.z[j][i]) \
        for (int v = 0; v < 2; v++) for (int u = 0; u < 2; u++) { \
            int x = (anhang_x + (i - anhang.ox) * M + u * (M - 1)) / M, y = (anhang_y + (j - anhang.oy) * M + v * (M - 1)) / M; \
            if (x >= 0 && y >= 0 && x < felder_b && y < felder_h) { tun; } }
    if (anhang_da && !bewegt) {
        int darunter = 0;
        UNTER(darunter |= gezeigt[y][x] != ton(x, y))
        bewegt = darunter;
    }
    if (anhang_da && bewegt) UNTER(gezeigt[y][x] = UNBEKANNT)

    int von = GROESSER(blick.x, 0), bis = KLEINER(blick.x + blick.b, felder_b), fertig = front >= FRONT + GLUT2;
    for (int y = GROESSER(blick.y, 0); y < KLEINER(blick.y + blick.h, felder_h); y++) {
        if (fertig && !memcmp(gezeigt[y] + von, flaeche.z[y] + von, bis - von)) continue;
        for (int x = von; x < bis;) {
            int c = ton(x, y), x0 = x;
            if (c == gezeigt[y][x]) { x++; continue; }
            while (x < bis && gezeigt[y][x] != c && ton(x, y) == c) gezeigt[y][x++] = c;
            kasten(x0 * M, y * M, (x - x0) * M, M, c);
            neu = 1;
        }
    }
    alles_abschicken();

    if (da && bewegt) {
        memcpy(anhang.z, frisch.z, kasten_y1 * sizeof frisch.z[0]);
        anhang_x = ax, anhang_y = ay;
        for (int j = kasten_y0; j < kasten_y1; j++) for (int i = kasten_x0; i < kasten_x1; i++) {
            int c = anhang.z[j][i], i0 = i;
            if (!c) continue;
#define ZX(k) (ax + ((k) - anhang.ox) * M)
            int py = ay + (j - anhang.oy) * M, fy = (py + M / 2) / M;
#define SEHBAR(k) (ZX(k) >= 0 && py >= 0 && (ZX(k) + M / 2) / M < felder_b && fy < felder_h && (fertig || stufe((ZX(k) + M / 2) / M, fy) == 3))
            if (!SEHBAR(i)) continue;
            while (i + 1 < kasten_x1 && anhang.z[j][i + 1] == c && SEHBAR(i + 1)) i++;
            kasten(ZX(i0), py, (i - i0 + 1) * M, M, c);
        }
        alles_abschicken();
    }
    anhang_da = da;
    return neu || bewegt;
}

/* ---- Ablauf ---- */
static int ruhig, grob = 1;                                     /* grob: 2 auf Rechnern, die 60 Bilder/s nicht schaffen */
static int tick, faellig_bild, gemalt;                                  /* seit das Fenster da ist; wann die Leinwand neu zu malen ist */
static const char *nur;
static int nur_art = -1;                                        /* 0 nur Totale, 1 nur Nahaufnahme */

static int maus_faehrt(void) { return buehne.da && buehne.dauer > 0 && zeit < buehne.t0 + buehne.dauer; }

static int geschichte(float dt)                                 /* liefert, ob sich auf der Leinwand etwas tut */
{
    int neu = 0;
    zeit += dt;
    for (int i = 0; F->dreh && zeit >= buehne.bis && i < 64; i++) {
        maus_schritt();                                         /* genau am Ziel stehen, bevor es weitergeht */
        if (buehne.dauer > 0 && zeit >= buehne.t0 + buehne.dauer) buehne.x = buehne.x1, buehne.y = buehne.y1;
        if (F->schritt) F->schritt();
        F->dreh();
        neu = 1;
    }
    maus_schritt();
    if (F->schritt) F->schritt();
    return neu;
}

static void male(void)
{
    memset(flaeche.z, 0, sizeof flaeche.z);
    satz = F->sorte;
    F->bild();
    if (F->etikett) etikett(F->b, F->h, F->sorte);
    satz = F->sorte;
}

static void lager_neu(void)
{
    int b = blick.b * blick.M, h = blick.h * blick.M;
    if (foto || !dpy) {
        free(foto);
        foto = calloc((size_t)b * h, 3);
        return;
    }
    if (lager) XFreePixmap(dpy, lager);
    lager = XCreatePixmap(dpy, win, b, h, DefaultDepth(dpy, DefaultScreen(dpy)));
    XSetForeground(dpy, gc, 0);
    XFillRectangle(dpy, lager, gc, 0, 0, b, h);
}

/* Weg der Kamera in echten Pixeln nach t Ticks: gleichmaessig ein Pixel alle q Ticks, dann sanft ausrollend bis zum Halt */
static int weg(int t)
{
    if (t <= blick.gerade * blick.q) return t / blick.q;
    if (!blick.ausrollen) return blick.gerade;
    float k = KLEINER(1, (t - blick.gerade * blick.q) / (2.0f * blick.ausrollen * blick.q));
    return blick.gerade + (int)(blick.ausrollen * (1 - (1 - k) * (1 - k)) + 0.001f);
}

static void einstellung(int nah)                                /* neue Kameraeinstellung auf dasselbe Fenster */
{
    int schnell = N >= 6 ? 1 : 2, tempo = TAKT / schnell;
    memset(&blick, 0, sizeof blick);
    blick.nah = nah;
    blick.q = schnell;
    if (nah) {
        int M = blick.M = 3 * N, sb = (breite + M - 1) / M, sh = (hoehe + M - 1) / M;
        const Nah *a = F->nah + zuf(F->nah[1].b ? 2 : 1);
        blick.dauer = NAH_DAUER;
        blick.gerade = (int)(NAH_DAUER * tempo);
        int lang = blick.gerade / M + 2, um = zuf(2) ? 1 : -1;
        blick.rx = -a->rx * um, blick.ry = -a->ry * um;         /* Kamera nach rechts = Bild nach links */
        blick.b = sb + (a->rx ? lang : 1), blick.h = sh + (a->ry ? lang : 1);
        blick.x = RAND + a->b - blick.b / 2, blick.y = RAND + a->h - blick.h / 2;
        blick.sx0 = blick.rx > 0 ? breite - blick.b * M : 0, blick.sy0 = blick.ry > 0 ? hoehe - blick.h * M : 0;
        if (!a->ry) blick.sy0 = (hoehe - blick.h * M) / 2;
        if (!a->rx) blick.sx0 = (breite - blick.b * M) / 2;
    } else {
        blick.M = N, blick.b = felder_b, blick.h = felder_h;
        blick.dauer = TOTALE_DAUER;
        int fh = F->h + (F->etikett ? ETIKETT : 0), frei = GROESSER(breite - F->b * N, 0), strecke = KLEINER(frei * 0.62f, tempo * 12);
        int spiel = (frei - strecke) / 2;
        blick.ausrollen = KLEINER(strecke / 2, (int)(tempo * 2.6f));
        blick.gerade = strecke - blick.ausrollen;
        blick.rx = ruhig || strecke < 8 ? 0 : zuf(2) ? 1 : -1;
        blick.sx0 = frei / 2 - blick.rx * strecke / 2 + (blick.rx ? (int)zufz(-spiel * 0.4f, spiel * 0.4f) : 0) - RAND * N;
        blick.sy0 = (hoehe - fh * N) / 2 - RAND * N;
    }
    blick.sx = blick.sx0, blick.sy = blick.sy0;
    lager_neu();
    memset(gezeigt, NICHTS, sizeof gezeigt);
    anhang_da = gemalt = 0;
    bau = front = baut_ab = 0;
    faellig_bild = 0;
    schwellen();
}

static void naechstes(void)
{
    static int folge[REIHUM], stelle = REIHUM, seit;
    const Fenster *alt = F;
    if (F && blick.nah && nur_art < 0) { einstellung(0); return; }
    if (stelle == REIHUM) {
        for (int i = 0; i < REIHUM; i++) folge[i] = i;
        do mischen(folge, REIHUM); while (FENSTER + folge[0] == alt);
        stelle = 0;
    }
    time_t jetzt = time(NULL);
    struct tm *heute = localtime(&jetzt);
    int stunde = heute->tm_hour, fest = heute->tm_mon == 0 && heute->tm_mday == 24;
    if (++seit > (fest ? 1 : 4) && !zuf(fest ? 3 : 14)) F = FENSTER + REIHUM, seit = -20;       /* wer Glueck hat, sieht es */
    else F = FENSTER + folge[stelle++];
    if (nur) for (int i = 0; i < ANZ(FENSTER); i++) if (!strcmp(FENSTER[i].name, nur)) F = FENSTER + i;
    memset(&Z, 0, sizeof Z);
    memset(&buehne, 0, sizeof buehne);
    buehne.form = &PFEIL;
    buehne.eile = 1;
    last = NULL;
    zeit = 0;
    tick = 0;
    satz = F->sorte;
    farben_setzen(nacht || stunde >= 22 || stunde < 6 ? 0.80 : 1);
    felder_b = F->b + 2 * RAND, felder_h = F->h + (F->etikett ? ETIKETT : 0) + 2 * RAND;
    if (F->dreh) F->dreh();                                     /* Anfangszustand herstellen */
    einstellung(nur_art >= 0 ? nur_art : !ruhig);
}

/* n Ticks weiter. Liefert, was zu zeigen ist: 0 nichts, 1 nur Geaendertes, 2 die Kamera hat sich bewegt, 3 alles. */
static int schritt(int n)
{
    float dt = n / (float)TAKT;
    blick.ticks += n, tick += n;
    float alter = blick.ticks / (float)TAKT;
    if (alter >= blick.dauer + LEER) {
        naechstes();
        return 3;
    }
    static int mx, my, fuhr;                                    /* wo der Zeiger beim letzten Malen stand */
    int x = blick.sx, y = blick.sy, w = weg(blick.ticks), neu = !gemalt;
    blick.sx = blick.sx0 + blick.rx * w, blick.sy = blick.sy0 + blick.ry * w;
    float b = alter < AUFBAU ? alter / AUFBAU : alter > blick.dauer - ABBAU ? (blick.dauer - alter) / ABBAU : 1;
    b = b < 0 ? 0 : b;
    bau = b;
    baut_ab = alter > blick.dauer / 2;
    front = bau >= 1 ? FRONT + GLUT2 : (int)((FRONT + GLUT2) * (0.35f * bau + 0.65f * bau * bau * (3 - 2 * bau)));
    if (zeit > 0 || bau > 0.5f) neu |= geschichte(dt);
    int faehrt = maus_faehrt();                                 /* der Inhalt kennt den Zeiger nur auf Felder genau */
    if (F->maus && (faehrt ? MX != mx || MY != my : fuhr)) neu = 1;
    if (F->laufend && tick >= faellig_bild) neu = 1;
    fuhr = faehrt;
    sx0 = sy0 = 1 << 20, sx1 = sy1 = 0;
    if (neu) {
        faellig_bild = tick + F->laufend;
        mx = MX, my = MY, gemalt = 1;
        male();
    }
    auffrischen();
    return x != blick.sx || y != blick.sy ? 2 : sx1 > 0;
}

/* Welches Stueck vom Lager auf den Bildschirm muss (x0, y0, x1, y1). Bei einem Kameraschritt in der Totale genuegt das
   Fenster samt einem Pixel Rand; der leere Streifen darum kommt nur mit, soweit gerade oder eben noch der Zeiger
   hineinragt. was: siehe schritt() */
static int zu_zeigen(int was, int r[4])
{
    static int alt[4];
    int M = blick.M, k[4] = {0, 0, blick.b * M, blick.h * M}, z[4] = {k[2], k[3], 0, 0};
    if (anhang_da) z[0] = anhang_x - 14 * M, z[1] = anhang_y - 16 * M, z[2] = anhang_x + 28 * M, z[3] = anhang_y + 38 * M;
    if (was == 1) k[0] = sx0, k[1] = sy0, k[2] = sx1, k[3] = sy1;
    else if (was == 2 && !blick.nah) {
        k[0] = k[1] = RAND * M - 1, k[2] -= RAND * M - 1, k[3] -= RAND * M - 1;
        for (int i = 0; i < 4; i++) k[i] = i < 2 ? KLEINER(k[i], KLEINER(z[i], alt[i])) : GROESSER(k[i], GROESSER(z[i], alt[i]));
    }
    memcpy(alt, z, sizeof alt);
    r[0] = GROESSER(GROESSER(k[0], 0), -blick.sx), r[1] = GROESSER(GROESSER(k[1], 0), -blick.sy);
    r[2] = KLEINER(KLEINER(k[2], blick.b * M), breite - blick.sx), r[3] = KLEINER(KLEINER(k[3], blick.h * M), hoehe - blick.sy);
    return r[2] > r[0] && r[3] > r[1];
}

/* Wie viele Ticks lang nichts geschieht: so lange darf geschlafen werden */
static int ruhe(void)
{
    float alter = blick.ticks / (float)TAKT;
    int n = 30, t = blick.ticks;
    if (alter >= blick.dauer) n = GROESSER(1, (int)ceilf((blick.dauer + LEER - alter) * TAKT));
    else {
        if (bau < 1) n = 2;
        else n = KLEINER(n, (int)ceilf((blick.dauer - ABBAU - alter) * TAKT));
        if (F->dreh && zeit > 0) n = KLEINER(n, (int)ceilf((buehne.bis - zeit) * TAKT));
        if (F->laufend) n = KLEINER(n, faellig_bild - tick);
        if (maus_faehrt()) n = 1;
        if (n > 1) for (int i = 1, w = weg(t); i < n; i++) if (weg(t + i) != w) n = i;
    }
    return GROESSER(n, grob);
}

static double skala = 1;                                        /* Bildschirmpixel je X-Pixel; nicht 1, wenn die Anzeige umrechnet */
static void masse(int b, int h)
{
    breite = GROESSER(b, 1), hoehe = GROESSER(h, 1);
    N = KLEINER(breite / 300, hoehe / 190);                     /* so gross, dass Platz zum Wandern bleibt */
    if (N < 1) N = 1;
    for (int n = N; n * 3 > N * 2; n--)                         /* auch am umgerechneten Bildschirm ganze Pixel je Feld */
        if (fabs(n * skala - lround(n * skala)) < 0.01) { N = n; break; }
}

/* ---- X11 ---- */
static int regler_bewegung(void)                                /* XSETTINGS: Gtk/EnableAnimations; 1, wenn unklar */
{
    char name[32];
    snprintf(name, sizeof name, "_XSETTINGS_S%d", DefaultScreen(dpy));
    Window w = XGetSelectionOwner(dpy, XInternAtom(dpy, name, False));
    Atom eigen = XInternAtom(dpy, "_XSETTINGS_SETTINGS", False), typ;
    unsigned long n = 0, rest;
    unsigned char *d = NULL;
    int form, an = 1;
    if (!w || XGetWindowProperty(dpy, w, eigen, 0, 65536, False, eigen, &typ, &form, &n, &rest, &d) || !d) return 1;
    static const char S[] = "Gtk/EnableAnimations";
    if (form == 8 && n > 12 && d[0] == 0)                       /* Wert steht nach Name (auf 4 gerundet) und Nummer */
        for (unsigned long i = 12; i + sizeof S + 8 <= n; i++)
            if (!memcmp(d + i, S, sizeof S - 1) && d[i - 4] == 0 && d[i - 2] == sizeof S - 1) an = d[i + 24] != 0;
    XFree(d);
    return an;
}

/* "Mehr Platz" in den Anzeige-Einstellungen: X zeichnet z. B. 2880 Pixel, der Bildschirm zeigt sie auf 2560. */
static double skala_lesen(void)
{
    int x = 0, y = 0, b, a;
    Window w;
    double s = 1;
    if (!XRRQueryExtension(dpy, &a, &b)) return 1;
    XTranslateCoordinates(dpy, win, DefaultRootWindow(dpy), 0, 0, &x, &y, &w);
    XRRScreenResources *r = XRRGetScreenResourcesCurrent(dpy, DefaultRootWindow(dpy));
    for (int i = 0; r && i < r->ncrtc; i++) {
        XRRCrtcInfo *c = XRRGetCrtcInfo(dpy, r, r->crtcs[i]);
        XRRCrtcTransformAttributes *t = NULL;
        if (c && c->mode && x >= c->x && y >= c->y && x < c->x + (int)c->width && y < c->y + (int)c->height
            && XRRGetCrtcTransform(dpy, r->crtcs[i], &t) && t) {
            double m = XFixedToDouble(t->currentTransform.matrix[0][0]);
            if (m > 0.1 && m < 10) s = 1 / m;
        }
        if (t) XFree(t);
        if (c) XRRFreeCrtcInfo(c);
    }
    if (r) XRRFreeScreenResources(r);
    return s;
}

static void zeigen(int was)
{
    int r[4];
    if (zu_zeigen(was, r)) XCopyArea(dpy, lager, win, gc, r[0], r[1], r[2] - r[0], r[3] - r[1], blick.sx + r[0], blick.sy + r[1]);
}

/* xfce4-screensaver haelt den Schoner an (SIGSTOP), sobald der Bildschirm sich abschaltet, setzt ihn aber nicht fort,
   wenn er wieder angeht (gs-manager.c, deepsleep_idle, 4.18.3). Dann stuende das letzte Bild fuer immer. Darum passt
   ein winziger Kindprozess auf: Schoner angehalten, Bildschirm aber an -> SIGCONT. */
static void weckdienst(void)
{
    pid_t eltern = getpid();
    if (fork()) return;
    prctl(PR_SET_PDEATHSIG, SIGKILL);
    prctl(PR_SET_NAME, "alte-sorten-weck");
    setsid();
    int null = open("/dev/null", O_RDWR);                       /* Ausgaben nicht erben: daran erkennt */
    for (int i = 0; i < 3; i++) dup2(null, i);                  /* xfce4-screensaver, dass der Schoner fertig ist */
    char pfad[32], zeile[512];
    snprintf(pfad, sizeof pfad, "/proc/%d/stat", eltern);
    for (; getppid() == eltern; sleep(2)) {
        FILE *f = fopen(pfad, "re");
        if (!f) _exit(0);
        size_t n = fread(zeile, 1, sizeof zeile - 1, f);
        fclose(f);
        zeile[n] = 0;
        char *p = strrchr(zeile, ')');
        if (!p || p[1] != ' ' || p[2] != 'T') continue;
        Display *d = XOpenDisplay(NULL);
        CARD16 stufe = 0;
        BOOL an = 0;
        int a, b;
        if (d && DPMSQueryExtension(d, &a, &b)) DPMSInfo(d, &stufe, &an);
        if (d) XCloseDisplay(d);
        if ((!an || stufe == DPMSModeOn) && getppid() == eltern) kill(eltern, SIGCONT);
    }
    _exit(0);
}

static double uhrzeit(void)
{
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return t.tv_sec + t.tv_nsec / 1e9;
}

static void ablichten(uint8_t *aus)
{
    int pb = blick.b * blick.M, ph = blick.h * blick.M, von = GROESSER(0, -blick.sx), bis = KLEINER(pb, breite - blick.sx);
    memset(aus, 0, (size_t)breite * hoehe * 3);
    for (int y = GROESSER(0, -blick.sy); y < ph && y + blick.sy < hoehe && bis > von; y++)
        memcpy(aus + ((size_t)(y + blick.sy) * breite + blick.sx + von) * 3, foto + ((size_t)y * pb + von) * 3, (bis - von) * 3);
}

static int bild_datei(const char *datei, float sekunde, int bilder, int je)
{
    uint8_t *aus = malloc((size_t)breite * hoehe * 3);
    FILE *f = strcmp(datei, "-") ? fopen(datei, "wb") : stdout;
    if (!f) return perror(datei), 1;
    naechstes();
    for (int i = 0; i < (int)(sekunde * TAKT); i++) schritt(1);
    while (bilder--) {
        for (int i = 0; i < je; i++) schritt(1);
        ablichten(aus);
        fprintf(f, "P6\n%d %d\n255\n", breite, hoehe);
        fwrite(aus, 3, (size_t)breite * hoehe, f);
    }
    return fclose(f) != 0;
}

#ifndef PRUEFEN
int main(int argc, char **argv)
{
    const char *datei = NULL, *fremd = getenv("XSCREENSAVER_WINDOW"), *sprache = NULL;
    int eigenes = 0, vollbild = 0, standbild = 0, bericht = 0, bilder = 1, je = 2;
    float sekunde = 8;
    keim ^= (uint64_t)time(NULL) * 0x9E3779B97F4A7C15ull ^ (uint64_t)getpid() << 32;
    for (int i = 0; i < 3 && (!sprache || !*sprache); i++) sprache = getenv((const char *[]){"LC_ALL", "LC_MESSAGES", "LANG"}[i]);
    deutsch = sprache && !strncmp(sprache, "de", 2);
    for (int i = 1; i < argc; i++) {
        const char *a = argv[i], *w = i + 1 < argc ? argv[i + 1] : "";
        if (!strcmp(a, "--fenster")) eigenes = 1;
        else if (!strcmp(a, "--vollbild")) eigenes = vollbild = 1;
        else if (!strcmp(a, "--standbild")) standbild = 1;
        else if (!strcmp(a, "--zeigen")) bericht = 1;
        else if (!strcmp(a, "--englisch")) deutsch = 0;
        else if (!strcmp(a, "--deutsch")) deutsch = 1;
        else if (!strcmp(a, "--nacht")) nacht = 1;
        else if (!strcmp(a, "--nah")) nur_art = 1;
        else if (!strcmp(a, "--totale")) nur_art = 0;
        else if (!strcmp(a, "--nur")) nur = w, i++;
        else if (!strcmp(a, "--keim")) keim = 88172645463325252ull + strtoull(w, NULL, 10) * 0x9E3779B97F4A7C15ull, i++;
        else if (!strcmp(a, "--bild")) datei = w, i++;
        else if (!strcmp(a, "--sekunde")) sekunde = atof(w), i++;
        else if (!strcmp(a, "--bilder")) bilder = atoi(w), i++;
        else if (!strcmp(a, "--je")) je = atoi(w), i++;
        else if (!strcmp(a, "--groesse")) { sscanf(w, "%dx%d", &breite, &hoehe); i++; }
        else return fprintf(stderr, "unbekannt: %s\n", a), 2;
    }
    if (!keim) keim = 1;
    if (datei) {
        masse(breite, hoehe);
        return bild_datei(datei, sekunde, bilder, je);
    }

    if (!eigenes && fremd) weckdienst();                        /* vor XOpenDisplay: das Kind erbt keine Verbindung */
    if (!(dpy = XOpenDisplay(NULL))) return fputs("kein Bildschirm\n", stderr), 1;
    int s = DefaultScreen(dpy);
    if (fremd && !eigenes) win = strtoul(fremd, NULL, 0);
    if (!win) {
        eigenes = 1;
        win = XCreateSimpleWindow(dpy, RootWindow(dpy, s), 0, 0, 1280, 800, 0, 0, 0);
        XStoreName(dpy, win, "Alte Sorten");
        if (vollbild) {
            Atom v = XInternAtom(dpy, "_NET_WM_STATE_FULLSCREEN", False);
            XChangeProperty(dpy, win, XInternAtom(dpy, "_NET_WM_STATE", False), XA_ATOM, 32, PropModeReplace, (void *)&v, 1);
            Pixmap leer = XCreateBitmapFromData(dpy, win, "", 1, 1);
            XColor k = {0};
            XDefineCursor(dpy, win, XCreatePixmapCursor(dpy, leer, leer, &k, &k, 0, 0));
        }
        XMapWindow(dpy, win);
    }
    XSelectInput(dpy, win, StructureNotifyMask | ExposureMask | (eigenes ? KeyPressMask : 0));
    XSetWindowBackground(dpy, win, 0);
    XClearWindow(dpy, win);
    gc = XCreateGC(dpy, win, 0, NULL);
    XSetGraphicsExposures(dpy, gc, False);
    XWindowAttributes wa;
    XGetWindowAttributes(dpy, win, &wa);
    skala = skala_lesen();
    masse(wa.width, wa.height);
    ruhig = standbild || !regler_bewegung();

    int code, ev, er, present = XPresentQueryExtension(dpy, &code, &ev, &er) && !ruhig;
    if (present) XPresentSelectInput(dpy, win, PresentCompleteNotifyMask);

    naechstes();

    uint64_t msc0 = 0, ust0 = 0, letzt = 0, soll = 0;
    double hz = 60, vorher = uhrzeit(), bericht_ab = vorher;
    int teiler = 0, stumm = 0, spaet = 0, bilder_ = 0, wach = 0, ganz = 0;
    if (present) XPresentNotifyMSC(dpy, win, 0, 0, 1, 0);
    for (;;) {
        int dran = 0, n = 1;
        if (ruhig) {                                            /* ein stilles Bild, sonst schlafen */
            for (int i = 0; i < 9 * TAKT; i++) geschichte(1.0f / TAKT);
            buehne.da = 0;
            bau = 1, baut_ab = 0, front = FRONT + GLUT2;
            male();
            XClearWindow(dpy, win);
            auffrischen();
            zeigen(3);
        } else n = ruhe();
        double ende = uhrzeit() + (ruhig ? STANDBILD : n / (double)TAKT + 0.5);
        if (present && teiler) {
            soll = letzt + (uint64_t)n * teiler;
            XPresentNotifyMSC(dpy, win, 0, soll, 0, 0);
        }
        while (!dran) {
            while (XPending(dpy)) {
                XEvent e;
                XNextEvent(dpy, &e);
                if (e.type == ConfigureNotify && (e.xconfigure.width != breite || e.xconfigure.height != hoehe)) {
                    skala = skala_lesen();
                    masse(e.xconfigure.width, e.xconfigure.height);
                    F = NULL;
                    naechstes();
                    XClearWindow(dpy, win);
                    dran = ruhig;
                } else if (e.type == Expose) zeigen(3);
                else if (e.type == DestroyNotify) return 0;
                else if (e.type == KeyPress && XLookupKeysym(&e.xkey, 0) == 0xff1b) return 0;
                else if (e.type == GenericEvent && present && e.xcookie.extension == code && XGetEventData(dpy, &e.xcookie)) {
                    XPresentCompleteNotifyEvent *p = e.xcookie.data;
                    if (e.xcookie.evtype == PresentCompleteNotify && p->kind == PresentCompleteKindNotifyMSC) {
                        if (!teiler) {                          /* Bildwiederholrate messen: 12 Bilder abwarten */
                            if (msc0 && p->msc > msc0 && p->ust > ust0) {
                                hz = (p->msc - msc0) * 1e6 / (p->ust - ust0);
                                if (hz < 20 || hz > 400) hz = 60;
                                teiler = GROESSER(1, (int)lround(hz / TAKT));
                                letzt = p->msc;
                                dran = 1, n = 1;
                            } else XPresentNotifyMSC(dpy, win, 0, p->msc + 12, 0, 0);
                            msc0 = p->msc, ust0 = p->ust;
                        } else if (p->msc >= soll) {
                            /* verpasste Bilder nachholen, damit das Tempo stimmt; nach einer langen Pause aber nicht springen */
                            n = KLEINER(GROESSER(1, (int)((p->msc - letzt) / teiler)), n + 3);
                            static int zaehler, zu_spaet;
                            zu_spaet += p->msc > soll, spaet += p->msc > soll;
                            if (++zaehler == 240) grob = zu_spaet > 80 ? 2 : grob, zaehler = zu_spaet = 0;
                            letzt = p->msc;
                            dran = 1, stumm = 0;
                        }
                    }
                    XFreeEventData(dpy, &e.xcookie);
                }
            }
            if (dran) break;
            int uhr = !present || stumm >= 3;                   /* Present schweigt: nach dreimal selbst zaehlen */
            double jetzt = uhrzeit(), warte = (uhr && !ruhig ? vorher + n / (double)TAKT : ende) - jetzt;
            if (warte <= 0) {
                dran = 1;
                if (ruhig) naechstes();
                else if (!uhr) stumm++;
                break;
            }
            struct pollfd p = {ConnectionNumber(dpy), POLLIN, 0};
            XFlush(dpy);
            poll(&p, 1, (int)ceil(warte * 1000));
        }
        if (ruhig) continue;
        double jetzt = uhrzeit();
        vorher = jetzt - vorher > 0.2 + n / (double)TAKT ? jetzt : vorher + n / (double)TAKT;
        int was = schritt(n);
        if (was) zeigen(was);
        XFlush(dpy);
        wach++, bilder_ += was > 0, ganz += was >= 2;
        if (bericht && jetzt - bericht_ab >= 5) {
            struct timespec c;
            clock_gettime(CLOCK_PROCESS_CPUTIME_ID, &c);
            double d = jetzt - bericht_ab;
            printf("%s %s: %.0fx/s wach, %.0f Bilder/s, davon %.0f ganze, verspaetet %d, %.1f Hz, M=%d x %.3f%s, Rechenzeit gesamt %.2f s%s\n", F->name,
                   blick.nah ? "nah" : "total", wach / d, bilder_ / d, ganz / d, spaet, hz, blick.M, skala, grob > 1 ? " grob" : "", c.tv_sec + c.tv_nsec / 1e9,
                   present && stumm < 3 ? "" : " (Uhr)");
            fflush(stdout);
            wach = spaet = bilder_ = ganz = 0, bericht_ab = jetzt;
        }
    }
}
#endif
