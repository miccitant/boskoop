/* Setzling-Stickschreiber: schreibt das boskoop-ISO auf den Stick und liest es zur Kontrolle zurueck.
 *
 * Warum ein eigenes Programm statt dd als Administrator: Ab macOS 10.15 verweigert der Datenschutz (TCC)
 * einem per "do shell script ... with administrator privileges" gestarteten dd das Oeffnen von /dev/rdiskN
 * ("Operation not permitted"), am Mac von Michael (Ventura) so passiert. Apples eigener Weg ist
 * /usr/libexec/authopen: es fragt selbst nach dem Passwort und reicht die geoeffnete Datei (fd) ueber
 * eine Socket-Verbindung zurueck (-stdoutpipe). So machen es auch andere Stick-Schreibprogramme.
 *
 * Aufruf: stickschreiber GERAET ISO STAND [SHA256]
 *   GERAET z. B. /dev/rdisk4, STAND = Datei fuer Fortschrittszeilen:
 *   start | schreibe BYTES | pruefe | fertig ok | fehler GRUND
 * SETZLING_DIREKT=1 (nur Probelauf als root): Geraet direkt oeffnen statt ueber authopen.
 * Gebaut von .github/workflows/setzling.yml (x86_64 + arm64, ab macOS 10.9). */
#include <CommonCrypto/CommonDigest.h>
#include <errno.h>
#include <stdarg.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

#define BLOCK (1024 * 1024)

static FILE *stand;

static void melde(const char *fmt, ...) __attribute__((format(printf, 1, 2)));
static void melde(const char *fmt, ...) {
	va_list ap;
	va_start(ap, fmt); vfprintf(stand, fmt, ap); va_end(ap);
	fputc('\n', stand); fflush(stand);
}

static int fehler(const char *grund, const char *detail) {
	fprintf(stderr, "stickschreiber: %s: %s\n", grund, detail ? detail : "");
	melde("fehler %s", grund);
	return 1;
}

/* Geraet ueber authopen oeffnen (Passwortfenster von macOS), fd ueber SCM_RIGHTS empfangen */
static int oeffne_authopen(const char *geraet, int *abgebrochen) {
	int sv[2];
	*abgebrochen = 0;
	if (socketpair(AF_UNIX, SOCK_STREAM, 0, sv) != 0) return -1;
	pid_t pid = fork();
	if (pid < 0) return -1;
	if (pid == 0) {
		close(sv[0]);
		dup2(sv[1], STDOUT_FILENO);
		char flags[16];
		snprintf(flags, sizeof flags, "%d", O_RDWR);
		execl("/usr/libexec/authopen", "authopen", "-stdoutpipe", "-o", flags, geraet, (char *)NULL);
		_exit(127);
	}
	close(sv[1]);
	char daten[1];
	char ctl[CMSG_SPACE(sizeof(int))];
	struct iovec iov = { daten, sizeof daten };
	struct msghdr msg;
	memset(&msg, 0, sizeof msg);
	msg.msg_iov = &iov; msg.msg_iovlen = 1;
	msg.msg_control = ctl; msg.msg_controllen = sizeof ctl;
	int fd = -1;
	ssize_t r;
	do { r = recvmsg(sv[0], &msg, 0); } while (r < 0 && errno == EINTR);
	if (r > 0) {
		struct cmsghdr *c = CMSG_FIRSTHDR(&msg);
		if (c && c->cmsg_level == SOL_SOCKET && c->cmsg_type == SCM_RIGHTS)
			memcpy(&fd, CMSG_DATA(c), sizeof fd);
	}
	close(sv[0]);
	int status = 0;
	while (waitpid(pid, &status, 0) < 0 && errno == EINTR) { }
	if (fd < 0) {
		/* authopen endet ohne fd: Passwortfenster abgebrochen oder Zugriff verweigert */
		fprintf(stderr, "stickschreiber: authopen Status %d\n", WIFEXITED(status) ? WEXITSTATUS(status) : -1);
		*abgebrochen = 1;
	}
	return fd;
}

static void hex(const unsigned char *d, char *aus) {
	for (int i = 0; i < CC_SHA256_DIGEST_LENGTH; i++) sprintf(aus + 2 * i, "%02x", d[i]);
}

