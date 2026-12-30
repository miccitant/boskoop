/* Die Fenster. Jedes hat ein Drehbuch (was geschieht), ein Bild (wie es aussieht) und, wo beim Ziehen laufend etwas
   passiert, einen Schritt. Es lebt immer nur eines, darum liegt sein Zustand einfach in Z.

   Drehbuch: eine Funktion, die an WARTE/HIN/ZIEH anhaelt und spaeter genau dort weitermacht. Was zwischen zwei Halten
   ueberleben soll, muss in Z stehen (nicht in lokalen Variablen). */

static int deutsch = 1, nacht;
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
static void kante(int x, int y, int b, int h, int oben, int unten)     /* Lichtkante oben und links, Schatten unten und rechts */
{
    voll(x, y, b, 1, oben), voll(x, y, 1, h, oben);
    voll(x + 1, y + h - 1, b - 1, 1, unten), voll(x + b - 1, y + 1, 1, h - 1, unten);
}
static void mulde(int x, int y, int b, int h, int innen)        /* vertiefte Flaeche */
{
    voll(x, y, b, h, innen);
    kante(x - 2, y - 2, b + 4, h + 4, SCHATTEN, LICHT);
    rahmen(x - 1, y - 1, b + 2, h + 2, TINTE);
}
static void fenster(int b, int h, const char *titel, int art)
{
    int tb = textbreite(TITEL_, titel), leiste = art == 1 ? AKZENT : PAPIER;
    voll(0, 0, b, h, PAPIER);
    rahmen(1, 1, b - 2, h - 2, TINTE);
    kante(2, 17, b - 4, h - 19, LICHT, SCHATTEN);
    voll(1, 16, b - 2, 1, TINTE);
    voll(2, 2, b - 4, 14, leiste);
    if (art == 0) {                                             /* twm: Knopf, Titel, Streifen, Griff */
        for (int y = 4; y < 14; y += 2) voll(18, y, b - 36, 1, AKZENT);
        voll((b - tb) / 2 - 6, 2, tb + 12, 14, PAPIER);
        text(TITEL_, (b - tb) / 2, 1, titel, TINTE);
        voll(4, 4, 10, 10, LICHT), rahmen(4, 4, 10, 10, TINTE), voll(7, 7, 4, 4, AKZENT);
        voll(b - 14, 4, 10, 10, LICHT), rahmen(b - 14, 4, 10, 10, TINTE), rahmen(b - 14, 4, 6, 6, TINTE);
    } else if (art == 1) {                                      /* mwm: farbige Leiste */
        kante(2, 2, b - 4, 14, PAPIER, TIEF);
        text(TITEL_, (b - tb) / 2 + 1, 2, titel, TIEF);
        text(TITEL_, (b - tb) / 2, 1, titel, LICHT);
        kante(4, 4, 10, 10, LICHT, TIEF), voll(6, 8, 6, 2, LICHT);
        kante(b - 14, 4, 10, 10, LICHT, TIEF), rahmen(b - 12, 6, 6, 6, LICHT);
    } else {                                                    /* fvwm: gerasterte Leiste */
        for (int y = 2; y < 16; y++) for (int x = 2; x < b - 2; x++) pkt(x, y, (x + y) & 1 ? ZWEIT : PAPIER);
        voll((b - tb) / 2 - 7, 2, tb + 14, 14, PAPIER);
        voll((b - tb) / 2 - 8, 2, 1, 14, TINTE), voll((b + tb) / 2 + 7, 2, 1, 14, TINTE);
        text(TITEL_, (b - tb) / 2, 1, titel, TINTE);
        voll(2, 2, 14, 14, LICHT);
        voll(16, 2, 1, 14, TINTE);
        bild1(5, 5, "#     #\n##   ##\n ## ##\n  ###\n  ###\n ## ##\n##   ##\n#     #\n", AKZENT);
    }
}

static void knopfform(int x, int y, int b, int h, int flaeche_, int gedrueckt)
{
    if (!gedrueckt) voll(x + 2, y + h, b - 2, 1, TIEF), voll(x + b, y + 2, 1, h - 2, TIEF), pkt(x + b - 1, y + h - 1, TIEF);
    voll(x + 1, y + 1, b - 2, h - 2, gedrueckt ? TIEF : flaeche_);
    if (!gedrueckt) voll(x + 2, y + h - 2, b - 3, 1, flaeche_ == LICHT ? SCHATTEN : TIEF), voll(x + b - 2, y + 2, 1, h - 3, flaeche_ == LICHT ? SCHATTEN : TIEF);
    voll(x + 1, y, b - 2, 1, TINTE), voll(x + 1, y + h - 1, b - 2, 1, TINTE);
    voll(x, y + 1, 1, h - 2, TINTE), voll(x + b - 1, y + 1, 1, h - 2, TINTE);
}
static void knopf(int x, int y, int b, int h, const char *t, int gedrueckt)
{
    knopfform(x, y, b, h, LICHT, gedrueckt);
    mittig(NORMAL, x, b, y + (h - 13) / 2, t, gedrueckt ? LICHT : TINTE);
}

/* ---- Aepfel: Punkt fuer Punkt gerechnet, zwischen festen Toenen gerastert ----
   dreh: Drehung um den Stiel in Umlaeufen; fort: 0 .. 1, wie weit der Apfel schon da ist */
static void apfel_malen(int x0, int y0, int g, int sorte, float dreh, float fort)
{
    const Sorte *s = SORTEN + sorte;
    int war = satz, stiel = g > 50 ? g / 5 : g / 6;
    float R = (g - stiel) / 2.0f, mx = x0 + g / 2.0f - 0.5f, my = y0 + stiel + R - 0.5f, w0 = dreh * 2 * (float)M_PI;
    satz = sorte;
    for (int y = y0 + stiel - 2; y < y0 + g + 2; y++) for (int x = x0 - 3; x < x0 + g + 3; x++) {
        if (bayer(x, y) >= fort * 64) continue;
        float v = (y - my) / (R * s->h), u = (x - mx) / (R * s->b * (1 - s->konisch * v));
        if (u * u > 1.1f || v * v > 1.3f) continue;
        float mulde_ = 0.30f * expf(-u * u * 9) * (v < 0), unten = 0.12f * expf(-u * u * 14) * (v > 0);
        float r = u * u + powf(fabsf(v) / (1 - mulde_ - unten), 2.2f);
        if (r > 1) continue;
        float nz = sqrtf(1 - r), licht = -0.50f * u - 0.55f * v + 0.67f * nz, d = 1 - licht;
        float laenge = atan2f(u, nz) + w0;                      /* wo auf der Schale, von Stiel zu Stiel gesehen */
        float rot = s->rot + 0.55f * (cosf(laenge - 0.9f) * 0.75f - 0.30f * v) * (1 - 0.6f * s->rot);
        if (s->schale == 2) rot += 0.34f * sinf(laenge * 9 + 2.2f * sinf(laenge * 3 + v * 2)) * (1 - v * v * 0.4f);
        if (s->schale == 3 || s->schale == 0) rot += 0.10f * sinf(laenge * 7 + v * 5);
        if (v < -0.35f) rot -= (-0.35f - v) * 1.1f;             /* um den Stiel bleibt die Grundfarbe */
        int l = (int)floorf((laenge / (2 * (float)M_PI) + 4) * 26), b_ = (int)floorf((v + 2) * 9);
        uint32_t h = hash(l % 26, b_ + sorte * 64);
        int rau = 0, stern = 0;
        if (s->schale == 1) rau = (hash((int)floorf((laenge + 30) * R * 0.55f), (int)floorf((v + 3) * R * 0.55f)) & 7) == 0;
        if (s->schale == 3 && h % 4 == 0) stern = 1;
        float korn = 0.06711056f * (x & 255) + 0.00583715f * (y & 255);
        korn = 52.9829189f * (korn - floorf(korn));            /* anderes Raster als beim Licht, sonst gibt es Streifen */
        int deck = korn - floorf(korn) < rot;
        float glanz = (u + 0.40f) * (u + 0.40f) * 1.1f + (v + 0.42f) * (v + 0.42f) * 1.6f;
        d += rau * 0.22f + 0.20f * mulde_ * 3 * (v < -0.3f);
        if (r > 0.80f && u + v > 0.7f) d -= 0.25f * (r - 0.80f) / 0.2f;     /* Gegenlicht am Rand */
        d = d * 2.6f + 0.42f;                                   /* 0 Licht .. 1 Farbe .. 2 dunkel .. 3 Tinte */
        d = glanz < 0.035f ? -1 : glanz < 0.10f ? KLEINER(d, 0.5f) : KLEINER(d, g > 50 ? 2.75f : 2.45f);
        d += (bayer(x, y) + 0.5f) / 64 - 0.5f;
        if (stern && glanz > 0.05f && hypotf(fmodf((laenge / (2 * (float)M_PI) + 4) * 26, 1) - 0.5f, fmodf((v + 2) * 9, 1) - 0.5f) < 0.24f) deck = 0, d = 1;
        int st = r > 1 - 3.0f / R ? GROESSER(2, (int)lroundf(d)) : (int)lroundf(d);
        pkt(x, y, st <= 0 ? LICHT : st == 1 ? (deck ? BACKE : GRUND) : st == 2 ? (deck ? BACKE_D : GRUND_D) : TINTE);
    }
    if (fort > 0.6f) {                                          /* Stiel und Blatt */
        int sx = (int)lroundf(mx), oben = y0 + stiel + (int)(R * 0.42f), dick = g > 50 ? 3 : g > 24 ? 2 : 1, hoch = oben - y0 - 2;
        for (int i = 0; i <= hoch; i++) {
            int x = sx + i * i * g / 84 / 60;
            voll(x, oben - i, dick, 1, g > 50 ? TINTE : GRUND_D);
            if (g > 50 && i > 2) pkt(x, oben - i, GRUND_D);
        }
        int bl = g / 3, bh = GROESSER(2, g / 13);
        for (int y = -bh - 1; y <= bh + 1; y++) for (int x = 0; x < bl; x++) {
            float t = x / (float)(bl - 1), m = -0.30f * bl * t + 0.12f * bl, w = bh * sinf(powf(t, 0.8f) * (float)M_PI), e = y - m;
            if (fabsf(e) > w) continue;
            int rand_ = fabsf(e) > w - 1, ader = fabsf(e) < 0.5f;
            pkt(sx + dick + x, y0 + stiel / 2 + 2 + y, g > 40 && (rand_ || ader) ? TINTE : BLATT);
        }
    }
    satz = war;
}

