/* Die Fenster. Jedes hat ein Drehbuch (was geschieht), ein Bild (wie es aussieht) und, wo beim Ziehen laufend etwas
   passiert, einen Schritt. Es lebt immer nur eines, darum liegt sein Zustand einfach in Z.

   Drehbuch: eine Funktion, die an WARTE/HIN/ZIEH anhaelt und spaeter genau dort weitermacht. Was zwischen zwei Halten
   ueberleben soll, muss in Z stehen (nicht in lokalen Variablen). */

static int deutsch = 1;
#define L(d, e) (deutsch ? (d) : (e))

/* ---- Mauszeiger: '#' Tinte, 'o' Papier. sx, sy: das Feld, das wirklich zeigt (Spitze). ---- */
typedef struct { int sx, sy; const char *bild; } Zeiger;
static const Zeiger PFEIL = {1, 1,
    "oo\n"
    "o#o\n"
    "o##o\n"
    "o###o\n"
    "o####o\n"
    "o#####o\n"
    "o######o\n"
    "o#######o\n"
    "o########o\n"
    "o#########o\n"
    "o######ooooo\n"
    "o###o##o\n"
    "o##oo##o\n"
    "o#o  o##o\n"
    "oo   o##o\n"
    "      o##o\n"
    "      o##o\n"
    "       oo\n"};
static const Zeiger HAND = {5, 1,
    "    ooo\n"
    "   oo#oo\n"
    "   o#o#o\n"
    "   o#o#o\n"
    "   o#o#ooo\n"
    "   o#o###oooo\n"
    "   o#o#oo###oo\n"
    "oooo#o#oo#oo##o\n"
    "o##o#o#oo#oo#o#o\n"
    "o#o##ooooooooo#o\n"
    "oo#o#ooooooooo#o\n"
    " o#oooooooooo#o\n"
    " oo#ooooooooo#o\n"
    "  o#ooooooooo#o\n"
    "  oo#ooooooo#oo\n"
    "   o#ooooooo#o\n"
    "   o#########o\n"
    "   ooooooooooo\n"};
static const Zeiger STRICH = {4, 8,
    " ooooooo\n"
    " o##o##o\n"
    " ooo#ooo\n"
    "   o#o\n   o#o\n   o#o\n   o#o\n   o#o\n   o#o\n   o#o\n   o#o\n   o#o\n   o#o\n"
    " ooo#ooo\n"
    " o##o##o\n"
    " ooooooo\n"};
static const Zeiger STIFT = {1, 14,
    "         ooo\n"
    "        oo#oo\n"
    "       oo###oo\n"
    "       o#o###oo\n"
    "      oo#oo###o\n"
    "      o#oooo#oo\n"
    "     oo#oooo#o\n"
    "     o#oooo#oo\n"
    "    oo#oooo#o\n"
    "    o#oooo#oo\n"
    "   oo#oooo#o\n"
    "   o##ooo#oo\n"
    "  oo####oo\n"
    " oo####oo\n"
    "oo##oooo\n"
    "oooo\n"};
static const Zeiger EIMER = {1, 13,
    "      ooo\n"
    "     oo#oo\n"
    "    oo#o#oo\n"
    "   oo#ooo#oo\n"
    "  oo#o#ooo#oo\n"
    " oo#ooo#ooo#oo\n"
    "oo#########oo#oo\n"
    "o############o#o\n"
    "o#o##########oo\n"
    "o#oo########oo\n"
    "o#ooo######oo\n"
    "o#o ooo##ooo\n"
    "o#o   oooo\n"
    "o#o\n"
    "ooo\n"};

/* ---- Buehne ---- */
static float zeit;                                              /* Sekunden seit dieses Fenster fertig aufgebaut ist */
static struct {
    int stelle;
    float bis;                                                  /* wann das Drehbuch weitergeht */
    float x, y, x0, y0, x1, y1, t0, dauer;
    float eile;                                                 /* 1 = gemuetlich, kleiner = flotter */
    int gerade, druck, da;                                      /* gerade: gleichmaessig ziehen statt sanft gleiten */
    const Zeiger *form;
} buehne;

#define ANFANG switch (buehne.stelle) { case 0:
#define ENDE }
#define HALT(s) do { buehne.bis += (s); buehne.stelle = __LINE__; return; case __LINE__:; } while (0)
#define WARTE(s) HALT(s)
#define HIN(X, Y) HALT(maus_los((X), (Y), 0))
#define ZIEH(X, Y, tempo) HALT(maus_los((X), (Y), (tempo)))

static void maus_da(const Zeiger *form, int x, int y)
{
    buehne.form = form;
    buehne.da = 1;
    buehne.x = buehne.x0 = buehne.x1 = x;
    buehne.y = buehne.y0 = buehne.y1 = y;
}

static float maus_los(int x, int y, float tempo)
{
    float weg = hypotf(x - buehne.x1, y - buehne.y1);
    buehne.x0 = buehne.x1;
    buehne.y0 = buehne.y1;
    buehne.x1 = x;
    buehne.y1 = y;
    buehne.t0 = buehne.bis;
    buehne.gerade = tempo > 0;
    buehne.dauer = tempo > 0 ? weg / tempo : weg < 0.5f ? 0 : (0.42f + weg * 0.0065f) * buehne.eile;
    return buehne.dauer;
}

static void maus_schritt(void)
{
    float k = buehne.dauer > 0 ? (zeit - buehne.t0) / buehne.dauer : 1;
    k = k < 0 ? 0 : k > 1 ? 1 : k;
    if (!buehne.gerade) k = k * k * k * (k * (6 * k - 15) + 10);        /* weich anfahren, weich ankommen */
    buehne.x = buehne.x0 + (buehne.x1 - buehne.x0) * k;
    buehne.y = buehne.y0 + (buehne.y1 - buehne.y0) * k;
}
#define MX ((int)lroundf(buehne.x))
#define MY ((int)lroundf(buehne.y))

/* Was gerade gezogen wird, haengt an der Maus und bewegt sich mit ihr, also auch zwischen den Feldern */
static void (*last)(void);
static int last_dx, last_dy;

/* ---- Fensterrahmen ---- */
enum { TITEL = 18 };                                            /* erste freie Zeile unter der Titelleiste */
static void fenster(int b, int h, const char *titel, int art)
{
    int tb = zeichenzahl(titel) * FETT.b;
    voll(0, 0, b, h, PAPIER);
    rahmen(1, 1, b - 2, h - 2, TINTE);
    voll(1, 16, b - 2, 1, TINTE);
    if (art == 0) {                                             /* twm: Knopf, Titel, Streifen, Griff */
        rahmen(4, 4, 10, 10, TINTE);
        voll(7, 7, 4, 4, TINTE);
        text(FETT, 18, 2, titel, TINTE);
        for (int y = 4; y < 14; y += 2) voll(18 + tb + 4, y, b - 18 - tb - 4 - 18, 1, TINTE);
        rahmen(b - 14, 4, 10, 10, TINTE);
        rahmen(b - 14, 4, 6, 6, TINTE);
    } else if (art == 1) {                                      /* mwm: dunkle Leiste */
        voll(2, 2, b - 4, 14, TINTE);
        rahmen(4, 4, 10, 10, PAPIER);
        voll(6, 8, 6, 2, PAPIER);
        mittig(FETT, 0, b, 2, titel, PAPIER);
        rahmen(b - 14, 4, 10, 10, PAPIER);
        rahmen(b - 12, 6, 6, 6, PAPIER);
    } else {                                                    /* fvwm: gerasterte Leiste */
        for (int y = 2; y < 16; y++) for (int x = 2; x < b - 2; x++) pkt(x, y, (x + y) & 1 ? TINTE : PAPIER);
        voll((b - tb) / 2 - 5, 2, tb + 10, 14, PAPIER);
        mittig(FETT, 0, b, 2, titel, TINTE);
        voll(2, 2, 15, 14, PAPIER);
        voll(16, 2, 1, 14, TINTE);
        bild(5, 5, "#     #\n##   ##\n ## ##\n  ###\n  ###\n ## ##\n##   ##\n#     #\n");
    }
}

static void knopf(int x, int y, int b, int h, const char *t, int gedrueckt)
{
    voll(x, y, b, h, PAPIER);
    rahmen(x, y, b, h, TINTE);
    if (gedrueckt) voll(x + 1, y + 1, b - 2, h - 2, TINTE);
    else voll(x + 2, y + h, b - 1, 1, TINTE), voll(x + b, y + 2, 1, h - 1, TINTE);
    mittig(NORMAL, x, b, y + (h - 13) / 2, t, gedrueckt ? PAPIER : TINTE);
}

/* ==== Zustand: was das jeweilige Fenster braucht ==== */
static union {
    struct { char zeile[9][40]; int z, i, n, k; const char *p, *aus; int folge[12]; } xt;
    struct { int zu; } augen;
    struct { uint8_t an[16][16]; int m, z, a, e, folge[4]; } bm;
    struct { uint8_t bombe[9][9], offen[9][9], fahne[9][9]; int x, y, runde, start, gewonnen; } mi;
    struct { uint8_t p[104][152]; int i, k, werkzeug, bild, folge[3]; } ma;
    struct { int stapel[7][8], n[7], folge[24], fs[24], ablage[4], i, s, karte; } pa;
    struct { char anzeige[24], rechnung[32]; int i, taste; double a, b; char op; } re;
    struct { int weg[8], i, d, ziel, wohin, papier, runde; } da;
    struct { int i, k, druck, folge[8]; } fr;
    struct { uint8_t feld[18][10]; int form, dreh, x, y, zx, zd, naechste, punkte, i, voll[18], nv, blink; } st;
    struct { int wert[3], haken[3], punkt, i, k, zieh, folge[8]; } rg;
    struct { int offen, i, wahl; } me;
    struct { float h[19], ziel[19]; int lied, spielt, i; float t; } sp;
    struct { int i, alt, druck; float seit; } so;
    struct { uint8_t f[27][48], g[27][48]; int n; } le;
} Z;

