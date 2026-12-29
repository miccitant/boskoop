/* Prueft den Bildschirmschoner ohne Bildschirm:  cc -O2 -fsanitize=address,undefined -o /tmp/p pruefen.c -lX11 -lXext
   -lXpresent -lXrandr -lm && /tmp/p [0-3]
   Laesst jedes Fenster ganz durchlaufen und sieht nach:
   1. nur Schwarz und eine Farbe; ohne Zeiger ist jedes Feld ein volles Quadrat aus N x N Pixeln
   2. das nur teilweise nachgemalte Bild ist gleich dem vollstaendig neu gemalten (keine Spuren vom Mauszeiger)
   3. jeder Schritt ist genau ein Pixel weit
   4. steht der Zeiger still, liegt er genau im Raster */
#define PRUEFEN
#include "boskoop-alte-sorten.c"

int main(int argc, char **argv)
{
    static uint8_t g[MAXH][MAXB];
    static const int GROESSE[4][2] = {{1280, 800}, {1366, 768}, {2560, 1600}, {300, 190}};
    int fehler = 0;
    for (int m = 0; m < 4; m++) {
        if (argc > 1 && atoi(argv[1]) != m) continue;                  /* einzeln, damit vier zugleich laufen koennen */
        masse(GROESSE[m][0], GROESSE[m][1]);
        takt = N >= 6 ? 60 : 30;
        size_t gross = (size_t)MAXB * MAXH * N * N * 3;
        foto = calloc(gross, 1);
        uint8_t *merk = malloc(gross);
        for (int i = 0; i < ANZ(FENSTER); i++) for (int lauf = 0; lauf < (m ? 1 : 2); lauf++) {
            int alt = fehler;
            nur = FENSTER[i].name;
            naechstes();
            alter = lauf ? alter : 0;
            for (int n = 0; alter < dauer && n < 5000; n++) {
                int x = px, y = py;
                schritt();
                if (abs(px - x) > 1 || abs(py - y) > 1 || (frei_x && px == x && n > 1 && px && px != frei_x)) fehler++, printf("Schritt %d %d\n", px - x, py - y);
                if (n % (m == 2 ? 211 : 17)) continue;
                int ax = anhang_x, ay = anhang_y;
                if (anhang_da && buehne.x == lroundf(buehne.x) && buehne.y == lroundf(buehne.y) && (ax % N || ay % N)) fehler++, puts("Zeiger");
                memcpy(merk, foto, gross);
                memcpy(g, gezeigt, sizeof g);
                memset(gezeigt, UNBEKANNT, sizeof gezeigt);
                anhang_da = 0;
                auffrischen();
                size_t zeile = (size_t)MAXB * N * 3;
                for (int j = 0; j < felder_h * N; j++) if (memcmp(merk + j * zeile, foto + j * zeile, felder_b * N * 3)) { fehler++, puts("Spuren"); break; }
                for (int j = 0; j < felder_h * N; j++) for (int k = 0; k < felder_b * N; k++) {
                    uint8_t *p = foto + j * zeile + k * 3, *q = foto + j / N * N * zeile + k / N * N * 3;
                    unsigned long c = p[0] << 16 | p[1] << 8 | p[2];
                    if (c && c != farbe[PAPIER]) fehler++;
                    if (!buehne.da && memcmp(p, q, 3)) fehler++;
                }
            }
            printf("%dx%d N=%d %-9s %s\n", breite, hoehe, N, F->name, fehler == alt ? "gut" : "FEHLER");
        }
        free(foto), free(merk);
    }
    return fehler != 0;
}
