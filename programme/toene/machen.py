#!/usr/bin/env python3
"""Rechnet boskoops eigene Toene (keine Aufnahmen, keine Apple-Toene) als WAV, 44,1 kHz, 16 Bit, mono.
  python3 -I machen.py ZIELORDNER     (Standard: ./boskoop-toene)
Das Paket baut sie nach /usr/share/sounds/boskoop/stereo (paket/inhalt.sh).
Alles aus Sinus, Rauschen und Huellkurven; mit festem Zufall, damit jeder Bau dieselben Dateien liefert."""
import math, os, random, struct, sys, wave

R = 44100
Z = sys.argv[1] if len(sys.argv) > 1 else "boskoop-toene"
os.makedirs(Z, exist_ok=True)
rnd = random.Random(20261211)


def schreiben(name, s, laut=0.8):
    m = max(1e-9, max(abs(x) for x in s))
    k = laut / m
    with wave.open(os.path.join(Z, name + ".wav"), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(R)
        w.writeframes(b"".join(struct.pack("<h", int(max(-1, min(1, x * k)) * 32767)) for x in s))


def stille(sek):
    return [0.0] * int(R * sek)


def mischen(*spuren):
    n = max(len(s) for s in spuren)
    return [sum(s[i] if i < len(s) else 0 for s in spuren) for i in range(n)]


def ton(freq, sek, abkling, anschlag=0.003, teile=((1, 1),), gleiten=None):
    """Summe von Teiltoenen (Faktor, Staerke), exponentiell abklingend; gleiten = Zielfrequenz."""
    n = int(R * sek); aus = []; ph = [0.0] * len(teile)
    for i in range(n):
        t = i / R
        f = freq if not gleiten else freq + (gleiten - freq) * min(1, t / sek) ** 0.6
        h = min(1, t / anschlag) * math.exp(-t / abkling)
        x = 0
        for j, (fa, st) in enumerate(teile):
            ph[j] += 2 * math.pi * f * fa / R
            x += st * math.sin(ph[j]) * (math.exp(-t / (abkling / (1 + 0.6 * j))) if j else 1)
        aus.append(h * x)
    return aus


def rauschen(sek, abkling, tief=0.15, hoch=0.0, anschlag=0.002):
    """gefiltertes Rauschen: tief = Glaettung (0..1, mehr = dumpfer), hoch = Anteil Hochpass"""
    n = int(R * sek); y = 0; alt = 0; aus = []
    for i in range(n):
        t = i / R
        x = rnd.uniform(-1, 1)
        y = y + (x - y) * (1 - tief)
        v = y - hoch * alt; alt = y
        aus.append(v * min(1, t / anschlag) * math.exp(-t / abkling))
    return aus


def verzoegert(s, sek):
    return stille(sek) + s


# Lautstaerke-Plopp: kurzer, weicher Tropfen nach unten
schreiben("audio-volume-change", ton(1150, 0.09, 0.022, 0.002, ((1, 1), (2, 0.15)), gleiten=650), 0.6)

# Bildschirmfoto: zwei trockene Klicks wie ein Verschluss
klick = lambda: mischen(rauschen(0.04, 0.006, 0.35, 0.5), ton(190, 0.04, 0.01))
schreiben("screen-capture", mischen(klick(), verzoegert(klick(), 0.085)), 0.7)

# Papierkorb leeren: Knistern und Rascheln, dann leiser werdend
korb = []
for k in range(26):
    t0 = 0.6 * (k / 26) ** 1.3 + rnd.uniform(0, 0.02)
    korb.append(verzoegert([x * (1 - k / 32) for x in rauschen(0.05, rnd.uniform(0.004, 0.012), rnd.uniform(0.1, 0.5), 0.6)], t0))
korb.append([x * 0.35 for x in rauschen(0.7, 0.25, 0.7, 0.2, 0.05)])
schreiben("trash-empty", mischen(*korb), 0.6)

# In den Papierkorb legen: kurzes Knuellen (ein paar trockene Knackser, dicht hintereinander)
knuell = []
for k in range(9):
    t0 = 0.16 * (k / 9) + rnd.uniform(0, 0.012)
    knuell.append(verzoegert([x * (1 - k / 14) for x in rauschen(0.035, rnd.uniform(0.003, 0.008), rnd.uniform(0.2, 0.6), 0.5)], t0))
knuell.append(verzoegert(ton(150, 0.06, 0.015, 0.002), 0.17))
schreiben("trash-add", mischen(*knuell), 0.5)

# Ladekabel angesteckt: heller, kurzer Doppel-Klang (eigener Ton, steigende Quinte)
glas = ((1, 1), (2.0, 0.25), (3.0, 0.06))
schreiben("power-plug", mischen(ton(1046.5, 0.5, 0.12, 0.003, glas), verzoegert(ton(1568.0, 0.6, 0.16, 0.003, glas), 0.075)), 0.4)

# Startton: weicher, voller F-Dur-Klang mit langsamem Ausklingen (eigener Akkord)
teile = ((1, 1), (2, 0.35), (3, 0.12), (4, 0.05))
akkord = [ton(f * d, 3.2, 1.1, 0.03, teile) for f in (87.31, 174.61, 220.0, 261.63, 349.23) for d in (0.998, 1.002)]
schreiben("desktop-login", mischen(*akkord), 0.55)

# Hinweistoene zum Auswaehlen (Systemeinstellungen > Ton)
schreiben("hinweis-tropfen", ton(620, 0.25, 0.05, 0.002, ((1, 1), (2, 0.1)), gleiten=1500), 0.6)
schreiben("hinweis-pling", ton(1568, 0.7, 0.16, 0.002, ((1, 1), (2.76, 0.25), (5.4, 0.08))), 0.55)
schreiben("hinweis-holz", mischen(ton(880, 0.12, 0.018, 0.001, ((1, 1), (2.3, 0.4))), rauschen(0.02, 0.003, 0.2, 0.5)), 0.6)
schreiben("hinweis-kling", mischen(ton(880, 0.6, 0.15, 0.003, ((1, 1), (3, 0.08))), verzoegert(ton(1318.5, 0.6, 0.17, 0.003, ((1, 1), (3, 0.08))), 0.09)), 0.55)
schreiben("hinweis-blubb", mischen(ton(300, 0.12, 0.03, 0.003, gleiten=520), verzoegert(ton(360, 0.12, 0.03, 0.003, gleiten=620), 0.07)), 0.6)
schreiben("hinweis-glocke", ton(988, 1.4, 0.45, 0.002, ((1, 1), (2.0, 0.5), (2.76, 0.3), (5.4, 0.1), (8.9, 0.04))), 0.5)
schreiben("hinweis-ton", ton(660, 0.22, 0.09, 0.006, ((1, 1), (2, 0.08))), 0.5)
# Hinweiston ab Werk: Tropfen (pro Konto waehlbar mit boskoop-ton --hinweis)
for n in ("bell", "dialog-warning", "dialog-error"):
    z = os.path.join(Z, n + ".wav")
    if os.path.lexists(z):
        os.remove(z)
    os.symlink("hinweis-tropfen.wav", z)
print("Toene in", Z)
