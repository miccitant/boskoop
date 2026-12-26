/* boskoop-passwort: die Passwortabfrage von boskoop (polkit-Agent), wie am Mac.
 *
 * Linux fragt nach dem Passwort, bevor etwas am System geaendert wird (Updates, Einstellungen).
 * Mints Fenster dafuer ("Legitimieren", "Privilegien", org.aptkit.install-or-remove-packages) wirkt
 * auf Umsteiger wie eine Fehlermeldung. Dieses Programm zeigt stattdessen ein ruhiges Fenster:
 * ein Satz, was passieren soll, ein Passwortfeld, Abbrechen und OK. Bei falschem Passwort
 * schuettelt es sich und fragt noch einmal.
 *
 * Technisch dasselbe wie polkit-gnome-authentication-agent-1: Es meldet sich bei polkit als Agent
 * der Sitzung an, das Passwort prueft polkits eigener Helfer (PAM). GTK wird erst beim ersten
 * Fenster geladen, bis dahin braucht der Agent kaum Arbeitsspeicher.
 *
 *   boskoop-passwort                 Agent fuer diese Sitzung (Autostart)
 *   boskoop-passwort --prozess PID   Agent nur fuer einen Prozess (zum Pruefen ohne Anmeldesitzung)
 *
 * Ende mit 0: Sitzung vorbei. Ende mit 3: Anmelden bei polkit ging nicht; der Autostart nimmt
 * dann Mints Agenten (siehe boskoop-passwort.desktop).
 *
 * Bauen: cc -O2 -o boskoop-passwort boskoop-passwort.c $(pkg-config --cflags --libs gtk+-3.0 polkit-agent-1 x11)
 */
#define POLKIT_AGENT_I_KNOW_API_IS_SUBJECT_TO_CHANGE
#include <polkitagent/polkitagent.h>
#include <gtk/gtk.h>
#include <glib-unix.h>
#include <X11/Xlib.h>
#include <libintl.h>
#include <locale.h>
#include <pwd.h>
#include <signal.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

#define _(s) dgettext ("boskoop", s)

/* ------------------------------------------------------------------ eine Anfrage */
typedef struct
{
  GTask *task;
  char *aktion, *meldung, *cookie;
  PolkitDetails *details;
  GList *wer_darf;              /* PolkitIdentity: wessen Passwort gilt */
  PolkitIdentity *wer;          /* gewaehlt */
  GCancellable *abbruch;
  gulong abbruch_id;
  PolkitAgentSession *sitzung;
  gboolean wartet;              /* PAM wartet auf eine Eingabe */
  gboolean ok_gedrueckt;        /* OK kam, bevor PAM gefragt hat */
  gboolean gefragt;             /* PAM hat in dieser Sitzung schon etwas gefragt */
} Anfrage;

static GQueue wartend = G_QUEUE_INIT;
static Anfrage *aktuell;

static struct
{
  GtkWidget *fenster, *kopf, *unter, *name, *wahl, *feld_zeile, *feld, *hinweis, *ok, *abbrechen;
  guint schuetteln;
  int schritt, x, y;
} F;

#define BREIT 260  /* wie HINWEIS_BREIT in mac-kuerzel/dialog.h */

static void naechste (void);
static void sitzung_starten (Anfrage *a);

/* ------------------------------------------------------------------ Texte */
static gboolean
bin_ich (PolkitIdentity *wer)
{
  return POLKIT_IS_UNIX_USER (wer) && polkit_unix_user_get_uid (POLKIT_UNIX_USER (wer)) == (gint) getuid ();
}

/* "Michael Kobler" (oder der Kontoname) */
static char *
anzeigename (PolkitIdentity *wer)
{
  if (POLKIT_IS_UNIX_USER (wer))
    {
      struct passwd *p = getpwuid (polkit_unix_user_get_uid (POLKIT_UNIX_USER (wer)));
      if (p)
        {
          char *voll = g_strdup (p->pw_gecos ? p->pw_gecos : "");
          char *komma = strchr (voll, ',');
          if (komma)
            *komma = 0;
          g_strstrip (voll);
          if (*voll && g_utf8_validate (voll, -1, NULL))
            return voll;
          g_free (voll);
          return g_strdup (p->pw_name);
        }
    }
  return polkit_identity_to_string (wer);
}

/* Welches Programm fragt? Nur fuer die zwei, die Mint-Nutzer kennen. 1 = Aktualisierungsverwaltung,
   2 = Anwendungsverwaltung, 0 = unbekannt. */