/* ==== xterm ==== */
enum { XT_B = 32, XT_Z = 9 };
static const char *XTERM[][4] = {       /* Befehl und Ausgabe, deutsch und englisch */
    {"ls", "Mail/     apfel.c   giessen.sh\nNews/     ernte.dat sorten.txt\nbin/      most.txt  src/",
     "ls", "Mail/     apple.c   water.sh\nNews/     crop.dat  sorts.txt\nbin/      cider.txt src/"},
    {"cc -o apfel apfel.c", "", "cc -o apple apple.c", ""},
    {"./apfel", "Hallo, Garten!", "./apple", "Hello, orchard!"},
    {"uname -a", "Linux boskoop 1.2.13 #7 i486", "uname -a", "Linux boskoop 1.2.13 #7 i486"},
    {"uptime", " up 212 days, 1 user, load 0.02", "uptime", " up 212 days, 1 user, load 0.02"},
    {"fortune", "Der Apfel fällt nicht weit\nvom Baum.", "fortune", "An apple a day keeps the\nreboot away."},
    {"factor 1856", "1856: 2 2 2 2 2 2 29", "factor 1856", "1856: 2 2 2 2 2 2 29"},
    {"who", "oma      tty1   Mar  3 08:12\ntux      ttyp0  Mar  3 21:40", "who",
     "granny   tty1   Mar  3 08:12\ntux      ttyp0  Mar  3 21:40"},
    {"ping -c 2 obstgarten", "64 bytes: seq=0 time=1.2 ms\n64 bytes: seq=1 time=0.9 ms\n2 packets, 0% loss",
     "ping -c 2 orchard", "64 bytes: seq=0 time=1.2 ms\n64 bytes: seq=1 time=0.9 ms\n2 packets, 0% loss"},
    {"cal 3 1996 | tail -3", "10 11 12 13 14 15 16\n17 18 19 20 21 22 23\n24 25 26 27 28 29 30",
     "cal 3 1996 | tail -3", "10 11 12 13 14 15 16\n17 18 19 20 21 22 23\n24 25 26 27 28 29 30"},
    {"apfelsay moin", "      (\n  .-')-.   ------\n /      \\ < moin >\n \\      /  ------\n  '-..-'",
     "applesay hi", "      (\n  .-')-.   ----\n /      \\ < hi >\n \\      /  ----\n  '-..-'"},
    {"make baum", "cc -c wurzel.c\ncc -c stamm.c\ncc -c ast.c\nld -o baum *.o", "make tree",
     "cc -c root.c\ncc -c trunk.c\ncc -c branch.c\nld -o tree *.o"},
};
static void xt_neu(void)
{
    if (Z.xt.z == XT_Z - 1) memmove(Z.xt.zeile[0], Z.xt.zeile[1], sizeof Z.xt.zeile - sizeof Z.xt.zeile[0]);
    else Z.xt.z++;
    Z.xt.zeile[Z.xt.z][0] = 0;
}
static void xt_dreh(void)
{
    ANFANG
    maus_da(&STRICH, 170, 118);
    for (Z.xt.i = 0; Z.xt.i < ANZ(XTERM); Z.xt.i++) Z.xt.folge[Z.xt.i] = Z.xt.i;
    mischen(Z.xt.folge, ANZ(XTERM));
    strcpy(Z.xt.zeile[0], "Linux 1.2.13 (tty1)");
    strcpy(Z.xt.zeile[1], L("Sie haben neue Post.", "You have new mail."));
    Z.xt.z = 2;
    for (Z.xt.i = 0;; Z.xt.i = (Z.xt.i + 1) % ANZ(XTERM)) {
        strcpy(Z.xt.zeile[Z.xt.z], "tux:~$ ");
        WARTE(zufz(0.7f, 1.3f));
        for (Z.xt.p = XTERM[Z.xt.folge[Z.xt.i]][L(0, 2)]; *Z.xt.p; Z.xt.p++) {
            strncat(Z.xt.zeile[Z.xt.z], Z.xt.p, 1);
            WARTE(zufz(0.06f, 0.15f));
        }
        WARTE(0.4f);
        for (Z.xt.aus = XTERM[Z.xt.folge[Z.xt.i]][L(1, 3)]; *Z.xt.aus;) {
            xt_neu();
            Z.xt.n = strcspn(Z.xt.aus, "\n");
            snprintf(Z.xt.zeile[Z.xt.z], sizeof Z.xt.zeile[0], "%.*s", Z.xt.n, Z.xt.aus);
            Z.xt.aus += Z.xt.n + (Z.xt.aus[Z.xt.n] == '\n');
            WARTE(0.12f);
        }
        xt_neu();
    }
    ENDE
}
static void xt_bild(void)
{
    fenster(204, 142, "xterm", 0);
    for (int i = 0; i < XT_Z; i++) text(NORMAL, 6, 20 + i * 13, Z.xt.zeile[i], TINTE);
    int x = 6 + zeichenzahl(Z.xt.zeile[Z.xt.z]) * 6;
    if (x < 198) voll(x, 21 + Z.xt.z * 13, 6, 11, TINTE);
}

/* ==== xclock: die echte Zeit ==== */
static void uhr_bild(void)
{
    fenster(136, 152, "xclock", 2);
    time_t jetzt = time(NULL);
    struct tm *t = localtime(&jetzt);
    int mx = 67, my = 83;
    for (int i = 0; i < 60; i++) {
        double w = i * M_PI / 30;
        int gross = i % 5 == 0;
        for (int r = gross ? 50 : 56; r <= 57; r++) {
            int x = (int)floor(mx + 0.5 + r * sin(w)), y = (int)floor(my + 0.5 - r * cos(w));
            voll(x, y, 1 + gross, 1 + gross, TINTE);
        }
    }
    double std = (t->tm_hour % 12 + t->tm_min / 60.0) * M_PI / 6, min = (t->tm_min + t->tm_sec / 60.0) * M_PI / 30,
           sek = t->tm_sec * M_PI / 30;
#define ZEIG(w, r, d) linie(mx, my, (int)lround(mx + (r) * sin(w)), (int)lround(my - (r) * cos(w)), d, TINTE)
    ZEIG(std, 30, 4);
    ZEIG(min, 46, 3);
    ZEIG(sek, 48, 1);
    linie(mx, my, (int)lround(mx - 12 * sin(sek)), (int)lround(my + 12 * cos(sek)), 1, TINTE);
    ellipse(mx - 4, my - 4, 9, 9, TINTE, TINTE);
    voll(mx - 1, my - 1, 3, 3, PAPIER);
}

/* ==== xeyes: schauen dem Mauszeiger nach ==== */
static void augen_dreh(void)
{
    ANFANG
    maus_da(&PFEIL, 84, 108);
    for (;;) {
        WARTE(zufz(0.3f, 1.2f));
        if (zuf(3) == 0) {
            Z.augen.zu = 1;
            WARTE(0.13f);
            Z.augen.zu = 0;
            WARTE(0.25f);
        }
        HIN(6 + zuf(146), 22 + zuf(96));
    }
    ENDE
}
static void augen_bild(void)
{
    fenster(168, 126, "xeyes", 0);
    for (int i = 0; i < 2; i++) {
        int x = 10 + i * 76, y = 23, b = 72, h = 96;
        if (Z.augen.zu) {
            ellipse(x, y, b, h, TINTE, TINTE);
            voll(x + 8, y + h / 2 + 4, b - 16, 2, PAPIER);
            continue;
        }
        ellipse(x, y, b, h, TINTE, TINTE);
        ellipse(x + 6, y + 6, b - 12, h - 12, PAPIER, PAPIER);
        double dx = buehne.x - (x + b / 2.0), dy = buehne.y - (y + h / 2.0), w = atan2(dy / h, dx / b);
        double gx = (b / 2.0 - 17) * cos(w), gy = (h / 2.0 - 19) * sin(w);
        if (fabs(dx) < fabs(gx)) gx = dx;
        if (fabs(dy) < fabs(gy)) gy = dy;
        ellipse(x + b / 2 - 9 + (int)lround(gx), y + h / 2 - 10 + (int)lround(gy), 18, 20, TINTE, TINTE);
        voll(x + b / 2 - 4 + (int)lround(gx), y + h / 2 - 5 + (int)lround(gy), 4, 4, PAPIER);
    }
}

