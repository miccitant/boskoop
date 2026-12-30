/* sperre-tasten.h: Sondertasten (Helligkeit, Tastaturlicht, Lautstaerke, Wiedergabe) in der Sperre und am Anmeldefenster.
 * In der Sitzung sind das Kuerzel von Xfce (boskoop-hud). Der Bildschirmschoner nimmt in der Sperre aber die ganze
 * Tastatur fuer sich (Grab), und am Anmeldefenster laeuft kein Xfce: dort taten die Tasten nichts, ein dunkel
 * gestelltes Display blieb dunkel. Hier ruft das Programm, das die Tastatur hat, boskoop-hud selbst auf.
 * Die Taste geht danach normal weiter (weckt also auch die Passwortabfrage).
 * Makes the brightness, keyboard light, volume and media keys work on the lock screen and in the greeter. */
#ifndef BOSKOOP_SPERRE_TASTEN_H
#define BOSKOOP_SPERRE_TASTEN_H
#include <gtk/gtk.h>
#include <gdk/gdkkeysyms.h>
#include <stdlib.h>

static gboolean sonder_nur_licht;  /* Anmeldefenster: nur Helligkeit und Tastaturlicht, Ton gehoert der Sitzung */

static const gchar *
sonder_befehl (guint taste)
{
  switch (taste)
    {
    case GDK_KEY_MonBrightnessUp:   return "heller";
    case GDK_KEY_MonBrightnessDown: return "dunkler";
    case GDK_KEY_KbdBrightnessUp:   return "tastatur-heller";
    case GDK_KEY_KbdBrightnessDown: return "tastatur-dunkler";
    default: break;
    }
  if (sonder_nur_licht)
    return NULL;
  switch (taste)
    {
    case GDK_KEY_AudioRaiseVolume:  return "lauter";
    case GDK_KEY_AudioLowerVolume:  return "leiser";
    case GDK_KEY_AudioMute:         return "stumm";
    case GDK_KEY_AudioPlay:
    case GDK_KEY_AudioPause:        return "spielen";
    case GDK_KEY_AudioNext:         return "vor";
    case GDK_KEY_AudioPrev:         return "zurueck";
    case GDK_KEY_AudioStop:         return "stopp";
    default:                        return NULL;
    }
}

G_GNUC_BEGIN_IGNORE_DEPRECATIONS  /* gtk_key_snooper: genau dafuer da, in GTK 3 bis zuletzt enthalten */
static gint
sonder_taste (GtkWidget *w, GdkEventKey *e, gpointer daten)
{
  const guint fein = GDK_SHIFT_MASK | GDK_MOD1_MASK;
  const gchar *was = e->type == GDK_KEY_PRESS ? sonder_befehl (e->keyval) : NULL;

  (void) daten;
  if (was)
    {
      gchar *argv[] = { "boskoop-hud", (gchar *) was, (e->state & fein) == fein ? "fein" : NULL, NULL };
      gchar **umwelt = g_get_environ (), *faktor = g_strdup_printf ("%d", w ? gtk_widget_get_scale_factor (w) : 1);

      umwelt = g_environ_setenv (umwelt, "GDK_SCALE", faktor, TRUE);  /* Kaestchen auch ohne Xfce-Einstellungen gross genug */
      g_spawn_async (NULL, argv, umwelt, G_SPAWN_SEARCH_PATH | G_SPAWN_STDOUT_TO_DEV_NULL | G_SPAWN_STDERR_TO_DEV_NULL,
                     NULL, NULL, NULL, NULL);
      g_free (faktor);
      g_strfreev (umwelt);
    }
  return FALSE;
}

static void
sondertasten_an (gboolean nur_licht)
{
  sonder_nur_licht = nur_licht;
  gtk_key_snooper_install (sonder_taste, NULL);
}
G_GNUC_END_IGNORE_DEPRECATIONS
#endif
