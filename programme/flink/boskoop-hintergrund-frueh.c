/* boskoop-hintergrund-frueh: zeigt das Schreibtischbild schon beim Anmelden, bevor xfdesktop fertig ist.
 *
 * Nach dem Passwort startet zuerst der Fenstermanager mit seinem Compositor. Der malt alles, was noch kein Fenster
 * ist, mit dem Hintergrund aus _XROOTPMAP_ID, und den gibt es erst, wenn xfdesktop sein Bild geladen hat
 * (gemessen: 4,5 s spaeter). Bis dahin war der Bildschirm schwarz: das Flackern nach dem Anmelden.
 * Dieses Programm legt das Bild (oder die Farbe) des Hauptbildschirms aus xfce4-desktop.xml sofort als Hintergrund des Bildschirms an (gefuellt und
 * mittig beschnitten wie "Vergroessert") und raeumt sich weg, sobald xfdesktop seinen eigenen Hintergrund setzt.
 * Gestartet aus /etc/X11/Xsession.d (im Hintergrund, vor der Xfce-Sitzung).
 *
 *   boskoop-hintergrund-frueh [BILD]
 */
#include <X11/Xlib.h>
#include <X11/Xatom.h>
#include <X11/Xutil.h>
#include <X11/extensions/Xrandr.h>
#include <gdk-pixbuf/gdk-pixbuf.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>
#include <sys/select.h>

/* Ein Eintrag .../monitorNAME/workspaceN aus xfce4-desktop.xml */
typedef struct
{
    char monitor[128];
    int arbeitsflaeche;
    char *bild;            /* last-image */
    int stil;              /* image-style: 0 = kein Bild (nur Farbe), -1 = nicht gesetzt */
    int wechsel;           /* backdrop-cycle-enable */
    double farbe[4];       /* rgba1 */
    int farben;
} Eintrag;

static Eintrag eintraege[64];
static int anzahl;

/* XML-Zeichen (&amp; ...) im Wert zurueckwandeln */
static void entschluesseln(char *s)
{
    static const struct { const char *e; char c; } tab[] = {
        {"&amp;", '&'}, {"&lt;", '<'}, {"&gt;", '>'}, {"&quot;", '"'}, {"&apos;", '\''}};
    char *r = s, *w = s;
    while (*r)
    {
        size_t i;
        int gefunden = 0;
        if (*r == '&')
            for (i = 0; i < sizeof tab / sizeof tab[0]; i++)
                if (!strncmp(r, tab[i].e, strlen(tab[i].e)))
                {
                    *w++ = tab[i].c;
                    r += strlen(tab[i].e);
                    gefunden = 1;
                    break;
                }
        if (!gefunden)
            *w++ = *r++;
    }
    *w = '\0';
}

/* Wert eines Attributs (name="..." / value="...") aus einer Zeile, entschluesselt; NULL wenn keins */
static char *attribut(const char *zeile, const char *name)
{
    char muster[32], *a, *e, *w;
    snprintf(muster, sizeof muster, " %s=\"", name);
    if (!(a = strstr(zeile, muster)))
        return NULL;
    a += strlen(muster);
    if (!(e = strchr(a, '"')))
        return NULL;
    w = strndup(a, (size_t) (e - a));
    entschluesseln(w);
    return w;
}

/* xfce4-desktop.xml zeilenweise lesen (xfconf schreibt eine Eigenschaft pro Zeile) und je monitorX/workspaceN
 * Bild, Stil, Farbe und Bildwechsel merken */
