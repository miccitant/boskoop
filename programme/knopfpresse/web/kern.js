// Knopfpresse, der Motor. Laeuft ohne Browser (Node), im Fenster und im Worker.
// Ein Rezept beschreibt ein Icon vollstaendig. svg(rezept) macht daraus das Bild.
// Feld: 128 x 128 Einheiten, ein Modul misst 8. Das SVG rechnet mal 4 (512).
function KernBau() {
const ZEICHEN = '#ox+*=';   // sechs Farbebenen, '.' ist leer

// ---------- Zufall und MD5 (MD5 nur, damit der boskoop-Satz bitgenau gleich herauskommt) ----------
function md5(s) {
  const b = [...new TextEncoder().encode(s)], n = b.length * 8; b.push(128);
  while (b.length % 64 !== 56) b.push(0);
  for (let i = 0; i < 8; i++) b.push(Math.floor(n / 2 ** (8 * i)) & 255);
  const S = [7, 12, 17, 22, 5, 9, 14, 20, 4, 11, 16, 23, 6, 10, 15, 21];
  let h = [0x67452301, 0xefcdab89, 0x98badcfe, 0x10325476];
  for (let o = 0; o < b.length; o += 64) {
    const w = Array.from({ length: 16 }, (_, i) => b[o + i * 4] | b[o + i * 4 + 1] << 8 | b[o + i * 4 + 2] << 16 | b[o + i * 4 + 3] << 24);
    let [a, c, d, e] = h;
    for (let i = 0; i < 64; i++) {
      const r = i >> 4;
      let f = r === 0 ? c & d | ~c & e : r === 1 ? e & c | ~e & d : r === 2 ? c ^ d ^ e : d ^ (c | ~e);
      const g = [i, 5 * i + 1, 3 * i + 5, 7 * i][r] % 16;
      f = f + a + Math.floor(Math.abs(Math.sin(i + 1)) * 4294967296) + w[g] | 0;
      const k = S[r * 4 + i % 4]; a = e; e = d; d = c; c = c + (f << k | f >>> 32 - k) | 0;
    }
    h = [h[0] + a | 0, h[1] + c | 0, h[2] + d | 0, h[3] + e | 0];
  }
  return h[0] & 255;  // nur das erste Byte wird gebraucht
}
function wuerfel(text) {       // fester Zufall: gleicher Text, gleiche Folge
  let h = 1779033703 ^ text.length;
  for (let i = 0; i < text.length; i++) { h = Math.imul(h ^ text.charCodeAt(i), 3432918353); h = h << 13 | h >>> 19; }
  const f = () => { h = h + 0x6D2B79F5 | 0; let t = Math.imul(h ^ h >>> 15, 1 | h); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
  f(); f.normal = () => Math.sqrt(-2 * Math.log(1 - f())) * Math.cos(2 * Math.PI * f());
  return f;
}

// ---------- Farben ----------
const rgb = c => { c = String(c).replace('#', ''); if (c.length === 3) c = [...c].map(z => z + z).join(''); const n = parseInt(c, 16); return isNaN(n) ? [0, 0, 0] : [n >> 16 & 255, n >> 8 & 255, n & 255]; };
const hex = a => '#' + a.map(v => Math.max(0, Math.min(255, Math.round(v))).toString(16).padStart(2, '0')).join('');
const misch = (a, b, t) => { const x = rgb(a), y = rgb(b); return hex(x.map((v, i) => v + (y[i] - v) * t)); };
const hell = (c, t) => t >= 0 ? misch(c, '#ffffff', t) : misch(c, '#000000', -t);
function hsl(h, s, l) { h = (h % 360 + 360) % 360; s /= 100; l /= 100; const k = n => (n + h / 30) % 12, a = s * Math.min(l, 1 - l), f = n => l - a * Math.max(-1, Math.min(k(n) - 3, 9 - k(n), 1)); return hex([f(0), f(8), f(4)].map(v => v * 255)); }
const leucht = c => { const [r, g, b] = rgb(c).map(v => (v /= 255) <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4); return .2126 * r + .7152 * g + .0722 * b; };
const kontrast = (a, b) => { const x = leucht(a), y = leucht(b); return (Math.max(x, y) + .05) / (Math.min(x, y) + .05); };
const farbe = c => /^#[0-9a-f]{3}([0-9a-f]{3})?$/i.test(c) ? c : '#ff00ff';

// ---------- Zellen und Umrisse ----------
const key = (x, y) => x + ',' + y;
function zellen(bild, zeichen) {
  const m = new Map();
  bild.forEach((r, y) => [...r].forEach((c, x) => { if (zeichen.includes(c) && c !== '.') m.set(key(x, y), [x, y]); }));
  return m;
}
function umrisse(z) {  // Randzuege, das Innere liegt rechts; nur ueber Eck beruehrte Zellen bleiben getrennt
  const kanten = new Map(), neu = (a, b) => { const k = key(...a); kanten.has(k) || kanten.set(k, []); kanten.get(k).push([a, b]); };
  const sort = [...z.values()].sort((a, b) => a[0] - b[0] || a[1] - b[1]);
  for (const [x, y] of sort) {
    if (!z.has(key(x, y - 1))) neu([x, y], [x + 1, y]);
    if (!z.has(key(x + 1, y))) neu([x + 1, y], [x + 1, y + 1]);
    if (!z.has(key(x, y + 1))) neu([x + 1, y + 1], [x, y + 1]);
    if (!z.has(key(x - 1, y))) neu([x, y + 1], [x, y]);
  }
  const zuege = [], anf = [...kanten.keys()].map(k => k.split(',').map(Number)).sort((a, b) => a[0] - b[0] || a[1] - b[1]);
  for (const p of anf) while (kanten.has(key(...p))) {
    const l = kanten.get(key(...p)); let e = l.pop(); if (!l.length) kanten.delete(key(...p));
    const zug = [e];
    while (e[1][0] !== zug[0][0][0] || e[1][1] !== zug[0][0][1]) {
      const q = e[1], dx = e[1][0] - e[0][0], dy = e[1][1] - e[0][1], k = kanten.get(key(...q));
      let i = k.findIndex(n => n[1][0] - q[0] === -dy && n[1][1] - q[1] === dx); if (i < 0) i = 0;
      const n = k.splice(i, 1)[0]; if (!k.length) kanten.delete(key(...q));
      zug.push(n); e = n;
    }
    zuege.push(zug);
  }
  return zuege;
}
function laeufe(zug) {
  const l = [];
  for (const [a, b] of zug) {
    const d = [b[0] - a[0], b[1] - a[1]], v = l[l.length - 1];
    if (v && v[0][0] === d[0] && v[0][1] === d[1]) v[2] = b; else l.push([d, a, b]);
  }
  const v = l[l.length - 1];
  if (l.length > 1 && l[0][0][0] === v[0][0] && l[0][0][1] === v[0][1]) { l[0][1] = v[1]; l.pop(); }
  return l;
}

// ---------- Heidis Hand: aus geraden Kanten werden Kanten von Hand (Werte am Button gemessen) ----------
const HAND = { rund: .185, streu: .55, rundMax: .42, kipp: 4.2, welle: .011, beule: .08 };
// l: Liste [Punkt, Punkt] der geraden Kanten eines Zugs. Liefert Punkte fuer eine weiche Kurve.
function vonHand(ecken, M, R, saat) {
  const s = R.hand, f = R.fein || {}, n = ecken.length;
  const K = ecken.map((a, i) => {
    const b = ecken[(i + 1) % n], L = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1e-6, w = wuerfel(saat + '/' + ((a[0] + b[0]) / M).toFixed(1) + '/' + ((a[1] + b[1]) / M).toFixed(1) + (b[0] > a[0] || b[1] > a[1]));
    const kipp = Math.max(-2.2, Math.min(2.2, w.normal())) * HAND.kipp * s * (f.kipp ?? 1) / Math.max(1, Math.sqrt(L / M)) * Math.PI / 180;
    const u = [(b[0] - a[0]) / L, (b[1] - a[1]) / L], c = Math.cos(kipp), q = Math.sin(kipp);
    return { m: [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2], u: [u[0] * c - u[1] * q, u[0] * q + u[1] * c], w };
  });
  const E = K.map((k, i) => {  // Schnitt mit der vorigen Kante
    const v = K[(i + n - 1) % n], D = v.u[0] * k.u[1] - v.u[1] * k.u[0], a = ecken[i];
    if (Math.abs(D) < .2) return a;
    const t = ((k.m[0] - v.m[0]) * k.u[1] - (k.m[1] - v.m[1]) * k.u[0]) / D, p = [v.m[0] + v.u[0] * t, v.m[1] + v.u[1] * t];
    return Math.hypot(p[0] - a[0], p[1] - a[1]) > M * .5 ? a : p;
  });
  const len = E.map((a, i) => { const b = E[(i + 1) % n]; return Math.hypot(b[0] - a[0], b[1] - a[1]); });
  const rad = E.map((a, i) => {
    const w = wuerfel(saat + '|' + (ecken[i][0] / M).toFixed(1) + '|' + (ecken[i][1] / M).toFixed(1));
    let r = Math.exp(Math.log(HAND.rund) + Math.max(-1.8, Math.min(1.8, w.normal())) * HAND.streu);
    r = Math.min(r, HAND.rundMax) * M * s * (f.rund ?? 1) + (R.ecke || 0) * M;
    return Math.min(r, .47 * len[i], .47 * len[(i + n - 1) % n]);
  });
  const pts = [];
  for (let i = 0; i < n; i++) {
    const a = E[i], b = E[(i + 1) % n], v = E[(i + n - 1) % n], r = rad[i], L = len[i], k = K[i], w = k.w;
    const u = [(b[0] - a[0]) / L, (b[1] - a[1]) / L], z = len[(i + n - 1) % n], o = [(v[0] - a[0]) / z, (v[1] - a[1]) / z];
    if (r > .02 * M) {      // Bogen: Beginn, Scheitel, Ende
      const h = .2929;      // Scheitel des Viertelkreises
      pts.push([a[0] + o[0] * r, a[1] + o[1] * r], [a[0] + (o[0] + u[0]) * r * h, a[1] + (o[1] + u[1]) * r * h], [a[0] + u[0] * r, a[1] + u[1] * r]);
    } else pts.push(a.concat(1));
    const r2 = rad[(i + 1) % n], frei = L - r - r2, am = HAND.welle * 1.15 * M * s * (f.welle ?? 1), N = Math.floor(frei / (M * .3));
    if (am > 0 && N > 0) {
      const p1 = w() * 6.28, p2 = w() * 6.28, bu = w() < .08 * L / M * (f.beule ?? 1) ? [r + frei * (.2 + .6 * w()), (w() < .5 ? -1 : 1) * HAND.beule * (.5 + .5 * w()) * M * s] : null;
      for (let j = 1; j <= N; j++) {
        const t = r + frei * j / (N + 1); let q = am * (Math.sin(t / M * 6.28 / 1.35 + p1) + .7 * Math.sin(t / M * 6.28 / .62 + p2));
        if (bu) q += bu[1] * Math.exp(-(((t - bu[0]) / (M * .22)) ** 2));
        q *= Math.min(1, (t - r) / (M * .2), (L - r2 - t) / (M * .2));
        pts.push([a[0] + u[0] * t - u[1] * q, a[1] + u[1] * t + u[0] * q]);
      }
    }
  }
  return pts;
}

const z4 = v => { v = Math.round(v * 400) / 100; return Object.is(v, -0) ? 0 : v; };
const eckig = p => 'M' + p.map(q => z4(q[0]) + ' ' + z4(q[1])).join('L') + 'Z';
function weich(p) {   // Catmull-Rom als Bezier, die Punkte liegen auf der Kurve
  const n = p.length; if (n < 3) return ''; let d = 'M' + z4(p[0][0]) + ' ' + z4(p[0][1]);
  for (let i = 0; i < n; i++) {
    const a = p[(i + n - 1) % n], b = p[i], c = p[(i + 1) % n], e = p[(i + 2) % n], L = Math.hypot(c[0] - b[0], c[1] - b[1]);
    const g = (x, y, s) => { const h = Math.hypot(...s) || 1, k = Math.min(1, L * 2.2 / h) / 6; return z4(x + s[0] * k) + ' ' + z4(y + s[1] * k); };
    d += 'C' + (b[2] ? z4(b[0]) + ' ' + z4(b[1]) : g(b[0], b[1], [c[0] - a[0], c[1] - a[1]])) + ' ' + (c[2] ? z4(c[0]) + ' ' + z4(c[1]) : g(c[0], c[1], [b[0] - e[0], b[1] - e[1]])) + ' ' + z4(c[0]) + ' ' + z4(c[1]);
  }
  return d + 'Z';
}

const DELTA = [-1, 0, 0, 1, 0, 1, -1, 0];
function masse(z, saat, ox, oy, M, R) {   // zusammenhaengende Flaeche -> {d, zuege}
  const zuege = []; let d = '';
  umrisse(z).sort((a, b) => { const m = q => q.reduce((v, e) => e[0][0] < v[0] || e[0][0] === v[0] && e[0][1] < v[1] ? e[0] : v, q[0][0]); const x = m(a), y = m(b); return x[0] - y[0] || x[1] - y[1]; }).forEach((zug, zi) => {
    const l = laeufe(zug), V = R.versatz ?? 1;
    const pos = l.map(([r, a], i) => { const e = V ? DELTA[md5(saat + '/' + zi + '/' + i) % 8] * V : 0; return r[0] ? ['y', oy + a[1] * M - e * r[0]] : ['x', ox + a[0] * M + e * r[1]]; });
    const p = l.map((_, i) => { const a = pos[i], b = pos[(i + 1) % l.length]; return [a[0] === 'x' ? a[1] : b[1], a[0] === 'y' ? a[1] : b[1]]; });
    const h = formen(p, M, R, saat); zuege.push(h.p); d += h.d;
  });
  return { d, zuege };
}
function formen(p, M, R, saat) {
  if (R.hand > 0 || R.ecke > 0) { const h = vonHand(p, M, { ...R, hand: R.hand || 0 }, saat); return { p: h, d: weich(h) }; }
  return { p, d: eckig(p) };
}

// ---------- Formen eines einzelnen Moduls ----------
const vieleck = (n, r, dreh = 0, r2) => Array.from({ length: r2 ? n * 2 : n }, (_, i) => { const a = dreh + i / (r2 ? n * 2 : n) * 2 * Math.PI, q = r2 && i % 2 ? r2 : r; return [Math.sin(a) * q, -Math.cos(a) * q]; });
const MODULFORMEN = {
  quadrat: [[-.5, -.5], [.5, -.5], [.5, .5], [-.5, .5]], kreis: vieleck(16, .5), raute: vieleck(4, .62), dreieck: [[0, -.5], [.52, .45], [-.52, .45]],
  plus: [[-.17, -.5], [.17, -.5], [.17, -.17], [.5, -.17], [.5, .17], [.17, .17], [.17, .5], [-.17, .5], [-.17, .17], [-.5, .17], [-.5, -.17], [-.17, -.17]],
  sechseck: vieleck(6, .56), stern: vieleck(5, .6, 0, .27), blume: Array.from({ length: 24 }, (_, i) => { const a = i / 24 * 2 * Math.PI, r = .4 + .13 * Math.cos(a * 5); return [Math.sin(a) * r, -Math.cos(a) * r]; }),
  tropfen: [[0, -.6], [.22, -.22], [.38, .1], [.3, .38], [0, .5], [-.3, .38], [-.38, .1], [-.22, -.22]],
  strich: [[-.5, -.2], [.5, -.2], [.5, .2], [-.5, .2]], herz: Array.from({ length: 22 }, (_, i) => { const t = i / 22 * 2 * Math.PI; return [16 * Math.sin(t) ** 3 / 32, -(13 * Math.cos(t) - 5 * Math.cos(2 * t) - 2 * Math.cos(3 * t) - Math.cos(4 * t)) / 32]; }),
};
const RUND = new Set(['kreis', 'blume', 'tropfen', 'herz']);
function einzeln(x, y, m, saat, ox, oy, M, R) {
  const form = MODULFORMEN[m.form] ? m.form : MODULFORMEN[R.modulform] ? R.modulform : 'quadrat', g = (m.gross ?? 1) * (1 - (R.spalt || 0)), a = ((m.dreh || 0) + (R.moduldreh || 0)) * Math.PI / 180;
  const cx = ox + (x + .5 + (m.dx || 0)) * M, cy = oy + (y + .5 + (m.dy || 0)) * M; if (!(g > .01)) return null;
  const p = MODULFORMEN[form].map(([u, v]) => [cx + (u * Math.cos(a) - v * Math.sin(a)) * g * M, cy + (u * Math.sin(a) + v * Math.cos(a)) * g * M]);
  if (RUND.has(form)) return { p, d: weich(p) };
  return formen(p, M * Math.min(1, g), { ...R, hand: (R.hand || 0) * (form === 'quadrat' ? 1 : .5) }, saat + key(x, y));
}

// ---------- Heidis Apfel: Nachbau in Rechtecken und die echte Kontur vom Foto ----------
const APFEL = [[16, 0, 20, 5], [21, 6, 25, 10], [30, 1, 45, 11], [25, 11, 36, 21], [6, 16, 19, 21], [36, 17, 44, 22], [0, 21, 44, 34], [44, 21, 49, 35], [6, 34, 44, 48], [10, 48, 25, 53], [31, 48, 40, 54], [40, 48, 44, 50], [25, 48, 31, 49]];
let KONTUR = null;
function apfel(e, R) {
  const { x, y, k } = e;
  if (KONTUR && (R.hand > 0 || e.echt)) {
    const zuege = KONTUR.map(z => z.map(([a, b]) => [x + (a + 4.9) * 5 * k, y + (b + 5.4) * 5 * k]));
    return { d: zuege.map(weich).join(''), zuege };
  }
  return { d: APFEL.map(([a, b, c, f]) => `M${z4(x + a * k)} ${z4(y + b * k)}H${z4(x + c * k)}V${z4(y + f * k)}H${z4(x + a * k)}Z`).join(''), zuege: APFEL.map(([a, b, c, f]) => [[x + a * k, y + b * k], [x + c * k, y + b * k], [x + c * k, y + f * k], [x + a * k, y + f * k]]) };
}

// ---------- Rezept ----------
const VORGABE = { name: 'neu', bild: [], farben: { '#': '#fff4dc', o: '#dc7a2f' }, kachel: { form: 'rund', farbe: '#2357b6' }, modul: 8, versatz: 1, hand: 0, fein: {}, ecke: 0, spalt: 0, modulform: 'quadrat', material: 'flach', tiefe: .5, licht: 135, fuge: 8, schliff: 1, mod: {}, extra: [], code: '', regler: {} };
const voll = r => ({ ...VORGABE, ...r, kachel: { ...VORGABE.kachel, ...r.kachel }, fein: { ...r.fein }, mod: r.mod || {}, extra: r.extra || [] });
function ursprung(R) {
  if (R.ox != null) return [R.ox, R.oy];
  const z = [...zellen(R.bild, Object.keys(R.farben).join('')).values()], M = R.modul; if (!z.length) return [64 - 8 * M, 64 - 8 * M];
  const X = z.map(a => a[0]), Y = z.map(a => a[1]), m = v => { v = 64 - v * M / 2; const f = Math.floor(v), e = v - f; return M % 1 ? v : e === .5 ? f + f % 2 : Math.round(v); };
  return [m(Math.min(...X) + Math.max(...X) + 1) + (R.dx || 0), m(Math.min(...Y) + Math.max(...Y) + 1) + (R.dy || 0)];
}
function ebenen(R, bild, farben, saat, ox, oy) {   // Liste {d, zuege, farbe, z} von unten nach oben
  const alle = zellen(bild, Object.keys(farben).join('')), M = R.modul, aus = [];
  const teilig = R.spalt > 0 || R.modulform !== 'quadrat' || R.moduldreh || Object.keys(R.mod).length > 0;
  Object.entries(farben).forEach(([c, f], i) => {
    const z = zellen(bild, c);
    if (i === 0 && !teilig) for (const [k, [x, y]] of alle) if (!z.has(k) && [[x + 1, y], [x - 1, y], [x, y + 1], [x, y - 1]].every(p => alle.has(key(...p)))) z.set(k, [x, y]);
    if (!z.size) return;
    if (!teilig) { aus.push({ ...masse(z, saat + '/' + c, ox, oy, M, R), farbe: farbe(f), z: c, M }); return; }
    // Module mit eigenen Werten einzeln, der Rest bleibt (wenn erlaubt) eine Masse
    const frei = new Map(), eigen = [];
    for (const [k, p] of z) { const m = R.mod[k]; if (m && m.weg) continue; if (m && Object.keys(m).some(q => q !== 'farbe') || R.spalt > 0 || R.modulform !== 'quadrat' || R.moduldreh) eigen.push([p, m || {}]); else if (m && m.farbe) { eigen.push([p, m]); frei.set(k, p); } else frei.set(k, p); }
    if (frei.size) aus.push({ ...masse(frei, saat + '/' + c, ox, oy, M, R), farbe: farbe(f), z: c, M });
    const g = new Map();
    for (const [[x, y], m] of eigen) {
      const e = einzeln(x, y, m, saat, ox, oy, M, R); if (!e) continue;
      const q = farbe(m.farbe || f), k = q + '/' + (m.alpha ?? 1); g.has(k) || g.set(k, { d: '', zuege: [], farbe: q, z: c, M, alpha: m.alpha ?? 1 });
      g.get(k).d += e.d; g.get(k).zuege.push(e.p);
    }
    aus.push(...g.values());
  });
  return aus;
}

// ---------- Kachel ----------
const KACHELN = ['rund', 'kreis', 'weich', 'stufen', 'sechseck', 'blatt', 'bluete', 'schild', 'marke', 'keine'];
function kachelpfad(k) {
  const poly = (f, n = 180) => 'M' + Array.from({ length: n }, (_, i) => f(i / n * 2 * Math.PI).map(v => +v.toFixed(1)).join(' ')).join('L') + 'Z', r = Math.max(0, Math.min(228, k.radius ?? 104));
  const rr = (a, b, c, d) => `M${28 + a} 28H${484 - b}A${b} ${b} 0 0 1 484 ${28 + b}V${484 - c}A${c} ${c} 0 0 1 ${484 - c} 484H${28 + d}A${d} ${d} 0 0 1 28 ${484 - d}V${28 + a}A${a} ${a} 0 0 1 ${28 + a} 28Z`;
  const hoch = (v, e) => Math.sign(v) * Math.abs(v) ** e;
  switch (k.form) {
    case 'kreis': return 'M28 256A228 228 0 1 1 484 256A228 228 0 1 1 28 256Z';
    case 'weich': return poly(t => [256 + 228 * hoch(Math.cos(t), 2 / 5), 256 + 228 * hoch(Math.sin(t), 2 / 5)], 240);
    case 'sechseck': return poly(t => { const s = Math.PI / 3, a = ((t + s / 2) % s + s) % s - s / 2, q = 215 / Math.cos(a), c = 232; const w = Math.min(q, c + (q - c) * .3); return [256 + w * Math.cos(t), 256 + w * Math.sin(t)]; }, 240);
    case 'blatt': return rr(210, 48, 210, 48);
    case 'bluete': return poly(t => { const w = 212 + 17 * Math.cos(t * 12); return [256 + w * Math.cos(t), 256 + w * Math.sin(t)]; }, 360);
    case 'schild': return 'M60 40Q256 4 452 40Q474 46 474 70V262C474 392 372 458 256 494C140 458 38 392 38 262V70Q38 46 60 40Z';
    case 'marke': { const n = 9, g = 456 / n; let d = 'M28 28'; const s = (dx, dy, sw) => { for (let i = 0; i < n; i++) d += `l${dx * g * .28} ${dy * g * .28}a${g * .22} ${g * .22} 0 0 0 ${dx * g * .44} ${dy * g * .44}l${dx * g * .28} ${dy * g * .28}`; }; s(1, 0); s(0, 1); s(-1, 0); s(0, -1); return d + 'Z'; }
    default: return rr(r, r, r, r);
  }
}
function stufenkachel(R) {   // die Kachel selbst aus Modulen, ebenfalls von Hand
  const z = new Map(), e = [4, 2, 1, 1]; for (let y = 0; y < 14; y++) for (let x = 0; x < 14; x++) { const a = e[Math.min(y, 13 - y)] ?? 0; if (x >= a && x < 14 - a) z.set(key(x, y), [x, y]); }
  return masse(z, 'kachel', 8, 8, 8, { ...R, ecke: 0 }).d;
}

// ---------- Bild bauen ----------
const KOPF = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">';
const FORM = '<rect x="28" y="28" width="456" height="456" rx="104"';
const nz = (d, f, x = '') => `<path d="${d}" fill="${f}"${x}/>`;
const pf = (d, f, x = '') => `<path fill-rule="evenodd" d="${d}" fill="${f}"${x}/>`;
const alph = e => e.alpha != null && e.alpha < 1 ? ` fill-opacity="${+e.alpha}"` : '';
function teile(R) {
  const [ox, oy] = ursprung(R), S = R.saat ?? R.name, hin = [], vor = [];
  for (const e of R.extra) {
    if (e.t === 'apfel') (e.hinten ? hin : vor).push({ ...apfel(e, R), farbe: farbe(e.farbe), apfel: 1, M: 5 * e.k });
    if (e.t === 'bild') (e.hinten ? hin : vor).push(...ebenen({ ...R, mod: {} }, e.bild, e.farben, e.saat || S, e.ox, e.oy));
  }
  return { ox, oy, lagen: [...hin, ...ebenen(R, R.bild, R.farben, S, ox, oy), ...vor] };
}
function svg(rezept, eilig) {
  const R = voll(rezept); if (R.material === 'einlage') return (typeof Schliff !== 'undefined' ? Schliff : require('./schliff.js')).svg(R, eilig); const k = R.kachel, { lagen, ox, oy } = teile(R), ohne = k.form === 'keine', T = farbe(k.farbe), U = farbe(k.farbe2 || k.farbe);
  if (R.material === 'flach' && (k.form === 'rund' && (k.radius ?? 104) === 104 || ohne) && !R.dreh && ['halb', 'band', undefined, 'keine'].includes(k.teilung)) {   // genau wie heidi.py
    let s = KOPF;
    if (!ohne) {
      s += FORM + ` fill="${k.farbe}"/>`;
      if (k.teilung === 'halb' || k.teilung === 'band') s += `<clipPath id="k">${FORM}/></clipPath>` + (k.teilung === 'halb' ? `<rect x="256" width="256" height="512" fill="${U}" clip-path="url(#k)"/>` : `<rect width="512" height="${k.band * 4}" fill="${U}" clip-path="url(#k)"/>`);
    }
    return s + lagen.map(e => e.apfel ? `<path d="${e.d}" fill="${e.farbe}"/>` : pf(e.d, e.farbe, alph(e))).join('') + '</svg>';
  }
  const D = k.form === 'stufen' ? stufenkachel(R) : kachelpfad(k), tl = Math.max(0, Math.min(1, R.tiefe)), w = R.licht * Math.PI / 180, lx = Math.cos(w), ly = Math.sin(w);  // Richtung, in die der Schatten faellt: rechts unten = 45
  const teil = { halb: `<rect x="256" width="256" height="512" fill="${U}"/>`, band: `<rect width="512" height="${(k.band ?? 39) * 4}" fill="${U}"/>`, quer: `<rect y="256" width="512" height="256" fill="${U}"/>`, schraeg: `<path d="M512 0V512H0Z" fill="${U}"/>`, verlauf: `<rect width="512" height="512" fill="url(#vl)"/>`, sonne: Array.from({ length: 12 }, (_, i) => `<path d="M256 256L${256 + 500 * Math.cos(i * Math.PI / 6)} ${256 + 500 * Math.sin(i * Math.PI / 6)}L${256 + 500 * Math.cos((i + .5) * Math.PI / 6)} ${256 + 500 * Math.sin((i + .5) * Math.PI / 6)}Z" fill="${U}"/>`).join(''), punkte: `<rect width="512" height="512" fill="url(#pk)"/>` }[k.teilung] || '';
  let defs = `<clipPath id="k"><path d="${D}"/></clipPath>` + (k.teilung === 'verlauf' ? `<linearGradient id="vl" x1="0" y1="0" x2="0" y2="1"><stop stop-color="${T}"/><stop offset="1" stop-color="${U}"/></linearGradient>` : '') + (k.teilung === 'punkte' ? `<pattern id="pk" width="64" height="64" patternUnits="userSpaceOnUse"><rect x="16" y="16" width="32" height="32" fill="${U}"/></pattern>` : '');
  const grund = (extra = '') => ohne ? '' : `<path d="${D}" fill="${T}"${extra}/>` + (teil ? `<g clip-path="url(#k)">${teil}</g>` : '');
  const fig = (x = '') => lagen.map(e => pf(e.d, e.farbe, alph(e) + x)).join(''), alleD = lagen.map(e => e.d).join('');
  const sch = (id, dx, dy, b, a, c = '#000') => `<filter id="${id}" x="-30%" y="-30%" width="160%" height="160%" color-interpolation-filters="sRGB"><feDropShadow dx="${+dx.toFixed(1)}" dy="${+dy.toFixed(1)}" stdDeviation="${b}" flood-color="${c}" flood-opacity="${a}"/></filter>`;
  const korn = (id, f, a, s = 3) => `<filter id="${id}" x="0" y="0" width="100%" height="100%" color-interpolation-filters="sRGB"><feTurbulence type="fractalNoise" baseFrequency="${f}" numOctaves="3" seed="${s}" result="n"/><feColorMatrix in="n" values="0 0 0 0 .5  0 0 0 0 .5  0 0 0 0 .5  ${a} 0 0 0 ${-a * .5}"/><feComposite in2="SourceGraphic" operator="in"/></filter>`;
  const mod4 = R.modul * 4, muster = (id, g, innen, x0 = ox * 4, y0 = oy * 4) => `<pattern id="${id}" x="${x0}" y="${y0}" width="${g}" height="${g}" patternUnits="userSpaceOnUse">${innen}</pattern>`;
  let b = '';
  switch (R.material) {
    case 'button': {
      defs += sch('s1', lx * 10, ly * 10 + 6, 12, .45) + `<radialGradient id="w1" cx=".5" cy=".46" r=".56"><stop offset=".62" stop-color="#000" stop-opacity="0"/><stop offset=".9" stop-color="#000" stop-opacity="${.16 + tl * .2}"/><stop offset="1" stop-color="#000" stop-opacity="${.4 + tl * .4}"/></radialGradient><linearGradient id="g1" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#fff" stop-opacity="${.35 + tl * .5}"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient><filter id="u1" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="5"/></filter>` + korn('k1', '.35', .5);
      const g = R.licht + 180, f = (v, r) => { const a = v * Math.PI / 180; return (256 + r * Math.cos(a)).toFixed(1) + ' ' + (256 + r * Math.sin(a)).toFixed(1); };
      b = `<g filter="url(#s1)">${grund()}</g><g clip-path="url(#k)">${fig()}${nz(alleD, '#000', ' filter="url(#k1)" opacity=".5"')}<path d="${D}" fill="url(#w1)"/>` +
        `<path d="M${f(g - 52, 214)}A214 214 0 0 1 ${f(g + 38, 214)}L${f(g + 34, 194)}A300 300 0 0 0 ${f(g - 46, 200)}Z" fill="#fff" opacity="${.3 + tl * .55}" filter="url(#u1)"/><path d="M${f(g + 146, 216)}A216 216 0 0 1 ${f(g + 206, 216)}" stroke="#fff" stroke-width="7" fill="none" opacity="${.12 + tl * .25}" filter="url(#u1)" stroke-linecap="round"/></g><path d="${D}" fill="none" stroke="#000" stroke-opacity=".5" stroke-width="3"/>`; break;
    }
    case 'papier': {
      defs += sch('s1', lx * (4 + tl * 16), ly * (4 + tl * 16), 3 + tl * 9, .38) + sch('s2', lx * 3, ly * 3 + 4, 9, .28) + korn('k1', '.045 .06', .55, 5) + korn('k2', '.8', .6, 8);
      b = `<g filter="url(#s2)">${grund()}</g>` + (ohne ? '' : pf(D, '#000', ' filter="url(#k1)" opacity=".35"')) + `<g${ohne ? '' : ' clip-path="url(#k)"'}>` + lagen.map(e => `<g filter="url(#s1)">${pf(e.d, e.farbe, alph(e))}</g><path d="${e.d}" fill="none" stroke="#fff" stroke-opacity=".45" stroke-width="1.6" transform="translate(${-lx} ${-ly})"/>`).join('') + nz(alleD, '#000', ' filter="url(#k1)" opacity=".35"') + '</g>'; break;
    }
    case 'klotz': {
      const t = 4 + tl * 26, vx = lx * t, vy = ly * t, quad = [], lang = R.schatten ?? 1;
      for (const e of lagen) for (const p of e.zuege) p.forEach((a, i) => {
        const c = p[(i + 1) % p.length], nx = c[1] - a[1], ny = a[0] - c[0], L = Math.hypot(nx, ny); if (L < 1e-6 || nx * vx + ny * vy <= 0) return;
        const he = (nx * lx + ny * ly) / L, ne = Math.abs(nx / L) > Math.abs(ny / L) ? .34 : .5;
        quad.push([(a[0] + c[0]) * vx + (a[1] + c[1]) * vy, `<path d="${eckig([a, c, [c[0] + vx, c[1] + vy], [a[0] + vx, a[1] + vy]])}" fill="${hell(e.farbe, -(ne - .06 * he))}" stroke="${hell(e.farbe, -(ne - .06 * he))}" stroke-width=".8"/>`]);
      });
      quad.sort((a, c) => a[0] - c[0]);
      const st = 26, sw = lang ? `<g fill="#000" opacity=".2" clip-path="url(#k)"><g>${Array.from({ length: st }, (_, i) => `<use href="#ad" transform="translate(${(vx * 4 + lx * i * mod4 * .34).toFixed(1)} ${(vy * 4 + ly * i * mod4 * .34).toFixed(1)})"/>`).join('')}</g></g>` : '';
      if (!ohne) defs += `<path id="ad" d="${alleD}"/>`;
      b = grund() + (ohne ? '' : sw.replace('fill="#000" opacity=".2"', `fill="${hell(T, -.26)}"`)) + `<g transform="translate(${(-vx * 2).toFixed(1)} ${(-vy * 2).toFixed(1)})">${quad.map(q => q[1]).join('')}${fig()}</g>`; break;
    }
    case 'knete': {
      const licht = (id, st, h, o) => `<filter id="${id}" x="-10%" y="-10%" width="120%" height="120%" color-interpolation-filters="sRGB"><feGaussianBlur in="SourceAlpha" stdDeviation="${st}" result="b"/><feDiffuseLighting in="b" surfaceScale="${h}" diffuseConstant="1.05" lighting-color="#fff" result="d"><feDistantLight azimuth="${(R.licht + 180) % 360}" elevation="52"/></feDiffuseLighting><feSpecularLighting in="b" surfaceScale="${h * .8}" specularConstant=".55" specularExponent="22" lighting-color="#fff" result="p"><feDistantLight azimuth="${(R.licht + 180) % 360}" elevation="48"/></feSpecularLighting><feComposite in="SourceGraphic" in2="d" operator="arithmetic" k1="1.15" k2=".08" result="f"/><feComposite in="f" in2="p" operator="arithmetic" k2="1" k3="${o}" result="g"/><feComposite in="g" in2="SourceAlpha" operator="in"/></filter>`;
      defs += licht('l1', 9, 9 + tl * 14, .7) + licht('l2', 14, 6 + tl * 10, .35) + sch('s1', lx * 8, ly * 8 + 2, 8, .4);
      b = (ohne ? '' : `<g filter="url(#l2)">${grund()}</g>`) + lagen.map(e => `<g filter="url(#s1)"><g filter="url(#l1)">${pf(e.d, e.farbe, alph(e))}</g></g>`).join(''); break;
    }
    case 'baustein': {
      const g = mod4, r = g * .31;
      defs += muster('m1', g, `<path d="M0 0H${g}V${g * .07}H0ZM0 0H${g * .07}V${g}H0Z" fill="#fff" opacity=".28"/><path d="M0 ${g}H${g}V${g * .92}H0ZM${g} 0V${g}H${g * .92}V0Z" opacity=".3"/><circle cx="${g / 2 + lx * g * .07}" cy="${g / 2 + ly * g * .07}" r="${r}" opacity=".32"/><circle cx="${g / 2}" cy="${g / 2}" r="${r}" fill="#fff" opacity=".16"/><path d="M${g / 2 - r * .8} ${g / 2 + r * .2}A${r * .82} ${r * .82} 0 0 1 ${g / 2 + r * .2} ${g / 2 - r * .8}" stroke="#fff" stroke-width="${g * .05}" fill="none" opacity=".7"/>`) + sch('s1', lx * (3 + tl * 9), ly * (3 + tl * 9), 2.5, .5);
      b = grund() + (ohne ? '' : `<path d="${D}" fill="url(#m1)" opacity=".55"/>`) + `<g filter="url(#s1)">${fig()}</g>` + nz(alleD, 'url(#m1)'); break;
    }
    case 'strick': {
      const g = mod4 / 2, v = `<path d="M${g * .04} ${-g * .3}Q${g * .42} ${g * .02} ${g * .5} ${g * .72}Q${g * .1} ${g * .55} ${g * .04} ${-g * .3}ZM${g * .96} ${-g * .3}Q${g * .58} ${g * .02} ${g * .5} ${g * .72}Q${g * .9} ${g * .55} ${g * .96} ${-g * .3}Z"/>`, m = v + `<g transform="translate(0 ${g})">${v}</g>`;
      const wolle = (id, c) => muster(id, g, `<rect width="${g}" height="${g}" fill="${hell(c, -.28 - tl * .24)}"/><g fill="${c}" stroke="${hell(c, -.3)}" stroke-width="${g * .03}">${m}</g><g fill="none" stroke="${hell(c, .35)}" stroke-width="${g * .05}" opacity=".6"><path d="M${g * .16} ${g * .02}Q${g * .34} ${g * .2} ${g * .42} ${g * .5}M${g * .84} ${g * .02}Q${g * .66} ${g * .2} ${g * .58} ${g * .5}"/></g>`);
      const c = [...new Set([T, U, ...lagen.map(e => e.farbe)])]; c.forEach((q, i) => defs += wolle('w' + i, q)); const id = q => `url(#w${c.indexOf(q)})`;
      defs += sch('s2', 2, 7, 8, .35);
      b = ohne ? '' : `<g filter="url(#s2)"><path d="${D}" fill="${id(T)}"/></g>` + (teil ? `<g clip-path="url(#k)">${teil.replaceAll(U, id(U))}</g>` : ''); b += lagen.map(e => pf(e.d, id(e.farbe), alph(e))).join(''); break;
    }
    case 'kreuzstich': {
      const g = mod4 / 2, o = g * .2, fd = (id, c) => muster(id, g, `<g stroke-linecap="round" stroke-width="${g * .3}"><path d="M${o} ${g - o}L${g - o} ${o}" stroke="${hell(c, -.28)}"/><path d="M${o} ${o}L${g - o} ${g - o}" stroke="${c}"/><path d="M${o * 1.3} ${o}L${g - o * 1.2} ${g - o * 1.4}" stroke="${hell(c, .4)}" stroke-width="${g * .06}" opacity=".7"/></g>`);
      const c = [...new Set(lagen.map(e => e.farbe))]; c.forEach((q, i) => defs += fd('w' + i, q));
      defs += muster('st', g, `<path d="M0 0H${g}V${g}H0Z" fill="#000" opacity=".05"/><path d="M0 ${g * .25}H${g}M0 ${g * .75}H${g}" stroke="#000" stroke-width="${g * .06}" opacity=".16"/><path d="M${g * .25} 0V${g}M${g * .75} 0V${g}" stroke="#fff" stroke-width="${g * .1}" opacity=".16"/><circle r="${g * .1}" opacity=".5"/><circle cx="${g}" r="${g * .1}" opacity=".5"/><circle cy="${g}" r="${g * .1}" opacity=".5"/><circle cx="${g}" cy="${g}" r="${g * .1}" opacity=".5"/>`) + sch('s1', lx * 2, ly * 2 + 1, 1.5, .3 + tl * .4) + sch('s2', 2, 6, 8, .3);
      b = (ohne ? '' : `<g filter="url(#s2)">${grund()}</g><path d="${D}" fill="url(#st)"/>`) + `<g filter="url(#s1)">` + lagen.map(e => pf(e.d, `url(#w${c.indexOf(e.farbe)})`, alph(e))).join('') + '</g>'; break;
    }
    case 'neon': {
      const N = hell(T, -.72), W = 5 + tl * 5;
      defs += `<filter id="n1" x="-40%" y="-40%" width="180%" height="180%"><feGaussianBlur stdDeviation="${10 + tl * 16}"/></filter><filter id="n2" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="4"/></filter><radialGradient id="nr" cy=".45"><stop stop-color="${hell(T, -.35)}"/><stop offset="1" stop-color="${N}"/></radialGradient>`;
      const l = (c, w, x) => lagen.map(e => `<path d="${e.d}" fill="none" stroke="${c(e.farbe)}" stroke-width="${w}" stroke-linejoin="round"${x}/>`).join('');
      b = (ohne ? '' : `<path d="${D}" fill="url(#nr)"/>`) + `<g${ohne ? '' : ' clip-path="url(#k)"'}>${l(c => c, W * 2.6, ' filter="url(#n1)" opacity=".95"')}${lagen.map(e => pf(e.d, e.farbe, ' opacity=".09"')).join('')}${l(c => c, W * 1.5, ' filter="url(#n2)"')}${l(c => c, W, '')}${l(c => hell(c, .78), W * .42, '')}</g>`; break;
    }
    case 'glas': {
      defs += `<linearGradient id="g1" x1="0" y1="0" x2="0" y2="1"><stop stop-color="${hell(T, .34)}"/><stop offset="1" stop-color="${hell(T, -.14)}"/></linearGradient><linearGradient id="g2" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#fff" stop-opacity="${.25 + tl * .4}"/><stop offset=".5" stop-color="#fff" stop-opacity="0"/><stop offset="1" stop-color="#fff" stop-opacity=".16"/></linearGradient>` + sch('s1', 0, 6 + tl * 10, 8 + tl * 8, .3, hell(T, -.6)) + sch('s2', 0, 8, 10, .28);
      b = (ohne ? '' : `<path d="${D}" fill="${k.teilung && k.teilung !== 'keine' ? T : 'url(#g1)'}" filter="url(#s2)"/>` + (teil ? `<g clip-path="url(#k)">${teil}</g>` : '') + `<path d="${D}" fill="none" stroke="url(#g2)" stroke-width="7" clip-path="url(#k)"/>`) + lagen.map((e, i) => `<g filter="url(#s1)">${pf(e.d, e.farbe, ` fill-opacity="${.8 - tl * .22}"`)}</g>${pf(e.d, 'url(#g2)')}<path d="${e.d}" fill="none" stroke="#fff" stroke-opacity=".6" stroke-width="2"/>`).join(''); break;
    }
    case 'linol': {
      defs += `<filter id="l1" x="-5%" y="-5%" width="110%" height="110%" color-interpolation-filters="sRGB"><feTurbulence type="fractalNoise" baseFrequency=".06" numOctaves="2" seed="4" result="a"/><feDisplacementMap in="SourceGraphic" in2="a" scale="${2 + tl * 9}" xChannelSelector="R" yChannelSelector="G" result="v"/><feTurbulence type="fractalNoise" baseFrequency=".5 .09" numOctaves="3" seed="9" result="n"/><feColorMatrix in="n" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 ${-7 - tl * 4} 0 0 ${(6.1 + tl * 1.3).toFixed(2)}" result="m"/><feComposite in="v" in2="m" operator="in"/></filter>` + korn('k1', '.03 .05', .8, 5);
      b = (ohne ? '' : `<path d="${D}" fill="${hell(T, .55)}"/><g filter="url(#l1)">${grund()}</g>`) + lagen.map(e => `<g filter="url(#l1)">${pf(e.d, e.farbe, alph(e))}</g>`).join(''); break;
    }
    default: b = grund() + fig();
  }
  if (R.dreh) b = b.replace(/^/, `<g transform="rotate(${+R.dreh} 256 256)">`) + '</g>';
  return KOPF + `<defs>${defs}</defs>` + b + (R.rohsvg || '') + '</svg>';
}
const MATERIALIEN = { flach: 'Flach', einlage: 'Einlegearbeit', button: 'Button', papier: 'Papier', linol: 'Linoldruck', klotz: 'Klotz', baustein: 'Baustein', knete: 'Knete', strick: 'Strick', kreuzstich: 'Kreuzstich', glas: 'Glas', neon: 'Neon' };

// ---------- Pruefung: sieben gemessene Regeln und drei neue ----------
function messen(rezept) {
  const R = voll(rezept), farben = Object.keys(R.farben).join(''), z = zellen(R.bild, farben), n = z.size; if (!n) return null;
  let lang = 0, wo = null, eins = 0, kanten = 0;
  for (const zug of umrisse(z)) for (const [, a, b] of laeufe(zug)) { const L = Math.abs(b[0] - a[0]) + Math.abs(b[1] - a[1]); kanten++; if (L === 1) eins++; if (L > lang) { lang = L; wo = [a, b]; } }
  const rest = new Map(z), stuecke = [];
  while (rest.size) { const s = [rest.values().next().value], t = []; rest.delete(key(...s[0])); while (s.length) { const [x, y] = s.pop(); t.push([x, y]); for (const q of [[x + 1, y], [x - 1, y], [x, y + 1], [x, y - 1]]) if (rest.delete(key(...q))) s.push(q); } stuecke.push(t); }
  stuecke.sort((a, b) => b.length - a.length);
  const X = [...z.values()].map(p => p[0]), Y = [...z.values()].map(p => p[1]), x0 = Math.min(...X), x1 = Math.max(...X), y0 = Math.min(...Y), y1 = Math.max(...Y);
  let gleich = 0; for (const [x, y] of z.values()) if (z.has(key(x0 + x1 - x, y))) gleich++;
  const benutzt = Object.keys(R.farben).filter(c => R.bild.some(r => r.includes(c))), ohne = R.kachel.form === 'keine', [ox, oy] = ursprung(R);
  const kon = ohne ? null : Math.min(...benutzt.slice(0, 1).map(c => Math.max(kontrast(R.farben[c], R.kachel.farbe), 1))), M = R.modul;
  const kern = stuecke[0].length / n, gew = n * M * M / (ohne ? 128 * 128 : 114 * 114);
  return { kanten, eins, lang, wo, stuecke, kern, b: x1 - x0 + 1, h: y1 - y0 + 1, x0, x1, y0, y1, spiegel: gleich / n, farben: benutzt.length, kontrast: kon, gewicht: gew, raster: [(ox + x0 * M) / 8, (oy + y0 * M) / 8].map(v => Math.abs(v - Math.round(v)) < .07), z };
}
function pruefen(rezept) {
  const R = voll(rezept), m = messen(R); if (!m) return [];
  const p = (id, name, stufe, wert, tipp) => ({ id, name, stufe, wert, tipp }), de = (v, n = 0) => v.toFixed(n).replace('.', ',');
  const l = [
    p('modul', 'Ein Modul', R.modul >= 6.5 ? 2 : R.modul >= 4.5 ? 1 : 0, `${m.eins} von ${m.kanten} Kanten sind genau ein Modul lang`, 'Unter 6,5 Einheiten verschwinden Stufen bei 16 Pixeln.'),
    p('gerade', 'Keine lange Gerade', m.lang <= 4 ? 2 : m.lang <= 11 && m.lang / Math.max(m.b, m.h) <= 1 && m.lang < 9 ? 1 : 0, `längste Kante ${m.lang} Module, beim Apfel sind es 3`, 'Eine Kerbe oder Stufe bringt den Umriss in Bewegung.'),
    p('masse', 'Eine Masse', m.kern >= .9 && m.stuecke.length <= 4 ? 2 : m.kern >= .7 ? 1 : 0, `${de(m.kern * 100)} % hängen zusammen, ${m.stuecke.length} ${m.stuecke.length === 1 ? 'Teil' : 'Teile'}`, 'Höchstens zwei, drei lose Module, wie der Stiel des Apfels.'),
    p('schief', 'Schief mit System', m.spiegel >= .999 ? 0 : m.spiegel > .4 ? 2 : 1, m.spiegel >= .999 ? 'links und rechts genau gleich' : `${de((1 - m.spiegel) * 100)} % weichen vom Spiegelbild ab`, 'Ein Modul Unterschied zwischen links und rechts reicht.'),
    p('farbe', 'Eine Farbe, ein Akzent', m.farben <= 2 ? 2 : m.farben === 3 ? 1 : 0, `${m.farben} ${m.farben === 1 ? 'Farbe' : 'Farben'} in der Figur`, 'Jede weitere Farbe nimmt der Form Kraft.'),
    p('hand', 'Von Hand', R.hand >= .5 ? 2 : R.hand > 0 || R.versatz > 0 ? 1 : 0, R.hand > 0 ? `${de(R.hand * 100)} % von Heidis gemessener Hand` : R.versatz ? 'Kanten versetzt, Ecken noch scharf' : 'alles mit dem Lineal', 'Bei 100 % runden und kippen die Kanten wie am Button.'),
    ...(m.kontrast ? [p('kontrast', 'Kräftiger Kontrast', m.kontrast >= 4.5 ? 2 : m.kontrast >= 2.6 ? 1 : 0, `Figur zu Kachel ${de(m.kontrast, 1)} zu 1`, 'Unter 3 zu 1 geht die Figur im Dock unter.')] : []),
    p('gewicht', 'Gleiches Gewicht', m.gewicht >= .26 && m.gewicht <= .56 ? 2 : m.gewicht >= .18 && m.gewicht <= .66 ? 1 : 0, `Figur füllt ${de(m.gewicht * 100)} % der Kachel`, 'Zwischen 26 und 56 % wirken alle Icons im Dock gleich schwer.'),
    p('raster', 'Trifft die Bildpunkte', m.raster[0] && m.raster[1] && Math.abs(R.modul - 8) < .01 ? 2 : m.raster[0] || m.raster[1] ? 1 : 0, m.raster[0] && m.raster[1] && Math.abs(R.modul - 8) < .01 ? 'bei 16 Pixeln sitzt jedes Modul auf einem Bildpunkt' : 'bei 16 Pixeln fallen Kanten zwischen zwei Bildpunkte', 'Die Figur auf ganze Module schieben.'),
  ];
  return R.material === 'einlage' ? l.filter(q => ['farbe', 'kontrast', 'gewicht'].includes(q.id)) : l;   // die uebrigen Regeln messen Kaestchen, und die sind hier weggeschliffen
}
const setz = (bild, x, y, c) => bild.map((r, j) => j === y ? r.slice(0, x) + c + r.slice(x + 1) : r);
function beheben(rezept, id) {
  const R = voll(rezept), m = messen(R); if (!m) return rezept; let bild = R.bild.map(r => r.padEnd(Math.max(...R.bild.map(q => q.length)), '.'));
  const neu = x => ({ ...rezept, ...x });
  if (id === 'modul' || id === 'raster') {
    const [ox, oy] = ursprung({ ...R, modul: 8, ox: id === 'modul' ? null : R.ox, oy: R.oy }); if (id === 'modul') return neu({ modul: 8, ox: null, oy: null });
    return neu({ modul: 8, ox: Math.round(ox / 8) * 8, oy: Math.round(oy / 8) * 8 });
  }
  if (id === 'gerade') {     // die laengste Kante an einem Ende um ein Modul einkerben
    for (let i = 0; i < 10; i++) {
      const q = messen({ ...R, bild }); if (q.lang <= 4) break; const [a, b] = q.wo, w = wuerfel(R.name + i), d = [Math.sign(b[0] - a[0]), Math.sign(b[1] - a[1])], L = q.lang, t = L > 7 ? Math.round(L * (.35 + .3 * w())) : w() < .5 ? 0 : L - 1;
      const x = Math.floor(Math.min(a[0] + d[0] * t, a[0] + d[0] * (t + 1)) + (d[1] ? (d[1] > 0 ? -1 : 0) : 0)), y = Math.floor(Math.min(a[1] + d[1] * t, a[1] + d[1] * (t + 1)) + (d[0] ? (d[0] > 0 ? 0 : -1) : 0));
      if (bild[y]?.[x] === undefined) break; bild = setz(bild, x, y, '.');
    }
    return neu({ bild });
  }
  if (id === 'masse') { m.stuecke.slice(1).forEach((t, i) => { if (i > 2 || t.length > 6 && m.stuecke.length > 4) t.forEach(([x, y]) => bild = setz(bild, x, y, '.')); }); return neu({ bild }); }
  if (id === 'schief') { const o = [...m.z.values()].filter(p => p[1] === m.y0 && p[0] > (m.x0 + m.x1) / 2).sort((a, b) => b[0] - a[0])[0], u = [...m.z.values()].filter(p => p[1] === m.y1 && p[0] < (m.x0 + m.x1) / 2).sort((a, b) => a[0] - b[0])[0]; if (o) bild = setz(bild, ...o, '.'); if (u) bild = setz(bild, ...u, '.'); return neu({ bild }); }
  if (id === 'farbe') { const c = Object.keys(R.farben); return neu({ bild: bild.map(r => [...r].map(q => c.indexOf(q) > 1 ? c[1] : q).join('')) }); }
  if (id === 'hand') return neu({ hand: 1 });
  if (id === 'kontrast') { const c = Object.keys(R.farben)[0], a = '#fff4dc', b = '#241519'; return neu({ farben: { ...R.farben, [c]: kontrast(a, R.kachel.farbe) > kontrast(b, R.kachel.farbe) ? a : b } }); }
  if (id === 'gewicht') { const g = Math.sqrt(.42 / m.gewicht); return neu({ modul: Math.max(5, Math.min(Math.floor(104 / Math.max(m.b, m.h) * 4) / 4, Math.round(R.modul * g * 4) / 4)), ox: null, oy: null }); }
  return rezept;
}

// ---------- Programmieren ----------
// Ein Programm bekommt das gezeichnete Bild und darf alles daran aendern. t laeuft von 0 bis 1 (Bewegung).
function rauschen(saat) {
  const c = new Map(), g = (x, y) => { const k = key(x, y); if (!c.has(k)) c.set(k, wuerfel(saat + k)()); return c.get(k); }, s = t => t * t * (3 - 2 * t);
  return (x, y = 0) => { const a = Math.floor(x), b = Math.floor(y), u = s(x - a), v = s(y - b); return (g(a, b) * (1 - u) + g(a + 1, b) * u) * (1 - v) + (g(a, b + 1) * (1 - u) + g(a + 1, b + 1) * u) * v; };
}
const SCHRIFT = { A: '.##. #..# #### #..# #..#', B: '###. #..# ###. #..# ###.', C: '.### #... #... #... .###', D: '###. #..# #..# #..# ###.', E: '#### #... ###. #... ####', F: '#### #... ###. #... #...', G: '.### #... #.## #..# .###', H: '#..# #..# #### #..# #..#', I: '### .#. .#. .#. ###', J: '..## ...# ...# #..# .##.', K: '#..# #.#. ##.. #.#. #..#', L: '#... #... #... #... ####', M: '#...# ##.## #.#.# #...# #...#', N: '#..# ##.# #.## #..# #..#', O: '.##. #..# #..# #..# .##.', P: '###. #..# ###. #... #...', Q: '.##. #..# #..# #.## .###', R: '###. #..# ###. #.#. #..#', S: '.### #... .##. ...# ###.', T: '##### ..#.. ..#.. ..#.. ..#..', U: '#..# #..# #..# #..# .##.', V: '#...# #...# .#.#. .#.#. ..#..', W: '#...# #...# #.#.# ##.## #...#', X: '#..# #..# .##. #..# #..#', Y: '#...# .#.#. ..#.. ..#.. ..#..', Z: '#### ..#. .#.. #... ####', 0: '.##. #..# #..# #..# .##.', 1: '.#. ##. .#. .#. ###', 2: '###. ...# .##. #... ####', 3: '###. ...# .##. ...# ###.', 4: '#..# #..# #### ...# ...#', 5: '#### #... ###. ...# ###.', 6: '.##. #... ###. #..# .##.', 7: '#### ...# ..#. .#.. .#..', 8: '.##. #..# .##. #..# .##.', 9: '.##. #..# .### ...# .##.', '!': '# # # . #', '?': '###. ...# .##. .... .#..', '.': '. . . . #', '-': '... ... ### ... ...', '+': '... .#. ### .#. ...', ':': '. # . # .', ' ': '.. .. .. .. ..' };
function laufen(rezept, t = 0, motive = {}) {
  const R = structuredClone(voll(rezept)); if (!R.code.trim()) return { rezept: R, regler: [] };
  const M0 = R.mod, liste = [], werte = R.regler || {}, farbig = c => String(c ?? '#')[0];
  let F = R.bild.map(r => [...r]); const br = () => F.reduce((m, r) => Math.max(m, r.length), 0);
  const eben = () => { const b = br(); F.forEach(r => { while (r.length < b) r.push('.'); }); }; eben();
  const lies = (x, y) => F[Math.round(y)]?.[Math.round(x)] ?? '.', punkt = (x, y, c = '#') => { x = Math.round(x); y = Math.round(y); if (F[y] && x >= 0 && x < F[y].length) F[y][x] = farbig(c); };
  const reg = (art, name, vor, x = {}) => { name = String(name).slice(0, 40); if (!liste.some(r => r.name === name)) { if (liste.length > 40) throw Error('zu viele Regler'); liste.push({ art, name, vor, ...x }); } return name in werte ? werte[name] : vor; };
  const api = {
    t, tag: new Date().getDate(), get b() { return br(); }, get h() { return F.length; },
    regler: (n, v = 0, min = 0, max = 10, schritt = Number.isInteger(v) && Number.isInteger(min) && Number.isInteger(max) ? 1 : (max - min) / 100) => Math.max(min, Math.min(max, +reg('zahl', n, v, { min, max, schritt }))),
    schalter: (n, v = false) => !!reg('schalter', n, v), wahl: (n, l) => { const v = reg('wahl', n, l[0], { liste: l.map(String) }); return l.map(String).includes(String(v)) ? v : l[0]; }, eingabe: (n, v = 'Hallo') => String(reg('text', n, v)).slice(0, 40), farbwahl: (n, v = '#dc7a2f') => farbe(reg('farbe', n, v)),
    leinwand: (b = 12, h = b) => { b = Math.max(1, Math.min(64, b | 0)); h = Math.max(1, Math.min(64, h | 0)); F = Array.from({ length: h }, () => Array(b).fill('.')); R.ox = R.oy = null; R.mod = {}; },
    leeren: () => F.forEach(r => r.fill('.')), punkt, lies,
    rechteck: (x, y, b, h, c = '#') => { for (let j = 0; j < h; j++) for (let i = 0; i < b; i++) punkt(x + i, y + j, c); },
    linie: (x, y, x2, y2, c = '#', dick = 1) => { const n = Math.max(Math.abs(x2 - x), Math.abs(y2 - y), 1); for (let i = 0; i <= n; i++) for (let a = 0; a < dick; a++) for (let e = 0; e < dick; e++) punkt(x + (x2 - x) * i / n + a, y + (y2 - y) * i / n + e, c); },
    kreis: (mx, my, r, c = '#') => F.forEach((z, y) => z.forEach((_, x) => { if (Math.hypot(x - mx, y - my) <= r) z[x] = farbig(c); })),
    ring: (mx, my, r, dick = 1, c = '#') => F.forEach((z, y) => z.forEach((_, x) => { const d = Math.hypot(x - mx, y - my); if (d <= r && d > r - dick) z[x] = farbig(c); })),
    vieleck: (mx, my, r, n, dreh = 0, c = '#') => F.forEach((z, y) => z.forEach((_, x) => { const a = Math.atan2(x - mx, -(y - my)) - dreh * Math.PI / 180, s = 2 * Math.PI / n, q = ((a % s) + s) % s - s / 2; if (Math.hypot(x - mx, y - my) * Math.cos(q) <= r * Math.cos(s / 2) + .01) z[x] = farbig(c); })),
    fuellen: (x, y, c = '#') => { const a = lies(x, y); c = farbig(c); if (a === c || !F[y]) return; const s = [[x, y]]; while (s.length) { const [i, j] = s.pop(); if (F[j]?.[i] !== a) continue; F[j][i] = c; s.push([i + 1, j], [i - 1, j], [i, j + 1], [i, j - 1]); } },
    bild: (z, x = 0, y = 0, c) => (Array.isArray(z) ? z : String(z).trim().split('\n').map(s => s.trim())).forEach((r, j) => [...r].forEach((q, i) => { if (q !== '.' && q !== ' ') punkt(x + i, y + j, c || q); })),
    motiv: (n, x = 0, y = 0, c) => { const m = motive[n] || Object.values(motive).find(q => q.titel === n); if (!m) throw Error('Motiv „' + n + '“ gibt es nicht'); if (!br()) api.leinwand(m.bild[0].length + x, m.bild.length + y); api.bild(m.bild, x, y, c); },
    schrift: (s, x = 0, y = 0, c = '#') => { for (const z of String(s).toUpperCase()) { const g = (SCHRIFT[z] || SCHRIFT['?']).split(' '); api.bild(g, x, y, c); x += g[0].length + 1; } return x - 1; },
    jedes: f => { const K = F.map(r => [...r]); K.forEach((r, y) => r.forEach((z, x) => { const n = f(x, y, z); if (n !== undefined && n !== null && n !== false) F[y][x] = n === true ? '#' : farbig(n); })); },
    nachbarn: (x, y) => { let n = 0; for (let j = -1; j < 2; j++) for (let i = -1; i < 2; i++) if ((i || j) && lies(x + i, y + j) !== '.') n++; return n; },
    spiegeln: (a = 'x') => { F = a === 'y' ? F.reverse() : F.map(r => r.reverse()); }, symmetrisch: () => F.forEach(r => r.forEach((z, x) => { if (z !== '.') r[r.length - 1 - x] = z; })),
    drehen: (n = 1) => { for (; n-- > 0;) F = F[0].map((_, x) => F.map(r => r[x]).reverse()); }, schieben: (dx, dy) => { const K = F.map(r => [...r]); F.forEach((r, y) => r.forEach((_, x) => r[x] = K[y - dy]?.[x - dx] ?? '.')); },
    module: f => F.forEach((r, y) => r.forEach((z, x) => { if (z === '.') return; const m = f(x, y, z); if (m) R.mod[key(x, y)] = { ...R.mod[key(x, y)], ...m }; })),
    stil: s => { for (const k in s) if (k === 'kachel' || k === 'farben' || k === 'fein') R[k] = { ...R[k], ...s[k] }; else if (k !== 'code' && k in VORGABE || ['dreh', 'moduldreh', 'saat', 'dx', 'dy', 'schatten'].includes(k)) R[k] = s[k]; },
    apfel: (o = {}) => { const k = (o.gross ?? 1) * 1.6; R.extra.push({ t: 'apfel', x: 64 + (o.x || 0) * 8 - 24.5 * k, y: 64 + (o.y || 0) * 8 - 27 * k, k, farbe: farbe(o.farbe || '#fff4dc'), hinten: o.hinten ? 1 : 0, echt: 1 }); }, ohneExtras: () => { R.extra = []; },
    zufall: Object.assign(wuerfel(String(R.saat ?? R.name)), {}), rauschen: rauschen(String(R.saat ?? R.name)), hsl, misch, heller: hell, sin: x => Math.sin(x * 2 * Math.PI), cos: x => Math.cos(x * 2 * Math.PI), PI: Math.PI,
  };
  const n = Object.keys(api).filter(k => !['b', 'h'].includes(k));
  new Function('$', ...n, '"use strict";const Breite=()=>$.b,Hoehe=()=>$.h;' + R.code + '\n')(api, ...n.map(k => api[k]));
  eben(); R.bild = F.map(r => r.join('')); return { rezept: R, regler: liste };
}

// ---------- fertige Bewegungen ----------
const BEWEGUNGEN = { keine: 'Keine', kochen: 'Lebendige Linie', aufbau: 'Aufbauen', welle: 'Welle', glitzern: 'Glitzern', licht: 'Wanderndes Licht', atmen: 'Atmen', schaukeln: 'Schaukeln' };
function bewegen(R, art, t) {
  if (!art || art === 'keine') return R; R = { ...voll(R) }; const s = Math.sin(t * 2 * Math.PI), mod = { ...R.mod }, z = [...zellen(R.bild, Object.keys(R.farben).join('')).entries()];
  if (art === 'kochen') return { ...R, hand: R.hand || 1, saat: (R.saat ?? R.name) + '~' + Math.floor(t * 6 + 1e-6) };
  if (art === 'licht') return { ...R, licht: R.licht + t * 360 };
  if (art === 'schaukeln') return { ...R, dreh: (R.dreh || 0) + s * 6 };
  if (art === 'atmen') { const [ox, oy] = ursprung(R), f = 1 + .05 * s; return { ...R, modul: R.modul * f, ox: 64 + (ox - 64) * f, oy: 64 + (oy - 64) * f, extra: R.extra.map(e => e.t === 'apfel' ? { ...e, k: e.k * f, x: 64 + (e.x - 64) * f, y: 64 + (e.y - 64) * f } : e) }; }
  const H = Math.max(1, R.bild.length);
  for (const [k, [x, y]] of z) {
    const m = { ...mod[k] };
    if (art === 'welle') m.dy = (m.dy || 0) + .45 * Math.sin((t + x / 11) * 2 * Math.PI);
    if (art === 'aufbau') { const w = wuerfel('auf' + k)(), a = (H - 1 - y) / H * .55 + w * .12, q = Math.max(0, Math.min(1, (t - a) / .16)), e = 1 - (1 - q) ** 3; if (q >= 1) continue; if (q <= 0) m.weg = 1; else m.dy = -(1 - e) * 9; }
    if (art === 'glitzern') { const w = wuerfel('gl' + k), p = w(), q = Math.max(0, 1 - Math.abs(((t - p + 1.5) % 1) - .5) * 9); if (q <= 0 || w() > .45) continue; const c = R.bild[y][x]; m.farbe = misch(m.farbe || R.farben[c], leucht(R.farben[c]) > .6 ? R.farben.o || '#f4bd45' : '#ffffff', q * .85); }
    mod[k] = m;
  }
  return { ...R, mod };
}
return { svg, voll, messen, pruefen, beheben, laufen, bewegen, ursprung, zellen, umrisse, kachelpfad: k => k.form === 'stufen' ? stufenkachel(voll({ hand: 0, versatz: 0 })) : kachelpfad(k), kontrast, misch, hell, hsl, leucht, wuerfel, teile, md5, setzKontur: k => { KONTUR = k; }, MATERIALIEN, BEWEGUNGEN, KACHELN, MODULFORMEN, ZEICHEN, VORGABE, HAND };
}
const Kern = KernBau();
if (typeof module !== 'undefined') module.exports = Kern;
