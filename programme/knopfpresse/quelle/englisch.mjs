#!/usr/bin/env node
// Übersetzt die Texte in web/*.js und index.html: aus englisch.txt und den Quellen wird web/en.json, eine Liste
// genauer Stellen je Datei. Das Programm setzt sie beim Laden ein (knopfpresse/app.py), die Quellen bleiben deutsch.
// Braucht nur beim Entwickeln Node und das Paket acorn:  NODE_PATH=…/node_modules node quelle/englisch.mjs
import { createRequire } from 'module';
import { createHash } from 'crypto';
import fs from 'fs';
import path from 'path';
const acorn = createRequire(process.env.NODE_PATH ? path.join(process.env.NODE_PATH, 'x.js') : import.meta.url)('acorn');
const H = path.dirname(new URL(import.meta.url).pathname), W = path.join(H, '..', 'web');
const buch = new Map(), genau = {}, um = s => s.replaceAll('\\n', '\n');
for (const z of fs.readFileSync(path.join(H, 'englisch.txt'), 'utf8').split('\n')) {
  if (!z.trim() || z.startsWith('# ')) continue;
  const g = /^@([\w.]+): (.*) => (.*)$/.exec(z); if (g) { (genau[g[1]] ||= []).push([g[2], g[3]]); continue; }
  const t = z.includes(' == ') ? ' == ' : ' = ', i = z.indexOf(t), d = um(z.slice(0, i)), e = um(z.slice(i + t.length)); if (i < 0) throw Error('Zeile ohne " = ": ' + z);
  if (buch.has(d) && buch.get(d) !== e) throw Error('doppelt: ' + d); buch.set(d, e);
}
const DEUTSCH = /[äöüßÄÖÜ„“]|\b(der|die|das|ein|eine|und|nicht|dein|deine|mit|von|ist|kein|keine|zum|aus|bei|für|Icons? [a-z]+en)\b|^[A-ZÄÖÜ][a-zäöüß]{3,}$/, EGAL = new Set(['und', 'Thunar', 'Tab', 'Escape', 'Enter', 'None', 'Ändere dieses Icon: ', 'Wunsch: ', 'keine']);
const js = s => JSON.stringify(s).slice(1, -1), tpl = s => s.replace(/[\\`]|\$\{/g, '\\$&').replaceAll('\n', '\\n');
const aus = {}, benutzt = new Set(), fehlt = new Set();
for (const f of fs.readdirSync(W).filter(f => /\.(js|html)$/.test(f)).sort()) {
  const src = fs.readFileSync(path.join(W, f), 'utf8'), st = []; if (/[\u{10000}-\u{10ffff}]/u.test(src)) throw Error(f + ': Zeichen außerhalb der BMP');
  for (const [a, n] of genau[f] || []) { let i = -1, da = 0; while ((i = src.indexOf(a, i + 1)) >= 0) { st.push([i, i + a.length, n]); da++; } if (!da) throw Error(f + ': Stelle nicht gefunden: ' + a); }
  const frei = (a, b) => !st.some(q => q[0] < b && a < q[1]);
  const geh = (n, e, k) => {
    if (n.type === 'Literal' && typeof n.value === 'string' && frei(n.start, n.end)) {
      const kl = e?.type === 'Property' && e.value === n && ['className', 'id', 'type', 'htmlFor', 'name', 'form', 'material'].includes(e.key.name ?? e.key.value) && !/[ A-ZÄÖÜäöü]/.test(n.value);
      if (!(e?.type === 'Property' && k === 'key') && e?.type !== 'MemberExpression' && !kl) { if (buch.has(n.value)) { benutzt.add(n.value); if (buch.get(n.value) !== n.value) st.push([n.start, n.end, src[n.start] === "'" ? "'" + js(buch.get(n.value)).replaceAll('\\"', '"').replaceAll("'", "\\'") + "'" : JSON.stringify(buch.get(n.value))]); } else if (DEUTSCH.test(n.value) && !EGAL.has(n.value) && n.value.length < 600) fehlt.add(f + ': ' + n.value); }
    } else if (n.type === 'TemplateLiteral' && frei(n.start, n.end)) {
      const s = n.quasis.map((q, i) => q.value.cooked + (i < n.expressions.length ? `{${i}}` : '')).join('');
      if (buch.has(s)) {   // nur die Textstücke tauschen; die Reihenfolge der eingesetzten Werte muss gleich bleiben
        benutzt.add(s); const t = buch.get(s).split(/\{\d\}/), r = [...buch.get(s).matchAll(/\{(\d)\}/g)].map(m => +m[1]); if (r.some((v, i) => v !== i) || r.length !== n.expressions.length) throw Error('Reihenfolge der Werte: ' + s);
        n.quasis.forEach((q, i) => st.push([q.start, q.end, tpl(t[i])]));
      } else if (DEUTSCH.test(s.replace(/\{\d\}/g, ' ')) && s.length < 600 && f !== 'beispiele.js' && !/^(neu\(|"use strict"|<text class="k")/.test(s)) fehlt.add(f + ': ' + s);
    }
    for (const [kk, v] of Object.entries(n)) for (const x of Array.isArray(v) ? v : [v]) if (x && typeof x.type === 'string' && x !== n) geh(x, n, kk);
  };
  if (f.endsWith('.js')) geh(acorn.parse(src, { ecmaVersion: 'latest', sourceType: 'script' }));
  st.sort((a, b) => a[0] - b[0]); let e = 0, neu = ''; for (const [a, b, n] of st) { neu += src.slice(e, a) + n; e = b; } neu += src.slice(e);
  if (f.endsWith('.js')) acorn.parse(neu, { ecmaVersion: 'latest', sourceType: 'script' });
  if (st.length) aus[f] = { sha256: createHash('sha256').update(src).digest('hex'), stellen: st };
}
if (fehlt.size) console.log('Ohne Übersetzung:\n  ' + [...fehlt].map(s => s.replaceAll('\n', '\\n')).join('\n  '));
const alt = [...buch.keys()].filter(k => !benutzt.has(k)); if (alt.length) console.log('Unbenutzt:\n  ' + alt.map(s => s.replaceAll('\n', '\\n')).join('\n  '));
fs.writeFileSync(path.join(W, 'en.json'), JSON.stringify(aus, null, 0).replaceAll('],[', '],\n[') + '\n');
console.log(Object.values(aus).reduce((s, q) => s + q.stellen.length, 0), 'Stellen in web/en.json'); process.exitCode = fehlt.size || alt.length ? 1 : 0;