static int
wer_fragt (PolkitDetails *details)
{
  const char *pid = details ? polkit_details_lookup (details, "polkit.subject-pid") : NULL;
  if (!pid || !*pid || strspn (pid, "0123456789") != strlen (pid))
    return 0;
  char *pfad = g_strdup_printf ("/proc/%s/cmdline", pid), *inhalt = NULL;
  gsize laenge = 0;
  int art = 0;
  if (g_file_get_contents (pfad, &inhalt, &laenge, NULL))
    for (gsize i = 0; i < laenge && !art; i += strlen (inhalt + i) + 1)
      {
        if (g_str_has_suffix (inhalt + i, "/mintUpdate/mintUpdate.py") || g_str_has_suffix (inhalt + i, "/mintupdate"))
          art = 1;
        else if (g_str_has_suffix (inhalt + i, "/mintinstall/mintinstall.py") || g_str_has_suffix (inhalt + i, "/mintinstall"))
          art = 2;
      }
  g_free (inhalt);
  g_free (pfad);
  return art;
}

/* "Legitimierung ist erforderlich, um X." -> "Dein Passwort ist noetig, um X." (und englisch). NULL = passt nicht. */
static char *
sanfter (const char *meldung, gboolean ich)
{
  static const struct { const char *muster, *mein, *fremd; } M[] = {
    { "^(?:Eine )?(?:Legitimierung|Legitimation|Authentifizierung|Authentisierung|Anmeldung) ist (?:erforderlich|notwendig|nötig), um (.+?)\\.?$",
      "Dein Passwort ist nötig, um \\1.", "Das Passwort eines Administrators ist nötig, um \\1." },
    { "^Sie müssen (?:Ihr Passwort eingeben|sich legitimieren|sich authentifizieren), um (.+?)\\.?$",
      "Dein Passwort ist nötig, um \\1.", "Das Passwort eines Administrators ist nötig, um \\1." },
    { "^Authentication is (?:required|needed) to (.+?)\\.?$",
      "Your password is needed to \\1.", "An administrator’s password is needed to \\1." },
    { "^To (.+?), you need to authenticate\\.?$",
      "Your password is needed to \\1.", "An administrator’s password is needed to \\1." },
  };
  for (gsize i = 0; i < G_N_ELEMENTS (M); i++)
    {
      GRegex *r = g_regex_new (M[i].muster, 0, 0, NULL);
      char *neu = NULL;
      if (r && g_regex_match (r, meldung, 0, NULL))
        neu = g_regex_replace (r, meldung, -1, 0, ich ? M[i].mein : M[i].fremd, 0, NULL);
      if (r)
        g_regex_unref (r);
      if (neu)
        return neu;
    }
  return NULL;
}

/* Ueberschrift (was soll passieren) und Zeile darunter */
static void
texte (Anfrage *a, char **kopf, char **unter)
{
  gboolean ich = bin_ich (a->wer), bekannt = TRUE, geglaettet = FALSE;
  char *meldung = g_strstrip (g_strdup (a->meldung ? a->meldung : ""));
  *kopf = NULL;
  if (g_str_has_prefix (a->aktion, "org.aptkit.") || g_str_has_prefix (a->aktion, "org.debian.apt."))
    {
      const char *rest = strrchr (a->aktion, '.') + 1;
      int fragt = wer_fragt (a->details);
      if (!strcmp (rest, "upgrade-packages") || (!strcmp (rest, "install-or-remove-packages") && fragt == 1))
        *kopf = g_strdup (_("Die Aktualisierungsverwaltung möchte Updates installieren."));
      else if (!strcmp (rest, "install-or-remove-packages") || !strcmp (rest, "install-file"))
        *kopf = g_strdup (fragt == 2 ? _("Die Anwendungsverwaltung möchte Programme installieren oder entfernen.")
                                     : _("Ein Programm möchte Software installieren oder entfernen."));
    }
  else if (!strcmp (a->aktion, "org.freedesktop.policykit.exec"))
    {
      /* pkexec nennt das Programm nur in seiner Meldung: ... um »/usr/sbin/gparted« als Superuser auszufuehren */
      GRegex *r = g_regex_new ("[`'\"»«„“‚‘]\\s*(/[^`'\"»«“”‘’\\s]+)\\s*[`'\"»«“”‘’]", 0, 0, NULL);
      GMatchInfo *treffer = NULL;
      if (r && g_regex_match (r, meldung, 0, &treffer))
        {
          char *pfad = g_match_info_fetch (treffer, 1), *kurz = g_path_get_basename (pfad);
          *kopf = g_strdup_printf (_("„%s“ möchte mit Administratorrechten starten."), kurz);
          g_free (kurz);
          g_free (pfad);
        }
      if (treffer)
        g_match_info_free (treffer);
      if (r)
        g_regex_unref (r);
    }
  if (!*kopf)
    {
      bekannt = FALSE;
      *kopf = sanfter (meldung, ich);
      geglaettet = *kopf != NULL;
      if (!*kopf)
        *kopf = g_strdup (*meldung ? meldung : _("Für diese Änderung ist ein Passwort nötig."));
    }
  /* Zeile darunter: was zu tun ist. Sagt die Ueberschrift das schon, lieber, wozu die Frage gut ist. */
  if (geglaettet || (ich && !bekannt))
    *unter = g_strdup (_("So bleibt dein Mac vor ungewollten Änderungen geschützt."));
  else if (ich)
    *unter = g_strdup (_("Gib dein Passwort ein, um das zu erlauben."));
  else if (a->wer_darf && a->wer_darf->next)
    *unter = g_strdup (_("Dafür braucht es das Passwort eines Administrators."));
  else
    {
      char *n = anzeigename (a->wer);
      *unter = g_strdup_printf (_("Dafür braucht es das Passwort von %s."), n);
      g_free (n);
    }
  g_free (meldung);
}

