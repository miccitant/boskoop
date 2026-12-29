/* boskoop-Bildschirmschoner "Alte Sorten": alte Linux-Fenster von ungefaehr 1996, eines nach dem anderen.

   Regeln (Michael, 29.12.2026): Pixel sind quadratisch und exakt, kein Hintergrund, sparsam, ruhige Bewegung,
   Mauszeiger auf das Pixel genau.

   - Jedes alte Pixel ist ein Quadrat aus genau N x N echten Pixeln. Nichts wird gedreht, gekippt oder geglaettet.
   - Das Fenster wandert je Schritt genau ein echtes Pixel weit, im Takt des Bildschirms (Present-Erweiterung).
     Gleich grosse Schritte in gleichen Abstaenden: das ist die ruhigste Bewegung, die es ohne Zwischenpixel gibt.
   - Das Fenster liegt fertig vergroessert als Pixmap beim X-Server. Ein Schritt ist eine einzige Kopie (XCopyArea);
     neu gemalt werden nur die Felder, die sich geaendert haben. Kein OpenGL, kein GTK, kein Python.

   xfce4-screensaver startet das Programm mit XSCREENSAVER_WINDOW=<Fenster>. Zum Ausprobieren:
       boskoop-alte-sorten --fenster [--vollbild] [--nur NAME] [--standbild] [--takt 30|60] [--keim N] [--zeigen]
       boskoop-alte-sorten --bild aus.ppm [--groesse 1280x800] [--nur NAME] [--sekunde 8] [--bilder 1]
   Aufbau: zeichnen.h (Leinwand), fenster.h (die Fenster), schrift.h (Schriften, erzeugt von schrift-machen.py). */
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
#include "fenster.h"

#define AUFBAU 1.8f                     /* Sekunden, in denen sich ein Fenster Pixel fuer Pixel auf- oder abbaut */
#define LEER 0.5f                       /* Pause dazwischen */
#define STANDBILD 36                    /* Sekunden je Bild bei "Bewegung reduzieren" */

static Display *dpy;
static Window win;
static Pixmap lager;                    /* das fertig vergroesserte Fenster samt schwarzem Rand */
static GC gc;
static int breite = 1280, hoehe = 800, N = 4;
static uint8_t *foto;                   /* statt lager, wenn in eine Datei gemalt wird */
static unsigned long farbe[3];

/* ---- Farbe: OKLCH, gleiche Helligkeit bei jedem Farbton ---- */
static unsigned long pastell(double w)
{
    double L_ = 0.885, C = 0.082, a = C * cos(w), b = C * sin(w);
    double l = pow(L_ + 0.3963377774 * a + 0.2158037573 * b, 3), m = pow(L_ - 0.1055613458 * a - 0.0638541728 * b, 3),
           s = pow(L_ - 0.0894841775 * a - 1.2914855480 * b, 3);
    double f[3] = {4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s, -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
                   -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s};
    unsigned long aus = 0;
    for (int i = 0; i < 3; i++) {
        double v = f[i] <= 0 ? 0 : f[i] >= 1 ? 1 : f[i] <= 0.0031308 ? 12.92 * f[i] : 1.055 * pow(f[i], 1 / 2.4) - 0.055;
        aus = aus << 8 | (unsigned)lround(v * 255);
    }
    return aus;
}

