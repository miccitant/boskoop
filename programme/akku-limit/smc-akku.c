/*
 * smc-akku: Ladelimit (SMC-Schluessel BCLM) auf Intel-MacBooks lesen/setzen.
 * Protokoll wie im Linux-Treiber drivers/hwmon/applesmc.c (Port 0x300/0x304).
 *
 *   sudo ./smc-akku info      -> zeigt, ob BCLM existiert und den Wert
 *   sudo ./smc-akku set 80    -> setzt das Ladelimit auf 80 %
 *   sudo ./smc-akku set 100   -> zurueck auf normal
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <sys/io.h>

#define DATA_PORT 0x300
#define CMD_PORT  0x304
#define CMD_READ  0x10
#define CMD_WRITE 0x11
#define CMD_TYPE  0x13

#define ST_AWAIT  0x01
#define ST_IBCL   0x02
#define ST_BUSY   0x04

static int wait_status(unsigned char val, unsigned char mask)
{
	unsigned us = 8;
	for (int i = 0; i < 24; i++) {
		if ((inb(CMD_PORT) & mask) == val)
			return 0;
		usleep(us);
		if (us < 2000) us <<= 1;
	}
	return -1;
}

static int send_byte(unsigned char b, unsigned short port)
{
	if (wait_status(0, ST_IBCL)) return -1;
	if (wait_status(ST_BUSY, ST_BUSY)) return -1;
	outb(b, port);
	return 0;
}

static int send_cmd(unsigned char cmd)
{
	if (wait_status(0, ST_IBCL)) return -1;
	outb(cmd, CMD_PORT);
	return 0;
}

static int smc_idle(void)
{
	unsigned char st = inb(CMD_PORT);
	if (!(st & ST_BUSY)) return 0;
	/* Rest einer alten Antwort wegraeumen */
	for (int i = 0; i < 16; i++) {
		inb(DATA_PORT);
		usleep(10);
		if (!(inb(CMD_PORT) & ST_BUSY)) return 0;
	}
	return wait_status(0, ST_BUSY);
}

static int smc_xfer(unsigned char cmd, const char *key, unsigned char *buf, int len, int write)
{
	if (smc_idle()) return -1;
	if (send_cmd(cmd)) return -2;
	for (int i = 0; i < 4; i++)
		if (send_byte(key[i], DATA_PORT)) return -3;
	if (send_byte(len, DATA_PORT)) return -4;
	for (int i = 0; i < len; i++) {
		if (write) {
			if (send_byte(buf[i], DATA_PORT)) return -5;
		} else {
			if (wait_status(ST_AWAIT | ST_BUSY, ST_AWAIT | ST_BUSY)) return -6;
			buf[i] = inb(DATA_PORT);
		}
	}
	if (!write) {
		for (int i = 0; i < 16; i++) {
			usleep(10);
			if (!(inb(CMD_PORT) & ST_AWAIT)) break;
			inb(DATA_PORT);
		}
	}
	return wait_status(0, ST_BUSY) ? -7 : 0;
}

static int key_info(const char *key, int *len, char type[5])
{
	unsigned char b[6];
	if (smc_xfer(CMD_TYPE, key, b, 6, 0)) return -1;
	*len = b[0];
	memcpy(type, b + 1, 4);
	type[4] = 0;
	return (*len > 0 && *len <= 32) ? 0 : -1;
}

static void show(const char *key)
{
	int len; char type[5]; unsigned char v[32];
	if (key_info(key, &len, type)) {
		printf("%s: nicht vorhanden\n", key);
		return;
	}
	if (smc_xfer(CMD_READ, key, v, len, 0)) {
		printf("%s: vorhanden (Typ %s, %d Byte), Lesen fehlgeschlagen\n", key, type, len);
		return;
	}
	printf("%s: vorhanden (Typ %s, %d Byte), Wert:", key, type, len);
	for (int i = 0; i < len; i++) printf(" %02x", v[i]);
	printf("  (= %d)\n", v[0]);
}

int main(int argc, char **argv)
{
	if (argc < 2) {
		fprintf(stderr, "Benutzung: %s info | set <50-100>\n", argv[0]);
		return 1;
	}
	if (ioperm(DATA_PORT, 0x10, 1)) {
		perror("ioperm (mit sudo starten)");
		return 1;
	}
	if (!strcmp(argv[1], "info")) {
		show("BCLM");
		show("CHWA");
		show("BFCL");
		return 0;
	}
	if (!strcmp(argv[1], "set") && argc == 3) {
		int p = atoi(argv[2]);
		int len; char type[5];
		if (p < 50 || p > 100) { fprintf(stderr, "Wert 50-100\n"); return 1; }
		if (key_info("BCLM", &len, type) || len != 1) {
			fprintf(stderr, "BCLM gibt es auf diesem Mac nicht. Nichts geaendert.\n");
			return 2;
		}
		unsigned char v = (unsigned char)p;
		if (smc_xfer(CMD_WRITE, "BCLM", &v, 1, 1)) {
			fprintf(stderr, "Schreiben fehlgeschlagen.\n");
			return 3;
		}
		/* BFCL (Ladeanzeige "voll") knapp unter das Limit setzen, damit
		 * die MagSafe-LED gruen wird; bei 100 zurueck auf Apple-Standard 95 */
		if (!key_info("BFCL", &len, type) && len == 1) {
			unsigned char f = (p >= 100) ? 95 : (unsigned char)(p - 2);
			smc_xfer(CMD_WRITE, "BFCL", &f, 1, 1);
		}
		show("BCLM");
		show("BFCL");
		return 0;
	}
	fprintf(stderr, "Unbekannter Befehl\n");
	return 1;
}
