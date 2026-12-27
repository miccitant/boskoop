/* boskoop-hintergrund-frueh: zeigt das Schreibtischbild schon beim Anmelden, bevor xfdesktop fertig ist.
 *
 * Nach dem Passwort startet zuerst der Fenstermanager mit seinem Compositor. Der malt alles, was noch kein Fenster
 * ist, mit dem Hintergrund aus _XROOTPMAP_ID, und den gibt es erst, wenn xfdesktop sein Bild geladen hat
 * (gemessen: 4,5 s spaeter). Bis dahin war der Bildschirm schwarz: das Flackern nach dem Anmelden.
 * Dieses Programm legt das Bild (oder die Farbe) jedes Bildschirms aus xfce4-desktop.xml sofort als Hintergrund an (gefuellt
 * und mittig beschnitten wie "Vergroessert"). Stellt Xfce die Bildschirme danach noch um, malt es neu, sonst stuende das
 * Bild gekachelt da. Es raeumt sich weg, sobald xfdesktop seinen eigenen Hintergrund setzt.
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

/* Ein laufender Bildschirm: Name des Ausgangs und Platz auf dem gemeinsamen Schreibtisch */
typedef struct
{
    char name[128];
    int x, y, b, h;
} Schirm;

/* Laufende Bildschirme, Hauptbildschirm zuerst */
static int schirme_lesen(Display *d, Window wurzel, Schirm *s, int max)
{
    int n = 0, i;
    XRRScreenResources *res = XRRGetScreenResourcesCurrent(d, wurzel);
    RROutput haupt = XRRGetOutputPrimary(d, wurzel);

    if (!res)
        return 0;
    for (i = 0; i < res->noutput && n < max; i++)
    {
        XRROutputInfo *o = XRRGetOutputInfo(d, res, res->outputs[i]);
        XRRCrtcInfo *c = o && o->connection == RR_Connected && o->crtc ? XRRGetCrtcInfo(d, res, o->crtc) : NULL;
        if (c && c->width && c->height)
        {
            Schirm neu;
            snprintf(neu.name, sizeof neu.name, "%s", o->name);
            neu.x = c->x;
            neu.y = c->y;
            neu.b = (int) c->width;
            neu.h = (int) c->height;
            if (res->outputs[i] == haupt && n > 0)
            {
                memmove(&s[1], &s[0], sizeof *s * (size_t) n);
                s[0] = neu;
            }
            else
                s[n] = neu;
            n++;
        }
        if (c)
            XRRFreeCrtcInfo(c);
        if (o)
            XRRFreeOutputInfo(o);
    }
    XRRFreeScreenResources(res);
    return n;
}

static Eintrag *eintrag_fuer(const char *monitor)
{
    Eintrag *beste = NULL;
    int i;
    for (i = 0; i < anzahl; i++)
        if (!strcmp(eintraege[i].monitor, monitor) && (!beste || eintraege[i].arbeitsflaeche < beste->arbeitsflaeche))
            beste = &eintraege[i];
    return beste;
}

/* Der Eintrag, den xfdesktop gleich zeigen wird: Hauptbildschirm (sonst der erste angeschlossene), Schreibtisch 1.
 * Frueher nahm dieses Programm einfach das erste Bild in der Datei. Stand dort noch ein Eintrag fuer einen anderen
 * Bildschirmnamen (z.B. eDP-1 aus der Vorlage, der Mac heisst aber LVDS-1), kam kurz ein altes Bild. */
