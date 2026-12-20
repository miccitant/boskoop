/* Prueft das Passwortfeld von boskoop-passwort ohne polkit und ohne root: die vier Aufrufe an polkit werden hier
 * ersetzt (ein Programm geht mit eigenen Funktionen vor der Bibliothek), alles andere ist der echte Code.
 * Start ueber pruefen-feld.sh (Xvfb, abgeschottet). */
#define main boskoop_passwort_main
#include "boskoop-passwort.c"
#undef main

static char gesendet[256];
static int gestartet;

void
polkit_agent_session_response (PolkitAgentSession *s, const gchar *antwort)
{
  (void) s;
  g_strlcpy (gesendet, antwort, sizeof gesendet);
}

PolkitAgentSession *
polkit_agent_session_new (PolkitIdentity *wer, const gchar *cookie)
{
  (void) wer; (void) cookie;
  return g_object_new (POLKIT_AGENT_TYPE_SESSION, NULL);
}

void
polkit_agent_session_initiate (PolkitAgentSession *s)
{
  (void) s;
  gestartet++;
}

void
polkit_agent_session_cancel (PolkitAgentSession *s)
{
  (void) s;
}

static int fehler;

static void
pruef (const char *name, gboolean ok)
{
  printf ("  %s  %s\n", ok ? "ok    " : "FEHLER", name);
  if (!ok)
    fehler = 1;
}

static Anfrage *
neue_anfrage (void)
{
  Anfrage *a = g_new0 (Anfrage, 1);
  a->task = g_task_new (NULL, NULL, NULL, NULL);
  aktuell = a;
  sitzung_starten (a);
  return a;
}

int
main (int argc, char **argv)
{
  Anfrage *a;
  int vorher;

  gtk_init (&argc, &argv);
  fenster_bauen ();

  /* 1. Passwort gesendet, dann fragt PAM noch etwas Sichtbares (Code): das Passwort darf nicht dastehen */
  a = neue_anfrage ();
  gtk_entry_set_text (GTK_ENTRY (F.feld), "geheim-123");
  pam_fragt (a->sitzung, "Password: ", FALSE, a);
  ok_geklickt (NULL, NULL);
  pruef ("das Passwort geht an PAM", g_strcmp0 (gesendet, "geheim-123") == 0);
  pam_fragt (a->sitzung, "Bestaetigungscode:", TRUE, a);
  pruef ("zweite, sichtbare Frage: Feld ist leer", g_strcmp0 (gtk_entry_get_text (GTK_ENTRY (F.feld)), "") == 0);
  fertig (a, TRUE);

  /* 2. falsches Passwort nach einer Frage: wie bisher noch einmal fragen */
  a = neue_anfrage ();
  pam_fragt (a->sitzung, "Password: ", FALSE, a);
  vorher = gestartet;
  pam_fertig (a->sitzung, FALSE, a);
  pruef ("falsches Passwort: neue Sitzung, noch einmal fragen", gestartet == vorher + 1 && aktuell == a);
  fertig (a, FALSE);

  /* 3. abgelehnt, ohne je gefragt zu haben: nicht endlos neu starten, sondern aufhoeren */
  a = neue_anfrage ();
  vorher = gestartet;
  pam_fertig (a->sitzung, FALSE, a);
  pruef ("ohne Frage abgelehnt: kein Neustart (keine Endlosschleife)", gestartet == vorher && aktuell == NULL);

  /* 4. anderes Konto gewaehlt, nachdem PAM schon gefragt hatte: OK schickt nichts, bevor die neue Sitzung fragt */
  a = neue_anfrage ();
  a->wer_darf = g_list_append (g_list_append (NULL, polkit_unix_user_new (1000)), polkit_unix_user_new (1001));
  a->wer = a->wer_darf->data;
  F.wahl = gtk_combo_box_text_new ();
  gtk_combo_box_text_append_text (GTK_COMBO_BOX_TEXT (F.wahl), "eins");
  gtk_combo_box_text_append_text (GTK_COMBO_BOX_TEXT (F.wahl), "zwei");
  pam_fragt (a->sitzung, "Password: ", FALSE, a);
  gtk_combo_box_set_active (GTK_COMBO_BOX (F.wahl), 1);
  anderer_gewaehlt (GTK_COMBO_BOX (F.wahl), NULL);
  gesendet[0] = 0;
  gtk_entry_set_text (GTK_ENTRY (F.feld), "fuer-konto-zwei");
  ok_geklickt (NULL, NULL);
  pruef ("Kontowechsel: OK wartet auf die Frage der neuen Sitzung", gesendet[0] == 0);
  pam_fragt (a->sitzung, "Password: ", FALSE, a);
  pruef ("... und schickt dann das Passwort", g_strcmp0 (gesendet, "fuer-konto-zwei") == 0);
  fertig (a, FALSE);

  printf (fehler ? "Es gab Fehler.\n" : "Alles in Ordnung.\n");
  return fehler;
}
