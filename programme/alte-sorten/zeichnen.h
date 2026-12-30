/* Zeichnen auf einer kleinen Leinwand. Ein Feld der Leinwand ist ein "altes" Pixel; am Bildschirm wird daraus ein
   Quadrat aus genau M x M echten Pixeln. Jedes Fenster traegt die Farben einer Apfelsorte (farben.h): zwoelf feste
   Toene, keine Verlaeufe. Was weich aussieht, ist gerastert. */
#include <math.h>
#include <stdint.h>
#include <time.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

enum { NICHTS, PAPIER, TINTE, LICHT, SCHATTEN, AKZENT, TIEF, ZWEIT, GRUND, GRUND_D, BACKE, BACKE_D, BLATT, TOENE = 12, UNBEKANNT = 255 };
enum { MAXB = 280, MAXH = 220, RAND = 14 };                     /* RAND: Platz um das Fenster, fuer den Mauszeiger */

#include "schrift.h"

typedef struct { uint8_t z[MAXH][MAXB]; int ox, oy; } Leinwand;
static Leinwand flaeche = {.ox = RAND, .oy = RAND}, *ziel = &flaeche;
static int satz;                                                /* Apfelsorte, in deren Farben gerade gezeichnet wird */

/* Bayer-Matrix 8 x 8, Werte 0 bis 63 */
static int bayer(int x, int y)
{
    int v = 0, a = x ^ y;
    for (int i = 0; i < 3; i++) v |= ((a >> i & 1) << (5 - 2 * i)) | ((y >> i & 1) << (4 - 2 * i));
    return v;
}

static void pkt(int x, int y, int c)
{
    x += ziel->ox;
    y += ziel->oy;
    if (x >= 0 && y >= 0 && x < MAXB && y < MAXH) ziel->z[y][x] = c ? c + satz * TOENE : NICHTS;
}

static int lies(int x, int y)
{
    x += ziel->ox;
    y += ziel->oy;
    int c = x >= 0 && y >= 0 && x < MAXB && y < MAXH ? ziel->z[y][x] : NICHTS;
    return c ? (c - 1) % TOENE + 1 : NICHTS;
}

static void voll(int x, int y, int b, int h, int c)
{
    for (int j = y; j < y + h; j++) for (int i = x; i < x + b; i++) pkt(i, j, c);
}

/* Raster: stufe 0 (nur Ton a) bis 64 (nur Ton b) */
static void raster(int x, int y, int b, int h, int stufe, int a, int z)
{
    for (int j = y; j < y + h; j++) for (int i = x; i < x + b; i++) pkt(i, j, bayer(i, j) < stufe ? z : a);
}

static void rahmen(int x, int y, int b, int h, int c)
{
    voll(x, y, b, 1, c);
    voll(x, y + h - 1, b, 1, c);
    voll(x, y, 1, h, c);
    voll(x + b - 1, y, 1, h, c);
}

/* Auswahl: Schrift hell, alles andere in der Akzentfarbe */
static void waehlen(int x, int y, int b, int h)
{
    for (int j = y; j < y + h; j++) for (int i = x; i < x + b; i++) {
        int c = lies(i, j);
        if (c) pkt(i, j, c == TINTE ? LICHT : AKZENT);
    }
}

static void linie(int x0, int y0, int x1, int y1, int dick, int c)
{
    int dx = abs(x1 - x0), dy = -abs(y1 - y0), sx = x0 < x1 ? 1 : -1, sy = y0 < y1 ? 1 : -1, f = dx + dy;
    for (;;) {
        voll(x0 - (dick - 1) / 2, y0 - (dick - 1) / 2, dick, dick, c);
        if (x0 == x1 && y0 == y1) return;
        int e = 2 * f;
        if (e >= dy) f += dy, x0 += sx;
        if (e <= dx) f += dx, y0 += sy;
    }
}

/* Ellipse in das Rechteck x,y,b,h; Feld fuer Feld aus der Gleichung, darum in allen vier Vierteln gleich */
static int in_ellipse(int i, int j, int b, int h)
{
    long u = (2 * i + 1 - b) * (long)h, v = (2 * j + 1 - h) * (long)b;
    return i >= 0 && j >= 0 && i < b && j < h && u * u + v * v <= (long)b * b * h * h;
}