static void einstellungen_lesen(void)
{
    char pfad[4096], zeile[8192];
    const char *home = getenv("HOME");
    char stapel[8][128];
    int tiefe = 0;
    FILE *f;
    Eintrag *jetzt = NULL;
    int in_farbe = 0;

    if (!home)
        return;
    snprintf(pfad, sizeof pfad, "%s/.config/xfce4/xfconf/xfce-perchannel-xml/xfce4-desktop.xml", home);
    if (!(f = fopen(pfad, "r")))
        return;
    while (fgets(zeile, sizeof zeile, f))
    {
        char *name;
        if (strstr(zeile, "</property>"))
        {
            if (tiefe > 0)
                tiefe--;
            if (in_farbe)
                in_farbe = 0;
            else if (tiefe < 4)
                jetzt = NULL;
            continue;
        }
        if (in_farbe && jetzt && strstr(zeile, "<value"))
        {
            char *v = attribut(zeile, "value");
            if (v && jetzt->farben < 4)
                jetzt->farbe[jetzt->farben++] = atof(v);
            free(v);
            continue;
        }
        if (!strstr(zeile, "<property") || !(name = attribut(zeile, "name")))
            continue;
        if (!strstr(zeile, "/>"))
        {
            /* oeffnende Eigenschaft: Pfad merken */
            if (tiefe < 8)
                snprintf(stapel[tiefe], sizeof stapel[0], "%s", name);
            tiefe++;
            if (tiefe == 4 && !strcmp(stapel[0], "backdrop") && !strncmp(stapel[2], "monitor", 7)
                && !strncmp(stapel[3], "workspace", 9) && anzahl < 64)
            {
                jetzt = &eintraege[anzahl++];
                memset(jetzt, 0, sizeof *jetzt);
                snprintf(jetzt->monitor, sizeof jetzt->monitor, "%s", stapel[2] + 7);
                jetzt->arbeitsflaeche = atoi(stapel[3] + 9);
                jetzt->stil = -1;
            }
            else if (tiefe == 5 && jetzt && !strcmp(name, "rgba1"))
                in_farbe = 1;
            free(name);
            continue;
        }
        if (jetzt && tiefe == 4)
        {
            char *v = attribut(zeile, "value");
            if (v)
            {
                if (!strcmp(name, "last-image"))
                {
                    free(jetzt->bild);
                    jetzt->bild = v;
                    v = NULL;
                }
                else if (!strcmp(name, "image-style"))
                    jetzt->stil = atoi(v);
                else if (!strcmp(name, "backdrop-cycle-enable"))
                    jetzt->wechsel = !strcmp(v, "true");
            }
            free(v);
        }
        free(name);
    }
    fclose(f);
}

/* Den Eintrag, den xfdesktop gleich zeigen wird: Hauptbildschirm (sonst der erste angeschlossene), Schreibtisch 1.
 * Frueher nahm dieses Programm einfach das erste Bild in der Datei. Stand dort noch ein Eintrag fuer einen anderen
 * Bildschirmnamen (z.B. eDP-1 aus der Vorlage, der Mac heisst aber LVDS-1), kam kurz ein altes Bild. */
static Eintrag *eintrag_waehlen(Display *d, Window wurzel)
{
    char namen[8][128];
    int n = 0, i, k;
    XRRScreenResources *res = XRRGetScreenResourcesCurrent(d, wurzel);
    RROutput haupt = XRRGetOutputPrimary(d, wurzel);

    if (res)
    {
        for (i = 0; i < res->noutput && n < 8; i++)
        {
            XRROutputInfo *o = XRRGetOutputInfo(d, res, res->outputs[i]);
            if (!o)
                continue;
            if (o->connection == RR_Connected && o->crtc)
            {
                /* Hauptbildschirm nach vorne */
                if (res->outputs[i] == haupt && n > 0)
                {
                    memmove(namen[1], namen[0], sizeof namen[0] * (size_t) n);
                    snprintf(namen[0], sizeof namen[0], "%s", o->name);
                }
                else
                    snprintf(namen[n], sizeof namen[0], "%s", o->name);
                n++;
            }
            XRRFreeOutputInfo(o);
        }
        XRRFreeScreenResources(res);
    }
    for (k = 0; k < n; k++)
    {
        Eintrag *beste = NULL;
        for (i = 0; i < anzahl; i++)
            if (!strcmp(eintraege[i].monitor, namen[k])
                && (!beste || eintraege[i].arbeitsflaeche < beste->arbeitsflaeche))
                beste = &eintraege[i];
        if (beste)
            return beste;
    }
    /* kein Eintrag fuer diesen Bildschirm: nur zeigen, wenn alle Eintraege dasselbe Bild haben, sonst lieber nichts
     * als ein falsches Bild */
    for (i = 0; i < anzahl; i++)
        if (eintraege[i].bild && *eintraege[i].bild)
            break;
    if (i == anzahl)
        return NULL;
    for (k = i + 1; k < anzahl; k++)
        if (eintraege[k].bild && *eintraege[k].bild && strcmp(eintraege[k].bild, eintraege[i].bild))
            return NULL;
    return &eintraege[i];
}