/* ------------------------------------------------------------------ Ende einer Anfrage */
static void
anfrage_frei (Anfrage *a)
{
  /* ein noch anstehender spaeter Abbruch (abbruch_von_polkit) gehoert zu dieser Anfrage: mit ihr weg, sonst liefe er
   * mit einem Zeiger auf freigegebenen Speicher (und traefe eine neue Anfrage an derselben Stelle) */
  while (g_idle_remove_by_data (a))
    ;
  if (a->sitzung)
    {
      g_signal_handlers_disconnect_by_data (a->sitzung, a);
      g_object_unref (a->sitzung);
    }
  if (a->abbruch)
    {
      if (a->abbruch_id)
        g_signal_handler_disconnect (a->abbruch, a->abbruch_id);
      g_object_unref (a->abbruch);
    }
  g_list_free_full (a->wer_darf, g_object_unref);
  g_clear_object (&a->details);
  g_clear_object (&a->task);
  g_free (a->aktion);
  g_free (a->meldung);
  g_free (a->cookie);
  g_free (a);
}

static void
fenster_zu (void)
{
  if (F.schuetteln)
    {
      g_source_remove (F.schuetteln);
      F.schuetteln = 0;
    }
  if (F.fenster)
    {
      gtk_entry_set_text (GTK_ENTRY (F.feld), "");
      gtk_widget_hide (F.fenster);
    }
}

/* erlaubt = TRUE: Passwort stimmte. Sonst abgebrochen. */
static void
fertig (Anfrage *a, gboolean erlaubt)
{
  if (a->sitzung)
    {
      g_signal_handlers_disconnect_by_data (a->sitzung, a);
      if (!erlaubt)
        polkit_agent_session_cancel (a->sitzung);
    }
  if (erlaubt)
    g_task_return_boolean (a->task, TRUE);
  else
    g_task_return_new_error (a->task, POLKIT_ERROR, POLKIT_ERROR_CANCELLED, "Abgebrochen");
  if (a == aktuell)
    {
      aktuell = NULL;
      fenster_zu ();
    }
  else
    g_queue_remove (&wartend, a);
  anfrage_frei (a);
  if (!aktuell)
    naechste ();
}

/* ------------------------------------------------------------------ Fenster */
static gboolean
schuettel_schritt (gpointer daten)
{
  static const int weg[] = { -14, 14, -11, 11, -7, 7, -3, 3, 0 };
  (void) daten;
  gtk_window_move (GTK_WINDOW (F.fenster), F.x + weg[F.schritt], F.y);
  if (weg[F.schritt++] == 0)
    {
      F.schuetteln = 0;
      return G_SOURCE_REMOVE;
    }
  return G_SOURCE_CONTINUE;
}

static void
schuetteln (void)
{
  if (F.schuetteln || !gtk_widget_get_visible (F.fenster))
    return;
  gtk_window_get_position (GTK_WINDOW (F.fenster), &F.x, &F.y);
  F.schritt = 0;
  F.schuetteln = g_timeout_add (35, schuettel_schritt, NULL);
}

static void
eingabe_frei (gboolean frei)
{
  gtk_widget_set_sensitive (F.feld, frei);
  gtk_widget_set_sensitive (F.ok, frei);
  if (F.wahl)
    gtk_widget_set_sensitive (F.wahl, frei);
  /* ins Passwortfeld, ausser jemand blaettert gerade mit den Pfeiltasten durch die Namen */
  GtkWidget *wo = gtk_window_get_focus (GTK_WINDOW (F.fenster));
  if (frei && !(F.wahl && wo && (wo == F.wahl || gtk_widget_is_ancestor (wo, F.wahl))))
    gtk_widget_grab_focus (F.feld);
}

