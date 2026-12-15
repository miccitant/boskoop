/* boskoop-hintergrund-frueh: zeigt das Schreibtischbild schon beim Anmelden, bevor xfdesktop fertig ist.
 *
 * Nach dem Passwort startet zuerst der Fenstermanager mit seinem Compositor. Der malt alles, was noch kein Fenster
 * ist, mit dem Hintergrund aus _XROOTPMAP_ID, und den gibt es erst, wenn xfdesktop sein Bild geladen hat
 * (gemessen: 4,5 s spaeter). Bis dahin war der Bildschirm schwarz: das Flackern nach dem Anmelden.
 * Dieses Programm legt das Bild aus xfce4-desktop.xml sofort als Hintergrund des Bildschirms an (gefuellt und
 * mittig beschnitten wie "Vergroessert") und raeumt sich weg, sobald xfdesktop seinen eigenen Hintergrund setzt.
 * Gestartet aus /etc/X11/Xsession.d (im Hintergrund, vor der Xfce-Sitzung).
 *
 *   boskoop-hintergrund-frueh [BILD]
 */
#include <X11/Xlib.h>
#include <X11/Xatom.h>
#include <X11/Xutil.h>
#include <gdk-pixbuf/gdk-pixbuf.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>
#include <sys/select.h>

static char *bild_aus_einstellungen(void)
{
    char pfad[4096], zeile[8192];
    const char *home = getenv("HOME");
    FILE *f;
    char *ergebnis = NULL;

    if (!home)
        return NULL;
    snprintf(pfad, sizeof pfad, "%s/.config/xfce4/xfconf/xfce-perchannel-xml/xfce4-desktop.xml", home);
    f = fopen(pfad, "r");
    if (!f)
        return NULL;
    while (fgets(zeile, sizeof zeile, f))
    {
        char *p = strstr(zeile, "name=\"last-image\"");
        char *w, *e;
        if (!p || !(w = strstr(p, "value=\"")))
            continue;
        w += 7;
        if (!(e = strchr(w, '"')))
            continue;
        *e = '\0';
        ergebnis = strdup(w);
        break;
    }
    fclose(f);
    return ergebnis;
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

    datei = argc > 1 ? strdup(argv[1]) : bild_aus_einstellungen();
    if (!datei || !(d = XOpenDisplay(NULL)))
        return 0;
    wurzel = DefaultRootWindow(d);
    b = DisplayWidth(d, DefaultScreen(d));
    h = DisplayHeight(d, DefaultScreen(d));
    tiefe = DefaultDepth(d, DefaultScreen(d));
    if (tiefe != 24 && tiefe != 32)
        return 0;

    quelle = gdk_pixbuf_new_from_file(datei, NULL);
    if (!quelle)
        return 0;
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