/* ==== bitmap: ein Symbol entsteht Kaestchen fuer Kaestchen ==== */
static const char *MOTIVE[4][16] = {
    {"................", ".........##.....", "........###.....", ".......##.......", "..####.#.####...", ".############...",
     "##############..", "##.###########..", "#..###########..", "#.############..", "##############..", ".############...",
     ".############...", "..##########....", "...###..###.....", "................"},
    {"..##........##..", "..###......###..", "..####....####..", "..############..", ".##############.", ".###..####..###.",
     ".###..####..###.", ".##############.", ".######..######.", "..##.##..##.##..", "..###.####.###..", "...##########...",
     ".....######.....", "................", "................", "................"},
    {".......##.......", "......####......", ".....######..##.", "....########.##.", "...############.", "..############..",
     ".##############.", "################", "..############..", "..###..###..##..", "..###..###..##..", "..###..########.",
     "..###..########.", "..###..########.", "..###..########.", "................"},
    {".....######.....", "...##########...", "..####....####..", ".####......####.", ".###........###.", "####........####",
     "###############.", ".##############.", "......####......", ".....##..##.....", ".....##..##.....", ".....##..##.....",
     ".....######.....", "......####......", "................", "................"},
};
enum { BMX = 9, BMY = 22, BMZ = 7 };
static void bm_dreh(void)
{
    ANFANG
    maus_da(&STIFT, 150, 118);
    buehne.eile = 0.5f;
    for (Z.bm.m = 0; Z.bm.m < 4; Z.bm.m++) Z.bm.folge[Z.bm.m] = Z.bm.m;
    mischen(Z.bm.folge, 4);
    for (Z.bm.m = 0;; Z.bm.m = (Z.bm.m + 1) % 4) {
        WARTE(0.4f);
        for (Z.bm.z = 0; Z.bm.z < 16; Z.bm.z++)
            for (Z.bm.a = 0; Z.bm.a < 16; Z.bm.a = Z.bm.e + 1) {
#define BM(i) (MOTIVE[Z.bm.folge[Z.bm.m]][Z.bm.z][i] == '#')
                while (Z.bm.a < 16 && !BM(Z.bm.a)) Z.bm.a++;
                Z.bm.e = Z.bm.a;
                if (Z.bm.a == 16) break;
                while (Z.bm.e < 15 && BM(Z.bm.e + 1)) Z.bm.e++;
                HIN(BMX + Z.bm.a * BMZ + 3, BMY + Z.bm.z * BMZ + 3);
                buehne.druck = 1;
                ZIEH(BMX + Z.bm.e * BMZ + 3, BMY + Z.bm.z * BMZ + 3, 190);
                WARTE(0.05f);
                buehne.druck = 0;
            }
        HIN(160, 118);
        WARTE(3.5f);
        HIN(154, 88);
        buehne.druck = 2;
        WARTE(0.2f);
        buehne.druck = 0;
        memset(Z.bm.an, 0, sizeof Z.bm.an);
        WARTE(0.5f);
    }
    ENDE
}
static void bm_schritt(void)                                    /* alles ausmalen, worueber der Stift schon gezogen ist */
{
    int j = (MY - BMY) / BMZ;
    if (buehne.druck == 1 && j >= 0 && j < 16)
        for (int i = ((int)buehne.x0 - BMX) / BMZ; i <= (MX - BMX) / BMZ && i < 16; i++) if (i >= 0) Z.bm.an[j][i] = 1;
}
static void bm_bild(void)
{
    fenster(188, 142, "bitmap", 1);
    for (int j = 0; j <= 16; j++) for (int i = 0; i <= 16 * BMZ; i++) {     /* gepunktetes Gitter */
        if (i % 2 == 0 || j % 16 == 0) pkt(BMX + i - 1, BMY + j * BMZ - 1, TINTE);
        if (i % 2 == 0 || j % 16 == 0) pkt(BMX + j * BMZ - 1, BMY + i - 1, TINTE);
    }
    for (int j = 0; j < 16; j++) for (int i = 0; i < 16; i++)
        if (Z.bm.an[j][i]) {
            voll(BMX + i * BMZ, BMY + j * BMZ, BMZ - 1, BMZ - 1, TINTE);
            pkt(138 + i, 31 + j, TINTE);
        }
    rahmen(130, 22, 32, 34, TINTE);
    text(KLEIN, 130, 60, "16x16", TINTE);
    knopf(130, 78, 48, 18, L("Leer", "Clear"), buehne.druck == 2);
    knopf(130, 101, 48, 18, L("Gut", "Done"), 0);
}

/* ==== Minen ==== */
enum { MIX = 6, MIY = 44, MIZ = 12 };
static int mi_zahl(int x, int y)
{
    int n = 0;
    for (int j = y - 1; j <= y + 1; j++) for (int i = x - 1; i <= x + 1; i++)
        n += i >= 0 && j >= 0 && i < 9 && j < 9 && Z.mi.bombe[j][i];
    return n;
}
static void mi_auf(int x, int y)
{
    if (x < 0 || y < 0 || x > 8 || y > 8 || Z.mi.offen[y][x] || Z.mi.fahne[y][x]) return;
    Z.mi.offen[y][x] = 1;
    if (!mi_zahl(x, y)) for (int j = -1; j < 2; j++) for (int i = -1; i < 2; i++) mi_auf(x + i, y + j);
}
/* naechster Zug: was neben Offenem und nahe an der Maus liegt */
static int mi_zug(void)
{
    int best = 9999;
    for (int y = 0; y < 9; y++) for (int x = 0; x < 9; x++) {
        if (Z.mi.offen[y][x] || Z.mi.fahne[y][x]) continue;
        int nah = 0;
        for (int j = y - 1; j <= y + 1; j++) for (int i = x - 1; i <= x + 1; i++)
            nah |= i >= 0 && j >= 0 && i < 9 && j < 9 && Z.mi.offen[j][i];
        int w = 100 * !nah + 4 * (abs(x - Z.mi.x) + abs(y - Z.mi.y)) + zuf(6);
        if (w < best) best = w, Z.mi.start = y * 9 + x;
    }
    if (best == 9999) return 0;
    Z.mi.x = Z.mi.start % 9;
    Z.mi.y = Z.mi.start / 9;
    return 1;
}
static void mi_dreh(void)
{
    ANFANG
    maus_da(&PFEIL, 100, 34);
    for (;;) {
        memset(&Z.mi, 0, sizeof Z.mi);
        for (int n = 0; n < 10;) {
            int x = zuf(9), y = zuf(9);
            if (!Z.mi.bombe[y][x]) Z.mi.bombe[y][x] = 1, n++;
        }
        do Z.mi.x = zuf(9), Z.mi.y = zuf(9); while (mi_zahl(Z.mi.x, Z.mi.y));
        do {
            HIN(MIX + Z.mi.x * MIZ + 6, MIY + Z.mi.y * MIZ + 6);
            buehne.druck = 1;
            WARTE(0.12f);
            buehne.druck = 0;
            if (Z.mi.bombe[Z.mi.y][Z.mi.x]) Z.mi.fahne[Z.mi.y][Z.mi.x] = 1;
            else mi_auf(Z.mi.x, Z.mi.y);
            WARTE(zufz(0.1f, 0.35f));
        } while (mi_zug());
        Z.mi.gewonnen = 1;
        WARTE(1.0f);
        HIN(60, 31);
        WARTE(1.6f);
        buehne.druck = 1;
        WARTE(0.2f);
        buehne.druck = 0;
    }
    ENDE
}
static void mi_bild(void)
{
    char s[24];
    int n = 10;
    fenster(120, 158, L("Minen", "Mines"), 1);
    rahmen(4, 20, 112, 21, TINTE);
    for (int j = 0; j < 9; j++) for (int i = 0; i < 9; i++) n -= Z.mi.fahne[j][i];
    snprintf(s, sizeof s, "%03d", n);
    voll(8, 23, 25, 15, TINTE);
    text(FETT, 10, 24, s, PAPIER);
    snprintf(s, sizeof s, "%03d", (int)zeit % 1000);
    voll(87, 23, 25, 15, TINTE);
    text(FETT, 89, 24, s, PAPIER);
    ellipse(52, 23, 16, 16, PAPIER, TINTE);
    voll(57, 28, 2, 2, TINTE);
    voll(61, 28, 2, 2, TINTE);
    if (buehne.druck) ellipse(58, 32, 4, 4, TINTE, TINTE);
    else if (Z.mi.gewonnen) bild(56, 32, "#      #\n#      #\n ##  ##\n  ####\n");
    else bild(56, 32, "#      #\n ##  ##\n  ####\n");
    for (int j = 0; j < 9; j++) for (int i = 0; i < 9; i++) {
        int x = MIX + i * MIZ, y = MIY + j * MIZ, z = mi_zahl(i, j);
        rahmen(x - 1, y - 1, MIZ + 1, MIZ + 1, TINTE);
        if (!Z.mi.offen[j][i]) {
            int unten = buehne.druck && !Z.mi.gewonnen && MX >= x && MX < x + MIZ && MY >= y && MY < y + MIZ;
            if (unten) raster(x, y, MIZ - 1, MIZ - 1, 32);
            else raster(x + 1, y + 1, MIZ - 2, MIZ - 2, 16);
            if (Z.mi.fahne[j][i]) {
                voll(x + 1, y + 1, 9, 9, PAPIER);
                bild(x + 2, y + 2, "##\n#####\n#######\n#####\n##\n#\n#\n####\n");
            }
        } else if (z) {
            snprintf(s, sizeof s, "%d", z);
            text(MITTEL, x + 3, y + 1, s, TINTE);
        }
    }
}

/* ==== Malen: ein Bild entsteht Strich fuer Strich, die Eimer fuellen mit Rastern ==== */
typedef struct { char art; short x, y, r; } Strich;     /* M anfahren, L Linie, K Kreis, F fuellen mit Raster r */
static const Strich HAUS[] = {
    {'M', 0, 80}, {'L', 24, 72}, {'L', 50, 76}, {'L', 84, 70}, {'L', 120, 77}, {'L', 151, 71},
    {'M', 40, 75}, {'L', 40, 48}, {'L', 82, 48}, {'L', 82, 71}, {'M', 34, 48}, {'L', 61, 26}, {'L', 88, 48}, {'L', 34, 48},
    {'M', 54, 77}, {'L', 54, 59}, {'L', 65, 59}, {'L', 65, 76}, {'K', 127, 20, 10}, {'M', 112, 76}, {'L', 112, 58}, {'L', 116, 58}, {'L', 116, 77},
    {'K', 114, 45, 14}, {'F', 61, 38, 44}, {'F', 20, 90, 20}, {'F', 114, 45, 32}, {'F', 59, 68, 64}, {'F', 8, 8, 7}, {0}};
static const Strich BERGE[] = {
    {'M', 0, 60}, {'L', 26, 26}, {'L', 44, 48}, {'L', 70, 16}, {'L', 104, 56}, {'L', 122, 38}, {'L', 151, 62},
    {'M', 0, 72}, {'L', 151, 72}, {'M', 90, 82}, {'L', 130, 82}, {'L', 122, 92}, {'L', 98, 92}, {'L', 90, 82},
    {'M', 110, 82}, {'L', 110, 54}, {'L', 126, 77}, {'L', 110, 77}, {'K', 122, 16, 9},
    {'F', 70, 50, 26}, {'F', 20, 90, 12}, {'F', 112, 87, 64}, {'F', 114, 72, 0}, {'F', 6, 6, 40}, {0}};