static void
antworten (Anfrage *a)
{
  a->wartet = a->ok_gedrueckt = FALSE;
  eingabe_frei (FALSE);
  polkit_agent_session_response (a->sitzung, gtk_entry_get_text (GTK_ENTRY (F.feld)));
  /* gleich leeren: fragt PAM danach noch etwas mit sichtbarer Eingabe (Code, PIN), stuende sonst das eben
   * gesendete Passwort im Klartext da, und OK schickte es ein zweites Mal */
  gtk_entry_set_text (GTK_ENTRY (F.feld), "");
}

static void
ok_geklickt (GtkWidget *w, gpointer daten)
{
  (void) w; (void) daten;
  if (!aktuell)
    return;
  if (aktuell->wartet)
    antworten (aktuell);
  else
    aktuell->ok_gedrueckt = TRUE;
}

static void
abbrechen_geklickt (GtkWidget *w, gpointer daten)
{
  (void) w; (void) daten;
  if (aktuell)
    fertig (aktuell, FALSE);
}

static gboolean
fenster_schliessen (GtkWidget *w, GdkEvent *e, gpointer daten)
{
  abbrechen_geklickt (w, daten);
  (void) e;
  return TRUE;
}

static gboolean
taste (GtkWidget *w, GdkEventKey *e, gpointer daten)
{
  if (e->keyval == GDK_KEY_Escape)
    {
      abbrechen_geklickt (w, daten);
      return TRUE;
    }
  return FALSE;
}

static void
anderer_gewaehlt (GtkComboBox *wahl, gpointer daten)
{
  (void) daten;
  Anfrage *a = aktuell;
  int i = gtk_combo_box_get_active (wahl);
  PolkitIdentity *neu = a && i >= 0 ? g_list_nth_data (a->wer_darf, i) : NULL;
  if (!neu || neu == a->wer)
    return;
  a->wer = neu;
  if (a->sitzung)
    {
      g_signal_handlers_disconnect_by_data (a->sitzung, a);
      polkit_agent_session_cancel (a->sitzung);
      g_clear_object (&a->sitzung);
    }
  /* die neue Sitzung hat noch nichts gefragt: ein OK jetzt darf nicht sofort etwas an sie schicken */
  a->wartet = a->ok_gedrueckt = FALSE;
  gtk_entry_set_text (GTK_ENTRY (F.feld), "");
  gtk_entry_set_visibility (GTK_ENTRY (F.feld), FALSE);
  gtk_widget_hide (F.hinweis);
  sitzung_starten (a);
}

/* ohne Titelleiste: am freien Platz anfassen und verschieben */
static gboolean
ziehen (GtkWidget *w, GdkEventButton *e, gpointer daten)
{
  (void) daten;
  if (e->type != GDK_BUTTON_PRESS || e->button != GDK_BUTTON_PRIMARY)
    return FALSE;
  gtk_window_begin_move_drag (GTK_WINDOW (w), e->button, (gint) e->x_root, (gint) e->y_root, e->time);
  return TRUE;
}