static Eintrag *eintrag_waehlen(const Schirm *s, int n)
{
    int i, k;
    for (k = 0; k < n; k++)
    {
        Eintrag *e = eintrag_fuer(s[k].name);
        if (e)
            return e;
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

/* Bild oder Farbe eines Eintrags laden; NULL: lieber nichts zeigen */
static GdkPixbuf *laden(const Eintrag *e)
{
    GdkPixbuf *p;
    guint32 farbe = 0;
    int i;

    /* "Bild zufaellig wechseln" waehlt xfdesktop beim Start ein neues Bild: das gemerkte waere das alte */
    if (!e || e->wechsel)
        return NULL;
    if (e->stil != 0)
        return e->bild && *e->bild ? gdk_pixbuf_new_from_file(e->bild, NULL) : NULL;
    /* nur eine Farbe: die zeigen (ohne gemerkte Farbe lieber nichts) */
    if (e->farben < 3)
        return NULL;
    for (i = 0; i < 3; i++)
    {
        double f = e->farbe[i] < 0 ? 0 : e->farbe[i] > 1 ? 1 : e->farbe[i];
        farbe = farbe << 8 | (guint32) (f * 255 + .5);
    }
    p = gdk_pixbuf_new(GDK_COLORSPACE_RGB, FALSE, 8, 1, 1);
    gdk_pixbuf_fill(p, farbe << 8 | 0xff);
    return p;
}

/* quelle auf einen Bildschirm malen: fuellen und mittig beschneiden (wie xfdesktop "Vergroessert") */
static void malen(Display *d, Pixmap pm, GC gc, int tiefe, GdkPixbuf *quelle, const Schirm *s)
{
    int b = s->b, h = s->h, x, y, zs, kanaele;
    double f = (double) b / gdk_pixbuf_get_width(quelle);
    GdkPixbuf *bild;
    XImage *xi;
    unsigned char *pix;
    char *speicher;

    if ((double) h / gdk_pixbuf_get_height(quelle) > f)
        f = (double) h / gdk_pixbuf_get_height(quelle);
    if (!(bild = gdk_pixbuf_new(GDK_COLORSPACE_RGB, FALSE, 8, b, h)))
        return;
    gdk_pixbuf_scale(quelle, bild, 0, 0, b, h,
                     -(gdk_pixbuf_get_width(quelle) * f - b) / 2, -(gdk_pixbuf_get_height(quelle) * f - h) / 2,
                     f, f, GDK_INTERP_BILINEAR);
    speicher = malloc((size_t) b * h * 4);
    xi = speicher ? XCreateImage(d, DefaultVisual(d, DefaultScreen(d)), tiefe, ZPixmap, 0, speicher, b, h, 32, 0) : NULL;
    if (!xi)
    {
        free(speicher);
        g_object_unref(bild);
        return;
    }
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
    XPutImage(d, pm, gc, xi, 0, 0, s->x, s->y, b, h);
    XDestroyImage(xi);
    g_object_unref(bild);
}

/* Bild fuer alle Bildschirme in der jetzigen Anordnung; None: nichts zu zeigen */
static Pixmap hintergrund(Display *d, Window wurzel, GdkPixbuf *vorgabe)
{
    Schirm s[8];
    int nr = DefaultScreen(d), tiefe = DefaultDepth(d, nr), n, i, k;
    int b = 1, h = 1;
    GdkPixbuf *haupt;
    Pixmap pm;
    GC gc;

    /* nicht DisplayWidth(): das kennt eine Umstellung erst, wenn ihr Ereignis gelesen ist */
    n = schirme_lesen(d, wurzel, s, 8);
    if (n == 0)
    {
        s[0] = (Schirm) {"", 0, 0, DisplayWidth(d, nr), DisplayHeight(d, nr)};
        n = 1;
    }
    haupt = vorgabe ? g_object_ref(vorgabe) : laden(eintrag_waehlen(s, n));
    if (!haupt)
        return None;
    {
        Window w;
        int x, y;
        unsigned rand, t, wb, wh;
        if (XGetGeometry(d, wurzel, &w, &x, &y, &wb, &wh, &rand, &t))
        {
            b = (int) wb;
            h = (int) wh;
        }
    }
    pm = XCreatePixmap(d, wurzel, b, h, tiefe);
    gc = XCreateGC(d, pm, 0, NULL);
    XSetForeground(d, gc, BlackPixel(d, nr));
    XFillRectangle(d, pm, gc, 0, 0, b, h);
    for (i = 0; i < n; i++)
    {
        GdkPixbuf *eigenes;
        for (k = 0; k < i; k++)
            if (s[k].x == s[i].x && s[k].y == s[i].y && s[k].b == s[i].b && s[k].h == s[i].h)
                break;
        if (k < i)
            continue;                /* synchron: schon gemalt */
        /* ohne eigenen Eintrag bekommt ein Bildschirm das Bild des Hauptbildschirms (wie boskoop-bildschirme) */
        eigenes = i > 0 && !vorgabe ? laden(eintrag_fuer(s[i].name)) : NULL;
        malen(d, pm, gc, tiefe, eigenes ? eigenes : haupt, &s[i]);
        if (eigenes)
            g_object_unref(eigenes);
    }
    XFreeGC(d, gc);
    g_object_unref(haupt);
    return pm;
}

/* Bild, auf das eine Eigenschaft des Wurzelfensters zeigt */
static Pixmap gesetzt(Display *d, Window wurzel, Atom was)
{
    Atom typ;
    int fmt;
    unsigned long n, rest;
    unsigned char *daten = NULL;
    Pixmap pm = None;
    if (XGetWindowProperty(d, wurzel, was, 0, 1, False, XA_PIXMAP, &typ, &fmt, &n, &rest, &daten) == Success && n == 1)
        pm = *(Pixmap *) daten;
    if (daten)
        XFree(daten);
    return pm;
}

/* neu anzeigen, aber nur, solange noch niemand anders (xfdesktop) einen Hintergrund gesetzt hat; alt: unser voriger */
static int anzeigen(Display *d, Window wurzel, Pixmap neu, Pixmap alt)
{
    Atom xroot = XInternAtom(d, "_XROOTPMAP_ID", False), esetroot = XInternAtom(d, "ESETROOT_PMAP_ID", False);
    int frei;
    XGrabServer(d);
    frei = gesetzt(d, wurzel, xroot) == alt;
    if (frei)
    {
        XChangeProperty(d, wurzel, xroot, XA_PIXMAP, 32, PropModeReplace, (unsigned char *) &neu, 1);
        XChangeProperty(d, wurzel, esetroot, XA_PIXMAP, 32, PropModeReplace, (unsigned char *) &neu, 1);
        XSetWindowBackgroundPixmap(d, wurzel, neu);
        XClearWindow(d, wurzel);
    }
    XUngrabServer(d);
    XSync(d, False);
    return frei;
}

static long long jetzt_ms(void)
{
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return (long long) t.tv_sec * 1000 + t.tv_nsec / 1000000;
}

int main(int argc, char **argv)
{
    Display *d;
    Window wurzel;
    GdkPixbuf *vorgabe = NULL;
    Pixmap pm, alt = None;
    Atom xroot, esetroot;
    int tiefe, rr = 0, rr_fehler;
    long long ende, umgestellt = 0;

    if (!(d = XOpenDisplay(NULL)))
        return 0;
    wurzel = DefaultRootWindow(d);
    tiefe = DefaultDepth(d, DefaultScreen(d));
    if (tiefe != 24 && tiefe != 32)
        return 0;
    if (argc > 1)
    {
        if (!(vorgabe = gdk_pixbuf_new_from_file(argv[1], NULL)))
            return 0;
    }
    else
        einstellungen_lesen();

    xroot = XInternAtom(d, "_XROOTPMAP_ID", False);
    esetroot = XInternAtom(d, "ESETROOT_PMAP_ID", False);
    XSelectInput(d, wurzel, PropertyChangeMask);
    if (XRRQueryExtension(d, &rr, &rr_fehler))
        XRRSelectInput(d, wurzel, RRScreenChangeNotifyMask | RRCrtcChangeNotifyMask);
    else
        rr = -1000;

    if (!(pm = hintergrund(d, wurzel, vorgabe)))
        return 0;
    if (!anzeigen(d, wurzel, pm, None))
    {
        XCloseDisplay(d);
        return 0;
    }

    /* warten, bis xfdesktop seinen Hintergrund setzt (hoechstens 60 s), dann aufraeumen: das Bild gehoert diesem
     * Programm und verschwindet mit ihm aus dem Speicher des X-Servers */
    ende = jetzt_ms() + 60000;
    while (jetzt_ms() < ende)
    {
        while (XPending(d))
        {
            XEvent ev;
            XNextEvent(d, &ev);
            if (ev.type == PropertyNotify && ev.xproperty.atom == xroot)
            {
                if (gesetzt(d, wurzel, xroot) != pm)
                    goto fertig;
            }
            else if (ev.type == rr + RRScreenChangeNotify || ev.type == rr + RRNotify)
            {
                XRRUpdateConfiguration(&ev);
                umgestellt = jetzt_ms();
            }
        }
        /* Bildschirme umgestellt: kurz sammeln, dann in der neuen Anordnung malen */
        if (umgestellt && jetzt_ms() - umgestellt >= 60)
        {
            Pixmap neu = hintergrund(d, wurzel, vorgabe);
            umgestellt = 0;
            if (neu)
            {
                if (!anzeigen(d, wurzel, neu, pm))
                {
                    XFreePixmap(d, neu);
                    goto fertig;
                }
                /* das vorige Bild erst beim naechsten Mal wegnehmen: der Fenstermanager liest es vielleicht noch */
                if (alt)
                    XFreePixmap(d, alt);
                alt = pm;
                pm = neu;
            }
            continue;
        }
        {
            fd_set fds;
            struct timeval tv = {umgestellt ? 0 : 1, umgestellt ? 20000 : 0};
            FD_ZERO(&fds);
            FD_SET(ConnectionNumber(d), &fds);
            select(ConnectionNumber(d) + 1, &fds, NULL, NULL, &tv);
        }
    }
    /* niemand hat uebernommen: Eigenschaft wegnehmen, damit nichts auf ein geloeschtes Bild zeigt */
    XGrabServer(d);
    if (gesetzt(d, wurzel, xroot) == pm)
        XDeleteProperty(d, wurzel, xroot);
    XUngrabServer(d);
fertig:
    /* ESETROOT nur entfernen, wenn es noch auf unser Bild zeigt */
    if (gesetzt(d, wurzel, esetroot) == pm)
        XDeleteProperty(d, wurzel, esetroot);
    XSetWindowBackground(d, wurzel, BlackPixel(d, DefaultScreen(d)));
    XFreePixmap(d, pm);
    if (alt)
        XFreePixmap(d, alt);
    XCloseDisplay(d);
    return 0;
}