/* Einen Apfel zu rechnen dauert laenger als das ganze Fenster drumherum. Die letzten werden darum aufgehoben. */
#define KORB_G 90
static void apfel(int x0, int y0, int g, int sorte, float dreh, float fort)
{
    static struct { int x, y, g, sorte; float dreh, fort; uint8_t z[KORB_G][KORB_G]; } korb[4], *k = NULL;
    static Leinwand tisch;
    static int naechster;
    int b = g + 6 > KORB_G ? KORB_G : g + 6, ox = ziel->ox, oy = ziel->oy;
    for (int i = 0; i < ANZ(korb); i++) {
        k = korb + i;
        if (k->x == x0 && k->y == y0 && k->g == g && k->sorte == sorte && k->dreh == dreh && k->fort == fort) goto da;
    }
    k = korb + naechster++ % ANZ(korb);
    k->x = x0, k->y = y0, k->g = g, k->sorte = sorte, k->dreh = dreh, k->fort = fort;
    Leinwand *war = ziel;
    memset(tisch.z, 0, sizeof tisch.z);
    tisch.ox = ox, tisch.oy = oy;
    ziel = &tisch;
    apfel_malen(x0, y0, g, sorte, dreh, fort);
    ziel = war;
    for (int j = 0; j < b; j++) for (int i = 0; i < b; i++) {
        int x = x0 - 3 + i + ox, y = y0 - 3 + j + oy;
        k->z[j][i] = x >= 0 && y >= 0 && x < MAXB && y < MAXH ? tisch.z[y][x] : 0;
    }
da:
    for (int j = 0; j < b; j++) for (int i = 0; i < b; i++) if (k->z[j][i]) {
        int x = x0 - 3 + i + ox, y = y0 - 3 + j + oy;
        if (x >= 0 && y >= 0 && x < MAXB && y < MAXH) ziel->z[y][x] = k->z[j][i];
    }
}

/* ---- Etikett unter dem Fenster: die Sorte, deren Farben es traegt ---- */
enum { ETIKETT = 32 };
static void etikett(int b, int h, int sorte)
{
    const Sorte *s = SORTEN + sorte;
    char t[64];
    int y = h + 8;
    satz = sorte;
    apfel(0, y - 1, 22, sorte, 0.06f, 1);
    snprintf(t, sizeof t, "%s, %s", s->ort[!deutsch], s->jahr[!deutsch]);
    const char *name = s->name;
    int schrift = SORTE_M;
    if (textbreite(schrift, name) + 24 > b) schrift = SORTE_S;
    if (textbreite(schrift, name) + 24 > b && s->kurz) name = s->kurz, schrift = SORTE_M;
    int bis = 24 + GROESSER(textbreite(schrift, name), textbreite(NORMAL, t));
    text(schrift, 24, y - (schrift == SORTE_M ? 4 : 2), name, PAPIER);
    text(NORMAL, 24, y + 11, t, SCHATTEN);
    static const uint8_t PROBE[] = {PAPIER, LICHT, ZWEIT, AKZENT};
    for (int i = 0; i < 4 && bis < b - 22; i++) voll(b - 7 - i % 2 * 9, y + 3 + i / 2 * 9, 7, 7, PROBE[i]);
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
    struct { float h[19], spitze[19]; int lied, spielt, i; float t, war; } sp;
    struct { int i, alt, druck; float seit; } so;
    struct { int folge[SORTENZAHL], dran, fertig; float ab; } ta;
    struct { float t; } hallo;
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
static int zeichenzahl(const char *s)
{
    int n = 0;
    for (; *s; s++) n += (*s & 0xC0) != 0x80;
    return n;
}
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
    mulde(5, 20, 194, 117, TINTE);
    for (int i = 0; i < XT_Z; i++) {
        const char *z = Z.xt.zeile[i];
        int prompt = !strncmp(z, "tux:~$ ", 7);
        if (prompt) text(FEST, 7, 20 + i * 13, "tux:~$", ZWEIT);
        text(FEST, 7 + prompt * 42, 20 + i * 13, z + prompt * 7, prompt ? LICHT : PAPIER);
    }
    int x = 7 + zeichenzahl(Z.xt.zeile[Z.xt.z]) * 6;
    if (x < 196 && fmodf(zeit, 1.06f) < 0.65f) voll(x, 21 + Z.xt.z * 13, 6, 11, AKZENT);
}