static void
fenster_bauen (void)
{
  F.fenster = gtk_window_new (GTK_WINDOW_TOPLEVEL);
  GtkWindow *f = GTK_WINDOW (F.fenster);
  gtk_window_set_title (f, _("Passwort"));
  gtk_window_set_icon_name (f, "dialog-password");
  gtk_window_set_resizable (f, FALSE);
  gtk_window_set_position (f, GTK_WIN_POS_CENTER);
  gtk_window_set_type_hint (f, GDK_WINDOW_TYPE_HINT_DIALOG);
  gtk_window_set_keep_above (f, TRUE);
  gtk_window_set_skip_taskbar_hint (f, TRUE);
  gtk_window_stick (f);
  g_signal_connect (f, "delete-event", G_CALLBACK (fenster_schliessen), NULL);
  g_signal_connect (f, "key-press-event", G_CALLBACK (taste), NULL);

  /* Aufbau wie alle Hinweisfenster (mac-kuerzel/dialog.h, von dort kommen auch Farben und Knoepfe):
   * Symbol oben, Text mittig, keine Titelleiste, zwei gleich breite Knoepfe */
  gtk_style_context_add_class (gtk_widget_get_style_context (F.fenster), "boskoop-hinweis");
  GtkWidget *leer = gtk_box_new (GTK_ORIENTATION_HORIZONTAL, 0);
  gtk_style_context_add_class (gtk_widget_get_style_context (leer), "boskoop-leer");
  gtk_window_set_titlebar (f, leer);
  gtk_widget_add_events (F.fenster, GDK_BUTTON_PRESS_MASK);
  g_signal_connect (f, "button-press-event", G_CALLBACK (ziehen), NULL);

  GtkWidget *hoch = gtk_box_new (GTK_ORIENTATION_VERTICAL, 6);
  g_object_set (hoch, "margin", 20, NULL);
  gtk_widget_set_size_request (hoch, BREIT, -1);
  gtk_container_add (GTK_CONTAINER (f), hoch);

  GtkWidget *bild = gtk_image_new_from_icon_name ("dialog-password", GTK_ICON_SIZE_DIALOG);
  gtk_image_set_pixel_size (GTK_IMAGE (bild), 64);
  gtk_widget_set_margin_bottom (bild, 6);
  gtk_box_pack_start (GTK_BOX (hoch), bild, FALSE, FALSE, 0);

  F.kopf = gtk_label_new (NULL);
  F.unter = gtk_label_new (NULL);
  F.hinweis = gtk_label_new (NULL);
  F.feld_zeile = gtk_label_new (NULL);  /* nur sichtbar, wenn etwas anderes als das Passwort gefragt ist */
  GtkWidget *zeilen[] = { F.kopf, F.unter, F.hinweis, F.feld_zeile };
  for (gsize i = 0; i < G_N_ELEMENTS (zeilen); i++)
    {
      gtk_label_set_justify (GTK_LABEL (zeilen[i]), GTK_JUSTIFY_CENTER);
      gtk_label_set_line_wrap (GTK_LABEL (zeilen[i]), TRUE);
      gtk_label_set_line_wrap_mode (GTK_LABEL (zeilen[i]), PANGO_WRAP_WORD_CHAR);
      gtk_label_set_max_width_chars (GTK_LABEL (zeilen[i]), 1);  /* die Breite gibt der Kasten vor */
      gtk_style_context_add_class (gtk_widget_get_style_context (zeilen[i]),
                                   i == 0 ? "boskoop-hinweis-kopf" : "boskoop-hinweis-text");
    }
  gtk_box_pack_start (GTK_BOX (hoch), F.kopf, FALSE, FALSE, 0);
  gtk_box_pack_start (GTK_BOX (hoch), F.unter, FALSE, FALSE, 0);

  F.name = gtk_box_new (GTK_ORIENTATION_HORIZONTAL, 0);
  gtk_widget_set_margin_top (F.name, 8);
  gtk_box_pack_start (GTK_BOX (hoch), F.name, FALSE, FALSE, 0);

  F.feld = gtk_entry_new ();
  gtk_entry_set_visibility (GTK_ENTRY (F.feld), FALSE);
  gtk_entry_set_input_purpose (GTK_ENTRY (F.feld), GTK_INPUT_PURPOSE_PASSWORD);
  gtk_entry_set_activates_default (GTK_ENTRY (F.feld), TRUE);
  gtk_entry_set_width_chars (GTK_ENTRY (F.feld), 1);  /* fuellt die Breite */
  gtk_widget_set_margin_top (F.feld, 8);
  gtk_widget_set_margin_top (F.feld_zeile, 8);
  gtk_box_pack_start (GTK_BOX (hoch), F.feld_zeile, FALSE, FALSE, 0);
  gtk_box_pack_start (GTK_BOX (hoch), F.feld, FALSE, FALSE, 0);

  gtk_box_pack_start (GTK_BOX (hoch), F.hinweis, FALSE, FALSE, 0);

  GtkWidget *knoepfe = gtk_box_new (GTK_ORIENTATION_HORIZONTAL, 8);
  gtk_style_context_add_class (gtk_widget_get_style_context (knoepfe), "dialog-action-area");
  gtk_box_set_homogeneous (GTK_BOX (knoepfe), TRUE);
  gtk_widget_set_margin_top (knoepfe, 10);
  F.abbrechen = gtk_button_new_with_label (_("Abbrechen"));
  F.ok = gtk_button_new_with_label (_("OK"));
  gtk_style_context_add_class (gtk_widget_get_style_context (F.ok), "suggested-action");
  gtk_widget_set_can_default (F.ok, TRUE);
  g_signal_connect (F.abbrechen, "clicked", G_CALLBACK (abbrechen_geklickt), NULL);
  g_signal_connect (F.ok, "clicked", G_CALLBACK (ok_geklickt), NULL);
  gtk_box_pack_start (GTK_BOX (knoepfe), F.abbrechen, TRUE, TRUE, 0);
  gtk_box_pack_start (GTK_BOX (knoepfe), F.ok, TRUE, TRUE, 0);
  gtk_box_pack_start (GTK_BOX (hoch), knoepfe, FALSE, FALSE, 0);

  gtk_widget_show_all (hoch);
  gtk_widget_hide (F.feld_zeile);
  gtk_widget_hide (F.hinweis);
  gtk_widget_grab_default (F.ok);
}

static void
hinweis_zeigen (const char *text, gboolean fehler)
{
  char *sicher = g_markup_escape_text (text, -1);
  char *mit = fehler ? g_strdup_printf ("<span foreground=\"#e5484d\">%s</span>", sicher) : g_strdup (sicher);
  gtk_label_set_markup (GTK_LABEL (F.hinweis), mit);
  gtk_widget_show (F.hinweis);
  g_free (mit);
  g_free (sicher);
}

