/* boskoop: kleine Pixel-Symbole fuer die Menues der Menueleiste (eigene Zeichnungen, keine Apple-Grafiken).
 * Jedes Symbol ist ein Raster aus Zeilen; 'X' = Pixel. pixel_malen() zeichnet es mittig in ein Rechteck. */
#pragma once
#include <cairo.h>
#include <string.h>

typedef struct { const char *name; const char *zeilen[12]; } PixelSymbol;

static const PixelSymbol PIXEL[] = {
  { "laut",     { "..X.......", ".XX..X....", "XXX...X...", "XXX.X.X...", "XXX.X.X...", "XXX...X...", ".XX..X....", "..X.......", NULL } },
  { "leise",    { "..X...", ".XX...", "XXX...", "XXX.X.", "XXX.X.", "XXX...", ".XX...", "..X...", NULL } },
  { "stumm",    { "..X.......", ".XX.......", "XXX.X...X.", "XXX..X.X..", "XXX...X...", "XXX..X.X..", ".XX.X...X.", "..X.......", NULL } },
  { "laptop",   { "..XXXXXXXX..", "..X......X..", "..X......X..", "..X......X..", "..X......X..", "..XXXXXXXX..", "XXXXXXXXXXXX", ".XXXXXXXXXX.", NULL } },
  { "pult",     { "XXXXXXXXXXXX", "X..........X", "X.XX.XX.XX.X", "X.XX.XX.XX.X", "X..........X", "X.X.X.XXXX.X", "X..........X", "XXXXXXXXXXXX", NULL } },
  { "hoerer",   { "...XXXXXX...", "..X......X..", ".X........X.", ".X........X.", "XXX......XXX", "XXX......XXX", "XXX......XXX", ".XX......XX.", NULL } },
  { "box",      { "..XXXXXX..", "..X....X..", "..X.XX.X..", "..X....X..", "..X.XX.X..", "..X.XX.X..", "..X....X..", "..XXXXXX..", NULL } },
  { "schirm",   { "XXXXXXXXXXXX", "X..........X", "X..........X", "X..........X", "X..........X", "XXXXXXXXXXXX", ".....XX.....", "...XXXXXX...", NULL } },
  { "mikro",    { "....XXX.....", "...XXXXX....", "...XXXXX....", "...XXXXX....", ".X.XXXXX.X..", "..X.XXX.X...", "...XXXXX....", ".....X......", "...XXXXX....", NULL } },
  { "wlan",     { "..XXXXXXXX..", ".X........X.", "X..XXXXXX..X", "..X......X..", "....XXXX....", "...X....X...", ".....XX.....", ".....XX.....", NULL } },
  { "schloss",  { "..XXX..", ".X...X.", ".X...X.", "XXXXXXX", "XXX.XXX", "XXX.XXX", "XXXXXXX", NULL } },
  { "handy",    { "...XXXXXX...", "...X....X...", "...X....X...", "...X....X...", "...X....X...", "...X....X...", "...X.XX.X...", "...XXXXXX...", NULL } },
  { "pad",      { "..XX....XX..", ".XXXXXXXXXX.", "XX.XXXXXX.XX", "X...XXXX.X.X", "XX.XXXXXX.XX", "XXXXXXXXXXXX", "XXX......XXX", ".X........X.", NULL } },
  { "maus",     { "....XXXX....", "...X.X..X...", "...X.X..X...", "...XXXXXX...", "...X....X...", "...X....X...", "...X....X...", "....XXXX....", NULL } },
  { "tasten",   { "XXXXXXXXXXXX", "X.X.X.X.X.XX", "XXXXXXXXXXXX", "XX.X.X.X.X.X", "XXXXXXXXXXXX", "X.X......X.X", "XXXXXXXXXXXX", NULL } },
  { "blatt",    { "........XXX", ".....XXXXXX", "...XXXXXXXX", "..XXXXXX.XX", ".XXXXX.XXX.", ".XXX.XXXX..", "X..XXXX....", "X..........", NULL } },
  { "waage",    { ".....X.....", "XXXXXXXXXXX", ".X...X...X.", "X.X..X..X.X", "XXX..X..XXX", ".....X.....", "...XXXXX...", NULL } },
  { "blitz",    { "....XXX", "...XXX.", "..XXX..", ".XXXXXX", "...XXX.", "..XXX..", "..XX...", ".X.....", NULL } },
  { "welt",     { "...XXXX...", ".XX.X..XX.", ".X..X...X.", "XXXXXXXXXX", "X...X....X", ".X..X...X.", ".XX.X..XX.", "...XXXX...", NULL } },
  { NULL, { NULL } }
};