static void ellipse(int x, int y, int b, int h, int innen, int linie_)
{
    for (int j = 0; j < h; j++) for (int i = 0; i < b; i++) if (in_ellipse(i, j, b, h)) {
        int am_rand = !in_ellipse(i - 1, j, b, h) || !in_ellipse(i + 1, j, b, h) || !in_ellipse(i, j - 1, b, h)
                      || !in_ellipse(i, j + 1, b, h);
        if (am_rand ? linie_ : innen) pkt(x + i, y + j, am_rand ? linie_ : innen);
    }
}

/* Bild aus Zeichen: '#' Tinte, 'o' Licht, 'p' Papier, 's' Schatten, 'a' Akzent, 't' tiefer Akzent, 'z' zweite Farbe,
   'g' Blattgruen, sonst durchsichtig. Zeilen enden mit '\n'. bild1 malt alles in einem Ton. */
static void bild1(int x, int y, const char *s, int ton)
{
    static const char Z[] = "#opsatzg";
    static const uint8_t T[] = {TINTE, LICHT, PAPIER, SCHATTEN, AKZENT, TIEF, ZWEIT, BLATT};
    for (int i = x; *s; s++) {
        if (*s == '\n') { y++; i = x; continue; }
        const char *z = strchr(Z, *s);
        if (z) pkt(i, y, ton ? ton : T[z - Z]);
        i++;
    }
}
static void bild(int x, int y, const char *s) { bild1(x, y, s, 0); }

/* ---- Text ---- */
static const Glyphe *glyphe(int schrift, const char **s)        /* UTF-8 -> Latin-1 */
{
    static uint8_t platz[256];
    if (!platz['0']) for (int i = 0; i < (int)sizeof ZEICHEN; i++) platz[ZEICHEN[i]] = i;
    int c = (uint8_t)*(*s)++;
    if (c >= 0xC0 && **s) c = ((c & 3) << 6) | (*(*s)++ & 63);
    return SCHRIFT[schrift].g + platz[c];
}

static int textbreite(int schrift, const char *s)
{
    int b = 0;
    while (*s) b += glyphe(schrift, &s)->vor;
    return b;
}

static int text(int schrift, int x, int y, const char *s, int c)    /* y: Oberkante der Zeile */
{
    while (*s) {
        const Glyphe *g = glyphe(schrift, &s);
        for (int j = 0; j < g->h; j++) for (unsigned i = 0, z = ZEILEN[g->ab + j]; z; i++, z >>= 1)
            if (z & 1) pkt(x + g->links + (int)i, y + g->oben + j, c);
        x += g->vor;
    }
    return x;
}

static void mittig(int schrift, int x, int b, int y, const char *s, int c)
{
    text(schrift, x + (b - textbreite(schrift, s) + 1) / 2, y, s, c);
}
static void rechts(int schrift, int x, int y, const char *s, int c) { text(schrift, x - textbreite(schrift, s), y, s, c); }

/* ---- Zufall und Kleinigkeiten ---- */
static uint64_t keim = 88172645463325252ull;
static int zuf(int n)                                           /* 0 .. n-1 */
{
    keim ^= keim << 13;
    keim ^= keim >> 7;
    keim ^= keim << 17;
    return (int)((keim >> 11) % (uint64_t)n);
}
static uint32_t hash(int a, int b)                             /* fester Zufall je Stelle */
{
    uint32_t h = (uint32_t)a * 0x9E3779B1u ^ (uint32_t)b * 0x85EBCA77u;
    h = (h ^ h >> 15) * 0x2C1B3C6Du;
    return h ^ h >> 13;
}
static float zufz(float a, float b) { return a + (b - a) * zuf(10000) / 9999.0f; }
static void mischen(int *l, int n)
{
    for (int i = n - 1; i > 0; i--) { int k = zuf(i + 1), t = l[i]; l[i] = l[k]; l[k] = t; }
}
#define ANZ(a) ((int)(sizeof(a) / sizeof *(a)))
#define KLEINER(a, b) ((a) < (b) ? (a) : (b))
#define GROESSER(a, b) ((a) > (b) ? (a) : (b))