static const Strich OBST[] = {
    {'M', 0, 78}, {'L', 151, 78}, {'K', 58, 58, 20}, {'K', 98, 60, 18}, {'M', 58, 42}, {'L', 60, 32}, {'L', 63, 28},
    {'M', 60, 32}, {'L', 70, 24}, {'L', 82, 26}, {'L', 74, 33}, {'L', 60, 32}, {'M', 98, 46}, {'L', 101, 36},
    {'M', 40, 86}, {'L', 116, 86}, {'F', 58, 60, 34}, {'F', 98, 62, 18}, {'F', 72, 28, 64}, {'F', 10, 96, 50}, {'F', 6, 6, 4}, {0}};
static const Strich *const BILDER[] = {HAUS, BERGE, OBST};
enum { MAX_ = 40, MAY_ = 21, MAB = 152, MAH = 104 };
#define ST (BILDER[Z.ma.folge[Z.ma.bild]][Z.ma.i])
static void ma_punkt(int x, int y)
{
    for (int j = 0; j < 2; j++) for (int i = 0; i < 2; i++)
        if (x + i >= 0 && y + j >= 0 && x + i < MAB && y + j < MAH) Z.ma.p[y + j][x + i] = 1;
}
static void ma_fuellen(int x, int y, int stufe)
{
    static short sx[MAB * MAH], sy[MAB * MAH];
    static uint8_t war[MAH][MAB];
    int n = 0;
    memset(war, 0, sizeof war);
    sx[n] = x, sy[n++] = y, war[y][x] = 1;
    while (n) {
        x = sx[--n], y = sy[n];
        for (int d = 0; d < 4; d++) {
            int i = x + (d == 0) - (d == 1), j = y + (d == 2) - (d == 3);
            if (i < 0 || j < 0 || i >= MAB || j >= MAH || war[j][i] || Z.ma.p[j][i]) continue;
            war[j][i] = 1, sx[n] = i, sy[n++] = j;
        }
    }
    for (int j = 0; j < MAH; j++) for (int i = 0; i < MAB; i++) if (war[j][i]) Z.ma.p[j][i] = 2 + (bayer(i, j) < stufe);
}
static void ma_dreh(void)
{
    ANFANG
    maus_da(&PFEIL, 60, 60);
    buehne.eile = 0.75f;
    for (Z.ma.i = 0; Z.ma.i < 3; Z.ma.i++) Z.ma.folge[Z.ma.i] = Z.ma.i;
    mischen(Z.ma.folge, 3);
    for (;; Z.ma.bild = (Z.ma.bild + 1) % 3) {
        Z.ma.werkzeug = -1;
        for (Z.ma.i = 0; ST.art; Z.ma.i++) {
            if (Z.ma.werkzeug != (ST.art == 'F')) {
                buehne.form = &PFEIL;
                HIN(13 + 16 * (ST.art == 'F'), 30);
                WARTE(0.15f);
                Z.ma.werkzeug = ST.art == 'F';
                WARTE(0.2f);
                buehne.form = Z.ma.werkzeug ? &EIMER : &STIFT;
            }
            if (ST.art == 'M') HIN(MAX_ + ST.x, MAY_ + ST.y);
            else if (ST.art == 'L') {
                buehne.druck = 1;
                ZIEH(MAX_ + ST.x, MAY_ + ST.y, 95);
                buehne.druck = 0;
            } else if (ST.art == 'K') {
                HIN(MAX_ + ST.x + ST.r, MAY_ + ST.y);
                buehne.druck = 1;
                for (Z.ma.k = 1; Z.ma.k <= 32; Z.ma.k++)
                    ZIEH(MAX_ + (int)lround(ST.x + ST.r * cos(Z.ma.k * M_PI / 16)), MAY_ + (int)lround(ST.y + ST.r * sin(Z.ma.k * M_PI / 16)), 95);
                buehne.druck = 0;
            } else {
                HIN(MAX_ + ST.x, MAY_ + ST.y);
                WARTE(0.15f);
                ma_fuellen(ST.x, ST.y, ST.r);
                WARTE(0.35f);
            }
        }
        buehne.form = &PFEIL;
        HIN(180, 116);
        WARTE(4);
        memset(Z.ma.p, 0, sizeof Z.ma.p);
        WARTE(0.6f);
    }
    ENDE
}
static void ma_schritt(void)                                    /* genau auf der gedachten Linie, nicht wo die Maus gerundet steht */
{
    if (!buehne.druck) return;
    float weg = hypotf(buehne.x1 - buehne.x0, buehne.y1 - buehne.y0), k = weg > 0 ? hypotf(buehne.x - buehne.x0, buehne.y - buehne.y0) / weg : 1;
    if (ST.art == 'K') {
        double bis = (Z.ma.k - 1 + k) * M_PI / 16;
        for (double w = 0; w <= bis; w += 0.4 / ST.r) ma_punkt((int)lround(ST.x + ST.r * cos(w)), (int)lround(ST.y + ST.r * sin(w)));
        return;
    }
    float dx = buehne.x1 - buehne.x0, dy = buehne.y1 - buehne.y0;
    int n = GROESSER(fabsf(dx), fabsf(dy));
    for (int i = 0; i <= (int)(n * k + 0.01f); i++)
        ma_punkt((int)lroundf(buehne.x0 - MAX_ + dx * i / GROESSER(n, 1)), (int)lroundf(buehne.y0 - MAY_ + dy * i / GROESSER(n, 1)));
}
static void ma_bild(void)
{
    static const char *W[] = {      /* Stift, Eimer, Radierer, Auswahl, Linie, Rechteck, Kreis, Text */
        "       ##\n      #  #\n     #  #\n    #  #\n   #  #\n  #  #\n ## #\n ###\n ##\n", "    #\n   # #\n  # # #\n #######\n########\n# #####\n#  ###\n#   #\n#\n",
        "    #####\n   #   ##\n  #   # #\n #   # #\n##### #\n#   ##\n#####\n", "# # # # #\n\n#       #\n\n#       #\n\n#       #\n\n# # # # #\n",
        "#\n #\n  #\n   #\n    #\n     #\n      #\n       #\n        #\n", "#########\n#       #\n#       #\n#       #\n#       #\n#       #\n#########\n",
        "   ###\n ##   ##\n #     #\n#       #\n#       #\n#       #\n #     #\n ##   ##\n   ###\n", "#########\n#   #   #\n    #\n    #\n    #\n    #\n    #\n    #\n   ###\n"};
    fenster(198, 142, L("Malen", "Paint"), 2);
    for (int i = 0; i < 8; i++) {
        int x = 5 + i % 2 * 16, y = 21 + i / 2 * 16;
        rahmen(x, y, 17, 17, TINTE);
        bild(x + 4, y + 4, W[i]);
        if (i == Z.ma.werkzeug) umkehren(x + 1, y + 1, 15, 15);
    }
    for (int i = 0; i < 6; i++) {                               /* Raster zur Auswahl */
        rahmen(5 + i % 2 * 16, 89 + i / 2 * 12, 17, 13, TINTE);
        raster(6 + i % 2 * 16, 90 + i / 2 * 12, 15, 11, i * 64 / 5);
    }
    rahmen(MAX_ - 1, MAY_ - 1, MAB + 2, MAH + 2, TINTE);
    for (int j = 0; j < MAH; j++) for (int i = 0; i < MAB; i++) pkt(MAX_ + i, MAY_ + j, Z.ma.p[j][i] & 1 ? TINTE : PAPIER);
    text(KLEIN, MAX_, 130, L("obstgarten.xbm", "orchard.xbm"), TINTE);
    char s[24];
    snprintf(s, sizeof s, "%3d,%-3d", MX - MAX_, MY - MAY_);
    text(KLEIN, MAX_ + MAB - 35, 130, s, TINTE);
}

/* ==== Patience ==== */
static const char *FARBE[4] = {"   #\n  ###\n #####\n#######\n#######\n ## ##\n   #\n  ###\n", " ## ##\n#######\n#######\n#######\n #####\n  ###\n   #\n",
    "   #\n  ###\n #####\n#######\n #####\n  ###\n   #\n", "  ###\n  ###\n### ###\n#######\n### ###\n   #\n  ###\n"};
