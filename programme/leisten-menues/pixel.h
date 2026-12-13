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
