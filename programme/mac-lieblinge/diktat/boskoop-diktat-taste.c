/* boskoop-diktat-taste: zweimal kurz die fn-Taste druecken startet (und beendet) das Diktieren, wie am Mac.
 * Liest die Tastaturen direkt (/dev/input, Rechte gibt die udev-Regel uaccess der angemeldeten Person),
 * auch die virtuelle Tastatur von Toshy.  Schlaeft, solange keine Taste gedrueckt wird.
 * Danach startet:  boskoop-diktat umschalten
 * Bauen: cc -O2 -o boskoop-diktat-taste boskoop-diktat-taste.c */
#include <dirent.h>
#include <fcntl.h>
#include <linux/input.h>
#include <poll.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/inotify.h>
#include <sys/ioctl.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

#define MAX_GERAETE 32
#define ABSTAND_MS 450      /* so schnell muss das zweite Druecken kommen */
#define KURZ_MS 350         /* so kurz darf fn gehalten werden */

static struct pollfd pf[MAX_GERAETE + 1];
static int anzahl;

#define BIT(feld, n) ((feld)[(n) / 8] & (1 << ((n) % 8)))

static long ms (struct timeval t) { return t.tv_sec * 1000L + t.tv_usec / 1000; }

static void
geraete_suchen (void)
{
  for (int i = 1; i <= anzahl; i++) close (pf[i].fd);
  anzahl = 0;
  DIR *d = opendir ("/dev/input");
  struct dirent *e;
  while (d && (e = readdir (d)) && anzahl < MAX_GERAETE)
    {
      if (strncmp (e->d_name, "event", 5)) continue;
      char p[300];
      snprintf (p, sizeof p, "/dev/input/%s", e->d_name);
      int fd = open (p, O_RDONLY | O_NONBLOCK | O_CLOEXEC);
      if (fd < 0) continue;
      unsigned char tasten[KEY_MAX / 8 + 1] = { 0 };
      if (ioctl (fd, EVIOCGBIT (EV_KEY, sizeof tasten), tasten) < 0 || !BIT (tasten, KEY_FN))
        { close (fd); continue; }
      anzahl++;
      pf[anzahl].fd = fd;
      pf[anzahl].events = POLLIN;
    }
  if (d) closedir (d);
}

static void
starten (void)
{
  pid_t p = fork ();
  if (p == 0)
    {
      setsid ();
      execlp ("boskoop-diktat", "boskoop-diktat", "umschalten", (char *) NULL);
      _exit (127);
    }
}

int
main (void)
{
  signal (SIGCHLD, SIG_IGN);
  int ino = inotify_init1 (IN_NONBLOCK | IN_CLOEXEC);
  inotify_add_watch (ino, "/dev/input", IN_CREATE | IN_DELETE | IN_ATTRIB);
  pf[0].fd = ino;
  pf[0].events = POLLIN;
  geraete_suchen ();
  long fn_runter = 0, letzter_kurzer = 0, letztes_fn = 0;
  int fn_gedrueckt = 0, andere = 0, letzter_wert = -1;
  for (;;)
    {
      if (poll (pf, anzahl + 1, -1) < 0) continue;
      if (pf[0].revents & POLLIN)
        {
          char puffer[4096];
          while (read (ino, puffer, sizeof puffer) > 0) ;
          usleep (300000);        /* Rechte werden kurz nach dem Anlegen gesetzt */
          geraete_suchen ();
          continue;
        }
      for (int i = 1; i <= anzahl; i++)
        {
          if (pf[i].revents & (POLLERR | POLLHUP)) { geraete_suchen (); break; }
          if (!(pf[i].revents & POLLIN)) continue;
          struct input_event ev;
          while (read (pf[i].fd, &ev, sizeof ev) == sizeof ev)
            {
              if (ev.type != EV_KEY || ev.value == 2) continue;
              long t = ms (ev.time);
              if (ev.code != KEY_FN)
                {
                  if (ev.value == 1) { andere = 1; letzter_kurzer = 0; }
                  continue;
                }
              /* dasselbe fn von zwei Geraeten (echte Tastatur + Toshy) nur einmal zaehlen */
              if (ev.value == letzter_wert && t - letztes_fn < 40) continue;
              letzter_wert = ev.value;
              letztes_fn = t;
              if (ev.value == 1)
                {
                  fn_gedrueckt = 1; andere = 0; fn_runter = t;
                }
              else if (fn_gedrueckt)
                {
                  fn_gedrueckt = 0;
                  if (andere || t - fn_runter > KURZ_MS) { letzter_kurzer = 0; continue; }
                  if (letzter_kurzer && fn_runter - letzter_kurzer < ABSTAND_MS)
                    {
                      letzter_kurzer = 0;
                      starten ();
                    }
                  else
                    letzter_kurzer = t;
                }
            }
        }
    }
}
