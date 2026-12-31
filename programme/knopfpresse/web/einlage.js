// Einlegearbeit: der Motor des Feinschliffs. Laeuft ohne Browser (Node), im Fenster und im Worker.
// Ein Icon ist eine Liste von Stuecken. Jedes Stueck liegt in derselben Ebene, spaeter genannte weichen den frueheren
// um genau eine Fuge aus. Gerechnet wird mit Abstandsfeldern: Fuge, Rundung und Schnitt sind darin nur Plus und Minus.
// Feld: 512 x 512 Einheiten.
function EinlageBau() {
const NORM = { fuge: 8, rund: 7, fase: 5, licht: 60, glanz: 1 };   // Masse des Satzes

// ---------- Farben in OKLCH, damit Hell und Dunkel ihre Farbe behalten ----------
const lin = c => (c /= 255) <= .04045 ? c / 12.92 : ((c + .055) / 1.055) ** 2.4, gam = c => Math.round(255 * ((c = Math.max(0, Math.min(1, c))) <= .0031308 ? 12.92 * c : 1.055 * c ** (1 / 2.4) - .055));
const kurz = c => { c = String(c).replace('#', ''); return c.length === 3 ? [...c].map(z => z + z).join('') : c; };
function lch(c) {
  c = kurz(c); const [r, g, b] = [0, 2, 4].map(i => lin(parseInt(c.slice(i, i + 2), 16)));
  const l = Math.cbrt(.4122214708 * r + .5363325363 * g + .0514459929 * b), m = Math.cbrt(.2119034982 * r + .6806995451 * g + .1073969566 * b), s = Math.cbrt(.0883024619 * r + .2817188376 * g + .6299787005 * b);
  const a = 1.9779984951 * l - 2.428592205 * m + .4505937099 * s, d = .0259040371 * l + .7827717662 * m - .808675766 * s;
  return [.2104542553 * l + .793617785 * m - .0040720468 * s, Math.hypot(a, d), Math.atan2(d, a)];
}
function hex(L, C, H) {
  let v; for (let i = 0; i < 60; i++, C *= .95) {
    const a = C * Math.cos(H), b = C * Math.sin(H), l = (L + .3963377774 * a + .2158037573 * b) ** 3, m = (L - .1055613458 * a - .0638541728 * b) ** 3, s = (L - .0894841775 * a - 1.291485548 * b) ** 3;
    v = [4.0767416621 * l - 3.3077115913 * m + .2309699292 * s, -1.2684380046 * l + 2.6097574011 * m - .3413193965 * s, -.0041960863 * l - .7034186147 * m + 1.707614701 * s];
    if (v.every(q => q > -.002 && q < 1.002)) break;
  }
  return '#' + v.map(q => gam(q).toString(16).padStart(2, '0')).join('');
}
const ton = (c, d, k = 1) => { const [L, C, H] = lch(c); return hex(Math.max(0, Math.min(1, L + d)), C * k, H); };
const misch = (a, b, t) => { a = kurz(a); b = kurz(b); return '#' + [0, 2, 4].map(i => Math.round(parseInt(a.slice(i, i + 2), 16) * (1 - t) + parseInt(b.slice(i, i + 2), 16) * t).toString(16).padStart(2, '0')).join(''); };

// ---------- Formen ----------
const RAD = Math.PI / 180;
const bogen = (x, y, rx, ry, a, b, n) => Array.from({ length: n + 1 }, (_, i) => { const t = (a + (b - a) * i / n) * RAD; return [x + rx * Math.cos(t), y + ry * Math.sin(t)]; });
function flach(d) {      // SVG-Pfad (M L H V C Q A Z, dazu l und a) -> Vielecke
  const t = d.match(/[MLHVCQAZla]|-?\d*\.?\d+/g), aus = []; let i = 0, b = '', rel = false, x = 0, y = 0, p = null; const z = () => +t[i++];
  while (i < t.length) {
    if (/[A-Zal]/.test(t[i])) { rel = t[i] > 'Z'; b = t[i++].toUpperCase(); }
    if (b === 'Z') { p = null; continue; }
    if (b === 'M') { x = z(); y = z(); aus.push(p = [[x, y]]); b = 'L'; continue; }
    if (b === 'L') { x = z() + (rel ? x : 0); y = z() + (rel ? y : 0); } else if (b === 'H') x = z(); else if (b === 'V') y = z();
    else if (b === 'C' || b === 'Q') {
      let q = b === 'C' ? [z(), z(), z(), z(), z(), z()] : [z(), z(), z(), z()]; if (b === 'Q') q = [x + 2 / 3 * (q[0] - x), y + 2 / 3 * (q[1] - y), q[2] + 2 / 3 * (q[0] - q[2]), q[3] + 2 / 3 * (q[1] - q[3]), q[2], q[3]];
      const n = Math.max(6, Math.min(40, Math.ceil((Math.hypot(q[0] - x, q[1] - y) + Math.hypot(q[2] - q[0], q[3] - q[1]) + Math.hypot(q[4] - q[2], q[5] - q[3])) / 5)));
      for (let k = 1; k < n; k++) { const s = k / n, u = 1 - s; p.push([u * u * u * x + 3 * u * u * s * q[0] + 3 * u * s * s * q[2] + s * s * s * q[4], u * u * u * y + 3 * u * u * s * q[1] + 3 * u * s * s * q[3] + s * s * s * q[5]]); }
      x = q[4]; y = q[5];
    } else if (b === 'A') {
      let rx = z(), ry = z(); z(); const gr = z(), sw = z(), X = z() + (rel ? x : 0), Y = z() + (rel ? y : 0), dx = (x - X) / 2, dy = (y - Y) / 2, la = (dx / rx) ** 2 + (dy / ry) ** 2; if (la > 1) { rx *= Math.sqrt(la); ry *= Math.sqrt(la); }
      const k = (gr === sw ? -1 : 1) * Math.sqrt(Math.max(0, ((rx * ry) ** 2 - (rx * dy) ** 2 - (ry * dx) ** 2) / ((rx * dy) ** 2 + (ry * dx) ** 2))), cx = k * rx * dy / ry, cy = -k * ry * dx / rx;
      const a = Math.atan2((dy - cy) / ry, (dx - cx) / rx); let w = Math.atan2((-dy - cy) / ry, (-dx - cx) / rx) - a; if (sw && w < 0) w += 2 * Math.PI; if (!sw && w > 0) w -= 2 * Math.PI;
      const n = Math.max(6, Math.ceil(Math.abs(w) * Math.max(rx, ry) / 5)); for (let j = 1; j < n; j++) p.push([(x + X) / 2 + cx + rx * Math.cos(a + w * j / n), (y + Y) / 2 + cy + ry * Math.sin(a + w * j / n)]); x = X; y = Y;
    }
    p.push([x, y]);
  }
  return aus;
}
// Bausteine. Eine Form ist {v: Vielecke} oder eine Verknuepfung {und|oder|ohne|dick: ...}
const F = {
  pfad: d => ({ v: flach(d) }),
  eckig: (...p) => ({ v: [p] }),
  kasten: (x, y, b, h, r = 0) => { r = Math.min(r, b / 2, h / 2); return { v: [r ? [...bogen(x + b - r, y + r, r, r, -90, 0, 10), ...bogen(x + b - r, y + h - r, r, r, 0, 90, 10), ...bogen(x + r, y + h - r, r, r, 90, 180, 10), ...bogen(x + r, y + r, r, r, 180, 270, 10)] : [[x, y], [x + b, y], [x + b, y + h], [x, y + h]]] }; },
  kreis: (x, y, r, r2 = r) => ({ v: [bogen(x, y, r, r2, 0, 360, Math.max(24, Math.ceil(r / 1.2))).slice(1)] }),
  strich: (w, ...p) => ({ linie: p, w: w / 2 }),             // runde Enden
  keil: (x, y, a, b, r = 720) => ({ v: [[[x, y], ...bogen(x, y, r, r, a - 90, b - 90, 8)]] }),   // 0 = oben, im Uhrzeigersinn
  und: (...a) => ({ und: a }), oder: (...a) => ({ oder: a }), ohne: (a, ...b) => ({ ohne: [a, ...b] }), dick: (a, r) => ({ dick: a, r }),
  dreh: (f, w, x = 256, y = 256) => bild(f, ([a, b]) => { const c = Math.cos(w * RAD), s = Math.sin(w * RAD); a -= x; b -= y; return [x + a * c - b * s, y + a * s + b * c]; }),
  gross: (f, k, x = 256, y = 256, ky = k) => bild(f, ([a, b]) => [x + (a - x) * k, y + (b - y) * ky], Math.sqrt(Math.abs(k * ky))),
  schieb: (f, x, y) => bild(f, ([a, b]) => [a + x, b + y]),
  bild: (f, m, k) => bild(f, m, k),
  zahnrad: (x, y, r, a, n, k = 3) => ({ v: [Array.from({ length: n * 40 }, (_, i) => { const t = i / (n * 40) * 2 * Math.PI, q = r + a * Math.tanh(k * Math.cos(n * t)) / Math.tanh(k); return [x + q * Math.sin(t), y - q * Math.cos(t)]; })] }),
};
function bild(f, m, k = 1) {
  if (f.v) return { v: f.v.map(p => p.map(m)) };
  if (f.linie) return { linie: f.linie.map(m), w: f.w * k };
  if (f.dick) return { dick: bild(f.dick, m, k), r: f.r * k };
  if (f.misch) return { misch: f.misch.map(q => bild(q, m, k)), t: f.t };
  const n = f.und ? 'und' : f.oder ? 'oder' : 'ohne'; return { [n]: f[n].map(q => bild(q, m, k)) };
}
const eck = (x, y, w, h, R) => { const p = 1.5 * R, c = .281 * R, X = x + w, Y = y + h; return F.pfad(`M${x + p} ${y}H${X - p}C${X - c} ${y} ${X} ${y + c} ${X} ${y + p}V${Y - p}C${X} ${Y - c} ${X - c} ${Y} ${X - p} ${Y}H${x + p}C${x + c} ${Y} ${x} ${Y - c} ${x} ${Y - p}V${y + p}C${x} ${y + c} ${x + c} ${y} ${x + p} ${y}Z`); };
const KACHEL = eck(28, 28, 456, 456, 108);

// ---------- Abstandsfelder ----------
// Eine Karte ist ein rechteckiger Ausschnitt des Rasters: Spalten a..c, Zeilen b..e, dazu je Punkt der Abstand zum Rand
// (innen negativ). Ausserhalb des Ausschnitts gilt der Wert weit. So kostet ein kleines Stueck auch wenig Zeit.
function Tisch(h = 2) {       // h: Maschenweite. 1 fuer den Satz, 2 zum Ansehen, 4 beim Ziehen
  const N = Math.round(512 / h) + 5, O = -2 * h, X = i => O + i * h;     // zwei Maschen Rand
  function karte(x0, y0, x1, y1, weit) {
    const a = Math.max(0, Math.floor((x0 - weit - O) / h)), b = Math.max(0, Math.floor((y0 - weit - O) / h)), c = Math.max(a, Math.min(N, Math.ceil((x1 + weit - O) / h) + 1)), e = Math.max(b, Math.min(N, Math.ceil((y1 + weit - O) / h) + 1));
    return { a, b, c, e, w: c - a, weit, d: new Float32Array((c - a) * (e - b)) };
  }
  const rahmen = (v, weit) => { let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9; for (const p of v) for (const q of p) { if (q[0] < x0) x0 = q[0]; if (q[0] > x1) x1 = q[0]; if (q[1] < y0) y0 = q[1]; if (q[1] > y1) y1 = q[1]; } return karte(x0, y0, x1, y1, weit); };
  function strecke(K, p, q, B) {   // kleinster Abstand (im Quadrat) zur Strecke, nur im Band
    const dx = q[0] - p[0], dy = q[1] - p[1], L = dx * dx + dy * dy || 1e-9, d = K.d, y0 = Math.max(K.b, Math.floor((Math.min(p[1], q[1]) - B - O) / h)), y1 = Math.min(K.e - 1, Math.ceil((Math.max(p[1], q[1]) + B - O) / h)), schraeg = Math.abs(dy) > 1e-6, bx = schraeg ? B * Math.sqrt(L) / Math.abs(dy) : 0;
    for (let j = y0; j <= y1; j++) {
      const py = X(j) - p[1]; let l = Math.min(p[0], q[0]) - B, r = Math.max(p[0], q[0]) + B;
      if (schraeg) { const m = p[0] + py * dx / dy; l = Math.max(l, m - bx); r = Math.min(r, m + bx); }   // Streifen entlang der Strecke
      for (let i = Math.max(K.a, Math.floor((l - O) / h)), z = Math.min(K.c - 1, Math.ceil((r - O) / h)), k = (j - K.b) * K.w + i - K.a; i <= z; i++, k++) { const px = X(i) - p[0]; let t = (px * dx + py * dy) / L; t = t < 0 ? 0 : t > 1 ? 1 : t; const u = px - t * dx, v = py - t * dy, g = u * u + v * v; if (g < d[k]) d[k] = g; }
    }
  }
  function vieleck(v, B) {     // gerade/ungerade
    const K = rahmen(v, B), d = K.d.fill(B * B);
    for (const p of v) for (let i = 0; i < p.length; i++) strecke(K, p[i], p[i + 1 < p.length ? i + 1 : 0], B);
    for (let k = 0; k < d.length; k++) d[k] = Math.sqrt(d[k]);
    const reihe = Array.from({ length: K.e - K.b }, () => []);
    for (const p of v) for (let i = 0; i < p.length; i++) {
      let s = p[i], t = p[i + 1 < p.length ? i + 1 : 0]; if (s[1] === t[1]) continue; if (s[1] > t[1]) [s, t] = [t, s];
      for (let j = Math.max(K.b, Math.ceil((s[1] - 1e-7 - O) / h)); j < K.e; j++) { const y = X(j) + 1e-7; if (y < s[1]) continue; if (y >= t[1]) break; reihe[j - K.b].push(s[0] + (y - s[1]) / (t[1] - s[1]) * (t[0] - s[0])); }
    }
    reihe.forEach((s, j) => { s.sort((x, y) => x - y); for (let q = 0; q + 1 < s.length; q += 2) for (let i = Math.max(K.a, Math.ceil((s[q] - O) / h)); i < K.c && X(i) <= s[q + 1]; i++) d[j * K.w + i - K.a] *= -1; });
    return K;
  }
  const ueber = (K, Q, f) => { const a = Math.max(K.a, Q.a), c = Math.min(K.c, Q.c); for (let j = Math.max(K.b, Q.b), e = Math.min(K.e, Q.e); j < e; j++) for (let i = a, k = (j - K.b) * K.w + a - K.a, q = (j - Q.b) * Q.w + a - Q.a; i < c; i++, k++, q++) f(k, q); };   // gemeinsamer Ausschnitt
  function neu(a, b, c, e, weit) { c = Math.max(a, c); e = Math.max(b, e); return { a, b, c, e, w: c - a, weit, d: new Float32Array((c - a) * (e - b)).fill(weit) }; }
  function feld(f, B = 28) {
    if (f.v) return vieleck(f.v, B);
    if (f.linie) { const D = B + f.w, K = rahmen([f.linie], D), d = K.d.fill(D * D); for (let i = 0; i + 1 < f.linie.length; i++) strecke(K, f.linie[i], f.linie[i + 1], D); for (let k = 0; k < d.length; k++) d[k] = Math.sqrt(d[k]) - f.w; K.weit = B; return K; }
    if (f.dick) { const K = feld(f.dick, B + Math.abs(f.r)); for (let k = 0; k < K.d.length; k++) K.d[k] -= f.r; K.weit -= f.r; return K; }
    if (f.misch) {   // zwischen zwei Formen: t = 0 ist die erste, 1 die zweite
      const [P, Q] = f.misch.map(q => feld(q, B + 32)), t = f.t, w = B, K = neu(Math.min(P.a, Q.a), Math.min(P.b, Q.b), Math.max(P.c, Q.c), Math.max(P.e, Q.e), w), S = new Float32Array(K.d.length).fill(P.weit);
      ueber(K, P, (k, q) => S[k] = P.d[q]); K.d.fill(Q.weit); ueber(K, Q, (k, q) => K.d[k] = Q.d[q]); for (let k = 0; k < S.length; k++) K.d[k] = Math.min(w, S[k] + (K.d[k] - S[k]) * t); return K;
    }
    const l = (f.und || f.oder || f.ohne).map(q => feld(q, B)), P = l[0];
    if (f.ohne) { for (const Q of l.slice(1)) ueber(P, Q, (k, q) => { if (-Q.d[q] > P.d[k]) P.d[k] = -Q.d[q]; }); return P; }
    if (f.oder) { const K = neu(...['a', 'b'].map(s => Math.min(...l.map(q => q[s]))), ...['c', 'e'].map(s => Math.max(...l.map(q => q[s]))), B); for (const Q of l) ueber(K, Q, (k, q) => { if (Q.d[q] < K.d[k]) K.d[k] = Q.d[q]; }); return K; }
    const K = neu(...['a', 'b'].map(s => Math.max(...l.map(q => q[s]))), ...['c', 'e'].map(s => Math.min(...l.map(q => q[s]))), B); K.d.fill(-1e9); for (const Q of l) ueber(K, Q, (k, q) => { if (Q.d[q] > K.d[k]) K.d[k] = Q.d[q]; }); return K;
  }
  function linie(K, wert) {        // Hoehenlinie als geschlossene Zuege, innen liegt rechts
    const { w, d } = K, H = K.e - K.b, nach = new Int32Array(w * H * 2).fill(-1), anfang = [];
    const z = (p, q) => { nach[p] = q; anfang.push(p); };   // Kante 2n: von n nach rechts, 2n + 1: von n nach unten
    for (let j = 0; j < H - 1; j++) for (let i = 0, n = j * w; i < w - 1; i++, n++) {
      const a = d[n] < wert, b = d[n + 1] < wert, c = d[n + w + 1] < wert, e = d[n + w] < wert; if (a === b && b === c && c === e) continue;
      const o = n * 2, r = n * 2 + 3, u = (n + w) * 2, l = n * 2 + 1, voll = d[n] + d[n + 1] + d[n + w] + d[n + w + 1] < 4 * wert;
      switch (a | b << 1 | c << 2 | e << 3) {
        case 1: z(l, o); break; case 2: z(o, r); break; case 3: z(l, r); break; case 4: z(r, u); break;
        case 5: if (voll) { z(l, u); z(r, o); } else { z(l, o); z(r, u); } break;
        case 6: z(o, u); break; case 7: z(l, u); break; case 8: z(u, l); break; case 9: z(u, o); break;
        case 10: if (voll) { z(o, l); z(u, r); } else { z(o, r); z(u, l); } break;
        case 11: z(u, r); break; case 12: z(r, l); break; case 13: z(r, o); break; case 14: z(o, l); break;
      }
    }
    const ort = k => { const n = k >> 1, i = n % w, x = X(i + K.a), y = X((n - i) / w + K.b), t = (d[n] - wert) / (d[n] - d[k & 1 ? n + w : n + 1]) * h; return k & 1 ? [x, y + t] : [x + t, y]; }, aus = [];
    for (const s of anfang) { if (nach[s] < 0) continue; const zug = []; let k = s, vor = null, n = 0; do { const p = ort(k), m = nach[k]; n++; if (!vor || Math.hypot(p[0] - vor[0], p[1] - vor[1]) > h * .3) zug.push(vor = p); nach[k] = -1; k = m; } while (k >= 0 && k !== s && nach[k] >= 0); if (n > 3 && zug.length > 3) aus.push(zug); }
    return aus;
  }
  return { feld, linie, vieleck, ueber, neu, N, h };
}

function knapp(z, tol) {      // Punkte weglassen, die auf der Linie liegen (Douglas-Peucker). Spart beim Rechnen das meiste
  const n = z.length; if (n < 8) return z; let m = 0, w = 0; for (let i = 1; i < n; i++) { const a = Math.hypot(z[i][0] - z[0][0], z[i][1] - z[0][1]); if (a > w) { w = a; m = i; } }
  const p = [...z, z[0]], bleibt = new Uint8Array(n + 1), st = [[0, m], [m, n]]; bleibt[0] = bleibt[m] = 1;
  while (st.length) { const [a, b] = st.pop(), A = p[a], dx = p[b][0] - A[0], dy = p[b][1] - A[1], L = Math.hypot(dx, dy) || 1e-9; let g = tol, k = 0; for (let i = a + 1; i < b; i++) { const d = Math.abs((p[i][0] - A[0]) * dy - (p[i][1] - A[1]) * dx) / L; if (d > g) { g = d; k = i; } } if (k) { bleibt[k] = 1; st.push([a, k], [k, b]); } }
  return z.filter((_, i) => bleibt[i]);
}

// ---------- Kurven: Punktzuege als wenige Bezierkurven (Schneider) ----------
function kurven(p, tol) {
  const n = p.length, m = (a, b, t) => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t], V = (a, b) => [b[0] - a[0], b[1] - a[1]], E = v => { const l = Math.hypot(...v) || 1; return [v[0] / l, v[1] / l]; }, P = (a, b) => a[0] * b[0] + a[1] * b[1];
  const vor = (i, w) => { let l = 0, k = i; while (l < w) { const a = p[k % n]; k++; l += Math.hypot(...V(a, p[k % n])); if (k - i > n) break; } return p[k % n]; }, rueck = (i, w) => { let l = 0, k = i + n; while (l < w) { const a = p[(k + n) % n]; k--; l += Math.hypot(...V(a, p[(k + n) % n])); if (i + n - k > n) break; } return p[(k + n) % n]; };
  const knick = p.map((q, i) => P(E(V(rueck(i, 2.4), q)), E(V(q, vor(i, 2.4))))), scharf = [];
  for (let i = 0; i < n; i++) if (knick[i] < .72 && knick[i] <= knick[(i + n - 1) % n] && knick[i] < knick[(i + 1) % n]) scharf.push(i);
  const start = scharf.length ? scharf : [0], Z = v => { v = Math.round(v * 10) / 10; return Object.is(v, -0) ? 0 : v; }, Q = a => Z(a[0]) + ' ' + Z(a[1]);
  let d = 'M' + Q(p[start[0]]);
  const mitte = i => E(V(rueck(i, 1.6), vor(i, 1.6)));
  function stueck(s, t1, t2) {
    const k = s.length, a = s[0], b = s[k - 1], L = Math.hypot(...V(a, b));
    let ab = 0; if (L > 0) for (const q of s) ab = Math.max(ab, Math.abs((q[0] - a[0]) * (b[1] - a[1]) - (q[1] - a[1]) * (b[0] - a[0])) / L);
    if (k < 3 || L > 0 && ab < tol * .8) { d += 'L' + Q(b); return; }
    let u = [0]; for (let i = 1; i < k; i++) u.push(u[i - 1] + Math.hypot(...V(s[i - 1], s[i]))); u = u.map(q => q / u[k - 1]);
    let mx, wo;
    for (let r = 0; r < 5; r++) {
      let c00 = 0, c01 = 0, c11 = 0, x0 = 0, x1 = 0;
      for (let i = 0; i < k; i++) { const t = u[i], w = 1 - t, b0 = w * w * w, b1 = 3 * w * w * t, b2 = 3 * w * t * t, b3 = t * t * t, A = [t1[0] * b1, t1[1] * b1], B = [t2[0] * b2, t2[1] * b2], R = [s[i][0] - a[0] * (b0 + b1) - b[0] * (b2 + b3), s[i][1] - a[1] * (b0 + b1) - b[1] * (b2 + b3)]; c00 += P(A, A); c01 += P(A, B); c11 += P(B, B); x0 += P(A, R); x1 += P(B, R); }
      const D = c00 * c11 - c01 * c01; let al = D ? (x0 * c11 - x1 * c01) / D : 0, be = D ? (c00 * x1 - c01 * x0) / D : 0; if (!(al > L * .001) || !(be > L * .001) || al > L * 3 || be > L * 3) al = be = L / 3;
      const c1 = [a[0] + t1[0] * al, a[1] + t1[1] * al], c2 = [b[0] + t2[0] * be, b[1] + t2[1] * be], K = t => { const w = 1 - t; return [0, 1].map(i => w * w * w * a[i] + 3 * w * w * t * c1[i] + 3 * w * t * t * c2[i] + t * t * t * b[i]); };
      mx = 0; wo = k >> 1; for (let i = 1; i < k - 1; i++) { const e = Math.hypot(...V(K(u[i]), s[i])); if (e > mx) { mx = e; wo = i; } }
      if (mx < tol) { d += 'C' + Q(c1) + ' ' + Q(c2) + ' ' + Q(b); return; }
      if (mx > tol * 12) break;
      for (let i = 1; i < k - 1; i++) { const t = u[i], w = 1 - t, q = V(s[i], K(t)), g = [0, 1].map(j => 3 * w * w * (c1[j] - a[j]) + 6 * w * t * (c2[j] - c1[j]) + 3 * t * t * (b[j] - c2[j])), g2 = [0, 1].map(j => 6 * w * (c2[j] - 2 * c1[j] + a[j]) + 6 * t * (b[j] - 2 * c2[j] + c1[j])), ne = P(g, g) + P(q, g2); if (ne) u[i] = Math.max(0, Math.min(1, t - P(q, g) / ne)); }
    }
    const g = s.idx + wo, t = mitte(g % n), l = s.slice(0, wo + 1), r = s.slice(wo); l.idx = s.idx; r.idx = g; stueck(l, t1, [-t[0], -t[1]]); stueck(r, t, t2);
  }
  start.forEach((a, j) => {
    let b = start[(j + 1) % start.length]; if (b <= a) b += n; const s = []; for (let i = a; i <= b; i++) s.push(p[i % n]); s.idx = a;
    const rund = !scharf.length, t1 = rund ? mitte(a) : E(V(p[a], vor(a, 1.6))), t2 = rund ? mitte(b % n) : E(V(p[b % n], rueck(b % n, 1.6))); stueck(s, t1, rund ? [-t2[0], -t2[1]] : t2);
  });
  return d + 'Z';
}

