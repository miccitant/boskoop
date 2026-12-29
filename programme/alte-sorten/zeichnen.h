/* Zeichnen auf einer kleinen Leinwand. Ein Feld der Leinwand ist ein "altes" Pixel; am Bildschirm wird daraus ein
   Quadrat aus genau N x N echten Pixeln. Es gibt nur drei Werte: nichts (schwarz), Papier, Tinte. */
#include <math.h>
#include <stdint.h>
#include <time.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

enum { NICHTS, PAPIER, TINTE, UNBEKANNT = 255 };
enum { MAXB = 256, MAXH = 192, RAND = 14 };                     /* RAND: Platz um das Fenster, fuer den Mauszeiger */

typedef struct { int b, h; const unsigned short *bits; } Schrift;
#include "schrift.h"

typedef struct { uint8_t z[MAXH][MAXB]; int ox, oy; } Leinwand;
static Leinwand flaeche = {.ox = RAND, .oy = RAND}, *ziel = &flaeche;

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
    if (x >= 0 && y >= 0 && x < MAXB && y < MAXH) ziel->z[y][x] = c;
}

static int lies(int x, int y)
{
    x += ziel->ox;
    y += ziel->oy;
    return x >= 0 && y >= 0 && x < MAXB && y < MAXH ? ziel->z[y][x] : NICHTS;
}

static void voll(int x, int y, int b, int h, int c)
{
    for (int j = y; j < y + h; j++) for (int i = x; i < x + b; i++) pkt(i, j, c);
}

/* Raster: stufe 0 (Papier) bis 64 (Tinte) */
static void raster(int x, int y, int b, int h, int stufe)
{
    for (int j = y; j < y + h; j++) for (int i = x; i < x + b; i++) pkt(i, j, bayer(i, j) < stufe ? TINTE : PAPIER);
}

static void rahmen(int x, int y, int b, int h, int c)
{
    voll(x, y, b, 1, c);
    voll(x, y + h - 1, b, 1, c);
    voll(x, y, 1, h, c);
    voll(x + b - 1, y, 1, h, c);
}

static void umkehren(int x, int y, int b, int h)
{
    for (int j = y; j < y + h; j++) for (int i = x; i < x + b; i++) {
        int c = lies(i, j);
        if (c) pkt(i, j, c == TINTE ? PAPIER : TINTE);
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

/* Bild aus Zeichen: '#' Tinte, 'o' Papier, sonst durchsichtig. Zeilen enden mit '\n'. */
static void bild(int x, int y, const char *s)
{
    for (int i = x; *s; s++) {
        if (*s == '\n') { y++; i = x; continue; }
        if (*s == '#') pkt(i, y, TINTE);
        if (*s == 'o') pkt(i, y, PAPIER);
        i++;
    }
}

static int zeichen(const char **s)                              /* UTF-8 -> Latin-1 */
{
    int c = (uint8_t)*(*s)++;
    if (c >= 0xC0 && **s) c = ((c & 3) << 6) | (*(*s)++ & 63);
    return c;
}

static int zeichenzahl(const char *s)
{
    int n = 0;
    while (*s) zeichen(&s), n++;
    return n;
}

static int text(Schrift f, int x, int y, const char *s, int c)
{
    for (; *s; x += f.b) {
        int z = zeichen(&s);
        if (z < 32) continue;
        for (int j = 0; j < f.h; j++) for (int i = 0; i < f.b; i++)
            if (f.bits[(z - 32) * f.h + j] >> i & 1) pkt(x + i, y + j, c);
    }
    return x;
}

static void mittig(Schrift f, int x, int b, int y, const char *s, int c)
{
    text(f, x + (b - zeichenzahl(s) * f.b + 1) / 2, y, s, c);
}

/* ---- Zufall und Kleinigkeiten ---- */
static uint64_t keim = 88172645463325252ull;
static int zuf(int n)                                           /* 0 .. n-1 */
{
    keim ^= keim << 13;
    keim ^= keim >> 7;
    keim ^= keim << 17;
    return (int)((keim >> 11) % (uint64_t)n);
}
static float zufz(float a, float b) { return a + (b - a) * zuf(10000) / 9999.0f; }
static void mischen(int *l, int n)
{
    for (int i = n - 1; i > 0; i--) { int k = zuf(i + 1), t = l[i]; l[i] = l[k]; l[k] = t; }
}
#define ANZ(a) ((int)(sizeof(a) / sizeof *(a)))
#define KLEINER(a, b) ((a) < (b) ? (a) : (b))
#define GROESSER(a, b) ((a) > (b) ? (a) : (b))
