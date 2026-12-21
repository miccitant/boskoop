/* boskoop: Ist der Zeiger gerade ueber dem Dock (Plank)?
 *
 * Ein offenes Menue haelt Maus und Tastatur fest (X11-Grab). Faehrt man damit aufs Dock, bekommt
 * Plank keine Mausereignisse: es vergroessert nichts, zeigt sich halb und wirkt haengen geblieben,
 * bis ein Klick das Menue schliesst. Am Mac geht das Dock einfach. Darum schliessen boskoops Menues
 * sich selbst, sobald der Zeiger das Dock erreicht; danach bekommt Plank den Zeiger wieder.
 *
 * Is the pointer over the dock (Plank)? An open menu grabs the pointer, so Plank gets no events and
 * looks stuck until a click closes the menu. boskoop menus close themselves when the pointer reaches
 * the dock, so the dock works at once.
 *
 * Billig: eine kurze Frage an den X-Server je Mausbewegung, nur solange ein Menue offen ist
 * (GDK fasst Bewegungen ohnehin pro Bild zusammen).
 * Abschalten: Datei ~/.config/boskoop/menue-bleibt-ueber-dock anlegen. */
#pragma once
#include <gtk/gtk.h>
#include <sys/stat.h>
#ifdef GDK_WINDOWING_X11
#include <gdk/gdkx.h>
#include <X11/Xutil.h>

/* Gehoert das Fenster uns selbst? Dann ist das Menue Planks eigenes Rechtsklick-Menue (lange
 * druecken aufs Dock-Symbol): das muss offen bleiben, waehrend der Zeiger ueber das Dock faehrt.
 * Own window = the menu is Plank's own context menu; it must stay open over the dock. */
static gboolean
dock_eigenes_fenster (Window w)
{
  GdkDisplay *a = gdk_display_get_default ();
  return a && GDK_IS_X11_DISPLAY (a) && gdk_x11_window_lookup_for_display (a, w) != NULL;
}

static gboolean
dock_klasse_plank (Display *d, Window w)
{
  XClassHint h = { 0 };
  gboolean ja = FALSE;
  if (XGetClassHint (d, w, &h))
    {
      ja = (h.res_name && !g_ascii_strcasecmp (h.res_name, "plank"))
        || (h.res_class && !g_ascii_strcasecmp (h.res_class, "plank"));
      if (h.res_name) XFree (h.res_name);
      if (h.res_class) XFree (h.res_class);
    }
  return ja && !dock_eigenes_fenster (w);
}

/* Fenster oberster Ebene unter dem Zeiger; Plank selbst oder (falls der Fenstermanager einen Rahmen
 * darum legt) ein Kind davon */
static gboolean
dock_fenster_ist_plank (Display *d, Window w)
{
  if (dock_klasse_plank (d, w)) return TRUE;
  Window r, p, *k = NULL;
  unsigned n = 0;
  gboolean ja = FALSE;
  if (XQueryTree (d, w, &r, &p, &k, &n))
    for (unsigned i = 0; i < n && !ja; i++) ja = dock_klasse_plank (d, k[i]);
  if (k) XFree (k);
  return ja;
}
#endif

static gboolean
dock_frei_aus (void)
{
  static gchar *pfad;
  struct stat st;
  if (!pfad) pfad = g_build_filename (g_get_user_config_dir (), "boskoop", "menue-bleibt-ueber-dock", NULL);
  return stat (pfad, &st) == 0;
}

/* TRUE, wenn der Zeiger ueber dem Dock steht */
static gboolean
zeiger_ueber_dock (GdkDisplay *anzeige)
{
#ifdef GDK_WINDOWING_X11
  static Window zuletzt_fenster;
  static gboolean zuletzt_ja;

  if (!anzeige || !GDK_IS_X11_DISPLAY (anzeige)) return FALSE;
  if (dock_frei_aus ()) return FALSE;

  Display *d = GDK_DISPLAY_XDISPLAY (anzeige);
  Window wurzel = DefaultRootWindow (d), r, kind = None;
  int rx, ry, wx, wy;
  unsigned m;
  gboolean ja = FALSE;

  gdk_x11_display_error_trap_push (anzeige);  /* Fenster kann gerade verschwinden: kein Absturz */
  if (XQueryPointer (d, wurzel, &r, &kind, &rx, &ry, &wx, &wy, &m) && kind != None)
    {
      if (kind == zuletzt_fenster) ja = zuletzt_ja;
      else
        {
          ja = dock_fenster_ist_plank (d, kind);
          zuletzt_fenster = kind;
          zuletzt_ja = ja;
        }
    }
  gdk_x11_display_error_trap_pop_ignored (anzeige);
  return ja;
#else
  (void) anzeige;
  return FALSE;
#endif
}
