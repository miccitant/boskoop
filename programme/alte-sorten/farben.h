/* Sechzehn alte Apfelsorten: Herkunft, Aussehen und die Farben, in denen "ihr" Fenster gemalt wird.
   Angaben nach Arche Noah, Austria-Forum, Wikipedia und den Sortenblaettern der Staedte Walldorf und Dingolfing. */
typedef struct {
    const char *name, *ort[2], *jahr[2], *geschmack[2];
    unsigned papier, tinte, licht, akzent, zweit, grund, backe;     /* grund, backe: Grund- und Deckfarbe des Apfels */
    float b, h, konisch, rot;                                       /* Form; rot: wie viel vom Apfel die Deckfarbe hat */
    int schale;                                                     /* 0 glatt, 1 rau, 2 gestreift, 3 Sterne */
    const char *kurz;                                               /* fuer die Obsttafel */
} Sorte;
enum { BOSKOOP, GRAVENSTEINER, KRONPRINZ, COX, ANANAS, BERNER, JONATHAN, KLARAPFEL, GOLDPARMAENE, KAISER, KANTAPFEL, ONTARIO,
       KALVILL, STERNRENETTE, HIMBEER, CHAMPAGNER, SORTENZAHL, MCINTOSH = SORTENZAHL, SORTEN_ALLE };       /* die letzte steht in keinem Sortenbuch */