/* Fenster fuer die aktuelle Anfrage fuellen und zeigen */
static void
fenster_zeigen (Anfrage *a)
{
  if (!F.fenster)
    fenster_bauen ();
  char *kopf, *unter;
  texte (a, &kopf, &unter);
  char *fett = g_markup_printf_escaped ("<span weight=\"bold\" size=\"large\">%s</span>", kopf);  /* fett auch ohne das GTK-Modul */
  gtk_label_set_markup (GTK_LABEL (F.kopf), fett);
  gtk_label_set_text (GTK_LABEL (F.unter), unter);
  /* fuer Neugierige und fuer Fehlerberichte: was polkit wirklich fragt */
  char *genau = g_strdup_printf ("%s\n%s", a->meldung ? a->meldung : "", a->aktion);
  gtk_widget_set_tooltip_text (F.kopf, genau);
  g_free (genau);
  g_free (fett);
  g_free (kopf);
  g_free (unter);

  /* Name nur, wenn nicht das eigene Passwort gefragt ist */
  if (F.wahl)
    {
      gtk_widget_destroy (F.wahl);
      F.wahl = NULL;
    }
  gboolean zeigen = !bin_ich (a->wer);
  if (zeigen)
    {
      if (a->wer_darf->next)
        {
          F.wahl = gtk_combo_box_text_new ();
          for (GList *l = a->wer_darf; l; l = l->next)
            {
              char *n = anzeigename (l->data);
              gtk_combo_box_text_append_text (GTK_COMBO_BOX_TEXT (F.wahl), n);
              g_free (n);
            }
          gtk_combo_box_set_active (GTK_COMBO_BOX (F.wahl), g_list_index (a->wer_darf, a->wer));
          g_signal_connect (F.wahl, "changed", G_CALLBACK (anderer_gewaehlt), NULL);
        }
      else
        {
          char *n = anzeigename (a->wer);
          F.wahl = gtk_label_new (n);
          g_free (n);
        }
      gtk_box_pack_start (GTK_BOX (F.name), F.wahl, TRUE, TRUE, 0);
      gtk_widget_show (F.wahl);
    }
  gtk_widget_set_visible (F.name, zeigen);

  gtk_widget_hide (F.feld_zeile);
  gtk_entry_set_placeholder_text (GTK_ENTRY (F.feld), _("Passwort"));
  gtk_entry_set_text (GTK_ENTRY (F.feld), "");
  gtk_entry_set_visibility (GTK_ENTRY (F.feld), FALSE);
  gtk_widget_hide (F.hinweis);
  gtk_widget_set_sensitive (F.feld, TRUE);
  gtk_widget_set_sensitive (F.ok, TRUE);
  gtk_window_present (GTK_WINDOW (F.fenster));
  gtk_widget_grab_focus (F.feld);
}

/* ------------------------------------------------------------------ PAM-Sitzung */
static void
pam_fragt (PolkitAgentSession *s, const char *frage, gboolean sichtbar, gpointer daten)
{
  Anfrage *a = daten;
  (void) s;
  /* "Password: " / "Passwort: " von PAM ist unser normales Feld; alles andere (Code, PIN) woertlich zeigen */
  char *klein = g_utf8_strdown (frage ? frage : "", -1);
  if (!g_str_has_prefix (g_strstrip (klein), "passwor"))
    {
      char *f = g_strstrip (g_strdup (frage));
      gtk_label_set_text (GTK_LABEL (F.feld_zeile), f);
      gtk_widget_show (F.feld_zeile);
      gtk_entry_set_placeholder_text (GTK_ENTRY (F.feld), "");
      g_free (f);
    }
  g_free (klein);
  gtk_entry_set_visibility (GTK_ENTRY (F.feld), sichtbar);
  a->wartet = a->gefragt = TRUE;
  if (a->ok_gedrueckt)
    antworten (a);
  else
    eingabe_frei (TRUE);
}

static void
pam_meldet (PolkitAgentSession *s, const char *text, gpointer daten)
{
  (void) s; (void) daten;
  if (text && *text)
    hinweis_zeigen (text, FALSE);
}

