/* boskoop: Fenster als Overlay wie am Mac (Kontrollzentrum, Mitteilungen, Emoji).
 * Ein Popup-Fenster (override-redirect) wird vom Fenstermanager nicht verwaltet: es erscheint
 * nicht im Menue oben, nicht im Dock und nicht bei Cmd+Tab, und das Programm davor bleibt aktiv.
 * Tastatur und Maus kommen ueber einen Grab; ein Klick daneben oder Escape schliesst es. */
#pragma once
#include <gtk/gtk.h>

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

static void
overlay_einrichten (GtkWidget *w)
{
  gtk_widget_add_events (w, GDK_BUTTON_PRESS_MASK);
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