enum { KB = 25, KH = 36 };
static void karte(int x, int y, int k)                          /* k = Farbe * 16 + Wert */
{
    static const char *WERT[] = {"", "A", "2", "3", "4", "5", "6"};
    voll(x + 1, y, KB - 2, KH, PAPIER);
    voll(x, y + 1, KB, KH - 2, PAPIER);
    voll(x + 1, y, KB - 2, 1, TINTE);
    voll(x + 1, y + KH - 1, KB - 2, 1, TINTE);
    voll(x, y + 1, 1, KH - 2, TINTE);
    voll(x + KB - 1, y + 1, 1, KH - 2, TINTE);
    text(MITTEL, x + 3, y + 2, WERT[k & 15], TINTE);
    bild(x + 15, y + 3, FARBE[k >> 4]);
    bild(x + 9, y + 20, FARBE[k >> 4]);
}
static int pa_x(int s) { return 7 + s * 28; }
static int pa_y(int n) { return 63 + n * 13; }
static void pa_last(void) { karte(0, 0, Z.pa.karte); }
static void pa_dreh(void)
{
    ANFANG
    maus_da(&PFEIL, 150, 128);
    for (;;) {
        memset(&Z.pa, 0, sizeof Z.pa);
        {   /* rueckwaerts gegeben: die Reihenfolge, in der die Karten auf die Ablagen passen, geht immer auf */
            int f[4] = {0};
            for (int i = 0; i < 24;) { int q = zuf(4); if (f[q] < 6) Z.pa.folge[i++] = q * 16 + ++f[q]; }
            for (int i = 23; i >= 0; i--) {
                int s;
                do s = zuf(7); while (Z.pa.n[s] > 4 || Z.pa.n[s] > 1 + (23 - i) / 7);
                Z.pa.fs[i] = s;
                Z.pa.stapel[s][Z.pa.n[s]++] = Z.pa.folge[i];
            }
        }
        WARTE(1.0f);
        for (Z.pa.i = 0; Z.pa.i < 24; Z.pa.i++) {
            Z.pa.s = Z.pa.fs[Z.pa.i];
            HIN(pa_x(Z.pa.s) + 12, pa_y(Z.pa.n[Z.pa.s] - 1) + 14);
            WARTE(0.08f);
            Z.pa.karte = Z.pa.stapel[Z.pa.s][--Z.pa.n[Z.pa.s]];
            last = pa_last, last_dx = 12, last_dy = 14;
            HIN(pa_x(3 + (Z.pa.karte >> 4)) + 12, 22 + 14);
            last = NULL;
            Z.pa.ablage[Z.pa.karte >> 4] = Z.pa.karte;
            WARTE(0.12f);
        }
        WARTE(3);
    }
    ENDE
}
static void pa_bild(void)
{
    fenster(207, 156, "Patience", 0);
    for (int i = 0; i < 4; i++) {
        int x = pa_x(3 + i);
        if (Z.pa.ablage[i]) karte(x, 22, Z.pa.ablage[i]);
        else {
            for (int k = 0; k < KB; k += 2) pkt(x + k, 22, TINTE), pkt(x + k, 21 + KH, TINTE);
            for (int k = 1; k < KH; k += 2) pkt(x, 22 + k, TINTE), pkt(x + KB - 1, 22 + k, TINTE);
            bild(x + 9, 36, FARBE[i]);
        }
    }
    karte(pa_x(0), 22, 1);                                      /* Rueckseite des Stapels */
    for (int j = 2; j < KH - 2; j++) for (int i = 2; i < KB - 2; i++)
        pkt(pa_x(0) + i, 22 + j, (i + j) % 4 == 0 || (i - j + 64) % 4 == 0 ? TINTE : PAPIER);
    for (int s = 0; s < 7; s++) for (int n = 0; n < Z.pa.n[s]; n++) karte(pa_x(s), pa_y(n), Z.pa.stapel[s][n]);
}

/* ==== Rechner ==== */
static const char TASTEN[] = "789/456*123-C0=+";
static void re_dreh(void)
{
    ANFANG
    maus_da(&HAND, 108, 140);
    strcpy(Z.re.anzeige, "3.14159");
    Z.re.taste = -1;
    WARTE(0.8f);
    for (;;) {
        Z.re.a = 2 + zuf(98), Z.re.b = 2 + zuf(28), Z.re.op = "/*-+"[zuf(4)];
        if (zuf(4) == 0) Z.re.a = 355, Z.re.b = 113, Z.re.op = '/';
        snprintf(Z.re.rechnung, sizeof Z.re.rechnung, "C%d%c%d=", (int)Z.re.a, Z.re.op, (int)Z.re.b);
        for (Z.re.i = 0; Z.re.rechnung[Z.re.i]; Z.re.i++) {
            Z.re.taste = strchr(TASTEN, Z.re.rechnung[Z.re.i]) - TASTEN;
            HIN(7 + Z.re.taste % 4 * 27 + 12, 50 + Z.re.taste / 4 * 23 + 10);
            buehne.druck = 1;
            {
                char c = Z.re.rechnung[Z.re.i], v = Z.re.i ? Z.re.rechnung[Z.re.i - 1] : 'C';
                int n = strlen(Z.re.anzeige);
                double a = Z.re.a, b = Z.re.b;
                if (c == 'C') strcpy(Z.re.anzeige, "0");
                else if (c == '=') snprintf(Z.re.anzeige, sizeof Z.re.anzeige, "%.7g", Z.re.op == '/' ? a / b : Z.re.op == '*' ? a * b
                                            : Z.re.op == '-' ? a - b : a + b);
                else if (c >= '0' && c <= '9') {
                    if (v < '0' || v > '9') n = 0;
                    Z.re.anzeige[n] = c, Z.re.anzeige[n + 1] = 0;
                }
            }
            WARTE(0.16f);
            buehne.druck = 0;
            WARTE(zufz(0.05f, 0.2f));
        }
        WARTE(2.2f);
    }
    ENDE
}
static void re_bild(void)
{
    fenster(121, 148, L("Rechner", "Calculator"), 1);
    rahmen(7, 21, 107, 24, TINTE);
    text(GROSS, 110 - 10 * (int)strlen(Z.re.anzeige), 23, Z.re.anzeige, TINTE);
    for (int i = 0; i < 16; i++) {
        char s[2] = {TASTEN[i], 0};
        knopf(7 + i % 4 * 27, 50 + i / 4 * 23, 24, 20, s, buehne.druck && i == Z.re.taste);
    }
}

/* ==== Dateien: Papierkram in Ordner und Korb ziehen ==== */
static void da_papier(int x, int y, int art)
{
    for (int j = 0; j < 24; j++) voll(x, y + j, j < 5 ? 13 + j : 18, 1, PAPIER);
    voll(x, y, 13, 1, TINTE);
    voll(x, y, 1, 24, TINTE);
    voll(x, y + 23, 18, 1, TINTE);
    voll(x + 17, y + 5, 1, 19, TINTE);
    bild(x + 12, y, "#\n##\n# #\n#  #\n#   #\n######\n");
    if (art == 0) for (int i = 0; i < 5; i++) voll(x + 3, y + 7 + i * 3, i == 4 ? 7 : 12, 1, TINTE);
    if (art == 1) bild(x + 4, y + 8, "     ##\n    #\n ### ###\n#########\n#########\n#########\n#########\n #######\n  ## ##\n");
    if (art == 2) bild(x + 5, y + 8, "   ####\n   #  #\n   #  #\n   #  #\n   #  #\n ### ##\n### ###\n##  ##\n");
}
static void da_ordner(int x, int y, int an)
{
    voll(x + 1, y + 3, 28, 19, PAPIER);
    rahmen(x, y + 3, 30, 20, TINTE);
    voll(x + 1, y, 11, 4, PAPIER);
    voll(x + 1, y, 11, 1, TINTE), voll(x, y + 1, 1, 3, TINTE), voll(x + 12, y + 1, 1, 3, TINTE);
    voll(x + 1, y + 6, 28, 1, TINTE);
    if (an) umkehren(x + 1, y + 7, 28, 15);
}
static void da_korb(int x, int y, int an)
{
    bild(x, y, "       ######\n       #    #\n ##################\n #oooooooooooooooo#\n ##################\n");
    for (int j = 0; j < 20; j++) voll(x + 2 + j / 10, y + 5 + j, 16 - j / 10 * 2, 1, an ? TINTE : PAPIER);
    for (int j = 0; j < 20; j++) pkt(x + 2 + j / 10, y + 5 + j, TINTE), pkt(x + 17 - j / 10, y + 5 + j, TINTE);
    for (int i = 0; i < 3; i++) voll(x + 6 + i * 3, y + 7, 1, 15, an ? PAPIER : TINTE);
    voll(x + 3, y + 25, 14, 1, TINTE);
}
enum { DA_ZIELE = 3 };
static const char *DA_NAME[8][2] = {{"brief.txt", "letter.txt"}, {"apfel.xbm", "apple.xbm"}, {"lied.mod", "song.mod"}, {"ernte.dat", "crop.dat"},
    {"liste.txt", "list.txt"}, {"kern.xbm", "seed.xbm"}, {"polka.mod", "polka.mod"}, {"notiz.txt", "note.txt"}};
static const int DA_ART[8] = {0, 1, 2, 0, 0, 1, 2, 0};
static int da_x(int i) { return 21 + i % 4 * 50; }
static int da_y(int i) { return 24 + i / 4 * 38; }
static int da_zx(int z) { return 18 + z * 70; }
static void da_last(void) { da_papier(0, 0, Z.da.papier); }
static void da_dreh(void)
{
    static int f[8];
    ANFANG
    maus_da(&PFEIL, 100, 90);
    Z.da.ziel = -1;
    for (;;) {
        memset(Z.da.weg, 0, sizeof Z.da.weg);
        for (Z.da.i = 0; Z.da.i < 8; Z.da.i++) f[Z.da.i] = Z.da.i;
        mischen(f, 8);
        WARTE(0.6f);
        for (Z.da.i = 0; Z.da.i < 8; Z.da.i++) {
            Z.da.d = f[Z.da.i];
            HIN(da_x(Z.da.d) + 8, da_y(Z.da.d) + 12);
            WARTE(0.12f);
            Z.da.papier = DA_ART[Z.da.d];
            Z.da.weg[Z.da.d] = 1;
            last = da_last, last_dx = 8, last_dy = 12;
            Z.da.wohin = Z.da.papier == 1 ? 0 : Z.da.papier == 2 ? 1 : zuf(3) ? 2 : 0;
            HIN(da_zx(Z.da.wohin) + 13, 115);
            WARTE(0.15f);
            last = NULL;
            WARTE(0.3f);
        }
        HIN(120, 90);
        WARTE(1.6f);
    }
    ENDE
}
static void da_bild(void)
{
    const char *n[3] = {L("Bilder", "Images"), "Musik", L("Korb", "Trash")};
    if (!deutsch) n[1] = "Music";
    fenster(208, 144, L("Dateien", "Files"), 0);
    for (int i = 0; i < 8; i++) if (!Z.da.weg[i]) {
        da_papier(da_x(i), da_y(i), DA_ART[i]);
        mittig(KLEIN, da_x(i) - 16, 50, da_y(i) + 26, DA_NAME[i][L(0, 1)], TINTE);
    }
    voll(2, 101, 204, 1, TINTE);
    for (int z = 0; z < DA_ZIELE; z++) {
        int ueber = last && MX >= da_zx(z) && MX < da_zx(z) + 28 && MY > 101;
        if (z < 2) da_ordner(da_zx(z), 107, ueber);
        else da_korb(da_zx(z) + 5, 105, ueber);
        mittig(KLEIN, da_zx(z) - 10, 50, 132, n[z], TINTE);
    }
}