// ---------- Legen ----------
// icon: { form, fuge: Farbe, teile: [{ f: Form, c: Farbe, w: Schleifrichtung, r: Rundung, k: Glanz } | { pixel: [x, y, Kante], c }] }
// Der wichtigste Teil steht zuerst, der Grund zuletzt.
function legen(icon, mass = {}, h = 2) {
  const M = { ...NORM, ...mass }, T = Tisch(h), form = icon.form || KACHEL, gr = Math.max(M.rund, ...icon.teile.map(t => t.r || 0)), band = gr + 2 * h + 2, aus = [], B = 2 * gr + M.fuge + 2 * h + 2;
  const dF = T.feld(form, band), belegt = T.neu(0, 0, T.N, T.N, B), nimm = K => T.ueber(belegt, K, (b, k) => { if (K.d[k] < belegt.d[b]) belegt.d[b] = K.d[k]; });
  for (const t of icon.teile) {
    if (t.pixel) {
      const [x, y, s] = t.pixel, q = F.kasten(x - s / 2, y - s / 2, s, s); aus.push({ t, pixel: [x - s / 2, y - s / 2, s], zuege: q.v }); nimm(T.feld(q, B)); continue;
    }
    const K = T.feld(t.f, band), d = K.d, r = Math.min(t.r ?? M.rund, t.r != null && M.rund < NORM.rund ? M.rund : 1e9), innen = new Uint8Array(d.length); if (!d.length) continue;
    T.ueber(K, dF, (k, q) => { innen[k] = 1; if (dF.d[q] > d[k]) d[k] = dF.d[q]; }); for (let k = 0; k < d.length; k++) if (!innen[k] && d[k] < band) d[k] = band;   // was ueber die Form ragt, faellt weg
    T.ueber(K, belegt, (k, b) => { const v = M.fuge - belegt.d[b]; if (v > d[k]) d[k] = v; });
    const eng = T.linie(K, -r); if (!eng.length) continue;
    const e = T.vieleck(eng.map(z => knapp(z, .03)), B); for (let k = 0; k < e.d.length; k++) e.d[k] -= r;
    for (const g of gruppen(T.linie(e, 0))) aus.push({ t, zuege: g });
    nimm(e);
  }
  return { form, teile: aus, M };
}
const KLEIN = 260;             // kleinere Splitter bleiben Fuge
const inhalt = z => { let a = 0; for (let i = 0; i < z.length; i++) { const p = z[i], q = z[(i + 1) % z.length]; a += p[0] * q[1] - q[0] * p[1]; } return a / 2; };
const drin = (p, z) => { let c = false; for (let i = 0, j = z.length - 1; i < z.length; j = i++) if ((z[i][1] > p[1]) !== (z[j][1] > p[1]) && p[0] < (z[j][0] - z[i][0]) * (p[1] - z[i][1]) / (z[j][1] - z[i][1]) + z[i][0]) c = !c; return c; };
function gruppen(zuege) {      // jedes zusammenhaengende Stueck fuer sich, mit seinen Loechern
  const vz = Math.sign(zuege.reduce((a, z) => Math.abs(inhalt(z)) > Math.abs(a) ? inhalt(z) : a, 0)), g = zuege.filter(z => inhalt(z) * vz > KLEIN).map(z => [z]);
  for (const z of zuege) if (inhalt(z) * vz < 0) { const w = g.filter(q => drin(z[0], q[0])).sort((a, b) => Math.abs(inhalt(a[0])) - Math.abs(inhalt(b[0])))[0]; if (w) w.push(z); }
  return g;
}