/* ==== xclock: die echte Zeit ==== */
static void uhr_bild(void)
{
    fenster(136, 152, "xclock", 2);
    time_t jetzt = time(NULL);
    struct tm *t = localtime(&jetzt);
    int mx = 67, my = 83;
    ellipse(mx - 60, my - 59, 122, 122, SCHATTEN, SCHATTEN);
    ellipse(mx - 61, my - 61, 122, 122, LICHT, TINTE);
    for (int i = 0; i < 60; i++) {
        double w = i * M_PI / 30;
        int gross = i % 5 == 0;
        if (!gross) voll((int)floor(mx + 0.5 + 56 * sin(w)), (int)floor(my + 0.5 - 56 * cos(w)), 1, 1, TINTE);
        else for (int r = 47; r <= 56; r++) voll((int)floor(mx + 0.5 + r * sin(w)), (int)floor(my + 0.5 - r * cos(w)), 2, 2, i % 15 ? TINTE : AKZENT);
    }
    double std = (t->tm_hour % 12 + t->tm_min / 60.0) * M_PI / 6, min = (t->tm_min + t->tm_sec / 60.0) * M_PI / 30,
           sek = t->tm_sec * M_PI / 30;
#define ZEIG(w, r, d, dx, dy, c) linie(mx + dx, my + dy, (int)lround(mx + dx + (r) * sin(w)), (int)lround(my + dy - (r) * cos(w)), d, c)
    ZEIG(std, 30, 5, 2, 3, SCHATTEN);
    ZEIG(min, 45, 3, 2, 3, SCHATTEN);
    ZEIG(std, 30, 5, 0, 0, TINTE);
    ZEIG(min, 45, 3, 0, 0, TINTE);
    ZEIG(sek, 49, 1, 0, 0, AKZENT);
    ZEIG(sek + M_PI, 13, 3, 0, 0, AKZENT);
    ellipse(mx - 4, my - 4, 9, 9, AKZENT, AKZENT);
    voll(mx - 1, my - 1, 3, 3, LICHT);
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
        ellipse(x, y, b, h, TINTE, TINTE);
        if (Z.augen.zu) {
            for (int j = 5; j < h - 5; j++) for (int k = 5; k < b - 5; k++) if (in_ellipse(k - 5, j - 5, b - 10, h - 10))
                pkt(x + k, y + j, j > h / 2 + 4 && j < h / 2 + 8 ? TINTE : bayer(k, j) < (j - 10) * 0.8f ? TIEF : AKZENT);
            for (int k = 0; k < 7; k++) linie(x + 12 + k * 8, y + h / 2 + 7, x + 9 + k * 9, y + h / 2 + 15 - abs(k - 3), 2, TINTE);
            continue;
        }
        for (int j = 0; j < h - 10; j++) for (int k = 0; k < b - 10; k++) if (in_ellipse(k, j, b - 10, h - 10)) {
            float u = (k - 24) / 40.0f, v = (j - 32) / 56.0f, d = u * u + v * v;        /* Kugel: am Rand dunkler */
            pkt(x + 5 + k, y + 5 + j, bayer(k, j) < (d - 0.45f) * 70 ? (bayer(k + 3, j + 5) < (d - 1.25f) * 60 ? SCHATTEN : PAPIER) : LICHT);
        }
        double dx = MX - (x + b / 2.0), dy = MY - (y + h / 2.0), w = atan2(dy / h, dx / b);
        double gx = (b / 2.0 - 21) * cos(w), gy = (h / 2.0 - 23) * sin(w);
        if (fabs(dx) < fabs(gx)) gx = dx;
        if (fabs(dy) < fabs(gy)) gy = dy;
        int px = x + b / 2 - 14 + (int)lround(gx), py = y + h / 2 - 15 + (int)lround(gy);
        ellipse(px, py, 28, 30, AKZENT, TINTE);
        for (int k = 0; k < 24; k++) {                          /* Strahlen der Iris */
            double a = k * M_PI / 12;
            linie((int)lround(px + 13.5 + 9 * cos(a)), (int)lround(py + 14.5 + 10 * sin(a)), (int)lround(px + 13.5 + 11 * cos(a)), (int)lround(py + 14.5 + 12 * sin(a)), 1, k % 2 ? TIEF : ZWEIT);
        }
        ellipse(px + 6, py + 6, 16, 18, TINTE, TINTE);
        ellipse(px + 7, py + 6, 7, 7, LICHT, LICHT);
        voll(px + 17, py + 18, 2, 2, LICHT);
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
    mulde(BMX - 1, BMY - 1, 16 * BMZ + 1, 16 * BMZ + 1, LICHT);
    for (int j = 1; j < 16; j++) for (int i = 0; i < 16 * BMZ; i += 2)      /* gepunktetes Gitter */
        pkt(BMX + i - 1, BMY + j * BMZ - 1, SCHATTEN), pkt(BMX + j * BMZ - 1, BMY + i - 1, SCHATTEN);
    voll(130, 22, 32, 34, LICHT);
    for (int j = 0; j < 16; j++) for (int i = 0; i < 16; i++)
        if (Z.bm.an[j][i]) {
            voll(BMX + i * BMZ - 1, BMY + j * BMZ - 1, BMZ, BMZ, AKZENT);
            kante(BMX + i * BMZ - 1, BMY + j * BMZ - 1, BMZ, BMZ, ZWEIT, TIEF);
            pkt(138 + i, 31 + j, TINTE);
        }
    kante(129, 21, 34, 36, SCHATTEN, LICHT);
    rahmen(130, 22, 32, 34, TINTE);
    text(KLEIN, 131, 60, "16 × 16", TINTE);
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
    static const uint8_t ZAHLTON[] = {0, TINTE, AKZENT, TIEF, BLATT, BACKE_D, TINTE, TINTE, TINTE};
    char s[24];
    int n = 10;
    fenster(120, 158, L("Minen", "Mines"), 1);
    kante(4, 19, 112, 22, SCHATTEN, LICHT);
    for (int j = 0; j < 9; j++) for (int i = 0; i < 9; i++) n -= Z.mi.fahne[j][i];
    for (int i = 0; i < 2; i++) {
        snprintf(s, sizeof s, "%03d", i ? (int)zeit % 1000 : n);
        voll(8 + i * 78, 22, 26, 16, TINTE);
        for (int k = 0; k < 3; k++) mittig(TITEL_, 9 + i * 78 + k * 8, 8, 23, (char[]){s[k], 0}, i ? ZWEIT : PAPIER);
    }
    ellipse(52, 22, 17, 17, ZWEIT, TINTE);
    voll(57, 27, 2, 3, TINTE);
    voll(62, 27, 2, 3, TINTE);
    if (buehne.druck) ellipse(58, 32, 5, 5, TINTE, TINTE);
    else if (Z.mi.gewonnen) bild(56, 31, "#       #\n#########\n #ooooo#\n  #####\n");
    else bild(56, 32, "#       #\n ##   ##\n  #####\n");
    rahmen(MIX - 1, MIY - 1, 9 * MIZ + 1, 9 * MIZ + 1, TINTE);
    for (int j = 0; j < 9; j++) for (int i = 0; i < 9; i++) {
        int x = MIX + i * MIZ, y = MIY + j * MIZ, z = mi_zahl(i, j);
        int unten = buehne.druck && !Z.mi.gewonnen && MX >= x && MX < x + MIZ && MY >= y && MY < y + MIZ;
        if (Z.mi.offen[j][i]) {
            voll(x, y, MIZ, MIZ, LICHT);
            if (i < 8) voll(x + MIZ - 1, y, 1, MIZ, PAPIER);
            if (j < 8) voll(x, y + MIZ - 1, MIZ, 1, PAPIER);
            snprintf(s, sizeof s, "%d", z & 15);
            if (z) mittig(FETT, x, MIZ - 1, y - 1, s, ZAHLTON[z]);
        } else {
            voll(x, y, MIZ, MIZ, unten ? SCHATTEN : PAPIER);
            if (!unten) kante(x, y, MIZ, MIZ, LICHT, SCHATTEN), voll(x + 2, y + MIZ - 2, MIZ - 3, 1, SCHATTEN), voll(x + MIZ - 2, y + 2, 1, MIZ - 3, SCHATTEN);
            if (Z.mi.fahne[j][i]) bild(x + 2, y + 1, "#a\n#aaa\n#aaaaa\n#aaaaa\n#aaa\n#a\n#\n#\n###\n");
        }
    }
}

/* ==== Malen: ein Bild entsteht Strich fuer Strich, der Eimer fuellt mit zwei gerasterten Toenen ==== */
typedef struct { char art; short x, y, r; } Strich;     /* M anfahren, L Linie, K Kreis, F fuellen mit Mischung r */
#define MIT(a, b, stufe) ((a) * 100 + (b) * 1500 + (stufe))
static const Strich HAUS[] = {
    {'M', 0, 80}, {'L', 24, 72}, {'L', 50, 76}, {'L', 84, 70}, {'L', 120, 77}, {'L', 151, 71},
    {'M', 40, 75}, {'L', 40, 48}, {'L', 82, 48}, {'L', 82, 71}, {'M', 34, 48}, {'L', 61, 26}, {'L', 88, 48}, {'L', 34, 48},
    {'M', 54, 77}, {'L', 54, 59}, {'L', 65, 59}, {'L', 65, 76}, {'K', 127, 20, 10}, {'M', 112, 76}, {'L', 112, 58}, {'L', 116, 58}, {'L', 116, 77},
    {'K', 114, 45, 14}, {'F', 8, 8, MIT(PAPIER, LICHT, 24)}, {'F', 20, 90, MIT(BLATT, TINTE, 10)}, {'F', 61, 38, MIT(AKZENT, TIEF, 20)},
    {'F', 114, 45, MIT(BLATT, AKZENT, 12)}, {'F', 127, 20, MIT(ZWEIT, LICHT, 12)}, {'F', 59, 68, MIT(TIEF, TINTE, 0)}, {'F', 46, 60, MIT(LICHT, LICHT, 0)}, {0}};
static const Strich BERGE[] = {
    {'M', 0, 60}, {'L', 26, 26}, {'L', 44, 48}, {'L', 70, 16}, {'L', 104, 56}, {'L', 122, 38}, {'L', 151, 62},
    {'M', 0, 72}, {'L', 151, 72}, {'M', 90, 82}, {'L', 130, 82}, {'L', 122, 92}, {'L', 98, 92}, {'L', 90, 82},
    {'M', 110, 82}, {'L', 110, 54}, {'L', 126, 77}, {'L', 110, 77}, {'K', 122, 16, 9},
    {'F', 6, 6, MIT(PAPIER, ZWEIT, 14)}, {'F', 70, 50, MIT(AKZENT, TIEF, 34)}, {'F', 122, 16, MIT(ZWEIT, LICHT, 8)},
    {'F', 20, 90, MIT(TIEF, TINTE, 26)}, {'F', 112, 87, MIT(AKZENT, AKZENT, 0)}, {'F', 114, 72, MIT(LICHT, LICHT, 0)}, {0}};