static const PixelSymbol *
pixel_suchen (const char *name)
{
  for (const PixelSymbol *p = PIXEL; p->name; p++)
    if (strcmp (p->name, name) == 0) return p;
  return &PIXEL[0];
}

/* zeichnet das Symbol mittig in (x,y,b,h), ein Pixel = groesse Einheiten */
static void
pixel_malen (cairo_t *cr, const char *name, double x, double y, double b, double h, double groesse)
{
  const PixelSymbol *p = pixel_suchen (name);
  int zeilen = 0, spalten = 0;
  while (p->zeilen[zeilen]) { int l = (int) strlen (p->zeilen[zeilen]); if (l > spalten) spalten = l; zeilen++; }
  double ox = x + (b - spalten * groesse) / 2.0, oy = y + (h - zeilen * groesse) / 2.0;
  ox = (int) (ox + 0.5); oy = (int) (oy + 0.5);
  for (int r = 0; r < zeilen; r++)
    for (int s = 0; p->zeilen[r][s]; s++)
      if (p->zeilen[r][s] == 'X') cairo_rectangle (cr, ox + s * groesse, oy + r * groesse, groesse, groesse);
  cairo_fill (cr);
}

/* ---------- Symbole fuer die Leiste selbst: 8 Zeilen hoch, Buchstaben = Ebenen ----------
 * Jede Ebene (Buchstabe) kann eigens hell oder gedimmt gezeichnet werden (z. B. WLAN-Bogen je Stärke). */
static const char *const LEISTE_TON[] = {
  "..S.......", ".SS..O....", "SSS...O...", "SSS.I.O...", "SSS.I.O...", "SSS...O...", ".SS..O....", "..S.......", NULL };
static const char *const LEISTE_STUMM[] = {
  "..S.......", ".SS.......", "SSS.X...X.", "SSS..X.X..", "SSS...X...", "SSS..X.X..", ".SS.X...X.", "..S.......", NULL };
static const char *const LEISTE_WLAN[] = {
  "..AAAAAAAA..", ".A........A.", "A..BBBBBB..A", "..B......B..", "....CCCC....", "...C....C...", ".....DD.....", ".....DD.....", NULL };
static const char *const LEISTE_KABEL[] = {
  "...XXXXX...", "...X...X...", "...XXXXX...", ".....X.....", ".XXXXXXXXX.", ".X.......X.", "XXX.....XXX", "XXX.....XXX", NULL };
static const char *const LEISTE_BT[] = {
  "..X...", "..XX..", "X.X.X.", ".XXX..", ".XXX..", "X.X.X.", "..XX..", "..X...", NULL };
static const char *const LEISTE_STECKER[] = {
  "...XX", "..XX.", ".XX..", "XXXXX", "..XX.", ".XX..", "XX...", NULL };

static int
pixel_breite (const char *const *z)
{
  int b = 0;
  for (; *z; z++) { int l = (int) strlen (*z); if (l > b) b = l; }
  return b;
}

static int
pixel_hoehe (const char *const *z)
{
  int h = 0;
  while (z[h]) h++;
  return h;
}

/* zeichnet alle Pixel der Ebene c (bei c == 0: alle) ab (x,y), ein Pixel = u */
static void
pixel_ebene (cairo_t *cr, const char *const *z, double x, double y, double u, char c)
{
  for (int r = 0; z[r]; r++)
    for (int s = 0; z[r][s]; s++)
      if (z[r][s] != '.' && (!c || z[r][s] == c)) cairo_rectangle (cr, x + s * u, y + r * u, u, u);
  cairo_fill (cr);
}

/* Farbe fuer die Leiste: Vordergrund mit Deckkraft a */
typedef struct { double r, g, b; } PixelFarbe;

static void
pixel_farbe (cairo_t *cr, const PixelFarbe *f, double a)
{
  cairo_set_source_rgba (cr, f->r, f->g, f->b, a);
}

#define PIXEL_GEDIMMT 0.32