static const Sorte SORTEN[SORTEN_ALLE] = {
    [BOSKOOP] = {"Boskoop", {"Niederlande", "Netherlands"}, {"1856", "1856"}, {"säuerlich", "tart"},
        0xF1CC8A, 0x3A1A12, 0xFFF3DA, 0xC6402A, 0x8F9A3E, 0xD9A441, 0xC2452A, 1.00f, 0.90f, 0.10f, 0.52f, 1},
    [GRAVENSTEINER] = {"Gravensteiner", {"Nordschleswig", "Denmark"}, {"vor 1669", "before 1669"}, {"würzig", "spicy"},
        0xF9DD76, 0x2B1D4C, 0xFFF9DE, 0xE8432E, 0x6FAE4E, 0xF6CB3C, 0xE5472F, 0.98f, 0.92f, 0.12f, 0.40f, 2},
    [KRONPRINZ] = {"Kronprinz Rudolf", {"Steiermark", "Styria"}, {"um 1860", "c. 1860"}, {"fein weinig", "vinous"},
        0xB9E2AE, 0x10342B, 0xF2FCEA, 0xD5283B, 0xF2B93B, 0xC9D65A, 0xD62A35, 1.00f, 0.80f, 0.06f, 0.55f, 0, "Kronprinz"},
    [COX] = {"Cox Orange", {"England", "England"}, {"um 1825", "c. 1825"}, {"nussig, süß", "nutty, sweet"},
        0xFFC394, 0x41142F, 0xFFF0E0, 0xEF611C, 0x5E9E78, 0xEDB43E, 0xE0581F, 0.92f, 0.86f, 0.08f, 0.55f, 2},
    [ANANAS] = {"Ananasrenette", {"Niederlande", "Netherlands"}, {"um 1820", "c. 1820"}, {"wie Ananas", "pineapple"},
        0xF2E667, 0x1C3A1D, 0xFFFDE2, 0x3A9F49, 0xF08A1E, 0xF1D22E, 0xB9C53A, 0.84f, 0.92f, 0.04f, 0.22f, 1},
    [BERNER] = {"Berner Rosen", {"Schweiz", "Switzerland"}, {"1888", "1888"}, {"süß, fein", "sweet, fine"},
        0xF8B6C4, 0x440B2D, 0xFFF1F3, 0xD32456, 0x7C6AC4, 0xE9C46A, 0xB81E4B, 0.96f, 0.92f, 0.12f, 0.80f, 0},
    [JONATHAN] = {"Jonathan", {"New York", "New York"}, {"1826", "1826"}, {"mild, süß", "mild, sweet"},
        0xC8C1F6, 0x1D154F, 0xF6F4FF, 0xDA2D4A, 0xF4B82F, 0xF0D25A, 0xC4203A, 0.90f, 0.94f, 0.14f, 0.74f, 0},
    [KLARAPFEL] = {"Weißer Klarapfel", {"Baltikum", "Baltic"}, {"um 1850", "c. 1850"}, {"fein säuerlich", "gently tart"},
        0xCFF0CB, 0x0D3D3B, 0xFBFFF3, 0xFF7355, 0x86C95B, 0xE4EFA0, 0xCFE58A, 0.96f, 0.90f, 0.16f, 0.25f, 0, "Klarapfel"},
    [GOLDPARMAENE] = {"Goldparmäne", {"Normandie", "Normandy"}, {"um 1510", "c. 1510"}, {"nussig", "nutty"},
        0xF0B545, 0x391907, 0xFFF0C8, 0xD8451B, 0x2C7C77, 0xEFB02E, 0xD9541F, 0.86f, 0.96f, 0.10f, 0.45f, 2},
    [KAISER] = {"Kaiser Wilhelm", {"Witzhelden", "Rhineland"}, {"1864", "1864"}, {"süßsäuerlich", "sweet-sour"},
        0xEEDDB2, 0x13224E, 0xFFFBEF, 0xC31D39, 0x3E70C4, 0xEFC23F, 0xC92C3C, 1.02f, 0.88f, 0.06f, 0.42f, 2},
    [KANTAPFEL] = {"Danziger Kantapfel", {"Unbekannt", "Unknown"}, {"um 1760", "c. 1760"}, {"saftig, mild", "juicy, mild"},
        0xA6DAD6, 0x0B2E3D, 0xF0FCFB, 0xA81B42, 0xEBB54B, 0xD8CC5C, 0x97193A, 1.00f, 0.86f, 0.10f, 0.86f, 0, "Kantapfel"},
    [ONTARIO] = {"Ontario", {"Kanada", "Canada"}, {"1874", "1874"}, {"erfrischend", "refreshing"},
        0xB8DAF6, 0x0F2349, 0xF4FAFF, 0xE03A3C, 0xF3C743, 0xE3D860, 0xC83C40, 1.06f, 0.82f, 0.04f, 0.46f, 2},
    [KALVILL] = {"Weißer Winterkalvill", {"Frankreich", "France"}, {"vor 1600", "before 1600"}, {"süß, edel", "sweet, noble"},
        0xD3E5EF, 0x1C3246, 0xFBFEFF, 0xC79A1E, 0x79AF6A, 0xF0E08A, 0xE8C64C, 1.00f, 0.90f, 0.18f, 0.30f, 0, "Winterkalvill"},
    [STERNRENETTE] = {"Rote Sternrenette", {"Maastricht", "Maastricht"}, {"um 1830", "c. 1830"}, {"mild, duftig", "mild, fragrant"},
        0xF6A498, 0x470912, 0xFFEEE8, 0xB71229, 0xF6CB5E, 0xD9B455, 0xAE1428, 0.98f, 0.90f, 0.06f, 0.92f, 3, "Sternrenette"},
    [HIMBEER] = {"Himbeerapfel", {"Oberschwaben", "Swabia"}, {"1854", "1854"}, {"wie Zimt", "cinnamon"},
        0xE7B2E2, 0x390E48, 0xFDF1FC, 0xC0177C, 0x5CB8A5, 0xE6C06A, 0xA3165A, 0.94f, 0.92f, 0.12f, 0.88f, 0},
    [CHAMPAGNER] = {"Champagner Renette", {"Champagne", "Champagne"}, {"um 1770", "c. 1770"}, {"weinsäuerlich", "winy"},
        0xE9D8BE, 0x3A2C39, 0xFFFBF2, 0xB07A2C, 0x5C8D62, 0xEEE3A2, 0xE3A98A, 1.06f, 0.78f, 0.04f, 0.28f, 0, "Champagner"},
    [MCINTOSH] = {"McIntosh", {"Kanada", "Canada"}, {"1811", "1811"}, {"süß, saftig", "sweet, juicy"},
        0xDFD3B3, 0x2B2622, 0xF8F8EE, 0xB4202F, 0x5F9F4B, 0xA3C25C, 0xB3172E, 1.04f, 0.88f, 0.05f, 0.80f, 0},
};