// ---------- Bild ----------
function svg(icon, mass, h = 2, tol = .14) {
  const { form, teile, M } = legen(icon, mass, h), T1 = v => Math.round(v * 10) / 10, a = M.licht * RAD, vx = T1(Math.cos(a) * M.fase), vy = T1(Math.sin(a) * M.fase);
  const d = z => z.map(q => kurven(q, tol)).join('');
  let defs = '', b = `<path d="${d(kontur(form, h))}" fill="${icon.fuge}"/>`;
  teile.forEach((s, i) => {
    // Geschliffenes schimmert: je nachdem, wie das Licht zur Schleifrichtung steht, ist ein Stueck heller oder dunkler
    const schimmer = q => Math.cos(2 * ((s.t.w ?? 0) - q) * RAD), hu = s.pixel ? 0 : .03 * M.glanz * (schimmer(M.licht) - schimmer(60)), c = Math.abs(hu) > .001 ? ton(s.t.c, hu, 1) : s.t.c;
        if (s.pixel) { b += `<rect x="${s.pixel[0]}" y="${s.pixel[1]}" width="${s.pixel[2]}" height="${s.pixel[2]}" fill="${c}"/>`; return; }
    const xs = s.zuege[0].map(p => p[0]), ys = s.zuege[0].map(p => p[1]), x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys);
    const w = ((s.t.w ?? 0) + M.licht - 60) * RAD, dx = Math.sin(w), dy = -Math.cos(w), L = Math.abs(dx) * (x1 - x0) / 2 + Math.abs(dy) * (y1 - y0) / 2, X = (x0 + x1) / 2, Y = (y0 + y1) / 2, k = (s.t.k ?? .05) * M.glanz, weiss = lch(c)[0] > .93;
    const u = s.t.bis ? c : weiss ? ton(c, -k * .7, 1.6) : ton(c, -k, 1.03), o = s.t.bis || (weiss ? ton(c, k * .3, .7) : ton(c, k, .99)), R = Math.round;
    defs += `<path id="s${i}" fill-rule="evenodd" d="${d(s.zuege)}"/>` + (k ? `<linearGradient id="v${i}" gradientUnits="userSpaceOnUse" x1="${R(X - dx * L)}" y1="${R(Y - dy * L)}" x2="${R(X + dx * L)}" y2="${R(Y + dy * L)}"><stop stop-color="${u}"/><stop offset="1" stop-color="${o}"/></linearGradient>` : '');
    const fuell = k ? `url(#v${i})` : c;
    if (!M.fase) { b += `<use href="#s${i}" fill="${fuell}"/>`; return; }
    defs += `<clipPath id="k${i}"><use href="#s${i}"/></clipPath><clipPath id="l${i}"><use href="#s${i}" x="${vx}" y="${vy}"/></clipPath>`;
    b += `<g clip-path="url(#k${i})"><use href="#s${i}" fill="${misch(c, ton(c, .16, .75), .85)}"/><use href="#s${i}" x="${vx}" y="${vy}" fill="${misch(c, ton(c, -.17, 1.05), .6)}"/><g clip-path="url(#l${i})"><use href="#s${i}" x="${-vx}" y="${-vy}" fill="${fuell}"/></g></g>`;
  });
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512"><defs>${defs}</defs>${b}</svg>`;
}
const kontur = (f, h) => { const T = Tisch(h); return T.linie(T.feld(f, 3 * h), 0); };
return { NORM, F, KACHEL, eck, legen, svg, knapp, ton, misch, lch, farbe: hex, kurven, flach, Tisch };
}
const Einlage = EinlageBau();
if (typeof module !== 'undefined') module.exports = Einlage;