int main(int argc, char **argv)
{
    Display *d;
    Window wurzel;
    int b, h, tiefe, x, y;
    char *datei;
    GdkPixbuf *quelle, *bild;
    double s;
    Pixmap pm;
    XImage *xi;
    GC gc;
    Atom xroot, esetroot;
    unsigned char *pix;
    int zs, kanaele;
    time_t ende;

    Eintrag *e = NULL;
    double farbe[3] = {0, 0, 0};

    if (!(d = XOpenDisplay(NULL)))
        return 0;
    wurzel = DefaultRootWindow(d);
    b = DisplayWidth(d, DefaultScreen(d));
    h = DisplayHeight(d, DefaultScreen(d));
    tiefe = DefaultDepth(d, DefaultScreen(d));
    if (tiefe != 24 && tiefe != 32)
        return 0;

    if (argc > 1)
        datei = strdup(argv[1]);
    else
    {
        einstellungen_lesen();
        if (!(e = eintrag_waehlen(d, wurzel)))
            return 0;
        /* "Bild zufaellig wechseln" waehlt xfdesktop beim Start ein neues Bild: das gemerkte waere das alte */
        if (e->wechsel)
            return 0;
        datei = e->stil == 0 ? NULL : e->bild;
        if (e->stil == 0)
        {
            /* nur eine Farbe: die zeigen (ohne gemerkte Farbe lieber nichts) */
            if (e->farben < 3)
                return 0;
            for (x = 0; x < 3; x++)
                farbe[x] = e->farbe[x] < 0 ? 0 : e->farbe[x] > 1 ? 1 : e->farbe[x];
        }
        else if (!datei || !*datei)
            return 0;
    }

    if (datei)
    {
        quelle = gdk_pixbuf_new_from_file(datei, NULL);
        if (!quelle)
            return 0;
    }
    else
    {
        quelle = gdk_pixbuf_new(GDK_COLORSPACE_RGB, FALSE, 8, 1, 1);
        gdk_pixbuf_fill(quelle, ((guint32) (farbe[0] * 255 + .5) << 24) | ((guint32) (farbe[1] * 255 + .5) << 16)
                                    | ((guint32) (farbe[2] * 255 + .5) << 8) | 0xff);
    }
    /* fuellen und mittig beschneiden (wie xfdesktop "Vergroessert") */
    s = (double) b / gdk_pixbuf_get_width(quelle);
    if ((double) h / gdk_pixbuf_get_height(quelle) > s)
        s = (double) h / gdk_pixbuf_get_height(quelle);
    bild = gdk_pixbuf_new(GDK_COLORSPACE_RGB, FALSE, 8, b, h);
    gdk_pixbuf_scale(quelle, bild, 0, 0, b, h,
                     -(gdk_pixbuf_get_width(quelle) * s - b) / 2, -(gdk_pixbuf_get_height(quelle) * s - h) / 2,
                     s, s, GDK_INTERP_BILINEAR);
    g_object_unref(quelle);

    xi = XCreateImage(d, DefaultVisual(d, DefaultScreen(d)), tiefe, ZPixmap, 0, malloc((size_t) b * h * 4), b, h, 32, 0);
    pix = gdk_pixbuf_get_pixels(bild);
    zs = gdk_pixbuf_get_rowstride(bild);
    kanaele = gdk_pixbuf_get_n_channels(bild);
    for (y = 0; y < h; y++)
    {
        unsigned char *p = pix + y * zs;
        if (xi->bits_per_pixel == 32 && xi->byte_order == LSBFirst && xi->red_mask == 0xff0000)
        {
            unsigned char *z = (unsigned char *) xi->data + y * xi->bytes_per_line;   /* schnell: B G R X */
            for (x = 0; x < b; x++, p += kanaele, z += 4)
            {
                z[0] = p[2];
                z[1] = p[1];
                z[2] = p[0];
                z[3] = 0xff;
            }
        }
        else
            for (x = 0; x < b; x++, p += kanaele)
                XPutPixel(xi, x, y, ((unsigned long) p[0] << 16) | (p[1] << 8) | p[2]);
    }
    g_object_unref(bild);

    pm = XCreatePixmap(d, wurzel, b, h, tiefe);
    gc = XCreateGC(d, pm, 0, NULL);
    XPutImage(d, pm, gc, xi, 0, 0, 0, 0, b, h);
    XDestroyImage(xi);
    XFreeGC(d, gc);

    /* nur setzen, wenn noch niemand (xfdesktop) einen Hintergrund gesetzt hat */
    xroot = XInternAtom(d, "_XROOTPMAP_ID", False);
    esetroot = XInternAtom(d, "ESETROOT_PMAP_ID", False);
    XGrabServer(d);
    {
        Atom typ;
        int fmt;
        unsigned long n, rest;
        unsigned char *daten = NULL;
        int schon = XGetWindowProperty(d, wurzel, xroot, 0, 1, False, XA_PIXMAP, &typ, &fmt, &n, &rest, &daten) == Success
                    && n == 1;
        if (daten)
            XFree(daten);
        if (schon)
        {
            XUngrabServer(d);
            XCloseDisplay(d);
            return 0;
        }
    }
    XChangeProperty(d, wurzel, xroot, XA_PIXMAP, 32, PropModeReplace, (unsigned char *) &pm, 1);
    XChangeProperty(d, wurzel, esetroot, XA_PIXMAP, 32, PropModeReplace, (unsigned char *) &pm, 1);
    XSetWindowBackgroundPixmap(d, wurzel, pm);
    XClearWindow(d, wurzel);
    XUngrabServer(d);
    XSelectInput(d, wurzel, PropertyChangeMask);
    XFlush(d);

    /* warten, bis xfdesktop seinen Hintergrund setzt (hoechstens 60 s), dann aufraeumen: das Bild gehoert diesem
     * Programm und verschwindet mit ihm aus dem Speicher des X-Servers */
    ende = time(NULL) + 60;
    while (time(NULL) < ende)
    {
        while (XPending(d))
        {
            XEvent ev;
            XNextEvent(d, &ev);
            if (ev.type == PropertyNotify && ev.xproperty.atom == xroot)
            {
                Atom typ;
                int fmt;
                unsigned long n, rest;
                unsigned char *daten = NULL;
                Pixmap jetzt = None;
                if (XGetWindowProperty(d, wurzel, xroot, 0, 1, False, XA_PIXMAP, &typ, &fmt, &n, &rest, &daten) == Success
                    && n == 1)
                    jetzt = *(Pixmap *) daten;
                if (daten)
                    XFree(daten);
                if (jetzt != pm)
                    goto fertig;
            }
        }
        {
            fd_set fds;
            struct timeval tv = {1, 0};
            FD_ZERO(&fds);
            FD_SET(ConnectionNumber(d), &fds);
            select(ConnectionNumber(d) + 1, &fds, NULL, NULL, &tv);
        }
    }
    /* niemand hat uebernommen: Eigenschaften wegnehmen, damit nichts auf ein geloeschtes Bild zeigt */
    XGrabServer(d);
    {
        Atom typ;
        int fmt;
        unsigned long n, rest;
        unsigned char *daten = NULL;
        if (XGetWindowProperty(d, wurzel, xroot, 0, 1, False, XA_PIXMAP, &typ, &fmt, &n, &rest, &daten) == Success
            && n == 1 && *(Pixmap *) daten == pm)
            XDeleteProperty(d, wurzel, xroot);
        if (daten)
            XFree(daten);
    }
    XUngrabServer(d);
fertig:
    /* ESETROOT nur entfernen, wenn es noch auf unser Bild zeigt */
    {
        Atom typ;
        int fmt;
        unsigned long n, rest;
        unsigned char *daten = NULL;
        if (XGetWindowProperty(d, wurzel, esetroot, 0, 1, False, XA_PIXMAP, &typ, &fmt, &n, &rest, &daten) == Success
            && n == 1 && *(Pixmap *) daten == pm)
            XDeleteProperty(d, wurzel, esetroot);
        if (daten)
            XFree(daten);
    }
    XSetWindowBackground(d, wurzel, BlackPixel(d, DefaultScreen(d)));
    XFreePixmap(d, pm);
    XCloseDisplay(d);
    return 0;
}
