/* boskoop: Fenster als Overlay wie am Mac (Kontrollzentrum, Mitteilungen, Emoji).
 * Ein Popup-Fenster (override-redirect) wird vom Fenstermanager nicht verwaltet: es erscheint
 * nicht im Menue oben, nicht im Dock und nicht bei Cmd+Tab, und das Programm davor bleibt aktiv.
 * Tastatur und Maus kommen ueber einen Grab; ein Klick daneben oder Escape schliesst es. */
#pragma once
#include <gtk/gtk.h>
#include "../../mac-kuerzel/dock-frei.h"

static GtkWidget *
overlay_neu (GtkApplication *app)
{
  return g_object_new (GTK_TYPE_APPLICATION_WINDOW, "application", app, "type", GTK_WINDOW_POPUP, NULL);
}

static gboolean overlay_greifen (gpointer w);

static gboolean
overlay_greifen_spaeter (gpointer w)
{
  int n = GPOINTER_TO_INT (g_object_get_data (G_OBJECT (w), "overlay-versuche"));
  g_object_set_data (G_OBJECT (w), "overlay-versuche", GINT_TO_POINTER (n + 1));
  if (n < 40) overlay_greifen (w);
  g_object_unref (w);
  return G_SOURCE_REMOVE;
}

/* Tastatur und Maus holen (klappt nicht sofort, wenn z. B. die Leiste den Klick noch haelt) */
static gboolean
overlay_greifen (gpointer w)
{
  GdkWindow *g = gtk_widget_get_window (GTK_WIDGET (w));
  if (!g || !gtk_widget_get_mapped (GTK_WIDGET (w)) || g_object_get_data (G_OBJECT (w), "bleiben")) return FALSE;
  GdkSeat *s = gdk_display_get_default_seat (gdk_window_get_display (g));
  if (gdk_seat_grab (s, g, GDK_SEAT_CAPABILITY_ALL, TRUE, NULL, NULL, NULL, NULL) != GDK_GRAB_SUCCESS)
    {
      g_timeout_add (50, overlay_greifen_spaeter, g_object_ref (w));
      return FALSE;
    }
  gtk_grab_add (GTK_WIDGET (w));
  return FALSE;
}

static void
overlay_loslassen (GtkWidget *w)
{
  gtk_grab_remove (w);
  gdk_seat_ungrab (gdk_display_get_default_seat (gtk_widget_get_display (w)));
}

static gboolean
overlay_gezeigt (GtkWidget *w, GdkEvent *e, gpointer u)
{
  (void) e; (void) u;
  g_object_set_data (G_OBJECT (w), "overlay-versuche", NULL);
  overlay_greifen (w);
  gtk_window_set_focus (GTK_WINDOW (w), gtk_window_get_focus (GTK_WINDOW (w)));
  return FALSE;
}

/* Zeitpunkt, zu dem ein Klick in die Menueleiste (oberhalb des Overlays) es geschlossen hat. Galt der Klick dem
 * Symbol, das das Overlay oeffnet, startet die Leiste es beim Loslassen gleich wieder; mit overlay_gerade_zu ()
 * erkennt das Programm das und bleibt zu (zweiter Klick aufs Symbol schliesst, wie am Mac). */
static gint64 overlay_leiste_zu;

static gboolean
overlay_gerade_zu (void)
{
  return overlay_leiste_zu && g_get_monotonic_time () - overlay_leiste_zu < 700000;
}

/* Klick ausserhalb schliesst (wie am Mac); der Klick geht nicht an das Fenster darunter */
static gboolean
overlay_klick (GtkWidget *w, GdkEventButton *e, gpointer u)
{
  (void) u;
  if (g_object_get_data (G_OBJECT (w), "bleiben")) return FALSE;
  int x, y;
  gdk_window_get_origin (gtk_widget_get_window (w), &x, &y);
  int bw = gtk_widget_get_allocated_width (w), bh = gtk_widget_get_allocated_height (w);
  if (e->x_root < x || e->y_root < y || e->x_root >= x + bw || e->y_root >= y + bh)
    {
      overlay_leiste_zu = e->y_root < y ? g_get_monotonic_time () : 0;
      gtk_widget_destroy (w);
      return TRUE;
    }
  return FALSE;
}

/* wurde der Grab von aussen weggenommen (z. B. Bildschirmsperre), Fenster schliessen */
static gboolean
overlay_grab_weg (GtkWidget *w, GdkEventGrabBroken *e, gpointer u)
{
  (void) e; (void) u;
  if (!g_object_get_data (G_OBJECT (w), "bleiben") && gtk_widget_get_visible (w)) gtk_widget_destroy (w);
  return FALSE;
}