static void
pam_fertig (PolkitAgentSession *s, gboolean erlaubt, gpointer daten)
{
  Anfrage *a = daten;
  (void) s;
  if (erlaubt)
    {
      fertig (a, TRUE);
      return;
    }
  /* Ohne jede Frage abgelehnt (Helfer fehlt oder darf nicht, Konto gesperrt): nicht sofort neu starten, das gaebe
   * eine Endlosschleife mit dauerndem Schuetteln. Abbrechen, das aufrufende Programm bekommt "nicht erlaubt". */
  if (!a->gefragt)
    {
      g_printerr ("boskoop-passwort: Anmeldung abgelehnt, ohne nach einem Passwort zu fragen\n");
      fertig (a, FALSE);
      return;
    }
  /* falsches Passwort: schuetteln, Feld leeren, noch einmal fragen */
  g_signal_handlers_disconnect_by_data (a->sitzung, a);
  g_clear_object (&a->sitzung);
  a->wartet = a->ok_gedrueckt = FALSE;
  gtk_entry_set_text (GTK_ENTRY (F.feld), "");
  hinweis_zeigen (_("Das Passwort stimmt nicht. Versuch es noch einmal."), TRUE);
  schuetteln ();
  sitzung_starten (a);
}

static void
sitzung_starten (Anfrage *a)
{
  a->gefragt = FALSE;
  a->sitzung = polkit_agent_session_new (a->wer, a->cookie);
  g_signal_connect (a->sitzung, "request", G_CALLBACK (pam_fragt), a);
  g_signal_connect (a->sitzung, "show-info", G_CALLBACK (pam_meldet), a);
  g_signal_connect (a->sitzung, "show-error", G_CALLBACK (pam_meldet), a);
  g_signal_connect (a->sitzung, "completed", G_CALLBACK (pam_fertig), a);
  polkit_agent_session_initiate (a->sitzung);
}

static void
naechste (void)
{
  static gboolean gtk_da;
  Anfrage *a = g_queue_pop_head (&wartend);
  if (!a)
    return;
  aktuell = a;
  if (!gtk_da && !(gtk_da = gtk_init_check (NULL, NULL)))
    {
      g_printerr ("boskoop-passwort: kein Bildschirm\n");
      fertig (a, FALSE);
      return;
    }
  fenster_zeigen (a);
  sitzung_starten (a);
}

/* ------------------------------------------------------------------ polkit ruft */
static gboolean
abbruch_spaeter (gpointer daten)
{
  /* nur, wenn es die Anfrage noch gibt */
  if (daten == aktuell || g_queue_find (&wartend, daten))
    fertig (daten, FALSE);
  return G_SOURCE_REMOVE;
}

static void
abbruch_von_polkit (GCancellable *c, gpointer daten)
{
  (void) c;
  g_idle_add (abbruch_spaeter, daten);   /* nicht hier: der Aufruf haelt die Sperre des Abbruch-Objekts */
}

typedef struct { PolkitAgentListener eltern; } Agent;
typedef struct { PolkitAgentListenerClass eltern; } AgentClass;
G_DEFINE_TYPE (Agent, agent, POLKIT_AGENT_TYPE_LISTENER)

static void
agent_anfrage (PolkitAgentListener *listener, const gchar *aktion, const gchar *meldung, const gchar *symbol,
               PolkitDetails *details, const gchar *cookie, GList *wer_darf, GCancellable *abbruch,
               GAsyncReadyCallback rueckruf, gpointer daten)
{
  (void) symbol;
  Anfrage *a = g_new0 (Anfrage, 1);
  a->task = g_task_new (listener, NULL, rueckruf, daten);
  if (!wer_darf)
    {
      g_task_return_new_error (a->task, POLKIT_ERROR, POLKIT_ERROR_FAILED, "Niemand darf das erlauben");
      anfrage_frei (a);
      return;
    }
  a->aktion = g_strdup (aktion ? aktion : "");
  a->meldung = g_strdup (meldung);
  a->cookie = g_strdup (cookie);
  a->details = details ? g_object_ref (details) : NULL;
  for (GList *l = wer_darf; l; l = l->next)
    a->wer_darf = g_list_append (a->wer_darf, g_object_ref (l->data));
  a->wer = a->wer_darf->data;
  for (GList *l = a->wer_darf; l; l = l->next)
    if (bin_ich (l->data))
      a->wer = l->data;
  if (abbruch)
    {
      a->abbruch = g_object_ref (abbruch);
      a->abbruch_id = g_signal_connect (abbruch, "cancelled", G_CALLBACK (abbruch_von_polkit), a);
    }
  g_queue_push_tail (&wartend, a);
  if (!aktuell)
    naechste ();
}

static gboolean
agent_anfrage_ende (PolkitAgentListener *listener, GAsyncResult *ergebnis, GError **fehler)
{
  (void) listener;
  return g_task_propagate_boolean (G_TASK (ergebnis), fehler);
}

static void
agent_init (Agent *a)
{
  (void) a;
}

static void
agent_class_init (AgentClass *k)
{
  POLKIT_AGENT_LISTENER_CLASS (k)->initiate_authentication = agent_anfrage;
  POLKIT_AGENT_LISTENER_CLASS (k)->initiate_authentication_finish = agent_anfrage_ende;
}

