#!/usr/bin/env node
// Schreibt ../symbole/*.svg und ../symbole/kalender/1-31.svg neu:  node machen.mjs [Motiv …]
// Motive und Zeichenmotor liegen bei der Knopfpresse, damit ihr Material „Einlegearbeit“ und dieser Satz immer
// dasselbe zeichnen. Nur beim Entwickeln noetig, ohne Zusatzpakete.
import { createRequire } from 'module';
import { fork } from 'child_process';
import { availableParallelism } from 'os';
import { fileURLToPath } from 'url';
import fs from 'fs';
import path from 'path';
const hole = createRequire(import.meta.url), H = path.dirname(fileURLToPath(import.meta.url)), Z = path.join(H, '..', 'symbole');
const web = path.join(H, '..', '..', 'knopfpresse', 'web'), Einlage = hole(path.join(web, 'einlage.js')), Satz = hole(path.join(web, 'einlage-satz.js'));
const alle = Object.keys(Satz).flatMap(n => n === 'kalender' ? Array.from({ length: 31 }, (_, i) => `kalender/${i + 1}`) : [n]);
const zeichne = n => { const [m, tag] = n.split('/'), b = tag ? Satz[m](+tag) : Satz[m](); fs.writeFileSync(path.join(Z, n + '.svg'), Einlage.svg(b, {}, 1) + '\n'); };

if (process.send) { process.on('message', n => { zeichne(n); process.send('fertig'); }); process.send('bereit'); } else {   // jeder Kern zeichnet, was als Naechstes dran ist
  const nur = process.argv.slice(2), offen = alle.filter(n => !nur.length || nur.includes(n) || nur.includes(n.split('/')[0])), zahl = offen.length; if (!zahl) throw Error('kein solches Motiv');
  fs.mkdirSync(path.join(Z, 'kalender'), { recursive: true });
  if (!nur.length) for (const f of fs.readdirSync(Z)) if (f.endsWith('.svg') && !alle.includes(f.slice(0, -4))) fs.rmSync(path.join(Z, f));
  await Promise.all(Array.from({ length: Math.min(availableParallelism(), zahl) }, () => new Promise((ja, nein) => {
    const k = fork(fileURLToPath(import.meta.url)); k.on('message', () => { const n = offen.shift(); if (n) k.send(n); else k.disconnect(); }); k.on('exit', c => c ? nein(Error('Zeichnen abgebrochen')) : ja());
  })));
  console.log(`${zahl} Bilder geschrieben`);
}
