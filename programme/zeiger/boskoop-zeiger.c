/* boskoop-zeiger: ruhiger Mauszeiger, auch wenn ein Bildschirm umgerechnet wird.
 *
 * Bekommt ein Bildschirm in RandR eine Skalierung (zum Beispiel 1,5 für einen
 * 4K-Bildschirm neben dem Retina-Display), verzichtet der X-Server auf ALLEN
 * Bildschirmen auf den Zeiger der Grafikkarte und malt ihn selbst ins Bild.
 * Bei jedem Neuzeichnen verschwindet er dann kurz: er flackert.
 *
 * Dieses kleine Modul für den X-Server lässt den Zeiger der Grafikkarte an und
 * rechnet Bild und Position für die skalierten Bildschirme selbst um. Alles
 * andere (Drehen, Verzerren, zu große Zeiger, zweifarbige Zeiger) entscheidet
 * weiter der X-Server wie bisher.
 *
 * GPL-3.0-or-later, Teil von boskoop.
 */
#include <xorg-server.h>

#include <math.h>
#include <string.h>

#include <xf86.h>
#include <xf86Module.h>
#include <xf86Crtc.h>
#include <xf86Cursor.h>
#include <cursorstr.h>
#include <extension.h>
#include <extnsionst.h>

typedef struct {
    xf86CursorInfoPtr info;             /* NULL: hier nichts zu tun */
    Bool (*use_argb) (ScreenPtr, CursorPtr);
    Bool (*load_argb) (ScrnInfoPtr, CursorPtr);
    void (*position) (ScrnInfoPtr, int, int);
    int hot_x, hot_y;                   /* Spitze des geladenen Zeigers */
} Zeiger;

static Zeiger zeiger[MAXSCREENS];

/* Nur vergrößert oder verkleinert, weder gedreht noch verzerrt? */
static Bool
nur_skaliert(xf86CrtcPtr crtc)
{
    const struct pict_f_transform *t = &crtc->f_framebuffer_to_crtc;

    return crtc->rotation == RR_Rotate_0 &&
        !(crtc->driverIsPerformingTransform & XF86DriverTransformCursorPosition) &&
        t->m[0][0] > 0 && t->m[1][1] > 0 &&
        t->m[0][1] == 0 && t->m[1][0] == 0 &&
        t->m[2][0] == 0 && t->m[2][1] == 0 && t->m[2][2] == 1;
}

/* Die umgerechneten Bildschirme für die Dauer eines Aufrufs vor dem X-Server
 * verstecken, damit er nur die übrigen bedient. Rückgabe: Bitmaske. */
static unsigned
verstecken(xf86CrtcConfigPtr config)
{
    unsigned maske = 0;
    int c;

    for (c = 0; c < config->num_crtc && c < 32; c++)
        if (config->crtc[c]->enabled && config->crtc[c]->transformPresent) {
            config->crtc[c]->enabled = FALSE;
            maske |= 1u << c;
        }
    return maske;
}

static void
zurueckholen(xf86CrtcConfigPtr config, unsigned maske)
{
    int c;

    for (c = 0; c < config->num_crtc && c < 32; c++)
        if (maske & (1u << c))
            config->crtc[c]->enabled = TRUE;
}

static Bool
zeiger_erlaubt(ScreenPtr screen, CursorPtr cursor)
{
    ScrnInfoPtr scrn = xf86ScreenToScrn(screen);
    Zeiger *z = &zeiger[scrn->scrnIndex];
    xf86CrtcConfigPtr config = XF86_CRTC_CONFIG_PTR(scrn);
    unsigned maske;
    Bool ok;
    int c;

    for (c = 0; c < config->num_crtc; c++) {
        xf86CrtcPtr crtc = config->crtc[c];

        if (!crtc->enabled || !crtc->transformPresent)
            continue;
        if (c >= 32 || !nur_skaliert(crtc) ||
            ceil(cursor->bits->width * crtc->f_framebuffer_to_crtc.m[0][0]) >
            z->info->MaxWidth ||
            ceil(cursor->bits->height * crtc->f_framebuffer_to_crtc.m[1][1]) >
            z->info->MaxHeight)
            return z->use_argb(screen, cursor);
    }

    maske = verstecken(config);
    ok = z->use_argb(screen, cursor);
    zurueckholen(config, maske);
    return ok;
}