/* Zeiger erreicht das Dock: Overlay schliessen, sonst haelt der Grab das Dock fest (dock-frei.h) */
static gboolean
overlay_zug (GtkWidget *w, GdkEventMotion *e, gpointer u)
{
  (void) u;
  if (g_object_get_data (G_OBJECT (w), "bleiben") || !gtk_widget_get_visible (w)) return FALSE;
  int x, y;
  gdk_window_get_origin (gtk_widget_get_window (w), &x, &y);
  int bw = gtk_widget_get_allocated_width (w), bh = gtk_widget_get_allocated_height (w);
  if (e->x_root >= x && e->y_root >= y && e->x_root < x + bw && e->y_root < y + bh) return FALSE;
  if (zeiger_ueber_dock (gtk_widget_get_display (w))) gtk_widget_destroy (w);
  return FALSE;
}

static void
overlay_einrichten (GtkWidget *w)
{
  gtk_widget_add_events (w, GDK_BUTTON_PRESS_MASK | GDK_POINTER_MOTION_MASK);
  g_signal_connect (w, "motion-notify-event", G_CALLBACK (overlay_zug), NULL);
  g_signal_connect (w, "map-event", G_CALLBACK (overlay_gezeigt), NULL);
  g_signal_connect (w, "button-press-event", G_CALLBACK (overlay_klick), NULL);
  g_signal_connect (w, "grab-broken-event", G_CALLBACK (overlay_grab_weg), NULL);
}

/* Unterdialog (z. B. WLAN-Passwort): Overlay so lange ausblenden */
static void
overlay_pause (GtkWidget *w, gboolean an)
{
  if (an)
    {
      g_object_set_data (G_OBJECT (w), "bleiben", GINT_TO_POINTER (1));
      overlay_loslassen (w);
      gtk_widget_hide (w);
    }
  else
    {
      g_object_set_data (G_OBJECT (w), "bleiben", NULL);
      gtk_widget_show (w);
    }
}

/* Ein offenes Overlay/Menue haelt die Tastatur fest; Sondertasten (Lautstaerke, Helligkeit, Druck …) wuerden sonst
 * nicht beim System-Kuerzel ankommen. Darum: Kuerzel aus xfce4-keyboard-shortcuts nachschlagen und starten. */
static gboolean
overlay_sondertaste (GdkEventKey *e)
{
  /* XF86-Sondertasten liegen bei 0x1008FFxx; GDK nennt sie ohne "XF86" (z. B. AudioRaiseVolume).
   * Dazu die Druck-Taste (Bildschirmfotos, falls Toshy sie nicht selbst startet). */
  char n[64];
  if ((e->keyval & 0xFFFFFF00) == 0x1008FF00)
    {
      const char *name = gdk_keyval_name (e->keyval);
      if (!name) return FALSE;
      g_snprintf (n, sizeof n, "%s%s", g_str_has_prefix (name, "XF86") ? "" : "XF86", name);
    }
  else if (e->keyval == GDK_KEY_Print || e->keyval == GDK_KEY_Sys_Req) g_strlcpy (n, "Print", sizeof n);
  else return FALSE;
  gboolean sh = (e->state & GDK_SHIFT_MASK) != 0, alt = (e->state & GDK_MOD1_MASK) != 0, ctl = (e->state & GDK_CONTROL_MASK) != 0;
  char *pfade[3] = { NULL, NULL, NULL };
  int i = 0;
  if (sh && alt) pfade[i++] = g_strdup_printf ("/commands/custom/<Shift><Alt>%s", n);
  else if (sh) pfade[i++] = g_strdup_printf ("/commands/custom/<Shift>%s", n);
  else if (alt) pfade[i++] = g_strdup_printf ("/commands/custom/<Alt>%s", n);
  else if (ctl) pfade[i++] = g_strdup_printf ("/commands/custom/<Primary>%s", n);
  if (!(sh || alt || ctl) || (sh && alt)) pfade[i] = g_strdup_printf ("/commands/custom/%s", n);
  gboolean getan = FALSE;
  for (int j = 0; j < 3 && pfade[j] && !getan; j++)
    {
      char *argv[] = { "xfconf-query", "-c", "xfce4-keyboard-shortcuts", "-p", pfade[j], NULL };
      char *aus = NULL;
      int st = 1;
      if (g_spawn_sync (NULL, argv, NULL, G_SPAWN_SEARCH_PATH | G_SPAWN_STDERR_TO_DEV_NULL, NULL, NULL, &aus, NULL, &st, NULL)
          && st == 0 && aus && *g_strstrip (aus))
        getan = g_spawn_command_line_async (aus, NULL);
      g_free (aus);
    }
  for (int j = 0; j < 3; j++) g_free (pfade[j]);
  return getan;
}