/* ---- Rechtecke sammeln und auf einmal abschicken ---- */
static XRectangle sammel[3][2048];
static int gesammelt[3];
static void abschicken(int c)
{
    if (foto) {
        int pb = MAXB * N, ph = MAXH * N;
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
static void kasten(int x, int y, int b, int h, int c)
{
    sammel[c][gesammelt[c]++] = (XRectangle){x, y, b, h};
    if (gesammelt[c] == 2048) abschicken(c);
}

/* ---- Was gerade zu sehen ist ---- */
static const Fenster *F;
static uint8_t gezeigt[MAXH][MAXB], schwelle[MAXH][MAXB];
static Leinwand anhang = {.ox = 32, .oy = 32};      /* Zeiger und was er zieht; Spitze liegt bei ox, oy */
enum { kasten_x0 = 0, kasten_x1 = 64, kasten_y0 = 0, kasten_y1 = 64 };     /* mehr Platz braucht keiner (Spielkarte: 25 x 36) */
static int anhang_x, anhang_y, anhang_da;
static int felder_b, felder_h;                                  /* Leinwand dieses Fensters samt Rand, in Feldern */

static float bau;                                               /* 0 leer .. 1 fertig */
static int baut_ab;
static inline int sichtbar(int x, int y)
{
    int v = schwelle[y][x];
    return baut_ab ? v >= 250 - (int)(bau * 250) : v < (int)(bau * 250);
}

static void schwellen(void)                                     /* Reihenfolge, in der die Pixel kommen und gehen */
{
    static const int8_t R[4][2] = {{1, 0}, {-1, 0}, {1, 1}, {-1, 1}};
    const int8_t *r = R[zuf(4)];
    for (int y = 0; y < felder_h; y++) for (int x = 0; x < felder_b; x++) {
        float u = r[1] ? ((r[0] > 0 ? x : felder_b - 1 - x) + y) / (float)(felder_b + felder_h)
                       : (r[0] > 0 ? x : felder_b - 1 - x) / (float)felder_b;
        schwelle[y][x] = (int)(u * 160 + bayer(x, y) * 1.4f);
    }
}

/* Leinwand mit dem vergleichen, was schon gezeigt wird, und nur den Unterschied malen. Liefert, ob etwas neu ist. */
static int auffrischen(void)
{
    int neu = 0;
    static Leinwand frisch;
    int ax = 0, ay = 0, da = buehne.da && F->dreh;

    if (da) {                                                   /* Zeiger zusammensetzen */
        ax = (int)lroundf((buehne.x + RAND) * N), ay = (int)lroundf((buehne.y + RAND) * N);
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
    static int baute = -1;
    int stufe = (int)(bau * 250) * 2 + baut_ab;
    if (stufe != baute) bewegt = 1;
    baute = stufe;

    /* Felder unter dem alten Zeiger gelten als unbekannt, wenn er sich bewegt oder darunter etwas neu ist */
#define UNTER(tun) for (int j = kasten_y0; j < kasten_y1; j++) for (int i = kasten_x0; i < kasten_x1; i++) if (anhang.z[j][i]) \
        for (int v = 0; v < 2; v++) for (int u = 0; u < 2; u++) { \
            int x = (anhang_x + (i - anhang.ox) * N + u * (N - 1)) / N, y = (anhang_y + (j - anhang.oy) * N + v * (N - 1)) / N; \
            if (x >= 0 && y >= 0 && x < felder_b && y < felder_h) { tun; } }
    if (anhang_da && !bewegt) {
        int darunter = 0;
        UNTER(darunter |= gezeigt[y][x] != (sichtbar(x, y) ? flaeche.z[y][x] : NICHTS))
        bewegt = darunter;
    }
    if (anhang_da && bewegt) UNTER(gezeigt[y][x] = UNBEKANNT)

    for (int y = 0; y < felder_h; y++) for (int x = bau >= 1 && !memcmp(gezeigt[y], flaeche.z[y], felder_b) ? felder_b : 0; x < felder_b;) {
        int c = sichtbar(x, y) ? flaeche.z[y][x] : NICHTS, x0 = x;
        if (c == gezeigt[y][x]) { x++; continue; }
        while (x < felder_b && gezeigt[y][x] != c && (sichtbar(x, y) ? flaeche.z[y][x] : NICHTS) == c) gezeigt[y][x++] = c;
        kasten(x0 * N, y * N, (x - x0) * N, N, c);
        neu = 1;
    }
    for (int c = 0; c < 3; c++) abschicken(c);

    if (da && bewegt) {
        memcpy(anhang.z, frisch.z, kasten_y1 * sizeof frisch.z[0]);
        anhang_x = ax, anhang_y = ay;
        for (int j = kasten_y0; j < kasten_y1; j++) for (int i = kasten_x0; i < kasten_x1; i++) {
            int c = anhang.z[j][i], i0 = i;
            if (!c) continue;
#define ZX(k) (ax + ((k) - anhang.ox) * N)
            int py = ay + (j - anhang.oy) * N, fy = (py + N / 2) / N;
#define SEHBAR(k) (ZX(k) >= 0 && py >= 0 && (ZX(k) + N / 2) / N < felder_b && fy < felder_h && sichtbar((ZX(k) + N / 2) / N, fy))
            if (!SEHBAR(i)) continue;
            while (i + 1 < MAXB && anhang.z[j][i + 1] == c && SEHBAR(i + 1)) i++;
            kasten(ZX(i0), py, (i - i0 + 1) * N, N, c);
        }
        for (int c = 0; c < 3; c++) abschicken(c);
    }
    anhang_da = da;
    return neu || bewegt;
}

/* ---- Ablauf ---- */
static int takt = 30, schritt_px = 1, ruhig;                    /* Schritte je Sekunde, echte Pixel je Schritt */
static float alter, dauer;                                      /* seit das Fenster zu entstehen begann */
static int px, py, rx, ry, frei_x, frei_y, takte;
static const char *nur;

static void geschichte(float dt)
{
    zeit += dt;
    for (int i = 0; F->dreh && zeit >= buehne.bis && i < 64; i++) {
        maus_schritt();                                         /* genau am Ziel stehen, bevor es weitergeht */
        if (buehne.dauer > 0 && zeit >= buehne.t0 + buehne.dauer) buehne.x = buehne.x1, buehne.y = buehne.y1;
        if (F->schritt) F->schritt();
        F->dreh();
    }
    maus_schritt();
    if (F->schritt) F->schritt();
}

static void male(void)
{
    memset(flaeche.z, 0, sizeof flaeche.z);
    F->bild();
}

static void naechstes(void)
{
    static int folge[ANZ(FENSTER)], stelle = ANZ(FENSTER);
    static double ton = -1;
    const Fenster *alt = F;
    if (stelle == ANZ(FENSTER)) {
        for (int i = 0; i < ANZ(FENSTER); i++) folge[i] = i;
        do mischen(folge, ANZ(FENSTER)); while (FENSTER + folge[0] == alt);
        stelle = 0;
    }
    F = FENSTER + folge[stelle++];
    if (nur) for (int i = 0; i < ANZ(FENSTER); i++) if (!strcmp(FENSTER[i].name, nur)) F = FENSTER + i;
    memset(&Z, 0, sizeof Z);
    memset(&buehne, 0, sizeof buehne);
    buehne.form = &PFEIL;
    buehne.eile = 1;
    last = NULL;
    anhang_da = 0;
    zeit = alter = bau = 0;
    takte = 0;
    baut_ab = 0;
    felder_b = F->b + 2 * RAND, felder_h = F->h + 2 * RAND;
    schwellen();
    ton = ton < 0 ? zufz(0, 2 * M_PI) : ton + 0.83;             /* jedes Fenster ein Stueck weiter im Farbkreis */
    farbe[NICHTS] = farbe[TINTE] = 0;
    farbe[PAPIER] = pastell(ton);

    frei_x = GROESSER(breite - F->b * N, 0), frei_y = GROESSER(hoehe - F->h * N, 0);
    px = frei_x / 2, py = frei_y / 2;
    dauer = zufz(27, 34);
    rx = ry = 0;
    if (!ruhig) {
        float tempo = takt * schritt_px;
        px = zuf(frei_x + 1), py = zuf(frei_y + 1);
        if (frei_x) rx = px > frei_x / 2 ? -1 : 1;
        if (frei_y > 8 * tempo) ry = py > frei_y / 2 ? -1 : 1;  /* sonst stiesse es dauernd oben und unten an */
    }
    memset(gezeigt, UNBEKANNT, sizeof gezeigt);
    if (F->dreh) F->dreh();                                     /* Anfangszustand herstellen */
}

/* Ein Schritt. Liefert 0, solange nichts zu sehen ist. */
static int schritt(void)
{
    float dt = 1.0f / takt;
    alter += dt;
    if (alter > dauer + LEER) naechstes(), alter = dt;
    float b = alter < AUFBAU ? alter / AUFBAU : alter > dauer - AUFBAU ? (dauer - alter) / AUFBAU : 1;
    bau = b < 0 ? 0 : b;
    baut_ab = alter > dauer / 2;
    px += rx * schritt_px, py += ry * schritt_px;
    if (px <= 0 || px >= frei_x) rx = -rx, px = px <= 0 ? 0 : frei_x;
    if (py <= 0 || py >= frei_y) ry = -ry, py = py <= 0 ? 0 : frei_y;
    /* Inhalt mit hoechstens 30 Bildern/s neu zeichnen, den Zeiger bei jedem Schritt bewegen */
    if (alter >= AUFBAU && !baut_ab) geschichte(dt);
    else if (alter >= AUFBAU && bau >= 1) geschichte(dt);
    if (takt <= 30 || takte++ % 2 == 0) male();
    auffrischen();
    return bau > 0;
}

static double skala = 1;                                        /* Bildschirmpixel je X-Pixel; nicht 1, wenn die Anzeige umrechnet */
static void masse(int b, int h)
{
    breite = GROESSER(b, 1), hoehe = GROESSER(h, 1);
    N = KLEINER(breite / 300, hoehe / 184);                     /* so gross, dass Platz zum Wandern bleibt */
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

static void lager_neu(void)
{
    if (lager) XFreePixmap(dpy, lager);
    lager = XCreatePixmap(dpy, win, MAXB * N, MAXH * N, DefaultDepth(dpy, DefaultScreen(dpy)));
    XSetForeground(dpy, gc, 0);
    XFillRectangle(dpy, lager, gc, 0, 0, MAXB * N, MAXH * N);
}

static void zeigen(void)
{
    XCopyArea(dpy, lager, win, gc, 0, 0, felder_b * N, felder_h * N, px - RAND * N, py - RAND * N);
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

static int bild_datei(const char *datei, float sekunde, int bilder)
{
    foto = calloc((size_t)MAXB * MAXH * N * N, 3);
    uint8_t *aus = malloc((size_t)breite * hoehe * 3);
    FILE *f = strcmp(datei, "-") ? fopen(datei, "wb") : stdout;
    if (!f) return perror(datei), 1;
    naechstes();
    for (int i = 0; i < (int)(sekunde * takt); i++) schritt();
    while (bilder--) {
        schritt();
        memset(aus, 0, (size_t)breite * hoehe * 3);
        for (int y = 0; y < felder_h * N; y++) {
            int zy = y + py - RAND * N, von = GROESSER(0, RAND * N - px), bis = KLEINER(felder_b * N, breite - px + RAND * N);
            if (zy >= 0 && zy < hoehe && bis > von)
                memcpy(aus + (zy * breite + px - RAND * N + von) * 3, foto + (y * MAXB * N + von) * 3, (bis - von) * 3);
        }
        fprintf(f, "P6\n%d %d\n255\n", breite, hoehe);
        fwrite(aus, 3, (size_t)breite * hoehe, f);
    }
    return fclose(f) != 0;
}

#ifndef PRUEFEN
int main(int argc, char **argv)
{
    const char *datei = NULL, *fremd = getenv("XSCREENSAVER_WINDOW"), *sprache = NULL;
    int eigenes = 0, vollbild = 0, standbild = 0, wunsch = 0, bericht = 0, bilder = 1;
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
        else if (!strcmp(a, "--nur")) nur = w, i++;
        else if (!strcmp(a, "--takt")) wunsch = atoi(w), i++;
        else if (!strcmp(a, "--keim")) keim = 88172645463325252ull + strtoull(w, NULL, 10) * 0x9E3779B97F4A7C15ull, i++;
        else if (!strcmp(a, "--bild")) datei = w, i++;
        else if (!strcmp(a, "--sekunde")) sekunde = atof(w), i++;
        else if (!strcmp(a, "--bilder")) bilder = atoi(w), i++;
        else if (!strcmp(a, "--groesse")) { sscanf(w, "%dx%d", &breite, &hoehe); i++; }
        else return fprintf(stderr, "unbekannt: %s\n", a), 2;
    }
    if (!keim) keim = 1;
    if (datei) {
        masse(breite, hoehe);
        if (wunsch) takt = wunsch;
        return bild_datei(datei, sekunde, bilder);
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

    /* hohe Aufloesung: 60 Schritte zu einem Pixel statt 30, damit das Tempo gleich aussieht */
#define TAKT_WAEHLEN() (takt = wunsch ? wunsch : N >= 6 ? 60 : 30, schritt_px = N >= 6 && takt < 60 ? 2 : 1)
    TAKT_WAEHLEN();
    lager_neu();
    naechstes();

    uint64_t msc0 = 0, ust0 = 0, soll = 0;
    double hz = 60, faellig = uhrzeit(), bericht_ab = faellig;
    int teiler = 0, stumm = 0, gezaehlt = 0, spaet = 0, leer = 0;
    if (present) XPresentNotifyMSC(dpy, win, 0, 0, 1, 0);
    for (;;) {
        int dran = 0;
        if (ruhig) {                                            /* ein stilles Bild, sonst schlafen */
            zeit = 0;
            for (int i = 0; i < 9 * takt; i++) geschichte(1.0f / takt);
            buehne.da = 0;
            bau = 1;
            baut_ab = 0;
            male();
            XClearWindow(dpy, win);
            auffrischen();
            zeigen();
        }
        double ende = uhrzeit() + (ruhig ? STANDBILD : 0.5);
        while (!dran) {
            while (XPending(dpy)) {
                XEvent e;
                XNextEvent(dpy, &e);
                if (e.type == ConfigureNotify && (e.xconfigure.width != breite || e.xconfigure.height != hoehe)) {
                    skala = skala_lesen();
                    masse(e.xconfigure.width, e.xconfigure.height);
                    TAKT_WAEHLEN();
                    teiler = 0;
                    lager_neu();
                    naechstes();
                    XClearWindow(dpy, win);
                    dran = ruhig;
                } else if (e.type == Expose) zeigen();
                else if (e.type == DestroyNotify) return 0;
                else if (e.type == KeyPress && XLookupKeysym(&e.xkey, 0) == 0xff1b) return 0;
                else if (e.type == GenericEvent && present && e.xcookie.extension == code && XGetEventData(dpy, &e.xcookie)) {
                    XPresentCompleteNotifyEvent *p = e.xcookie.data;
                    if (e.xcookie.evtype == PresentCompleteNotify && p->kind == PresentCompleteKindNotifyMSC) {
                        if (!teiler) {                          /* Bildwiederholrate messen: 12 Bilder abwarten */
                            if (msc0 && p->msc > msc0 && p->ust > ust0) {
                                hz = (p->msc - msc0) * 1e6 / (p->ust - ust0);
                                if (hz < 20 || hz > 400) hz = 60;
                                teiler = GROESSER(1, (int)lround(hz / takt));
                            }
                            msc0 = p->msc, ust0 = p->ust;
                            soll = p->msc + (teiler ? teiler : 12);
                        } else {
                            spaet += p->msc > soll;
                            soll = p->msc + teiler;
                        }
                        XPresentNotifyMSC(dpy, win, 0, soll, 0, 0);
                        dran = 1, stumm = 0;
                    }
                    XFreeEventData(dpy, &e.xcookie);
                }
            }
            if (dran) break;
            double jetzt = uhrzeit(), warte = (present && stumm < 3) || ruhig ? ende - jetzt : faellig - jetzt;
            if (warte <= 0) {
                dran = 1;
                if (ruhig) naechstes();
                else if (present && stumm < 3) stumm++;         /* Present schweigt: nach dreimal selbst zaehlen */
                else if ((faellig += 1.0 / takt) < jetzt) faellig = jetzt + 1.0 / takt;
                break;
            }
            struct pollfd p = {ConnectionNumber(dpy), POLLIN, 0};
            XFlush(dpy);
            poll(&p, 1, (int)ceil(warte * 1000));
        }
        if (ruhig) continue;
        int sieht = schritt();
        if (sieht || !leer) zeigen();
        leer = !sieht;
        XFlush(dpy);
        gezaehlt++;
        if (bericht && uhrzeit() - bericht_ab >= 5) {
            struct timespec c;
            clock_gettime(CLOCK_PROCESS_CPUTIME_ID, &c);
            printf("%s: %.1f Schritte/s, verspaetet %d, %.1f Hz, N=%d x %.3f, Rechenzeit gesamt %.2f s%s\n", F->name,
                   gezaehlt / (uhrzeit() - bericht_ab), spaet, hz, N, skala, c.tv_sec + c.tv_nsec / 1e9, present && stumm < 3 ? "" : " (Uhr)");
            fflush(stdout);
            gezaehlt = spaet = 0, bericht_ab = uhrzeit();
        }
    }
}
#endif