static const Strich OBST[] = {
    {'M', 0, 78}, {'L', 151, 78}, {'K', 58, 58, 20}, {'K', 98, 60, 18}, {'M', 58, 42}, {'L', 60, 32}, {'L', 63, 28},
    {'M', 60, 32}, {'L', 70, 24}, {'L', 82, 26}, {'L', 74, 33}, {'L', 60, 32}, {'M', 98, 46}, {'L', 101, 36},
    {'M', 40, 86}, {'L', 116, 86}, {'F', 6, 6, MIT(SCHATTEN, PAPIER, 40)}, {'F', 10, 96, MIT(TIEF, TINTE, 22)}, {'F', 58, 60, MIT(BACKE, AKZENT, 24)},
    {'F', 98, 62, MIT(GRUND, ZWEIT, 20)}, {'F', 72, 28, MIT(BLATT, BLATT, 0)}, {0}};
static const Strich *const BILDER[] = {HAUS, BERGE, OBST};
enum { MAX_ = 40, MAY_ = 21, MAB = 152, MAH = 104 };
#define ST (BILDER[Z.ma.folge[Z.ma.bild]][Z.ma.i])
static void ma_punkt(int x, int y)
{
    for (int j = 0; j < 2; j++) for (int i = 0; i < 2; i++)
        if (x + i >= 0 && y + j >= 0 && x + i < MAB && y + j < MAH) Z.ma.p[y + j][x + i] = TINTE;
}
static void ma_fuellen(int x, int y, int mit)
{
    static short sx[MAB * MAH], sy[MAB * MAH];
    static uint8_t war[MAH][MAB];
    int n = 0, b = mit / 1500, a = mit % 1500 / 100, stufe_ = mit % 100;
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
    for (int j = 0; j < MAH; j++) for (int i = 0; i < MAB; i++) if (war[j][i]) Z.ma.p[j][i] = bayer(i, j) < stufe_ ? b : a;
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
        int x = 5 + i % 2 * 16, y = 21 + i / 2 * 16, an = i == Z.ma.werkzeug;
        voll(x, y, 17, 17, an ? AKZENT : LICHT);
        if (!an) voll(x + 1, y + 15, 15, 1, SCHATTEN), voll(x + 15, y + 1, 1, 15, SCHATTEN);
        rahmen(x, y, 17, 17, TINTE);
        bild1(x + 4, y + 4, W[i], an ? LICHT : TINTE);
    }
    static const uint8_t P[6][2] = {{LICHT, PAPIER}, {ZWEIT, LICHT}, {AKZENT, ZWEIT}, {AKZENT, TIEF}, {BLATT, ZWEIT}, {TIEF, TINTE}};
    for (int i = 0; i < 6; i++) {                               /* Mischungen zur Auswahl */
        rahmen(5 + i % 2 * 16, 89 + i / 2 * 12, 17, 13, TINTE);
        raster(6 + i % 2 * 16, 90 + i / 2 * 12, 15, 11, i % 2 ? 24 : 12, P[i][0], P[i][1]);
    }
    mulde(MAX_, MAY_, MAB, MAH, LICHT);
    for (int j = 0; j < MAH; j++) for (int i = 0; i < MAB; i++) if (Z.ma.p[j][i]) pkt(MAX_ + i, MAY_ + j, Z.ma.p[j][i]);
    text(KLEIN, MAX_, 129, L("obstgarten.xbm", "orchard.xbm"), TINTE);
    char s[24];
    snprintf(s, sizeof s, "%d, %d", MX - MAX_, MY - MAY_);
    if (MX >= MAX_ && MY >= MAY_ && MX < MAX_ + MAB && MY < MAY_ + MAH) rechts(KLEIN, MAX_ + MAB, 129, s, TINTE);
}

/* ==== Patience ==== */
static const char *FARBE[4] = {"   #\n  ###\n #####\n#######\n#######\n ## ##\n   #\n  ###\n", " ## ##\n#######\n#######\n#######\n #####\n  ###\n   #\n",
    "   #\n  ###\n #####\n#######\n #####\n  ###\n   #\n", "  ###\n  ###\n### ###\n#######\n### ###\n   #\n  ###\n"};
enum { KB = 25, KH = 36 };
static void karte(int x, int y, int k)                          /* k = Farbe * 16 + Wert */
{
    static const char *WERT[] = {"", "A", "2", "3", "4", "5", "6"};
    int f = k >> 4 == 1 || k >> 4 == 2 ? AKZENT : TINTE;
    voll(x + 1, y, KB - 2, KH, LICHT);
    voll(x, y + 1, KB, KH - 2, LICHT);
    voll(x + 1, y, KB - 2, 1, TINTE);
    voll(x + 1, y + KH - 1, KB - 2, 1, TINTE);
    voll(x, y + 1, 1, KH - 2, TINTE);
    voll(x + KB - 1, y + 1, 1, KH - 2, TINTE);
    voll(x + 2, y + KH - 2, KB - 3, 1, PAPIER), voll(x + KB - 2, y + 2, 1, KH - 3, PAPIER);
    text(KARTE, x + 3, y - 1, WERT[k & 15], f);
    bild1(x + 15, y + 3, FARBE[k >> 4], f);
    bild1(x + 9, y + 20, FARBE[k >> 4], f);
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
    raster(3, 18, 201, 135, 11, BLATT, TINTE);                   /* Filz */
    for (int i = 0; i < 4; i++) {
        int x = pa_x(3 + i);
        if (Z.pa.ablage[i]) karte(x, 22, Z.pa.ablage[i]);
        else {
                        for (int k = 0; k < KB; k += 2) pkt(x + k, 22, ZWEIT), pkt(x + k, 21 + KH, ZWEIT);
            for (int k = 1; k < KH; k += 2) pkt(x, 22 + k, ZWEIT), pkt(x + KB - 1, 22 + k, ZWEIT);
            bild1(x + 9, 36, FARBE[i], ZWEIT);
        }
    }
    voll(pa_x(0) + 2, 24, KB, KH, TINTE);
    karte(pa_x(0), 22, 1);                                      /* Rueckseite des Stapels */
    for (int j = 2; j < KH - 2; j++) for (int i = 2; i < KB - 2; i++)
        pkt(pa_x(0) + i, 22 + j, (i + j) % 6 == 0 || (i - j + 60) % 6 == 0 ? LICHT : (i + j) % 6 == 3 && (i - j + 60) % 6 == 3 ? ZWEIT : AKZENT);
    for (int s = 0; s < 7; s++) {
        if (Z.pa.n[s]) voll(pa_x(s) + KB, 65, 1, pa_y(Z.pa.n[s] - 1) - 65 + KH, TINTE), voll(pa_x(s) + 2, pa_y(Z.pa.n[s] - 1) + KH, KB - 2, 1, TINTE);
        for (int n = 0; n < Z.pa.n[s]; n++) karte(pa_x(s), pa_y(n), Z.pa.stapel[s][n]);
    }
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
    mulde(8, 22, 105, 22, TINTE);
    for (int j = 0; j < 22; j += 2) for (int i = j / 2 % 2; i < 105; i += 2) if (bayer(i, j) < 14) pkt(8 + i, 22 + j, TIEF);
    rechts(ZIFFERN, 111, 21, Z.re.anzeige, PAPIER);
    for (int i = 0; i < 16; i++) {
        char s[8] = {TASTEN[i], 0};
        int x = 7 + i % 4 * 27, y = 50 + i / 4 * 23, unten = buehne.druck && i == Z.re.taste, rechnen = i % 4 == 3, gleich = s[0] == '=';
        if (s[0] == '*') strcpy(s, "×");
        knopfform(x, y, 24, 20, gleich ? AKZENT : rechnen || s[0] == 'C' ? PAPIER : LICHT, unten);
        mittig(TITEL_, x, 24, y + 2, s, unten || gleich ? LICHT : rechnen || s[0] == 'C' ? TIEF : TINTE);
    }
}