/* ==== Fragen ==== */
static const char *FRAGEN[8][4] = {
    {"Kern gefunden.", "Einpflanzen?", "Seed found.", "Plant it?"}, {"Diesen Rechner", "behalten?", "Keep this", "computer?"},
    {"Noch einen Apfel", "essen?", "Eat another", "apple?"}, {"Der Drucker brennt.", "Nochmal versuchen?", "Printer on fire.", "Try again?"},
    {"Wurm im Apfel.", "Trotzdem öffnen?", "Worm in apple.", "Open anyway?"}, {"Fenster schließen?", "Es zieht.", "Close window?", "It is drafty."},
    {"Ende der Diskette.", "Bitte wenden.", "End of floppy.", "Please flip it."}, {"Jetzt schlafen", "gehen?", "Go to sleep", "now?"}};
static void fr_dreh(void)
{
    ANFANG
    maus_da(&HAND, 178, 40);
    Z.fr.druck = -1;
    for (Z.fr.i = 0; Z.fr.i < 8; Z.fr.i++) Z.fr.folge[Z.fr.i] = Z.fr.i;
    mischen(Z.fr.folge, 8);
    for (Z.fr.i = 0;; Z.fr.i = (Z.fr.i + 1) % 8) {
        WARTE(zufz(1.5f, 2.2f));
        Z.fr.k = zuf(3);
        if (zuf(3) == 0) {                                      /* kurz zoegern */
            HIN(10 + (Z.fr.k + 1) % 3 * 61 + 28, 80);
            WARTE(0.5f);
        }
        HIN(10 + Z.fr.k * 61 + 26 + zuf(10), 78 + zuf(5));
        WARTE(0.2f);
        Z.fr.druck = Z.fr.k;
        WARTE(0.22f);
        Z.fr.druck = -1;
        WARTE(0.12f);
    }
    ENDE
}
static void fr_bild(void)
{
    const char *k[3] = {L("Ja", "Yes"), L("Nein", "No"), L("Weiß nicht", "Maybe")}, **t = FRAGEN[Z.fr.folge[Z.fr.i]] + L(0, 2);
    fenster(200, 100, L("Frage", "Question"), 2);
    bild(12, 25, "           ####\n          ###\n         ##\n   ##### ## #####\n  ###############\n #################\n###################\n"
                 "###################\n#######ooooo#######\n######oo###oo######\n##########oo#######\n#########oo########\n#########oo########\n"
                 " #################\n #######ooo#######\n  ######ooo######\n   #############\n    ###########\n      ### ###\n");
    text(NORMAL, 44, 24, t[0], TINTE);
    text(NORMAL, 44, 38, t[1], TINTE);
    voll(8, 60, 184, 1, TINTE);
    for (int i = 0; i < 3; i++) {
        knopf(10 + i * 61, 68, 57, 20, i == 2 ? "" : k[i], Z.fr.druck == i);
        if (i == 2) mittig(KLEIN, 132, 57, 74, k[2], Z.fr.druck == 2 ? PAPIER : TINTE);
    }
}

/* ==== Steine ==== */
static void st_form(int f, int dreh, int a[4][2])
{
    static const int8_t F[7][8] = {{0, 0, 0, 1, 0, 2, 0, 3}, {0, 0, 0, 1, 1, 0, 1, 1}, {0, 0, 0, 1, 0, 2, 1, 1}, {0, 0, 0, 1, 0, 2, 1, 0},
                                   {0, 0, 0, 1, 0, 2, 1, 2}, {0, 1, 0, 2, 1, 0, 1, 1}, {0, 0, 0, 1, 1, 1, 1, 2}};
    int my = 9, mx = 9;
    for (int i = 0; i < 4; i++) a[i][0] = F[f][2 * i], a[i][1] = F[f][2 * i + 1];
    while (dreh--) for (int i = 0; i < 4; i++) { int t = a[i][0]; a[i][0] = a[i][1]; a[i][1] = -t; }
    for (int i = 0; i < 4; i++) my = KLEINER(my, a[i][0]), mx = KLEINER(mx, a[i][1]);
    for (int i = 0; i < 4; i++) a[i][0] -= my, a[i][1] -= mx;
}
static int st_passt(int f, int d, int x, int y)
{
    int a[4][2];
    st_form(f, d, a);
    for (int i = 0; i < 4; i++) {
        int j = y + a[i][0], k = x + a[i][1];
        if (k < 0 || k > 9 || j > 17 || (j >= 0 && Z.st.feld[j][k])) return 0;
    }
    return 1;
}
static void st_planen(void)                                     /* Lage mit den wenigsten Loechern suchen */
{
    float best = -1e9f;
    for (int d = 0; d < 4; d++) for (int x = 0; x < 10; x++) {
        if (!st_passt(Z.st.form, d, x, 0)) continue;
        int y = 0, a[4][2];
        uint8_t f[18][10];
        while (st_passt(Z.st.form, d, x, y + 1)) y++;
        memcpy(f, Z.st.feld, sizeof f);
        st_form(Z.st.form, d, a);
        for (int i = 0; i < 4; i++) f[y + a[i][0]][x + a[i][1]] = 1;
        float w = zufz(0, 0.2f);
        int vor = 0;
        for (int j = 0; j < 18; j++) { int n = 0; for (int k = 0; k < 10; k++) n += !!f[j][k]; w += n == 10 ? 7.6f : 0; }
        for (int k = 0; k < 10; k++) {
            int h = 0, l = 0;
            for (int j = 0; j < 18; j++) { if (f[j][k] && !h) h = 18 - j; if (h && !f[j][k]) l++; }
            w -= 0.51f * h + 3.6f * l;
            if (k) w -= 0.18f * 2 * abs(h - vor);
            vor = h;
        }
        if (w > best) best = w, Z.st.zx = x, Z.st.zd = d;
    }
    if (best < -1e8f) Z.st.zx = -1;
}
static void st_dreh(void)
{
    ANFANG
    for (int j = 13; j < 18; j++) for (int k = 0, l = zuf(10); k < 10; k++) Z.st.feld[j][k] = k == l || zuf(5) == 0 ? 0 : 1 + zuf(7);
    Z.st.naechste = zuf(7);
    for (;;) {
        Z.st.form = Z.st.naechste, Z.st.naechste = zuf(7), Z.st.dreh = 0, Z.st.x = 3, Z.st.y = 0;
        st_planen();
        if (Z.st.zx < 0) {
            for (Z.st.i = 0; Z.st.i < 18; Z.st.i++) { memset(Z.st.feld[Z.st.i], 0, 10); WARTE(0.06f); }
            Z.st.punkte = 0;
            continue;
        }
        WARTE(0.25f);
        while (Z.st.dreh != Z.st.zd || Z.st.x != Z.st.zx) {
            if (Z.st.dreh != Z.st.zd) Z.st.dreh++;
            else Z.st.x += Z.st.zx > Z.st.x ? 1 : -1;
            while (!st_passt(Z.st.form, Z.st.dreh, Z.st.x, Z.st.y) && Z.st.x > 0) Z.st.x--;
            if (!st_passt(Z.st.form, Z.st.dreh, Z.st.x, Z.st.y)) { Z.st.x = Z.st.zx, Z.st.dreh = Z.st.zd; }
            WARTE(0.11f);
        }
        while (st_passt(Z.st.form, Z.st.dreh, Z.st.x, Z.st.y + 1)) { Z.st.y++; WARTE(0.045f); }
        {
            int a[4][2];
            st_form(Z.st.form, Z.st.dreh, a);
            for (int i = 0; i < 4; i++) Z.st.feld[Z.st.y + a[i][0]][Z.st.x + a[i][1]] = Z.st.form + 1;
            Z.st.form = -1, Z.st.nv = 0, Z.st.punkte += 5;
            for (int j = 0; j < 18; j++) {
                int n = 0;
                for (int k = 0; k < 10; k++) n += !!Z.st.feld[j][k];
                if ((Z.st.voll[j] = n == 10)) Z.st.nv++;
            }
        }
        if (Z.st.nv) {
            for (Z.st.i = 0; Z.st.i < 5; Z.st.i++) {            /* volle Reihen loesen sich von der Mitte her auf */
                for (int j = 0; j < 18; j++) if (Z.st.voll[j]) Z.st.feld[j][4 - Z.st.i] = Z.st.feld[j][5 + Z.st.i] = 0;
                WARTE(0.06f);
            }
            for (int j = 0; j < 18; j++) if (Z.st.voll[j]) {
                memmove(Z.st.feld[1], Z.st.feld[0], j * 10);
                memset(Z.st.feld[0], 0, 10);
            }
            Z.st.punkte += (int[]){0, 40, 100, 300, 1200}[Z.st.nv];
        }
        WARTE(0.12f);
    }
    ENDE
}
static void st_stein(int x, int y, int art)
{
    static const int STUFE[8] = {0, 64, 0, 32, 48, 16, 40, 24};
    raster(x, y, 6, 6, STUFE[art]);
    rahmen(x, y, 6, 6, TINTE);
}
static void st_bild(void)
{
    fenster(128, 154, L("Steine", "Blocks"), 1);
    rahmen(7, 21, 73, 129, TINTE);
    for (int j = 0; j < 18; j++) for (int i = 0; i < 10; i++)
        if (Z.st.feld[j][i]) st_stein(9 + i * 7, 23 + j * 7, Z.st.feld[j][i]);
    int a[4][2];
    if (Z.st.form >= 0) {
        st_form(Z.st.form, Z.st.dreh, a);
        for (int i = 0; i < 4; i++) st_stein(9 + (Z.st.x + a[i][1]) * 7, 23 + (Z.st.y + a[i][0]) * 7, Z.st.form + 1);
    }
    text(KLEIN, 86, 22, L("Weiter", "Next"), TINTE);
    rahmen(86, 31, 36, 24, TINTE);
    st_form(Z.st.naechste, 0, a);
    for (int i = 0; i < 4; i++) st_stein(90 + a[i][1] * 7, 36 + a[i][0] * 7, Z.st.naechste + 1);
    char s[16];
    text(KLEIN, 86, 64, L("Punkte", "Score"), TINTE);
    snprintf(s, sizeof s, "%05d", Z.st.punkte);
    text(NORMAL, 87, 73, s, TINTE);
}