/* ------------------------------------------------------------------ Start */
/* Mints Agent laeuft schon (sein Autostart war schneller)? Dann uebernehmen: nur einer kann angemeldet sein. */
static void
andere_beenden (void)
{
  static const char *namen[] = { "polkit-gnome-authentication-agent-1", "polkit-mate-authentication-agent-1", NULL };
  GDir *proc = g_dir_open ("/proc", 0, NULL);
  const char *n;
  while (proc && (n = g_dir_read_name (proc)))
    {
      if (strspn (n, "0123456789") != strlen (n) || atoi (n) == getpid ())
        continue;
      char *pfad = g_strdup_printf ("/proc/%s/exe", n), *ziel = g_file_read_link (pfad, NULL);
      char *kurz = ziel ? g_path_get_basename (ziel) : NULL;
      /* /proc/PID/exe lesen duerfen wir nur bei eigenen Prozessen: trifft also keine anderen Konten */
      if (kurz && g_strv_contains (namen, kurz))
        kill (atoi (n), SIGTERM);
      g_free (kurz);
      g_free (ziel);
      g_free (pfad);
    }
  if (proc)
    g_dir_close (proc);
}

static gboolean
spaeter_aufraeumen (gpointer daten)
{
  (void) daten;
  andere_beenden ();
  return G_SOURCE_REMOVE;
}

static int
x_weg (Display *d)
{
  (void) d;
  _exit (0);
}

static gboolean
x_meldet (gint fd, GIOCondition was, gpointer daten)
{
  Display *d = daten;
  (void) fd;
  if (was & (G_IO_HUP | G_IO_ERR))
    _exit (0);
  while (XPending (d))      /* bricht die Verbindung ab, ruft Xlib x_weg */
    {
      XEvent e;
      XNextEvent (d, &e);
    }
  return G_SOURCE_CONTINUE;
}

static gboolean
schluss (gpointer schleife)
{
  g_main_loop_quit (schleife);
  return G_SOURCE_REMOVE;
}

int
main (int argc, char **argv)
{
  setlocale (LC_ALL, "");
  bindtextdomain ("boskoop", getenv ("BOSKOOP_LOCALEDIR") ? getenv ("BOSKOOP_LOCALEDIR") : "/usr/share/locale");
  bind_textdomain_codeset ("boskoop", "UTF-8");
  int prozess = argc > 2 && !strcmp (argv[1], "--prozess") ? atoi (argv[2]) : 0;

  /* Mit der Sitzung enden: Ohne Fenster haengt der Agent sonst an nichts, was beim Abmelden verschwindet. */
  Display *d = XOpenDisplay (NULL);
  if (!d)
    {
      g_printerr ("boskoop-passwort: kein Bildschirm\n");
      return 1;
    }
  XSetIOErrorHandler (x_weg);
  g_unix_fd_add (ConnectionNumber (d), G_IO_IN | G_IO_HUP | G_IO_ERR, x_meldet, d);

  GError *fehler = NULL;
  PolkitSubject *fuer = prozess > 0 ? polkit_unix_process_new_for_owner (prozess, 0, getuid ())
                                    : polkit_unix_session_new_for_process_sync (getpid (), NULL, &fehler);
  if (!fuer)
    {
      g_printerr ("boskoop-passwort: keine Anmeldesitzung: %s\n", fehler ? fehler->message : "?");
      return 3;
    }
  PolkitAgentListener *agent = g_object_new (agent_get_type (), NULL);
  gpointer angemeldet = NULL;
  for (int versuch = 0; versuch < 12 && !angemeldet; versuch++)
    {
      g_clear_error (&fehler);
      angemeldet = polkit_agent_listener_register (agent, POLKIT_AGENT_REGISTER_FLAGS_NONE, fuer,
                                                   "/at/macfixer/boskoop/Passwort", NULL, &fehler);
      if (!angemeldet)
        {
          if (!prozess)
            andere_beenden ();
          g_usleep (300000);
        }
    }
  if (!angemeldet)
    {
      g_printerr ("boskoop-passwort: Anmelden bei polkit ging nicht: %s\n", fehler ? fehler->message : "?");
      return 3;
    }

  /* Mints Agent, der gleichzeitig gestartet ist und sich nicht mehr anmelden konnte, braucht niemand */
  if (!prozess)
    {
      g_timeout_add_seconds (3, spaeter_aufraeumen, NULL);
      g_timeout_add_seconds (20, spaeter_aufraeumen, NULL);
    }

  GMainLoop *schleife = g_main_loop_new (NULL, FALSE);
  g_unix_signal_add (SIGTERM, schluss, schleife);
  g_unix_signal_add (SIGINT, schluss, schleife);
  g_unix_signal_add (SIGHUP, schluss, schleife);
  g_main_loop_run (schleife);
  polkit_agent_listener_unregister (angemeldet);
  return 0;
}