/* ==== Dateien: Papierkram in Ordner und Korb ziehen ==== */
static void da_papier(int x, int y, int art)
{
    for (int j = 0; j < 24; j++) voll(x, y + j, j < 5 ? 13 + j : 18, 1, LICHT);
    voll(x, y, 13, 1, TINTE);
    voll(x, y, 1, 24, TINTE);
    voll(x, y + 23, 18, 1, TINTE);
    voll(x + 17, y + 5, 1, 19, TINTE);
    voll(x + 1, y + 22, 16, 1, SCHATTEN);
    bild(x + 12, y, "#\n##\n#s#\n#ss#\n#sss#\n######\n");
    if (art == 0) for (int i = 0; i < 5; i++) voll(x + 3, y + 7 + i * 3, i == 4 ? 7 : 12, 1, i ? SCHATTEN : AKZENT);
    if (art == 1) bild(x + 4, y + 8, "     gg\n    g\n aaa aaa\naoaaaaaaa\naoaaaaaat\naaaaaaaat\naaaaaaatt\n aaaaatt\n  aa tt\n");
    if (art == 2) bild(x + 5, y + 8, "   zzzz\n   z  z\n   z  z\n   z  z\n   z  z\n zzz zz\nzzz zzz\nzz  zz\n");
}
static void da_ordner(int x, int y, int an)
{
    voll(x + 1, y + 1, 11, 5, ZWEIT);
    voll(x + 1, y + 4, 28, 18, an ? AKZENT : ZWEIT);
    voll(x + 1, y + 7, 28, 1, LICHT);
    raster(x + 1, y + 16, 28, 6, 24, an ? AKZENT : ZWEIT, TIEF);
    rahmen(x, y + 3, 30, 20, TINTE);
    voll(x + 1, y + 3, 11, 1, ZWEIT);
    voll(x + 1, y, 11, 1, TINTE), voll(x, y + 1, 1, 3, TINTE), voll(x + 12, y + 1, 1, 3, TINTE);
    voll(x + 1, y + 6, 28, 1, TINTE);
}
static void da_korb(int x, int y, int an)
{
    bild(x, y, "       ######\n       #    #\n ##################\n #oooooooooooooooo#\n ##################\n");
    for (int j = 0; j < 20; j++) voll(x + 2 + j / 10, y + 5 + j, 16 - j / 10 * 2, 1, an ? AKZENT : LICHT), voll(x + 12, y + 5 + j, 5 - j / 10, 1, an ? TIEF : SCHATTEN);
    for (int j = 0; j < 20; j++) pkt(x + 2 + j / 10, y + 5 + j, TINTE), pkt(x + 17 - j / 10, y + 5 + j, TINTE);
    for (int i = 0; i < 3; i++) voll(x + 6 + i * 3, y + 7, 1, 15, an ? LICHT : TINTE);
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
    voll(2, 101, 204, 41, SCHATTEN);
    raster(3, 102, 202, 39, 20, PAPIER, SCHATTEN);
    voll(2, 101, 204, 1, TINTE);
    for (int z = 0; z < DA_ZIELE; z++) {
        int ueber = last && MX >= da_zx(z) && MX < da_zx(z) + 28 && MY > 101;
        if (z < 2) da_ordner(da_zx(z), 107, ueber);
        else da_korb(da_zx(z) + 5, 105, ueber);
        mittig(NORMAL, da_zx(z) - 10, 50, 129, n[z], TINTE);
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
enum { F_sorte = GRAVENSTEINER };
static void fr_bild(void)
{
    const char *k[3] = {L("Ja", "Yes"), L("Nein", "No"), L("Weiß nicht", "Maybe")}, **t = FRAGEN[Z.fr.folge[Z.fr.i]] + L(0, 2);
    fenster(200, 100, L("Frage", "Question"), 2);
    apfel(8, 19, 34, F_sorte, 0.05f, 1);
    text(GROESSER_, 50, 23, t[0], TINTE);
    text(GROESSER_, 50, 38, t[1], TINTE);
    voll(8, 60, 184, 1, SCHATTEN), voll(8, 61, 184, 1, LICHT);
    rahmen(8, 67, 62, 25, AKZENT);
    for (int i = 0; i < 3; i++) knopf(10 + i * 61, 69, 57, 20, k[i], Z.fr.druck == i);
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
    static const uint8_t T[8][2] = {{0}, {AKZENT, TIEF}, {ZWEIT, GRUND_D}, {BACKE, BACKE_D}, {LICHT, SCHATTEN}, {GRUND, GRUND_D}, {PAPIER, SCHATTEN}, {BLATT, TINTE}};
    voll(x, y, 6, 6, T[art][0]);
    voll(x + 1, y + 5, 5, 1, T[art][1]), voll(x + 5, y + 1, 1, 5, T[art][1]);
    voll(x + 1, y + 1, 2, 1, LICHT), pkt(x + 1, y + 2, LICHT);
}
static void st_bild(void)
{
    fenster(128, 154, L("Steine", "Blocks"), 1);
    mulde(8, 22, 71, 127, TINTE);
    for (int j = 0; j < 18; j++) for (int i = 0; i < 10; i++) pkt(12 + i * 7, 26 + j * 7, TIEF);
    for (int j = 0; j < 18; j++) for (int i = 0; i < 10; i++)
        if (Z.st.feld[j][i]) st_stein(9 + i * 7, 23 + j * 7, Z.st.feld[j][i]);
    int a[4][2];
    if (Z.st.form >= 0) {
        st_form(Z.st.form, Z.st.dreh, a);
        for (int i = 0; i < 4; i++) st_stein(9 + (Z.st.x + a[i][1]) * 7, 23 + (Z.st.y + a[i][0]) * 7, Z.st.form + 1);
    }
    text(NORMAL, 86, 19, L("Weiter", "Next"), TINTE);
    mulde(87, 34, 34, 22, TINTE);
    st_form(Z.st.naechste, 0, a);
    for (int i = 0; i < 4; i++) st_stein(90 + a[i][1] * 7, 38 + a[i][0] * 7, Z.st.naechste + 1);
    char s[16];
    text(NORMAL, 86, 60, L("Punkte", "Score"), TINTE);
    snprintf(s, sizeof s, "%05d", Z.st.punkte);
    text(TITEL_, 86, 73, s, AKZENT);
    apfel(88, 108, 32, KAISER, 0.05f, 1);
}

/* ==== Regler ==== */
static int rg_x(int i) { return 74 + Z.rg.wert[i]; }
static int rg_y(int i) { return 25 + i * 19; }
static void rg_griff(int x, int y)
{
    voll(x + 1, y + 13, 9, 1, TIEF), voll(x + 9, y + 1, 1, 13, TIEF);
    voll(x, y, 9, 13, LICHT);
    kante(x + 1, y + 1, 7, 11, LICHT, SCHATTEN);
    rahmen(x, y, 9, 13, TINTE);
    voll(x + 3, y + 3, 1, 7, AKZENT);
    voll(x + 5, y + 3, 1, 7, AKZENT);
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
        voll(78, rg_y(i) + 4, 107, 5, TINTE);
        voll(79, rg_y(i) + 5, 105, 3, SCHATTEN);
        voll(79, rg_y(i) + 5, KLEINER(105, GROESSER(0, Z.rg.wert[i])), 3, AKZENT);
        for (int k = 0; k < 5; k++) voll(78 + k * 106 / 4, rg_y(i) + 13, 1, 3, TINTE);
        if (Z.rg.zieh != i) rg_griff(rg_x(i), rg_y(i));
    }
    voll(8, 83, 184, 1, SCHATTEN), voll(8, 84, 184, 1, LICHT);
    voll(100, 85, 1, 50, SCHATTEN), voll(101, 85, 1, 50, LICHT);
    for (int i = 0; i < 3; i++) {
        int y = 90 + i * 15;
        voll(12, y, 11, 11, Z.rg.haken[i] ? AKZENT : LICHT);
        rahmen(12, y, 11, 11, TINTE);
        if (Z.rg.haken[i]) bild1(14, y + 2, "      #\n     ##\n#   ##\n## ##\n ###\n  #\n", LICHT);
        text(NORMAL, 28, y - 1, h[i], TINTE);
        ellipse(112, y, 11, 11, LICHT, TINTE);
        if (Z.rg.punkt == i) ellipse(114, y + 2, 7, 7, AKZENT, AKZENT);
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
static void me_tafel(int x, int y, int b, int h)
{
    voll(x + 3, y + 3, b, h, TIEF);
    voll(x, y, b, h, PAPIER);
    kante(x + 2, y + 2, b - 4, h - 4, LICHT, SCHATTEN);
    rahmen(x + 1, y + 1, b - 2, h - 2, TINTE);
}
static void me_bild(void)
{
    int l = !deutsch;
    me_tafel(0, 0, ME_B, 128);
    voll(2, 2, ME_B - 4, 16, AKZENT);
    voll(2, 18, ME_B - 4, 1, TINTE);
    mittig(TITEL_, 1, ME_B, 3, L("Obstgarten", "Orchard"), TIEF);
    mittig(TITEL_, 0, ME_B, 2, L("Obstgarten", "Orchard"), LICHT);
    for (int i = 0; i < 7; i++) {
        text(NORMAL, 9, me_y(i) + 1, ME[l][i], TINTE);
        if (i > 0 && i < 4) bild(ME_B - 13, me_y(i) + 4, "#\n###\n#####\n#######\n#####\n###\n#\n");
        if (i == Z.me.offen && i ? 1 : !Z.me.offen && MX > 2 && MX < ME_B - 2 && MY >= me_y(i) && MY < me_y(i) + ME_Z)
            waehlen(3, me_y(i), ME_B - 6, ME_Z);
    }
    if (Z.me.offen) {
        int x = ME_B - 4, y = me_y(Z.me.offen) - 2, b = 84;
        me_tafel(x, y, b, 5 * ME_Z + 4);
        for (int i = 0; i < 5; i++) {
            int yy = y + 2 + i * ME_Z;
            text(NORMAL, x + 9, yy + 1, MEU[Z.me.offen - 1][l][i], TINTE);
            if (MX > x + 1 && MY >= yy && MY < yy + ME_Z && !Z.me.wahl) waehlen(x + 3, yy, b - 6, ME_Z);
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
    if (zeit < Z.sp.war + 1 / 30.0f) return;                    /* 30-mal je Sekunde genuegt */
    float dt = KLEINER(zeit - Z.sp.war, 0.2f), k = dt * 30;
    Z.sp.war = zeit;
    Z.sp.t += dt;
    float t = Z.sp.t, tempo = 1.7f + 0.25f * Z.sp.lied, schlag = expf(-fmodf(t * tempo, 1) * 3.5f);
    for (int i = 0; i < 19; i++) {
        float z = 0.1f + schlag * GROESSER(0, 1 - i / 7.0f) * 0.75f + 0.55f * fabsf(sinf(t * (1.1f + i * 0.13f) + i * 2.4f + Z.sp.lied)) * (1.1f - i / 28.0f);
        z = KLEINER(z, 1);
        Z.sp.h[i] += (z - Z.sp.h[i]) * KLEINER(1, (z > Z.sp.h[i] ? 0.6f : 0.14f) * k);
        Z.sp.spitze[i] = GROESSER(Z.sp.h[i], Z.sp.spitze[i] - 0.012f * k);
    }
}
static void sp_bild(void)
{
    char s[16];
    fenster(196, 122, L("Musik", "Music"), 2);
    mulde(9, 22, 178, 48, TINTE);
    for (int i = 0; i < 19; i++) {
        int n = (int)(Z.sp.h[i] * 15 + 0.5f), o = KLEINER(14, (int)(Z.sp.spitze[i] * 15 + 0.5f));
        for (int k = 0; k < 15; k++) voll(12 + i * 9 + 1, 66 - k * 3, 7, 2, k == o && k >= n ? LICHT : k >= n ? TINTE : k < 6 ? BLATT : k < 11 ? ZWEIT : AKZENT);
    }
    text(NORMAL, 8, 73, LIEDER[Z.sp.lied][L(0, 1)], TINTE);
    snprintf(s, sizeof s, "%d:%02d", (int)Z.sp.t / 60, (int)Z.sp.t % 60);
    rechts(NORMAL, 188, 73, s, TIEF);
    voll(9, 88, 178, 5, SCHATTEN);
    voll(9, 88, KLEINER(178, (int)(Z.sp.t * 178 / 150)), 5, AKZENT);
    rahmen(8, 87, 180, 7, TINTE);
    static const char *K[5] = {"#    #\n#   ##\n#  ###\n# ####\n#  ###\n#   ##\n#    #\n", "##\n####\n######\n#######\n######\n####\n##\n",
        "##  ##\n##  ##\n##  ##\n##  ##\n##  ##\n##  ##\n##  ##\n", "#    #\n##   #\n###  #\n#### #\n###  #\n##   #\n#    #\n",
        "   #\n  ###\n #####\n#######\n\n#######\n#######\n"};
    for (int i = 0; i < 5; i++) {
        int unten = buehne.druck && i == 3;
        knopfform(22 + i * 31, 98, 26, 16, i == 1 ? AKZENT : LICHT, unten);
        bild1(22 + i * 31 + 10, 102, K[i], unten || i == 1 ? LICHT : TINTE);
    }
}

/* ==== Sortenbuch: jeder Apfel dreht sich langsam auf seiner Karte ==== */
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
        Z.so.i = (Z.so.i + 5) % SORTENZAHL, Z.so.seit = zeit;
        WARTE(0.3f);
        HIN(120 + zuf(60), 100 + zuf(14));
    }
    ENDE
}
static void so_bild(void)
{
    const Sorte *s = SORTEN + Z.so.i;
    int l = !deutsch, war = satz;
    float da = KLEINER(1, (zeit - Z.so.seit) / 0.7f);
    fenster(206, 146, L("Sortenbuch", "Apple book"), 0);
    kante(8, 23, 94, 116, SCHATTEN, LICHT);
    rahmen(9, 24, 92, 114, TINTE);
    voll(10, 25, 90, 112, LICHT);
    satz = Z.so.i;                                              /* die Karte traegt die Farben ihrer Sorte */
    raster(13, 28, 84, 106, (int)(da * 64), LICHT, PAPIER);
    for (int y = 0; y < 13; y++) for (int x = 0; x < 72; x++) if (in_ellipse(x, y, 72, 13) && bayer(x, y) < 44 * da) pkt(21 + x, 113 + y, SCHATTEN);
    apfel(15, 34, 82, Z.so.i, floorf(zeit * 12) / 12 * 0.055f, da);   /* 12 Stellungen je Sekunde */
    satz = war;
    const char *name = s->name;
    if (textbreite(SORTE_S, name) > 92 && s->kurz) name = s->kurz;
    int fuer = textbreite(SORTE_M, name) <= 92 ? SORTE_M : textbreite(SORTE_S, name) <= 92 ? SORTE_S : KURSIV;
    text(fuer, 108, fuer == SORTE_M ? 21 : fuer == SORTE_S ? 24 : 23, name, TINTE);
    voll(108, 40, 90, 1, AKZENT);
    const char *k[3] = {L("Heimat", "Origin"), L("Bekannt seit", "Known since"), L("Geschmack", "Taste")}, *w[3] = {s->ort[l], s->jahr[l], s->geschmack[l]};
    for (int i = 0; i < 3; i++) {
        text(KLEIN, 108, 43 + i * 24, k[i], TIEF);
        text(GROESSER_, 108, 51 + i * 24, w[i], TINTE);
    }
    for (int i = 0; i < 2; i++) {
        knopfform(108 + i * 48, 119, 41, 17, LICHT, i && Z.so.druck);
        bild1(108 + i * 48 + 17, 123, i ? "##\n####\n######\n########\n######\n####\n##\n" : "      ##\n    ####\n  ######\n########\n  ######\n    ####\n      ##\n", i && Z.so.druck ? LICHT : AKZENT);
    }
}

/* ==== Leben ==== */
static void le_dreh(void)
{
    ANFANG
    for (;;) {
        for (int j = 0; j < 27; j++) for (int i = 0; i < 48; i++) Z.le.f[j][i] = zuf(100) < 28 ? 1 + zuf(20) : 0;
        for (Z.le.n = 0; Z.le.n < 260; Z.le.n++) {
            WARTE(0.12f);
            for (int j = 0; j < 27; j++) for (int i = 0; i < 48; i++) {
                int n = 0;
                for (int b = -1; b < 2; b++) for (int a = -1; a < 2; a++) if (a || b) n += !!Z.le.f[(j + b + 27) % 27][(i + a + 48) % 48];
                Z.le.g[j][i] = n == 3 || (n == 2 && Z.le.f[j][i]) ? KLEINER(250, Z.le.f[j][i] + 1) : 0;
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
    mulde(6, 21, 192, 109, TINTE);
    for (int j = 0; j < 27; j++) for (int i = 0; i < 48; i++) if (Z.le.f[j][i]) {
        int a = Z.le.f[j][i];                                   /* Neugeborene leuchten, Alte gluehen nach */
        voll(6 + i * 4, 22 + j * 4, 3, 3, a < 2 ? LICHT : a < 5 ? ZWEIT : a < 16 ? AKZENT : TIEF);
    }
    snprintf(s, sizeof s, "Generation %d", Z.le.n + 1);
    text(KLEIN, 6, 133, s, TINTE);
    rechts(KLEIN, 198, 133, "B3/S23", TIEF);
}

/* ==== Obsttafel: alle sechzehn Sorten, wie auf den Lehrtafeln in der Schule ==== */
enum { TA_B = 63, TA_H = 46, TA_G = 32 };
static void ta_dreh(void)                                       /* reihum macht ein Apfel eine Drehung */
{
    ANFANG
    for (int i = 0; i < SORTENZAHL; i++) Z.ta.folge[i] = i;
    mischen(Z.ta.folge, SORTENZAHL);
    for (Z.ta.dran = -1;; Z.ta.dran = (Z.ta.dran + 1) % SORTENZAHL) {
        Z.ta.ab = zeit;
        WARTE(1.3f);
    }
    ENDE
}
static void ta_apfel(int i, float dreh)
{
    satz = i;
    apfel(i % 4 * TA_B + (TA_B - TA_G) / 2, i / 4 * TA_H, TA_G, i, dreh, 1);
}
static void ta_bild(void)
{
    static uint8_t ruhend[MAXH][MAXB];                          /* die stehenden Aepfel nur einmal rechnen */
    if (!Z.ta.fertig) {
        for (int i = 0; i < SORTENZAHL; i++) {
            ta_apfel(i, 0);
            mittig(KLEIN, i % 4 * TA_B, TA_B, i / 4 * TA_H + TA_G + 3, SORTEN[i].kurz ? SORTEN[i].kurz : SORTEN[i].name, PAPIER);
        }
        memcpy(ruhend, flaeche.z, sizeof ruhend);
        Z.ta.fertig = 1;
    }
    memcpy(flaeche.z, ruhend, sizeof ruhend);
    if (Z.ta.dran < 0) return;
    float k = KLEINER(1, (zeit - Z.ta.ab) / 1.25f);
    ta_apfel(Z.ta.folge[Z.ta.dran], k * k * (3 - 2 * k));       /* deckt genau dieselben Felder wie der stehende */
}

/* ==== Ein Gruss an 1984 ====
   Kommt selten und steht nirgends angeschrieben. Alles selbst gezeichnet; der Apfel am Gehaeuse ist ein ganzer. */
#define HA_X 24                                                 /* Gehaeuse */
#define HA_BX (HA_X + 17)                                       /* Bild auf der Roehre */
#define HA_BY 16
#define HA_BB 74
#define HA_BH 50
enum { HA_AUS, HA_AN, HA_GESICHT, HA_WORT, HA_ENDE };
static const struct { float ab; int was, wort; } HA_PLAN[] = {
    {0, HA_AUS, 0}, {0.9f, HA_AN, 0}, {1.9f, HA_GESICHT, 0}, {5.4f, HA_WORT, 0}, {15.2f, HA_WORT, 1}, {21.4f, HA_WORT, 2},
    {27.6f, HA_GESICHT, 0}, {1e9f, HA_ENDE, 0}};
#define HA_WISCHEN 0.45f
#define HA_SCHREIBEN 3.4f
static int ha_station(float t) { int i = 0; while (t >= HA_PLAN[i + 1].ab) i++; return i; }
static void ha_dreh(void)                                       /* wacht nur auf, wenn sich etwas bewegt */
{
    int i = ha_station(Z.hallo.t = zeit);
    float in = zeit - HA_PLAN[i].ab, bis = HA_PLAN[i].was == HA_WORT && in < HA_WISCHEN + HA_SCHREIBEN + 0.1f ? 1 / 30.0f
                                         : HA_PLAN[i].was == HA_AN && in < 0.4f ? 1 / 30.0f : HA_PLAN[i].was == HA_GESICHT ? 0.1f : 60;
    buehne.bis = KLEINER(zeit + bis, HA_PLAN[i + 1].ab);
}

/* Schreibschrift: je Buchstabe Stuetzpunkte einer einzigen Linie, y nach oben, 0 ist die Grundlinie */
typedef struct { char c; int b, n; signed char p[18][2]; } Zug;
static const Zug ZUG[] = {
    {'h', 16, 15, {{0,1},{5,8},{9,19},{10,26},{8,29},{5,27},{4,19},{3,9},{2,0},{3,5},{7,11},{10,10},{10,4},{12,0},{15,2}}},
    {'e', 11, 9, {{0,2},{5,5},{8,8},{6,11},{3,10},{1,6},{3,1},{6,0},{10,3}}},
    {'l', 10, 10, {{0,2},{5,8},{9,19},{9,26},{7,29},{4,26},{3,16},{3,6},{5,0},{9,2}}},
    {'a', 15, 12, {{1,5},{4,10},{8,10},{4,11},{1,6},{3,0},{7,1},{10,7},{10,11},{10,4},{11,0},{14,2}}},
    {'o', 14, 10, {{4,8},{1,5},{3,0},{7,0},{10,4},{9,9},{6,11},{3,9},{7,8},{13,10}}},
};
static void ha_wort(const char *wort, float fertig)
{
    float x[96], y[96], breit = 0;
    int n = 0;
    for (const char *c = wort; *c; c++) for (int i = 0; i < ANZ(ZUG); i++) if (ZUG[i].c == *c) {
        for (int k = 0; k < ZUG[i].n; k++, n++) x[n] = breit + ZUG[i].p[k][0] + ZUG[i].p[k][1] * 0.20f, y[n] = ZUG[i].p[k][1];
        breit += ZUG[i].b;
    }
    float gr = KLEINER(1.0f, 62 / (breit + 2)), x0 = HA_BX + (HA_BB - (breit + 1) * gr) / 2.0f, y0 = HA_BY + 39;
    int schritte = 24, ende = (int)((n - 1) * schritte * fertig);
    for (int s = 0; s < ende; s++) {                            /* Catmull-Rom durch alle Punkte */
        int i = s / schritte, a = GROESSER(i - 1, 0), b = i + 1, c = KLEINER(i + 2, n - 1);
        float t = s % schritte / (float)schritte, u = t * t, v = u * t;
#define BAHN(w) (0.5f * (2 * w[i] + (w[b] - w[a]) * t + (2 * w[a] - 5 * w[i] + 4 * w[b] - w[c]) * u + (3 * w[i] - w[a] - 3 * w[b] + w[c]) * v))
        int px = (int)lroundf(x0 + BAHN(x) * gr), py = (int)lroundf(y0 - BAHN(y) * gr);
        voll(px, py - 1, 2, 2, TINTE);
    }
}

static void ha_gesicht(float t)                                 /* ein Apfel, der sich freut */
{
    int x = HA_BX + HA_BB / 2 - 15, y = HA_BY + 12;
#define DRIN(i, j) (in_ellipse(i, j, 20, 27) || in_ellipse((i) - 10, j, 20, 27))
    for (int j = 0; j < 27; j++) for (int i = 0; i < 30; i++) if (DRIN(i, j)) {
        int rand_ = !DRIN(i - 1, j) || !DRIN(i + 1, j) || !DRIN(i, j - 1) || !DRIN(i, j + 1) || !DRIN(i - 2, j) || !DRIN(i + 2, j);
        pkt(x + i, y + j, rand_ ? TINTE : LICHT);
    }
    bild(x + 13, y - 8, "       ####\n     ##oo##\n    ##oo##\n ## #####\n ####\n ##\n ##\n ##\n ##\n");
    int zu = (t > 1.1f && t < 1.25f) || (t > 4.0f && t < 4.15f), zwinkern = t > 2.1f && t < 2.7f;
    for (int k = 0; k < 2; k++) {
        int ax = x + 9 + k * 10;
        if (zu || (k && zwinkern)) voll(ax - 1, y + 11, 4, 1, TINTE);
        else voll(ax, y + 8, 2, 5, TINTE);
    }
    bild1(x + 9, y + 17, "#          #\n##        ##\n ##      ##\n  ########\n    ####\n", TINTE);
}

static void ha_bild(void)
{
    int x = HA_X, i = ha_station(Z.hallo.t), was = HA_PLAN[i].was;
    float in = Z.hallo.t - HA_PLAN[i].ab;
    static const uint8_t RUND[] = {4, 2, 1, 1};
    for (int j = 0; j < 122; j++) {                             /* Gehaeuse */
        int r = j < 4 ? RUND[j] : j > 117 ? RUND[121 - j] : 0;
        voll(x + r, j, 108 - 2 * r, 1, TINTE);
        if (j && j < 121) voll(x + r + 1, j, 106 - 2 * r, 1, PAPIER);
    }
    voll(x + 5, 1, 98, 2, LICHT), voll(x + 1, 5, 2, 112, LICHT);
    voll(x + 105, 5, 2, 112, SCHATTEN), voll(x + 5, 119, 98, 2, SCHATTEN);
    for (int j = 0; j < 62; j++) {                              /* Mulde um die Roehre */
        int r = j < 3 ? 3 - j : j > 58 ? j - 58 : 0;
        voll(x + 11 + r, 10 + j, 86 - 2 * r, 1, j < 3 ? SCHATTEN : j > 58 ? LICHT : SCHATTEN);
        if (j > 1 && j < 60) voll(x + 13 + r, 10 + j, 82 - 2 * r, 1, TINTE);
    }
    if (was != HA_AUS) {                                        /* was auf der Roehre zu sehen ist */
        int hoch = was == HA_AN ? KLEINER(HA_BH, 2 + (int)(in * in * 400)) : HA_BH, oben = HA_BY + (HA_BH - hoch) / 2;
        int weiss = was == HA_WORT ? KLEINER(64, (int)(in / HA_WISCHEN * 80)) : 0;
        for (int j = oben; j < oben + hoch; j++) for (int k = HA_BX; k < HA_BX + HA_BB; k++) {
            int ecke = (j == HA_BY || j == HA_BY + HA_BH - 1) && (k == HA_BX || k == HA_BX + HA_BB - 1);
            if (!ecke) pkt(k, j, i > 3 || (j + k) % 2 || bayer(k, j) < weiss || hoch < HA_BH ? LICHT : TINTE);
        }
        if (was == HA_GESICHT) ha_gesicht(in);
        if (was == HA_WORT && in > HA_WISCHEN) {
            static const char *WORT[2][3] = {{"hello", "hallo", "hola"}, {"hallo", "hello", "hola"}};
            float k = KLEINER(1, (in - HA_WISCHEN) / HA_SCHREIBEN);
            ha_wort(WORT[!!deutsch][HA_PLAN[i].wort], k);
        }
    } else for (int k = 0; k < 9; k++) voll(HA_BX + 5 + k, HA_BY + 12 - k, 2, 1, SCHATTEN);     /* Glanz auf dem dunklen Glas */
    voll(x + 60, 91, 36, 5, SCHATTEN), voll(x + 60, 95, 36, 1, LICHT);                          /* Schlitz fuer die Diskette */
    voll(x + 62, 92, 32, 2, TINTE), voll(x + 72, 90, 12, 5, SCHATTEN), voll(x + 72, 92, 12, 2, TINTE);
    apfel(x + 12, 85, 15, MCINTOSH, 0.06f, 1);
    voll(x + 1, 108, 106, 1, SCHATTEN), voll(x + 1, 109, 106, 1, LICHT);
    voll(x + 6, 122, 96, 4, TINTE), voll(x + 7, 122, 94, 3, SCHATTEN);                          /* Fuss */
    for (int j = 0; j < 21; j++) {                              /* Tastatur */
        int r = j < 2 ? 2 - j : j > 18 ? j - 18 : 0;
        voll(8 + r, 131 + j, 128 - 2 * r, 1, TINTE);
        if (j && j < 20) voll(9 + r, 131 + j, 126 - 2 * r, 1, j == 1 ? LICHT : j > 17 ? SCHATTEN : PAPIER);
    }
    for (int r = 0; r < 4; r++) for (int k = 0, tx = 12; tx < 131; k++) {
        int b = r == 3 ? (k == 2 ? 60 : k < 2 ? 9 : 10) : k == 0 ? 6 + r * 3 : 7;
        if (tx + b > 131) b = 131 - tx;
        if (b > 2) voll(tx, 134 + r * 4, b, 3, SCHATTEN), voll(tx, 134 + r * 4, b - 1, 2, LICHT);
        tx += b + 1;
    }
    linie(136, 137, 142, 137, 1, SCHATTEN), linie(142, 137, 146, 133, 1, SCHATTEN), linie(146, 133, 152, 133, 1, SCHATTEN), linie(152, 133, 155, 136, 1, SCHATTEN);
    voll(147, 136, 18, 16, TINTE), voll(148, 137, 16, 14, PAPIER), voll(148, 137, 16, 1, LICHT), voll(148, 149, 16, 2, SCHATTEN);   /* Maus */
    voll(150, 139, 12, 4, SCHATTEN), voll(150, 139, 11, 3, LICHT);
}

/* ==== Verzeichnis ====
   sorte: in wessen Farben; laufend: alle wie viele 1/60 s auch ohne Ereignis neu gemalt wird (0 nie)
   maus: das Bild haengt davon ab, wo der Zeiger gerade ist (sonst wird er nur darueber gelegt)
   nah: Mitte der Nahaufnahme in Feldern und Fahrtrichtung der Kamera */
typedef struct { short b, h; signed char rx, ry; } Nah;
typedef struct { const char *name; int b, h, sorte, etikett, laufend, maus; void (*dreh)(void), (*schritt)(void), (*bild)(void); Nah nah[2]; } Fenster;
static const Fenster FENSTER[] = {
    {"sorten", 206, 146, BOSKOOP, 0, 5, 0, so_dreh, NULL, so_bild, {{62, 78, 0, 1}, {84, 76, 1, 0}}},
    {"xterm", 204, 142, HIMBEER, 1, 32, 0, xt_dreh, NULL, xt_bild, {{60, 52, 1, 0}, {60, 62, 0, 1}}},
    {"xclock", 136, 152, ONTARIO, 1, 15, 0, NULL, NULL, uhr_bild, {{67, 66, 1, 0}, {80, 84, 0, 1}}},
    {"xeyes", 168, 126, CHAMPAGNER, 1, 0, 1, augen_dreh, NULL, augen_bild, {{84, 68, 1, 0}}},
    {"bitmap", 188, 142, KALVILL, 1, 0, 1, bm_dreh, bm_schritt, bm_bild, {{66, 58, 0, 1}, {76, 50, 1, 0}}},
    {"minen", 120, 158, KLARAPFEL, 1, 15, 1, mi_dreh, NULL, mi_bild, {{60, 84, 0, 1}, {60, 46, 1, 0}}},
    {"malen", 198, 142, JONATHAN, 1, 0, 1, ma_dreh, ma_schritt, ma_bild, {{74, 60, 1, 0}}},
    {"patience", 207, 156, STERNRENETTE, 1, 0, 0, pa_dreh, NULL, pa_bild, {{120, 56, 1, 0}, {130, 70, 0, 1}}},
    {"rechner", 121, 148, COX, 1, 0, 0, re_dreh, NULL, re_bild, {{60, 78, 0, 1}, {60, 46, 1, 0}}},
    {"dateien", 208, 144, KANTAPFEL, 1, 0, 1, da_dreh, NULL, da_bild, {{104, 60, 1, 0}, {70, 80, 0, 1}}},
    {"frage", 200, 100, GRAVENSTEINER, 1, 0, 0, fr_dreh, NULL, fr_bild, {{84, 52, 1, 0}}},
    {"steine", 128, 154, KAISER, 1, 0, 0, st_dreh, NULL, st_bild, {{58, 112, 1, 0}, {58, 96, 0, 1}}},
    {"regler", 200, 142, GOLDPARMAENE, 1, 0, 1, rg_dreh, rg_schritt, rg_bild, {{110, 50, 1, 0}, {70, 90, 0, 1}}},
    {"menue", 187, 146, BERNER, 1, 0, 1, me_dreh, NULL, me_bild, {{76, 60, 1, 0}, {90, 70, 0, 1}}},
    {"musik", 196, 122, KRONPRINZ, 1, 2, 0, sp_dreh, sp_schritt, sp_bild, {{80, 52, 1, 0}}},
    {"leben", 204, 146, ANANAS, 1, 0, 0, le_dreh, NULL, le_bild, {{100, 74, 1, 0}, {100, 74, 0, 1}}},
    {"tafel", 252, 183, BOSKOOP, 0, 2, 0, ta_dreh, NULL, ta_bild, {{126, 66, 1, 0}, {92, 84, 0, 1}}},
    {"hallo", 166, 152, MCINTOSH, 1, 0, 0, ha_dreh, NULL, ha_bild, {{78, 42, 0, 1}}},           /* zaehlt nicht mit, siehe naechstes() */
};
#define REIHUM (ANZ(FENSTER) - 1)
