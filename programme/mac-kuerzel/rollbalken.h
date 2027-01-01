/* Rollbalken wie am Mac: sichtbar nur beim Scrollen oder wenn der Zeiger zum Rollbalken faehrt.
 * GTK 3 blendet sie schon bei jeder Mausbewegung im Feld ein (captured_event_cb in gtkscrolledwindow.c, fest
 * eingebaut; gtk-overlay-scrolling kennt nur "einblenden" oder "immer"). Darum sitzt hier ein Filter davor:
 * Bewegungen fern der Rollbalken bekommt GTK nicht zu sehen, alles andere macht es wie gewohnt.
 * Abschalten: Datei ~/.config/boskoop/rollbalken-wie-frueher anlegen (gilt fuer neu geoeffnete Fenster).
 *
 * Scroll bars like on a Mac: shown only while scrolling or when the pointer gets close to them. GTK 3 fades them in
 * on any pointer motion inside the view and has no setting for that. */
#ifndef ROLLBALKEN_H
#define ROLLBALKEN_H

#define ROLLBALKEN_NAHE 5  /* wie INDICATOR_CLOSE_DISTANCE in GTK */

typedef gboolean (*FangFn) (GtkWidget *, GdkEvent *);
static FangFn alt_fang;
static void (*alt_rollfeld_realize) (GtkWidget *);

/* Gemeint ist der Streifen am Rand, auch wenn der Balken gerade unsichtbar ist */
static gboolean
rollbalken_nahe (GtkWidget *balken, gdouble x, gdouble y)
{
  GdkWindow *f;
  gint fx, fy;

  if (!balken || !gtk_widget_get_child_visible (balken) || !(f = gtk_widget_get_parent_window (balken)))
    return FALSE;
  gdk_window_get_origin (f, &fx, &fy);
  return x >= fx - ROLLBALKEN_NAHE && x < fx + gdk_window_get_width (f) + ROLLBALKEN_NAHE
      && y >= fy - ROLLBALKEN_NAHE && y < fy + gdk_window_get_height (f) + ROLLBALKEN_NAHE;
}

static gboolean
rollfeld_fang (GtkWidget *w, GdkEvent *e)
{
  if (e->type == GDK_MOTION_NOTIFY)
    {
      GtkScrolledWindow *s = GTK_SCROLLED_WINDOW (w);
      GtkWidget *ziel = gtk_get_event_widget (e);
      GtkWidget *v = gtk_scrolled_window_get_vscrollbar (s), *h = gtk_scrolled_window_get_hscrollbar (s);
      gboolean nahe = (ziel && (ziel == v || ziel == h))  /* auch beim Ziehen weit neben dem Balken */
                      || rollbalken_nahe (v, e->motion.x_root, e->motion.y_root)
                      || rollbalken_nahe (h, e->motion.x_root, e->motion.y_root);

      /* Die erste Bewegung nach dem Verlassen geht noch an GTK: es macht den Balken wieder schmal und blendet
       * ihn aus. / GTK still gets the first motion after leaving, so it can narrow and fade the bar. */
      if (!nahe && !g_object_get_data (G_OBJECT (w), "boskoop-rollbalken-nahe"))
        return GDK_EVENT_PROPAGATE;
      g_object_set_data (G_OBJECT (w), "boskoop-rollbalken-nahe", GINT_TO_POINTER (nahe));
    }
  return alt_fang (w, e);
}

static void
rollfeld_realize (GtkWidget *w)
{
  /* GTK merkt sich den Filter unter diesem Namen am Rollfeld (_gtk_widget_set_captured_event_handler);
   * fehlt er, bleibt alles beim Alten */
  FangFn f = (FangFn) g_object_get_data (G_OBJECT (w), "captured-event-handler");

  if (f && f != rollfeld_fang && (!alt_fang || alt_fang == f))
    {
      alt_fang = f;
      g_object_set_data (G_OBJECT (w), "captured-event-handler", (gpointer) rollfeld_fang);
    }
  alt_rollfeld_realize (w);
}

static void
rollbalken_wie_am_mac (void)
{
  GtkWidgetClass *k = g_type_class_ref (GTK_TYPE_SCROLLED_WINDOW);
  gchar *aus = g_build_filename (g_get_user_config_dir (), "boskoop", "rollbalken-wie-frueher", NULL);

  if (k->realize != rollfeld_realize && !g_file_test (aus, G_FILE_TEST_EXISTS))
    {
      alt_rollfeld_realize = k->realize;
      k->realize = rollfeld_realize;
    }
  g_free (aus);
}

#endif