int main(int argc, char **argv) {
	if (argc < 4) { fprintf(stderr, "Aufruf: stickschreiber GERAET ISO STAND [SHA256]\n"); return 2; }
	const char *geraet = argv[1], *iso = argv[2], *soll = argc > 4 ? argv[4] : "";
	stand = fopen(argv[3], "a");
	if (!stand) { perror(argv[3]); return 2; }

	int in = open(iso, O_RDONLY);
	if (in < 0) return fehler("iso", strerror(errno));
	struct stat st;
	if (fstat(in, &st) != 0 || st.st_size <= 0) return fehler("iso", "Groesse");
	long long groesse = st.st_size;

	int out, abgebrochen = 0;
	if (getenv("SETZLING_DIREKT")) out = open(geraet, O_RDWR);
	else out = oeffne_authopen(geraet, &abgebrochen);
	/* kein Zugang: Passwortfenster abgebrochen oder von macOS verweigert (Details auf stderr) */
	if (out < 0) return fehler("zugang", abgebrochen ? "authopen ohne Datei" : strerror(errno));
	melde("start");

	unsigned char *puffer = malloc(BLOCK);
	if (!puffer) return fehler("speicher", NULL);
	CC_SHA256_CTX iso_sha;
	CC_SHA256_Init(&iso_sha);

	/* Schreiben: immer ganze 1-MB-Bloecke (letzter mit Nullen aufgefuellt); ein Rohgeraet nimmt nur ganze Sektoren */
	long long geschrieben = 0;
	time_t zuletzt = 0;
	while (geschrieben < groesse) {
		ssize_t n = 0, r;
		while (n < BLOCK && (r = read(in, puffer + n, BLOCK - n)) > 0) n += r;
		if (n <= 0) return fehler("iso", "Lesefehler");
		CC_SHA256_Update(&iso_sha, puffer, (CC_LONG)n);
		if (n < BLOCK) memset(puffer + n, 0, BLOCK - n);
		ssize_t w = 0;
		while (w < BLOCK) {
			r = write(out, puffer + w, BLOCK - w);
			if (r < 0 && errno == EINTR) continue;
			if (r <= 0) {
				char d[160];
				snprintf(d, sizeof d, "%s (bei %lld Bytes)", strerror(errno), geschrieben);
				return fehler("schreiben", d);
			}
			w += r;
		}
		geschrieben += n;
		if (time(NULL) != zuletzt) { zuletzt = time(NULL); melde("schreibe %lld", geschrieben); }
	}
	fsync(out);
	melde("schreibe %lld", groesse);

	unsigned char d[CC_SHA256_DIGEST_LENGTH];
	char iso_hex[2 * CC_SHA256_DIGEST_LENGTH + 1], stick_hex[2 * CC_SHA256_DIGEST_LENGTH + 1];
	CC_SHA256_Final(d, &iso_sha);
	hex(d, iso_hex);
	if (*soll && strcasecmp(soll, iso_hex) != 0) return fehler("iso", "Pruefsumme der Datei falsch");

	/* Zuruecklesen und vergleichen */
	melde("pruefe");
	if (lseek(out, 0, SEEK_SET) != 0) return fehler("pruefung", strerror(errno));
	CC_SHA256_CTX stick_sha;
	CC_SHA256_Init(&stick_sha);
	long long gelesen = 0;
	while (gelesen < groesse) {
		ssize_t n = 0, r;
		while (n < BLOCK && (r = read(out, puffer + n, BLOCK - n)) > 0) n += r;
		if (n <= 0) return fehler("pruefung", "Lesefehler");
		long long rest = groesse - gelesen;
		CC_SHA256_Update(&stick_sha, puffer, (CC_LONG)(rest < n ? rest : n));
		gelesen += n;
	}
	CC_SHA256_Final(d, &stick_sha);
	hex(d, stick_hex);
	close(out);
	if (strcmp(iso_hex, stick_hex) != 0) {
		fprintf(stderr, "stickschreiber: ISO %s, Stick %s\n", iso_hex, stick_hex);
		melde("fehler pruefung");
		return 1;
	}
	melde("fertig ok");
	return 0;
}