/* Zeigerbild flächengewichtet umrechnen (die Farben sind schon mit der
 * Deckkraft multipliziert, dürfen also einfach gemittelt werden). */
static void
bild_umrechnen(const CARD32 *quelle, int qb, int qh, double sx, double sy,
               CARD32 *ziel, int zb, int zh)
{
    int breite = ceil(qb * sx), hoehe = ceil(qh * sy);
    int x, y, i, j, k;

    memset(ziel, 0, (size_t) zb * zh * sizeof(*ziel));
    if (breite > zb)
        breite = zb;
    if (hoehe > zh)
        hoehe = zh;

    for (y = 0; y < hoehe; y++) {
        double y1 = y / sy, y2 = (y + 1) / sy;

        for (x = 0; x < breite; x++) {
            double x1 = x / sx, x2 = (x + 1) / sx;
            double summe[4] = { 0, 0, 0, 0 };
            CARD32 punkt = 0;

            for (j = y1; j < y2 && j < qh; j++) {
                double hoch = fmin(y2, j + 1) - fmax(y1, j);

                for (i = x1; i < x2 && i < qb; i++) {
                    double anteil = hoch * (fmin(x2, i + 1) - fmax(x1, i));
                    CARD32 p = quelle[j * qb + i];

                    for (k = 0; k < 4; k++)
                        summe[k] += anteil * ((p >> (8 * k)) & 0xff);
                }
            }
            for (k = 0; k < 4; k++) {
                double wert = summe[k] * sx * sy + 0.5;

                punkt |= (CARD32) (wert > 255 ? 255 : wert) << (8 * k);
            }
            ziel[y * zb + x] = punkt;
        }
    }
}

static Bool
zeiger_laden(ScrnInfoPtr scrn, CursorPtr cursor)
{
    Zeiger *z = &zeiger[scrn->scrnIndex];
    xf86CrtcConfigPtr config = XF86_CRTC_CONFIG_PTR(scrn);
    CARD32 *bild = (CARD32 *) config->cursor_image;
    unsigned maske;
    Bool ok;
    int c;

    z->hot_x = cursor->bits->xhot;
    z->hot_y = cursor->bits->yhot;

    maske = verstecken(config);
    ok = z->load_argb(scrn, cursor);
    zurueckholen(config, maske);

    for (c = 0; ok && c < config->num_crtc && c < 32; c++) {
        xf86CrtcPtr crtc = config->crtc[c];

        if (!(maske & (1u << c)))
            continue;
        bild_umrechnen((const CARD32 *) cursor->bits->argb,
                       cursor->bits->width, cursor->bits->height,
                       crtc->f_framebuffer_to_crtc.m[0][0],
                       crtc->f_framebuffer_to_crtc.m[1][1],
                       bild, z->info->MaxWidth, z->info->MaxHeight);
        if (crtc->funcs->load_cursor_argb_check)
            ok = crtc->funcs->load_cursor_argb_check(crtc, bild);
        else if (crtc->funcs->load_cursor_argb)
            crtc->funcs->load_cursor_argb(crtc, bild);
        else
            ok = FALSE;
    }
    return ok;
}

