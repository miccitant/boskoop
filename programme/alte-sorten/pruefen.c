/* Prueft den Bildschirmschoner ohne Bildschirm:  cc -O2 -fsanitize=address,undefined -o /tmp/p pruefen.c -lX11 -lXext
   -lXpresent -lXrandr -lm && /tmp/p [0-4]
   Laesst jedes Fenster in Nahaufnahme und Totale ganz durchlaufen, mit denselben Schlafpausen wie am Bildschirm, und
   sieht nach:
   1. nur Schwarz und die festen Toene der Apfelsorten; ohne Zeiger ist jedes Feld ein volles Quadrat aus M x M Pixeln
   2. das nur teilweise nachgemalte Bild ist gleich dem vollstaendig neu gemalten (keine Spuren vom Mauszeiger)
   3. die Kamera macht hoechstens einen Pixel je Tick, kehrt nie um, und die Nahaufnahme fuellt immer den Bildschirm
   4. steht der Zeiger still, liegt er genau im Raster
   5. am Bildschirm kommt trotz Teilkopien genau das ganze Bild an
   6. beim Schlafen wird nichts verpasst: was die Leinwand jetzt zeigen muesste, ist auch zu sehen */
#define PRUEFEN
#include "boskoop-alte-sorten.c"

static int fehler;
#define FEHLER(...) do { if (fehler++ < 40) printf("  %s %s %.2f s: ", F->name, blick.nah ? "nah" : "total", blick.ticks / 60.0), printf(__VA_ARGS__), puts(""); } while (0)

int main(int argc, char **argv)
{
    static uint8_t g[MAXH][MAXB];
    static const int GROESSE[5][2] = {{1280, 800}, {1366, 768}, {2560, 1600}, {300, 190}, {1920, 1080}};
    for (int m = 0; m < 5; m++) {
        if (argc > 1 && atoi(argv[1]) != m) continue;                  /* einzeln, damit mehrere zugleich laufen koennen */
        masse(GROESSE[m][0], GROESSE[m][1]);
        for (int i = 0; i < ANZ(FENSTER); i++) for (nur_art = 0; nur_art < 2; nur_art++) {
            int alt = fehler, bilder = 0, wach = 0;
            nur = FENSTER[i].name;
            foto = calloc(1, 1);
            naechstes();
            int pb = blick.b * blick.M, ph = blick.h * blick.M, M = blick.M;
            size_t gross = (size_t)pb * ph * 3, zeile = (size_t)pb * 3;
            uint8_t *merk = malloc(gross);
            uint8_t *schirm = calloc((size_t)breite * hoehe, 3), *soll = malloc((size_t)breite * hoehe * 3);
            int r[4], was = 3;
            while (blick.ticks < (blick.dauer + LEER) * TAKT - 31) {
                int x = blick.sx, y = blick.sy, n = ruhe();
                int neu = schritt(n);
                was = GROESSER(was, neu);
                if (was && zu_zeigen(was, r)) for (int j = r[1]; j < r[3]; j++)
                    memcpy(schirm + ((size_t)(j + blick.sy) * breite + r[0] + blick.sx) * 3, foto + ((size_t)j * pb + r[0]) * 3, (r[2] - r[0]) * 3);
                was = 0;
                wach++;
                int dx = (blick.sx - x) * blick.rx, dy = (blick.sy - y) * blick.ry;
                if (dx < 0 || dy < 0 || dx > n || dy > n) FEHLER("Kamera %d %d in %d Ticks", dx, dy, n);
                if (blick.nah && (blick.sx > 0 || blick.sy > 0 || blick.sx + pb < breite || blick.sy + ph < hoehe)) FEHLER("Rand sichtbar");
                if (!FENSTER[i].laufend && zeit > 0) {
                    male();
                    for (int j = GROESSER(blick.y, 0); j < KLEINER(blick.y + blick.h, felder_h); j++)
                        for (int k = GROESSER(blick.x, 0); k < KLEINER(blick.x + blick.b, felder_b); k++)
                            if (gezeigt[j][k] != ton(k, j) && gezeigt[j][k] != UNBEKANNT) { FEHLER("verschlafen bei %d,%d", k, j); j = MAXH; break; }
                }
                if (wach % (m == 2 ? 97 : 23)) continue;
                bilder++;
                ablichten(soll);
                if (memcmp(schirm, soll, (size_t)breite * hoehe * 3)) FEHLER("am Bildschirm fehlt etwas");
                if (anhang_da && !maus_faehrt() && ((anhang_x % M) || (anhang_y % M))) FEHLER("Zeiger nicht im Raster");
                memcpy(merk, foto, gross);
                memcpy(g, gezeigt, sizeof g);
                memset(gezeigt, UNBEKANNT, sizeof gezeigt);
                anhang_da = 0;
                auffrischen();
                if (memcmp(merk, foto, gross)) FEHLER("Spuren");
                for (int j = 0; j < ph; j++) for (int k = 0; k < pb; k++) {
                    uint8_t *p = foto + j * zeile + k * 3, *q = foto + j / M * M * zeile + k / M * M * 3;
                    unsigned c = p[0] << 16 | p[1] << 8 | p[2];
                    int da = !c;
                    if (q != p && !memcmp(p, q, 3)) continue;
                    if (q != p && !buehne.da) { FEHLER("kein Quadrat"); j = ph; break; }
                    for (int f = 1; f < ANZ(farbe) && !da; f++) da = farbe[f] == c;
                    if (!da) { FEHLER("fremde Farbe %06x", c); j = ph; break; }
                }
            }
            printf("%dx%d M=%-2d %-9s %-5s %4d-mal wach, %3d Bilder: %s\n", breite, hoehe, M, F->name, nur_art ? "nah" : "total", wach, bilder, fehler == alt ? "gut" : "FEHLER");
            free(merk), free(schirm), free(soll);
        }
    }
    printf("%d Fehler\n", fehler);
    return fehler != 0;
}