/* ==== Regler ==== */
static int rg_x(int i) { return 74 + Z.rg.wert[i]; }
static int rg_y(int i) { return 25 + i * 19; }
static void rg_griff(int x, int y)
{
    voll(x, y, 9, 13, PAPIER);
    rahmen(x, y, 9, 13, TINTE);
    voll(x + 3, y + 3, 1, 7, TINTE);
    voll(x + 5, y + 3, 1, 7, TINTE);
}
static void rg_last(void) { rg_griff(0, 0); }
static void rg_dreh(void)
{
    ANFANG
    maus_da(&PFEIL, 150, 120);
    Z.rg.wert[0] = 30, Z.rg.wert[1] = 64, Z.rg.wert[2] = 80, Z.rg.haken[0] = Z.rg.haken[2] = 1, Z.rg.zieh = -1;
    for (;;) {
        for (Z.rg.i = 0; Z.rg.i < 8; Z.rg.i++) Z.rg.folge[Z.rg.i] = Z.rg.i;
        mischen(Z.rg.folge, 8);
        for (Z.rg.i = 0; Z.rg.i < 8; Z.rg.i++) {
            Z.rg.k = Z.rg.folge[Z.rg.i];
            WARTE(zufz(0.2f, 0.6f));
            if (Z.rg.k < 3) {
                HIN(rg_x(Z.rg.k) + 4, rg_y(Z.rg.k) + 6);
                WARTE(0.15f);
                Z.rg.zieh = Z.rg.k, last = rg_last, last_dx = 4, last_dy = 6;
                HIN(78 + zuf(107), rg_y(Z.rg.k) + 6);
                WARTE(0.15f);
                Z.rg.zieh = -1, last = NULL;
            } else if (Z.rg.k < 6) {
                HIN(17, 95 + (Z.rg.k - 3) * 15);
                WARTE(0.12f);
                Z.rg.haken[Z.rg.k - 3] ^= 1;
                WARTE(0.2f);
            } else {
                Z.rg.k = (Z.rg.punkt + 1 + zuf(2)) % 3;
                HIN(117, 95 + Z.rg.k * 15);
                WARTE(0.12f);
                Z.rg.punkt = Z.rg.k;
                WARTE(0.2f);
            }
        }
    }
    ENDE
}
static void rg_schritt(void) { if (Z.rg.zieh >= 0) Z.rg.wert[Z.rg.zieh] = MX - 78; }
static void rg_bild(void)
{
    const char *n[3] = {L("Ton", "Sound"), L("Kontrast", "Contrast"), L("Tempo", "Speed")},
               *h[3] = {L("Apfel links", "Apple left"), L("Piepsen", "Beep"), L("Schnurren", "Purr")},
               *p[3] = {L("Kuchen", "Pie"), L("Kompott", "Sauce"), L("Most", "Cider")};
    fenster(200, 142, L("Einstellungen", "Settings"), 0);
    for (int i = 0; i < 3; i++) {
        text(NORMAL, 10, rg_y(i), n[i], TINTE);
        for (int k = 0; k <= 106; k++) if (k % 2 == 0) voll(78 + k, rg_y(i) + 5, 1, 1, TINTE), voll(79 + k - (k == 106), rg_y(i) + 6, 1, 1, TINTE);
        for (int k = 0; k < 5; k++) voll(78 + k * 106 / 4, rg_y(i) + 14, 1, 2, TINTE);
        if (Z.rg.zieh != i) rg_griff(rg_x(i), rg_y(i));
    }
    voll(8, 83, 184, 1, TINTE);
    voll(100, 83, 1, 51, TINTE);
    for (int i = 0; i < 3; i++) {
        int y = 90 + i * 15;
        rahmen(12, y, 11, 11, TINTE);
        if (Z.rg.haken[i]) linie(14, y + 2, 20, y + 8, 1, TINTE), linie(20, y + 2, 14, y + 8, 1, TINTE);
        text(NORMAL, 28, y - 1, h[i], TINTE);
        ellipse(112, y, 11, 11, PAPIER, TINTE);
        if (Z.rg.punkt == i) ellipse(115, y + 3, 5, 5, TINTE, TINTE);
        text(NORMAL, 128, y - 1, p[i], TINTE);
    }
}

/* ==== Menü: was unter der Zeigerspitze liegt, ist gewählt ==== */
enum { ME_B = 104, ME_Z = 15 };
static const char *ME[2][8] = {{"Neues Fenster", "Programme", "Spiele", "Obstkorb", "Aufräumen", "Neu zeichnen", "Abmelden", NULL},
                               {"New window", "Programs", "Games", "Fruit basket", "Tidy up", "Redraw", "Log out", NULL}};
static const char *MEU[3][2][5] = {{{"xterm", "xclock", "xeyes", "bitmap", "Rechner"}, {"xterm", "xclock", "xeyes", "bitmap", "Calculator"}},
                                   {{"Minen", "Steine", "Patience", "Leben", "Schlange"}, {"Mines", "Blocks", "Patience", "Life", "Snake"}},
                                   {{"Boskoop", "Cox Orange", "Jonathan", "Renette", "Klarapfel"}, {"Boskoop", "Cox Orange", "Jonathan", "Renette", "Klarapfel"}}};
static int me_y(int i) { return 20 + i * ME_Z; }
static void me_dreh(void)
{
    ANFANG
    maus_da(&PFEIL, 60, 9);
    for (;;) {
        for (Z.me.i = 1; Z.me.i < 4; Z.me.i++) {
            HIN(66 + zuf(20), me_y(Z.me.i) + 7);
            WARTE(0.35f);
            Z.me.offen = Z.me.i;
            WARTE(0.3f);
            HIN(ME_B + 14, me_y(Z.me.i) + 7);
            HIN(ME_B + 34 + zuf(16), me_y(Z.me.i) + 7 + ME_Z * (1 + zuf(4)));
            Z.me.wahl = 1;                                      /* angeklickt: blinzelt zweimal */
            WARTE(0.1f);
            Z.me.wahl = 0;
            WARTE(0.1f);
            Z.me.wahl = 1;
            WARTE(0.1f);
            Z.me.wahl = 0;
            Z.me.offen = 0;
            WARTE(0.7f);
        }
        HIN(50, me_y(6) + 7);
        WARTE(0.5f);
        HIN(46, me_y(0) + 7);
        WARTE(0.5f);
    }
    ENDE
}
static void me_bild(void)
{
    int l = !deutsch;
    voll(0, 0, ME_B, 128, PAPIER);
    rahmen(1, 1, ME_B - 2, 126, TINTE);
    voll(2, 2, ME_B - 4, 15, TINTE);
    mittig(FETT, 0, ME_B, 3, L("Obstgarten", "Orchard"), PAPIER);
    for (int i = 0; i < 7; i++) {
        text(NORMAL, 9, me_y(i) + 1, ME[l][i], TINTE);
        if (i > 0 && i < 4) bild(ME_B - 13, me_y(i) + 4, "#\n###\n#####\n#######\n#####\n###\n#\n");
        if (i == Z.me.offen && i ? 1 : !Z.me.offen && MX > 2 && MX < ME_B - 2 && MY >= me_y(i) && MY < me_y(i) + ME_Z)
            umkehren(2, me_y(i), ME_B - 4, ME_Z);
    }
    if (Z.me.offen) {
        int x = ME_B - 4, y = me_y(Z.me.offen) - 2, b = 84;
        voll(x, y, b, 5 * ME_Z + 4, PAPIER);
        rahmen(x + 1, y + 1, b - 2, 5 * ME_Z + 2, TINTE);
        for (int i = 0; i < 5; i++) {
            int yy = y + 2 + i * ME_Z;
            text(NORMAL, x + 9, yy + 1, MEU[Z.me.offen - 1][l][i], TINTE);
            if (MX > x + 1 && MY >= yy && MY < yy + ME_Z && !Z.me.wahl) umkehren(x + 2, yy, b - 4, ME_Z);
        }
    }
}

/* ==== Musik ==== */
static const char *LIEDER[4][2] = {{"Lagerfeuer im Obstgarten", "Campfire in the orchard"}, {"Modem-Walzer in 14.4", "Modem waltz in 14.4"},
                                   {"Hummelflug, 8 Bit", "Bumblebee, 8 bit"}, {"Kernel Panic Polka", "Kernel panic polka"}};
