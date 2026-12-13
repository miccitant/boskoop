/* Setzling-Starter: ein kleines echtes Programm vor dem Skript Resources/setzling.sh.
 * Es startet bash als Kindprozess und wartet. So bleibt Setzling.app der "verantwortliche" Prozess:
 * macOS fragt dann (App-Verwaltung, Ordnerzugriff) nach "Setzling" statt nach "bash".
 * Gebaut von .github/workflows/setzling.yml (x86_64 + arm64, ab macOS 10.9). */
#include <spawn.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/wait.h>
#include <libgen.h>
#include <limits.h>
#include <mach-o/dyld.h>

extern char **environ;

int main(int argc, char **argv) {
	char pfad[PATH_MAX], echt[PATH_MAX], skript[PATH_MAX];
	uint32_t n = sizeof pfad;
	if (_NSGetExecutablePath(pfad, &n) != 0 || !realpath(pfad, echt)) return 1;
	/* .../Setzling.app/Contents/MacOS/Setzling -> .../Contents/Resources/setzling.sh */
	snprintf(skript, sizeof skript, "%s/../Resources/setzling.sh", dirname(echt));
	char *args[] = { "/bin/bash", skript, NULL };
	pid_t pid;
	if (posix_spawn(&pid, "/bin/bash", NULL, NULL, args, environ) != 0) { perror("posix_spawn"); return 1; }
	int status = 0;
	while (waitpid(pid, &status, 0) < 0) { }
	return WIFEXITED(status) ? WEXITSTATUS(status) : 1;
}