/* ---- OKLab: Mischen und Abdunkeln, wie das Auge es sieht ---- */
static void oklab(unsigned c, double l[3])
{
    double f[3];
    for (int i = 0; i < 3; i++) {
        double v = (c >> (16 - 8 * i) & 255) / 255.0;
        f[i] = v <= 0.04045 ? v / 12.92 : pow((v + 0.055) / 1.055, 2.4);
    }
    double a = cbrt(0.4122214708 * f[0] + 0.5363325363 * f[1] + 0.0514459929 * f[2]),
           b = cbrt(0.2119034982 * f[0] + 0.6806995451 * f[1] + 0.1073969566 * f[2]),
           d = cbrt(0.0883024619 * f[0] + 0.2817188376 * f[1] + 0.6299787005 * f[2]);
    l[0] = 0.2104542553 * a + 0.7936177850 * b - 0.0040720468 * d;
    l[1] = 1.9779984951 * a - 2.4285922050 * b + 0.4505937099 * d;
    l[2] = 0.0259040371 * a + 0.7827717662 * b - 0.8086757660 * d;
}
static unsigned rgb(const double l[3])
{
    double a = pow(l[0] + 0.3963377774 * l[1] + 0.2158037573 * l[2], 3), b = pow(l[0] - 0.1055613458 * l[1] - 0.0638541728 * l[2], 3),
           d = pow(l[0] - 0.0894841775 * l[1] - 1.2914855480 * l[2], 3);
    double f[3] = {4.0767416621 * a - 3.3077115913 * b + 0.2309699292 * d, -1.2684380046 * a + 2.6097574011 * b - 0.3413193965 * d,
                   -0.0041960863 * a - 0.7034186147 * b + 1.7076147010 * d};
    unsigned aus = 0;
    for (int i = 0; i < 3; i++) {
        double v = f[i] <= 0 ? 0 : f[i] >= 1 ? 1 : f[i] <= 0.0031308 ? 12.92 * f[i] : 1.055 * pow(f[i], 1 / 2.4) - 0.055;
        aus = aus << 8 | (unsigned)lround(v * 255);
    }
    return aus;
}
static unsigned misch(unsigned a, unsigned b, double k)
{
    double x[3], y[3];
    oklab(a, x), oklab(b, y);
    for (int i = 0; i < 3; i++) x[i] += (y[i] - x[i]) * k;
    return rgb(x);
}

static unsigned farbe[1 + SORTEN_ALLE * TOENE];
static void farben_setzen(double licht)                         /* licht: 1 am Tag, nachts gedaempft */
{
    for (int i = 0; i < SORTEN_ALLE; i++) {
        const Sorte *s = SORTEN + i;
        unsigned *f = farbe + i * TOENE;
        f[PAPIER] = s->papier, f[TINTE] = s->tinte, f[LICHT] = s->licht, f[AKZENT] = s->akzent, f[ZWEIT] = s->zweit;
        f[SCHATTEN] = misch(s->papier, s->tinte, 0.24);
        f[TIEF] = misch(s->akzent, s->tinte, 0.45);
        f[GRUND] = s->grund, f[GRUND_D] = misch(s->grund, misch(s->backe, s->tinte, 0.5), 0.45);
        f[BACKE] = s->backe, f[BACKE_D] = misch(s->backe, s->tinte, 0.55);
        f[BLATT] = misch(0x6FA83E, s->tinte, 0.18);
        for (int t = 1; t <= TOENE; t++) {
            double l[3];
            oklab(f[t], l);
            for (int k = 0; k < 3; k++) l[k] *= licht;
            f[t] = rgb(l);
        }
    }
}