static void sp_dreh(void)
{
    ANFANG
    maus_da(&HAND, 176, 30);
    Z.sp.lied = zuf(4), Z.sp.spielt = 1, Z.sp.t = zuf(90);
    for (;;) {
        WARTE(zufz(5, 7));
        HIN(144, 103);
        WARTE(0.15f);
        buehne.druck = 1;
        WARTE(0.18f);
        buehne.druck = 0;
        Z.sp.lied = (Z.sp.lied + 1) % 4, Z.sp.t = 0;
        WARTE(0.3f);
        HIN(100 + zuf(80), 40 + zuf(30));
    }
    ENDE
}
static void sp_schritt(void)
{
    Z.sp.t += 1 / 30.0f;
    float t = Z.sp.t, tempo = 1.7f + 0.25f * Z.sp.lied, schlag = expf(-fmodf(t * tempo, 1) * 3.5f);
    for (int i = 0; i < 19; i++) {
        float z = 0.1f + schlag * GROESSER(0, 1 - i / 7.0f) * 0.75f + 0.55f * fabsf(sinf(t * (1.1f + i * 0.13f) + i * 2.4f + Z.sp.lied)) * (1.1f - i / 28.0f);
        z = KLEINER(z, 1);
        Z.sp.h[i] += (z - Z.sp.h[i]) * (z > Z.sp.h[i] ? 0.6f : 0.14f);
    }
}
static void sp_bild(void)
{
    char s[16];
    fenster(196, 122, L("Musik", "Music"), 2);
    rahmen(8, 21, 180, 50, TINTE);
    for (int i = 0; i < 19; i++) for (int k = 0; k < (int)(Z.sp.h[i] * 15 + 0.5f); k++) voll(12 + i * 9 + 1, 66 - k * 3, 7, 2, TINTE);
    text(NORMAL, 8, 74, LIEDER[Z.sp.lied][L(0, 1)], TINTE);
    snprintf(s, sizeof s, "%d:%02d", (int)Z.sp.t / 60, (int)Z.sp.t % 60);
    text(NORMAL, 188 - 24, 74, s, TINTE);
    rahmen(8, 88, 180, 5, TINTE);
    voll(9, 89, KLEINER(178, (int)(Z.sp.t * 178 / 150)), 3, TINTE);
    static const char *K[5] = {"#    #\n#   ##\n#  ###\n# ####\n#  ###\n#   ##\n#    #\n", "##\n####\n######\n#######\n######\n####\n##\n",
        "##  ##\n##  ##\n##  ##\n##  ##\n##  ##\n##  ##\n##  ##\n", "#    #\n##   #\n###  #\n#### #\n###  #\n##   #\n#    #\n",
        "   #\n  ###\n #####\n#######\n\n#######\n#######\n"};
    for (int i = 0; i < 5; i++) {
        knopf(22 + i * 31, 97, 26, 15, "", buehne.druck && i == 3);
        if (!(buehne.druck && i == 3)) bild(22 + i * 31 + 10, 101, K[i]);
    }
}

/* ==== Sortenbuch: schattierte Aepfel, Punkt fuer Punkt gerechnet ==== */
typedef struct { const char *name, *her[2], *jahr[2], *geschmack[2]; float b, h; int schale; } Sorte;
static const Sorte SORTEN[] = {
    {"Boskoop", {"Niederlande", "Netherlands"}, {"1856", "1856"}, {"säuerlich", "tart"}, 1.0f, 0.90f, 1},
    {"Gravensteiner", {"Gravenstein", "Gravenstein"}, {"vor 1669", "before 1669"}, {"würzig", "spicy"}, 0.98f, 0.92f, 2},
    {"Kronprinz", {"Steiermark", "Styria"}, {"um 1860", "c. 1860"}, {"mild", "mild"}, 1.0f, 0.82f, 0},
    {"Cox Orange", {"England", "England"}, {"um 1825", "c. 1825"}, {"nussig, süß", "nutty, sweet"}, 0.92f, 0.86f, 2},
    {"Ananasrenette", {"Niederlande", "Netherlands"}, {"um 1820", "c. 1820"}, {"wie Ananas", "pineapple"}, 0.84f, 0.90f, 1},
    {"Berner Rosen", {"Schweiz", "Switzerland"}, {"1888", "1888"}, {"süß", "sweet"}, 0.96f, 0.92f, 0},
    {"Jonathan", {"New York", "New York"}, {"um 1826", "c. 1826"}, {"süß, fein", "sweet, fine"}, 0.90f, 0.94f, 0},
};
static void so_apfel(int x0, int y0, const Sorte *s, float fort)
{
    for (int y = 0; y < 84; y++) for (int x = 0; x < 84; x++) {
        if (bayer(x, y) >= fort * 64) continue;
        float u = (x - 41.5f) / (36 * s->b), v = (y - 47) / (35 * s->h);
        float mulde = 0.30f * expf(-u * u * 9) * (v < 0), unten = 0.12f * expf(-u * u * 14) * (v > 0);
        float r = u * u * (1 + 0.16f * v) + powf(fabsf(v) / (1 - mulde - unten), 2.2f);
        if (r > 1) continue;
        float nz = sqrtf(1 - r), licht = -0.50f * u - 0.55f * v + 0.67f * nz;
        float dunkel = 0.80f - 0.85f * licht;
        if (s->schale == 1 && (bayer(x * 5 + y * 3, y * 7 + x) < 7)) dunkel += 0.25f;     /* rau */
        if (s->schale == 2) dunkel += 0.13f * sinf(u / (0.25f + nz) * 11);                 /* Streifen */
        float glanz = (u + 0.42f) * (u + 0.42f) + (v + 0.42f) * (v + 0.42f);
        if (glanz < 0.02f) dunkel = 0;
        int rand_ = r > 0.955f;
        pkt(x0 + x, y0 + y, rand_ || bayer(x, y) < dunkel * 64 ? TINTE : PAPIER);
    }
    if (fort > 0.5f) {
        for (int i = 0; i < 17; i++) voll(x0 + 41 + i * i / 60, y0 + 24 - i, 3, 1, TINTE);
        for (int y = 0; y < 15; y++) for (int x = 0; x < 28; x++) {        /* Blatt */
            float t = x / 27.0f, m = 11 - 8 * t, w = 6.5f * sinf(t * (float)M_PI);
            if (fabsf(y - m) <= w) pkt(x0 + 46 + x, y0 + 4 + y, fabsf(y - m) > w - 1 || fabsf(y - m) < 0.6f || (y > m && (x + y) % 2) ? TINTE : PAPIER);
        }
    }
}
static void so_dreh(void)
{
    ANFANG
    maus_da(&HAND, 100, 116);
    Z.so.seit = -9;
    for (;;) {
        WARTE(zufz(4, 5));
        HIN(170 + zuf(12), 129);
        WARTE(0.15f);
        Z.so.druck = 1;
        WARTE(0.2f);
        Z.so.druck = 0;
        Z.so.i = (Z.so.i + 1) % ANZ(SORTEN), Z.so.seit = zeit;
        WARTE(0.3f);
        HIN(120 + zuf(60), 100 + zuf(14));
    }
    ENDE
}
static void so_bild(void)
{
    const Sorte *s = SORTEN + Z.so.i;
    int l = !deutsch;
    fenster(206, 146, L("Sortenbuch", "Apple book"), 0);
    rahmen(8, 24, 92, 114, TINTE);
    rahmen(10, 26, 88, 110, TINTE);
    so_apfel(12, 37, s, KLEINER(1, (zeit - Z.so.seit) / 0.7f));
    text(FETT, 107, 24, s->name, TINTE);
    voll(107, 38, 91, 1, TINTE);
    const char *k[3] = {L("Heimat", "Origin"), L("Bekannt", "Known"), L("Geschmack", "Taste")}, *w[3] = {s->her[l], s->jahr[l], s->geschmack[l]};
    for (int i = 0; i < 3; i++) {
        text(KLEIN, 107, 43 + i * 24, k[i], TINTE);
        text(NORMAL, 107, 51 + i * 24, w[i], TINTE);
    }
    knopf(107, 119, 40, 17, "<", 0);
    knopf(156, 119, 40, 17, ">", Z.so.druck);
}

/* ==== Leben ==== */
static void le_dreh(void)
{
    ANFANG
    for (;;) {
        for (int j = 0; j < 27; j++) for (int i = 0; i < 48; i++) Z.le.f[j][i] = zuf(100) < 28;
        for (Z.le.n = 0; Z.le.n < 260; Z.le.n++) {
            WARTE(0.12f);
            for (int j = 0; j < 27; j++) for (int i = 0; i < 48; i++) {
                int n = 0;
                for (int b = -1; b < 2; b++) for (int a = -1; a < 2; a++) if (a || b) n += Z.le.f[(j + b + 27) % 27][(i + a + 48) % 48];
                Z.le.g[j][i] = n == 3 || (n == 2 && Z.le.f[j][i]);
            }
            memcpy(Z.le.f, Z.le.g, sizeof Z.le.f);
        }
    }
    ENDE
}
static void le_bild(void)
{
    char s[24];
    fenster(204, 146, L("Leben", "Life"), 1);
    rahmen(4, 20, 196, 112, TINTE);
    for (int j = 0; j < 27; j++) for (int i = 0; i < 48; i++) if (Z.le.f[j][i]) voll(6 + i * 4, 22 + j * 4, 3, 3, TINTE);
    snprintf(s, sizeof s, "%s %d", L("Generation", "Generation"), Z.le.n + 1);
    text(KLEIN, 5, 135, s, TINTE);
    text(KLEIN, 200 - 6 * 5, 135, "B3/S23", TINTE);
}

/* ==== Verzeichnis ==== */
typedef struct { const char *name; int b, h; void (*dreh)(void), (*schritt)(void), (*bild)(void); } Fenster;
static const Fenster FENSTER[] = {
    {"sorten", 206, 146, so_dreh, NULL, so_bild},
    {"xterm", 204, 142, xt_dreh, NULL, xt_bild},
    {"xclock", 136, 152, NULL, NULL, uhr_bild},
    {"xeyes", 168, 126, augen_dreh, NULL, augen_bild},
    {"bitmap", 188, 142, bm_dreh, bm_schritt, bm_bild},
    {"minen", 120, 158, mi_dreh, NULL, mi_bild},
    {"malen", 198, 142, ma_dreh, ma_schritt, ma_bild},
    {"patience", 207, 156, pa_dreh, NULL, pa_bild},
    {"rechner", 121, 148, re_dreh, NULL, re_bild},
    {"dateien", 208, 144, da_dreh, NULL, da_bild},
    {"frage", 200, 100, fr_dreh, NULL, fr_bild},
    {"steine", 128, 154, st_dreh, NULL, st_bild},
    {"regler", 200, 142, rg_dreh, rg_schritt, rg_bild},
    {"menue", 184, 145, me_dreh, NULL, me_bild},
    {"musik", 196, 122, sp_dreh, sp_schritt, sp_bild},
    {"leben", 204, 146, le_dreh, NULL, le_bild},
};