static void
zeiger_position(ScrnInfoPtr scrn, int x, int y)
{
    Zeiger *z = &zeiger[scrn->scrnIndex];
    xf86CrtcConfigPtr config = XF86_CRTC_CONFIG_PTR(scrn);
    unsigned maske = verstecken(config);
    int c;

    z->position(scrn, x, y);
    zurueckholen(config, maske);

    for (c = 0; c < config->num_crtc && c < 32; c++) {
        xf86CrtcPtr crtc = config->crtc[c];
        const struct pict_f_transform *t = &crtc->f_framebuffer_to_crtc;
        int zx, zy;

        if (!(maske & (1u << c)))
            continue;

        /* Die Spitze muss sitzen, der Rest richtet sich nach ihr. */
        zx = floor(t->m[0][0] * (x + scrn->frameX0 + z->hot_x + 0.5) + t->m[0][2])
            - floor(t->m[0][0] * (z->hot_x + 0.5));
        zy = floor(t->m[1][1] * (y + scrn->frameY0 + z->hot_y + 0.5) + t->m[1][2])
            - floor(t->m[1][1] * (z->hot_y + 0.5));

        if (zx >= crtc->mode.HDisplay || zy >= crtc->mode.VDisplay ||
            zx <= -z->info->MaxWidth || zy <= -z->info->MaxHeight) {
            crtc->cursor_in_range = FALSE;
            xf86_crtc_hide_cursor(crtc);
        }
        else {
            crtc->cursor_in_range = TRUE;
            crtc->funcs->set_cursor_position(crtc, zx, zy);
            xf86_crtc_show_cursor(crtc);
        }
    }
}

/* Läuft, wenn alle Bildschirme eingerichtet sind, bei jedem Neustart der
 * Sitzung wieder. */
static void
zeiger_einhaengen(void)
{
    int s;

    for (s = 0; s < screenInfo.numScreens; s++) {
        ScrnInfoPtr scrn = xf86ScreenToScrn(screenInfo.screens[s]);
        xf86CrtcConfigPtr config;
        xf86CursorInfoPtr info;
        Zeiger *z = &zeiger[scrn->scrnIndex];

        if (xf86CrtcConfigPrivateIndex < 0)
            continue;
        config = XF86_CRTC_CONFIG_PTR(scrn);
        info = config ? config->cursor_info : NULL;
        if (!info || !info->UseHWCursorARGB || !info->LoadCursorARGBCheck ||
            !info->SetCursorPosition || !config->cursor_image ||
            info->UseHWCursorARGB == zeiger_erlaubt)
            continue;

        z->info = info;
        z->use_argb = info->UseHWCursorARGB;
        z->load_argb = info->LoadCursorARGBCheck;
        z->position = info->SetCursorPosition;
        info->UseHWCursorARGB = zeiger_erlaubt;
        info->LoadCursorARGBCheck = zeiger_laden;
        info->SetCursorPosition = zeiger_position;
        xf86DrvMsg(scrn->scrnIndex, X_INFO,
                   "boskoop-zeiger: Zeiger der Grafikkarte auch bei Skalierung\n");
    }
}

static const ExtensionModule erweiterung = {
    zeiger_einhaengen, "BOSKOOP-ZEIGER", NULL
};

static pointer
zeiger_start(pointer modul, pointer optionen, int *fehler, int *fehler2)
{
    static Bool geladen = FALSE;

    if (geladen) {
        if (fehler)
            *fehler = LDR_ONCEONLY;
        return NULL;
    }
    geladen = TRUE;
    LoadExtensionList(&erweiterung, 1, FALSE);
    return modul;
}

static XF86ModuleVersionInfo version = {
    "boskoop-zeiger",
    "boskoop",
    MODINFOSTRING1,
    MODINFOSTRING2,
    XORG_VERSION_CURRENT,
    1, 0, 0,
    ABI_CLASS_EXTENSION,
    ABI_EXTENSION_VERSION,
    MOD_CLASS_EXTENSION,
    { 0, 0, 0, 0 }
};

/* Der X-Server sucht "<Modulname>ModuleData"; der Name darf deshalb keinen
 * Bindestrich haben. */
_X_EXPORT XF86ModuleData boskoopzeigerModuleData = { &version, zeiger_start, NULL };
