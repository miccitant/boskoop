// Aus einem fertigen App-Icon wird ein Entwurf nach Heidis Regeln: ein Raster, wenige Farben, eine Masse.
// Nimmt die Bildpunkte (RGBA, quadratisch) und gibt Rezepte fuer Kern.svg zurueck. Rechnet nur, zeigt nichts an.
//   const Z = Vorlage.zerlegen(daten, 192);  Vorlage.ARTEN.map(a => Vorlage.entwurf(Z, 'Name', a))
function VorlageBau() {
const FASSUNG = 2;   // hochzaehlen, wenn die Entwuerfe im Feinschliff anders aussehen: dann macht „Alle Apps umwandeln“ von selbst neue
const Einlegen = typeof Einlage !== 'undefined' ? Einlage : require('./einlage.js');
const LEINWAND = '#fff4dc', TINTE = '#241519', GRUENDE = ['#232a52', '#2357b6', '#1c6a66', '#a8352a', '#4c259c', '#a82a55', '#2c7748', '#44506a', '#f4bd45', '#dc7a2f', '#5fb0dc', '#241519', '#fff4dc'];
const lin = Array.from({ length: 256 }, (_, i) => (i /= 255) <= .04045 ? i / 12.92 : ((i + .055) / 1.055) ** 2.4);
function lab(r, g, b) {   // OKLab
  r = lin[Math.max(0, Math.min(255, Math.round(r)))]; g = lin[Math.max(0, Math.min(255, Math.round(g)))]; b = lin[Math.max(0, Math.min(255, Math.round(b)))];
  const l = Math.cbrt(.4122214708 * r + .5363325363 * g + .0514459929 * b), m = Math.cbrt(.2119034982 * r + .6806995451 * g + .1073969566 * b), s = Math.cbrt(.0883024619 * r + .2817188376 * g + .6299787005 * b);
  return [.2104542553 * l + .793617785 * m - .0040720468 * s, 1.9779984951 * l - 2.428592205 * m + .4505937099 * s, .0259040371 * l + .7827717662 * m - .808675766 * s];
}
function hex([L, a, b]) {
  const l = (L + .3963377774 * a + .2158037573 * b) ** 3, m = (L - .1055613458 * a - .0638541728 * b) ** 3, s = (L - .0894841775 * a - 1.291485548 * b) ** 3;
  return '#' + [4.0767416621 * l - 3.3077115913 * m + .2309699292 * s, -1.2684380046 * l + 2.6097574011 * m - .3413193965 * s, -.0041960863 * l - .7034186147 * m + 1.707614701 * s].map(v => Math.max(0, Math.min(255, Math.round(255 * (v <= .0031308 ? 12.92 * v : 1.055 * Math.max(0, v) ** (1 / 2.4) - .055)))).toString(16).padStart(2, '0')).join('');
}
const vonHex = h => lab(...[1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16)));
const ab = (p, q) => Math.hypot((p[0] - q[0]) * .8, (p[1] - q[1]) * 1.6, (p[2] - q[2]) * 1.6);   // Ton zaehlt mehr als Licht: Schatten und Verlaeufe gehoeren zusammen

// ---------- 1. Bild lesen, Kachel erkennen ----------
function lesen(daten, n) {
  const N = n * n, A = new Uint8Array(N), P = Array(N); let x0 = n, y0 = n, x1 = -1, y1 = -1;
  for (let i = 0; i < N; i++) { const a = daten[i * 4 + 3]; if (a > 140) { A[i] = 1; P[i] = lab(daten[i * 4], daten[i * 4 + 1], daten[i * 4 + 2]); const x = i % n, y = (i - x) / n; if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; } }
  return x1 < 0 ? null : { n, A, P, x0, y0, x1: x1 + 1, y1: y1 + 1 };
}
function abstand(A, n) {   // Abstand zum Rand der Flaeche (Schachbrett genuegt)
  const D = new Float32Array(n * n); const w = (i, j, d) => { const v = (j < 0 ? 0 : D[j]) + d; if (v < D[i]) D[i] = v; };
  for (let i = 0; i < D.length; i++) { D[i] = A[i] ? 1e6 : 0; if (A[i]) { const x = i % n, y = (i - x) / n; w(i, x ? i - 1 : -1, 1); w(i, y ? i - n : -1, 1); w(i, x && y ? i - n - 1 : -1, 1.4); w(i, y && x < n - 1 ? i - n + 1 : -1, 1.4); } }
  for (let i = D.length - 1; i >= 0; i--) if (A[i]) { const x = i % n, y = (i - x) / n; w(i, x < n - 1 ? i + 1 : -1, 1); w(i, y < n - 1 ? i + n : -1, 1); w(i, x < n - 1 && y < n - 1 ? i + n + 1 : -1, 1.4); w(i, y < n - 1 && x ? i + n - 1 : -1, 1.4); }
  return D;
}
function huelle(A, n) {   // Anteil der Flaeche an ihrer konvexen Huelle
  const p = []; let f = 0; for (let y = 0; y < n; y++) { let l = -1, r = -1; for (let x = 0; x < n; x++) if (A[y * n + x]) { f++; if (l < 0) l = x; r = x + 1; } if (l >= 0) p.push([l, y], [r, y], [l, y + 1], [r, y + 1]); }
  p.sort((a, b) => a[0] - b[0] || a[1] - b[1]); const k = (o, a, b) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]), H = []; for (const q of p) { while (H.length > 1 && k(H.at(-2), H.at(-1), q) <= 0) H.pop(); H.push(q); } const t = H.length + 1; for (const q of p.reverse()) { while (H.length >= t && k(H.at(-2), H.at(-1), q) <= 0) H.pop(); H.push(q); }
  let s = 0; for (let i = 0; i < H.length - 1; i++) s += H[i][0] * H[i + 1][1] - H[i + 1][0] * H[i][1]; return f / Math.abs(s / 2);
}
function ebene(punkte) {   // Farbe des Grundes als sanfter Verlauf c0 + c1 x + c2 y, Ausreisser fallen heraus
  let c = null, W = punkte.map(() => 1); const med = k => punkte.map(p => p[2][k]).sort((a, b) => a - b)[punkte.length >> 1], m = [med(0), med(1), med(2)];
  punkte.forEach((p, i) => W[i] = ab(p[2], m) < .22 ? 1 : 0);
  for (let r = 0; r < 5; r++) {
    const S = Array.from({ length: 3 }, () => [0, 0, 0]), T = [[0, 0, 0], [0, 0, 0], [0, 0, 0]]; punkte.forEach(([x, y, q], i) => { if (!W[i]) return; const v = [1, x, y]; for (let a = 0; a < 3; a++) { for (let b = 0; b < 3; b++) S[a][b] += v[a] * v[b]; for (let k = 0; k < 3; k++) T[k][a] += v[a] * q[k]; } });
    for (let a = 0; a < 3; a++) S[a][a] += 1e-6 + (a ? punkte.length * 1e-3 : 0);
    c = T.map(t => loese(S, t)); punkte.forEach(([x, y, q], i) => W[i] = ab(q, c.map(z => z[0] + z[1] * x + z[2] * y)) < .09 ? 1 : 0); if (!W.some(Boolean)) break;
  }
  return { bei: (x, y) => c.map(z => z[0] + z[1] * x + z[2] * y), anteil: W.reduce((a, b) => a + b, 0) / W.length };
}
function loese(S, t) { const M = S.map((r, i) => [...r, t[i]]); for (let i = 0; i < 3; i++) { let p = i; for (let j = i + 1; j < 3; j++) if (Math.abs(M[j][i]) > Math.abs(M[p][i])) p = j; [M[i], M[p]] = [M[p], M[i]]; for (let j = 0; j < 3; j++) if (j !== i) { const f = M[j][i] / M[i][i]; for (let k = i; k < 4; k++) M[j][k] -= f * M[i][k]; } } return M.map((r, i) => r[3] / r[i]); }
function otsu(w) { const B = 64, h = new Float32Array(B), mx = .5; for (const v of w) h[Math.min(B - 1, Math.floor(v / mx * B))]++; let s = 0, S = 0, n = 0, b = 0, best = 0; h.forEach((c, i) => S += c * i); for (let i = 0; i < B; i++) { n += h[i]; s += h[i] * i; if (!n || n === w.length) continue; const v = n * (w.length - n) * (s / n - (S - s) / (w.length - n)) ** 2; if (v > best) { best = v; b = i; } } return (b + 1) / B * mx; }
function teile(n, F) {   // zusammenhaengende Stuecke
  const T = new Int32Array(F.length).fill(-1), l = []; for (let s = 0; s < F.length; s++) if (F[s] && T[s] < 0) { const st = [s], id = l.length; let g = 0, tief = 0; T[s] = id; while (st.length) { const i = st.pop(), x = i % n; g++; for (const j of [x ? i - 1 : -1, x < n - 1 ? i + 1 : -1, i - n, i + n]) if (j >= 0 && j < F.length && F[j] && T[j] < 0) { T[j] = id; st.push(j); } } l.push(g); } return { T, l };
}
function kreis(n, F, B) {   // runde Scheibe in der Mitte der Kachel, auch wenn die Figur bis an ihren Rand reicht
  let a = n, b = n, c = -1, d = -1, s = 0, r = 0; F.forEach((v, i) => { if (v) { const x = i % n, y = (i - x) / n; a = Math.min(a, x); c = Math.max(c, x + 1); b = Math.min(b, y); d = Math.max(d, y + 1); s++; } }); const R = (c - a + d - b) / 4, mx = (a + c) / 2, my = (b + d) / 2, g = Math.max(B.x1 - B.x0, B.y1 - B.y0);
  if (Math.abs(c - a - d + b) > .12 * R || Math.hypot(mx - (B.x0 + B.x1) / 2, my - (B.y0 + B.y1) / 2) > .04 * g) return 0; F.forEach((v, i) => { if (v && Math.hypot(i % n + .5 - mx, Math.floor(i / n) + .5 - my) > 1.04 * R) r++; }); return r < .01 * s && s > .55 * Math.PI * R * R ? Math.PI * R * R : 0;
}
function scheibe(n, F) {   // liegt hinter dem Rahmen wieder eine geschlossene Scheibe? (weisser Ring, darin die eigentliche Kachel)
  const V = new Uint8Array(F.length).fill(1); for (let a = 0; a < n; a++) { let l = n, r = -1, o = n, u = -1; for (let b = 0; b < n; b++) { if (F[a * n + b]) { l = Math.min(l, b); r = b; } if (F[b * n + a]) { o = Math.min(o, b); u = b; } } for (let b = 0; b < n; b++) { if (b < l || b > r) V[a * n + b] = 0; if (b < o || b > u) V[b * n + a] = 0; } }
  const g = V.reduce((a, b) => a + b, 0); if (huelle(V, n) < .95) return 0; const D = abstand(V, n); let k = 0, t = 0; for (let i = 0; i < V.length; i++) if (V[i] && D[i] < .05 * Math.sqrt(g)) { k++; t += F[i]; } return t / k > .8 ? g : 0;
}
function zerlegen(daten, seite) {
  const B = lesen(daten, seite); if (!B) return null; const { n, A, P } = B, w = B.x1 - B.x0, h = B.y1 - B.y0, D = abstand(A, n), voll = A.reduce((a, b) => a + b, 0), g = Math.max(w, h), eckig = voll / (w * h), rund = huelle(A, n);
  let kachel = null, F = A;
  if (rund > .93 && eckig > .7 && w / h > .62 && w / h < 1.6) {
    // vom Rand nach innen: der erste Ring mit einer ruhigen Farbe ist der Grund (ein Rahmen davor zaehlt nicht)
    let vor = null; for (const [a, b] of [[.025, .075], [.08, .12], [.12, .16], [.16, .2]]) {
      const ring = []; for (let i = 0; i < A.length; i++) if (D[i] > a * g && D[i] <= b * g) ring.push([i % n / n, Math.floor(i / n) / n, P[i]]); if (ring.length < 40) continue;
      const e = ebene(ring); if (e.anteil < .72) continue;
      const E = new Float32Array(A.length), innen = []; for (let i = 0; i < A.length; i++) if (A[i] && D[i] > a * g) { E[i] = ab(P[i], e.bei(i % n / n, Math.floor(i / n) / n)); innen.push(E[i]); }
      const t = Math.max(.07, Math.min(.2, otsu(innen) * .9)), Q = Uint8Array.from(E, v => v > t ? 1 : 0), { T, l } = teile(n, Q); for (let i = 0; i < Q.length; i++) if (Q[i] && l[T[i]] < voll * .0025) Q[i] = 0;
      const f = Q.reduce((x, y) => x + y, 0) / voll; if (f < .04 || f > .7) continue;
      let m = [0, 0, 0], k = 0; for (let i = 0; i < A.length; i++) if (A[i] && !Q[i] && D[i] > a * g) { for (let q = 0; q < 3; q++) m[q] += P[i][q]; k++; } m = m.map(v => v / k); if (vor && (ab(vor, m) < .12 || Math.max(scheibe(n, F), kreis(n, F, B)) < voll * .4)) continue; vor = kachel = m; F = Q;
    }
  }
  if (!kachel) { const { T, l } = teile(n, A); F = Uint8Array.from(A, (v, i) => v && l[T[i]] > voll * .004 ? 1 : 0); }
  const { T, l } = teile(n, F), gr = Math.max(...l), sum = l.reduce((a, b) => a + b, 0); if (l.filter(v => v > voll * .001).length > 6 && gr > sum * .5) F = Uint8Array.from(F, (v, i) => v && l[T[i]] > gr * .12 ? 1 : 0);   // Zierrat um eine klare Figur weglassen
  return { ...B, F, kachel };
}

// ---------- 2. Farben ----------
function farben(Z, hoechstens) {   // erst viele Gruppen, dann die aehnlichsten zusammenlegen
  const p = []; for (let i = 0; i < Z.F.length; i += 3) if (Z.F[i]) p.push(Z.P[i]); let m = [p[p.length >> 1]]; while (m.length < 9) { let b = 0, q = null; for (const v of p) { const d = Math.min(...m.map(u => ab(u, v))); if (d > b) { b = d; q = v; } } if (b < .06) break; m.push(q); }
  let g = []; for (let r = 0; r < 10; r++) { g = m.map(() => [0, 0, 0, 0]); for (const v of p) { let b = 9, k = 0; m.forEach((u, j) => { const d = ab(u, v); if (d < b) { b = d; k = j; } }); g[k][0] += v[0]; g[k][1] += v[1]; g[k][2] += v[2]; g[k][3]++; } g = g.filter(q => q[3]); m = g.map(q => [q[0] / q[3], q[1] / q[3], q[2] / q[3]]); }
  let G = m.map((c, i) => ({ c, n: g[i][3] / p.length }));
  while (G.length > 1) { let b = 1e9, w = null; for (let i = 0; i < G.length; i++) for (let j = i + 1; j < G.length; j++) { const d = ab(G[i].c, G[j].c) * Math.sqrt(2 * G[i].n * G[j].n / (G[i].n + G[j].n) + .01), e = ab(G[i].c, G[j].c); const v = Math.min(d * 3.2, e < .085 ? 0 : 9); if (v < b) { b = v; w = [i, j]; } } const klein = Math.min(...G.map(q => q.n)); if (b > (G.length <= hoechstens ? .11 : .29) && klein > .04) break; const [i, j] = w, s = G[i].n + G[j].n, gross = G[i].n >= G[j].n ? G[i] : G[j], k = gross.n / s > .8 ? 1 : gross.n / s, kl = gross === G[i] ? G[j] : G[i]; G[i] = { c: gross.c.map((v, t) => v * k + kl.c[t] * (1 - k)), n: s }; G.splice(j, 1); }
  return G.sort((a, b) => b.n - a.n);
}
function ton(c) {   // Weiss wird Leinwand, Schwarz wird Tinte, der Rest bleibt die Farbe der App, nur satt und flach
  const C = Math.hypot(c[1], c[2]); if (C < .035) return c[0] > .86 ? LEINWAND : c[0] < .34 ? TINTE : hex([c[0], c[1] * .5 + .004, c[2] * .5 + .01]);
  if (c[0] < .22) return TINTE; const k = C < .1 ? 1.1 : 1; return hex([Math.max(.33, Math.min(.88, c[0])), c[1] * k, c[2] * k]);
}

// ---------- 3. Raster suchen ----------
function feines(n, F, r) {   // Zipfel und schmale Luecken: was verschwindet, wenn man die Flaeche einmal enger und wieder weiter macht
  const D = abstand(F, n), E = abstand(Uint8Array.from(D, d => d > r ? 0 : 1), n); return Uint8Array.from(F, (v, i) => v && E[i] > r * 1.15 ? 1 : 0);
}
function dicker(Z, c) {   // Striche, die duenner als ein Modul sind, auf Modulbreite bringen
  const { n, F } = Z, D = abstand(F, n); let s = 0, k = 0; for (let i = 0; i < F.length; i++) if (F[i]) { const x = i % n; if ((x < 1 || D[i - 1] <= D[i]) && (x > n - 2 || D[i + 1] <= D[i]) && (i < n || D[i - n] <= D[i]) && (i >= F.length - n || D[i + n] <= D[i])) { s += 2 * D[i]; k++; } }
  const breit = s / Math.max(1, k), r = Math.min(.3 * c, (.95 * c - breit) / 2); if (r < 1) return Z; const Q = F.slice(), P = Z.P.slice(); let front = []; for (let i = 0; i < Q.length; i++) if (Q[i]) front.push(i);
  for (let t = 0; t < Math.round(r); t++) { const neu = []; for (const i of front) { const x = i % n; for (const j of [x ? i - 1 : -1, x < n - 1 ? i + 1 : -1, i - n, i + n, ...(t % 2 ? [x ? i - n - 1 : -1, x < n - 1 ? i - n + 1 : -1, x ? i + n - 1 : -1, x < n - 1 ? i + n + 1 : -1] : [])]) if (j >= 0 && j < Q.length && !Q[j]) { Q[j] = 1; P[j] = P[i]; neu.push(j); } } front = neu; }
  return { ...Z, F: Q, P };
}
function raster(Z, G, o) {
  const { n, F, P } = Z, K = G.length, X = [n, n, 0, 0]; for (let i = 0; i < F.length; i++) if (F[i]) { const x = i % n, y = (i - x) / n; if (x < X[0]) X[0] = x; if (y < X[1]) X[1] = y; if (x >= X[2]) X[2] = x + 1; if (y >= X[3]) X[3] = y + 1; }
  const w = X[2] - X[0], h = X[3] - X[1], g = Math.max(w, h), leer = G.map(q => Z.kachel ? Math.max(.16, Math.min(.5, ab(q.c, Z.kachel))) : .32), fl = F.reduce((a, b) => a + b, 0), W = n + 1, rc = g / (o.von + o.bis) * .95, f1 = feines(n, F, rc), f0 = feines(n, Uint8Array.from(F, v => v ? 0 : 1), rc * .8), schwer = 1.9;
  // Summenbilder: was kostet es, ein Feld leer zu lassen (0) oder in Farbe k zu malen?
  const S = Array.from({ length: K + 1 }, () => new Float64Array(W * W)), wert = new Float32Array(K + 1);
  for (let y = 0; y < n; y++) { const z = new Float64Array(K + 1); for (let x = 0; x < n; x++) { const i = y * n + x; if (F[i]) { let b = 9, bk = 0; for (let k = 0; k < K; k++) { wert[k + 1] = Math.min(.45, ab(P[i], G[k].c)); if (wert[k + 1] < b) { b = wert[k + 1]; bk = k; } } wert[0] = leer[bk]; for (let k = 1; k <= K; k++) wert[k] -= b; } else { wert[0] = 0; for (let k = 0; k < K; k++) wert[k + 1] = leer[k]; } if (f1[i] || f0[i]) for (let k = 0; k <= K; k++) wert[k] *= schwer; for (let k = 0; k <= K; k++) { z[k] += wert[k]; S[k][(y + 1) * W + x + 1] = S[k][y * W + x + 1] + z[k]; } } }
  const summe = (s, a, b, c, d) => { a = Math.max(0, Math.min(n, a)); c = Math.max(0, Math.min(n, c)); b = Math.max(0, Math.min(n, b)); d = Math.max(0, Math.min(n, d)); return s[d * W + c] - s[b * W + c] - s[d * W + a] + s[b * W + a]; };
  const stil = Z.kachel ? .3 : .32, soll = topo(n, F, (g / o.bis) ** 2 * .7), l = [];
  for (let N = o.von; N <= o.bis * 1.35; N += .5) { const c = g / N; for (let px = 0; px < 4; px++) for (let py = 0; py < 4; py++) {
    const nx = Math.ceil(w / c - .15) + (px ? 1 : 0), ny = Math.ceil(h / c - .15) + (py ? 1 : 0), ax = X[0] - (nx * c - w) / 2 + (px ? (px - 2) * c / 4 : 0), ay = X[1] - (ny * c - h) / 2 + (py ? (py - 2) * c / 4 : 0); 
    const X_ = Array.from({ length: nx + 1 }, (_, i) => Math.round(ax + i * c)), Y_ = Array.from({ length: ny + 1 }, (_, i) => Math.round(ay + i * c)), kosten = [], B = new Int8Array(nx * ny); let fehler = 0;
    for (let y = 0; y < ny; y++) for (let x = 0; x < nx; x++) { const v = S.map(s => summe(s, X_[x], Y_[y], X_[x + 1], Y_[y + 1])); let b = 0; for (let k = 1; k <= K; k++) if (v[k] < v[b]) b = k; B[y * nx + x] = b; kosten.push(v); fehler += v[b]; }
    const gr = mass(B, nx, ny); if (gr > o.bis || gr < o.von - 1.5) continue; l.push({ B, nx, ny, gr, kosten, fehler: fehler / fl / stil, N });
  } }
  const note = q => q.fehler + .022 * Math.max(0, q.gr - 11);
  l.sort((a, b) => note(a) - note(b)); const gut = l.slice(0, 40).map(q => putzen(q, soll, K, fl * stil)); gut.sort((a, b) => a.note - b.note); return gut;
}
function topo(n, F, min) { const m = Math.max(3, min), a = teile(n, F).l.filter(v => v > m).length, H = Uint8Array.from(F, v => v ? 0 : 1), b = teile(n, H).l.filter(v => v > m).length; return { stuecke: a, loecher: b - 1 }; }
function putzen(q, soll, K, norm) {   // was nur ueber Eck haengt, verbinden oder trennen; einzelne Kruemel weg
  const { nx, ny, kosten } = q, B = q.B.slice(), bei = (x, y) => x < 0 || y < 0 || x >= nx || y >= ny ? 0 : B[y * nx + x]; let mehr = 0;
  const setz = (i, k) => { mehr += (kosten[i][k] - kosten[i][B[i]]) / norm; B[i] = k; };
  for (let r = 0; r < 4; r++) { let neu = 0; for (let y = 0; y < ny - 1; y++) for (let x = 0; x < nx - 1; x++) { const i = y * nx + x, a = [i, i + 1, i + nx, i + nx + 1], v = a.map(j => B[j] ? 1 : 0); if (v[0] !== v[3] || v[1] !== v[2] || v[0] === v[1]) continue; let b = 1e9, w = null; for (const j of a) if (B[j]) { const d = kosten[j][0] - kosten[j][B[j]]; if (d < b) { b = d; w = [j, 0]; } } else { for (const nb of a) if (B[nb]) { const d = kosten[j][B[nb]] - kosten[j][0]; if (d < b) { b = d; w = [j, B[nb]]; } } } setz(...w); neu = 1; } if (!neu) break; }
  const V = (n0, F) => { const T = new Int32Array(F.length).fill(-1), l = []; F.forEach((v, s) => { if (!v || T[s] >= 0) return; const st = [s], t = []; T[s] = l.length; while (st.length) { const i = st.pop(), x = i % nx; t.push(i); for (const j of [x ? i - 1 : -1, x < nx - 1 ? i + 1 : -1, i - nx, i + nx]) if (j >= 0 && j < F.length && F[j] === v && T[j] < 0) { T[j] = l.length; st.push(j); } } l.push(t); }); return l; };
  const da = [...B].map(v => v ? 1 : 0); for (const t of V(nx, da)) if (t.length === 1 && soll.stuecke < 5) setz(t[0], 0);
  for (const t of V(nx, [...B])) if (t.length === 1) { const i = t[0], x = i % nx, y = (i - x) / nx, nb = [bei(x - 1, y), bei(x + 1, y), bei(x, y - 1), bei(x, y + 1)].filter(Boolean); if (nb.length > 2) { const k = nb.sort((a, b) => nb.filter(v => v === b).length - nb.filter(v => v === a).length)[0], d = (kosten[i][k] - kosten[i][B[i]]) / norm; if (d < .012) setz(i, k); } }
  const st = V(nx, [...B].map(v => v ? 1 : 0));
  const Lo = loch(B, nx, ny), top = .05 * Math.abs(st.length - soll.stuecke) + .045 * Math.abs(Lo - soll.loecher), farb = V(nx, [...B]).length - st.length;
  const g = mass(B, nx, ny); return { ...q, B, fehler: q.fehler + mehr, note: q.fehler + mehr + top + .006 * farb + .022 * Math.max(0, g - 11), stuecke: st.length, loecher: Lo };
}
const mass = (B, nx, ny) => { let a = nx, b = ny, c = -1, d = -1; for (let y = 0; y < ny; y++) for (let x = 0; x < nx; x++) if (B[y * nx + x]) { a = Math.min(a, x); c = Math.max(c, x); b = Math.min(b, y); d = Math.max(d, y); } return Math.max(c - a, d - b) + 1; };
function loch(B, nx, ny) { const w = nx + 2, h = ny + 2, F = new Uint8Array(w * h); for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) F[y * w + x] = x && y && x <= nx && y <= ny && B[(y - 1) * nx + x - 1] ? 0 : 1; return teile(w, F).l.length - 1; }

// ---------- 4. Rezept ----------
function rezept(q, F, grund, name, M = 8) {
  let z = Array.from({ length: q.ny }, (_, y) => [...q.B.slice(y * q.nx, y * q.nx + q.nx)]); const leer = r => r.every(v => !v); while (z.length && leer(z[0])) z.shift(); while (z.length && leer(z.at(-1))) z.pop(); while (z.length && z[0].length && z.every(r => !r[0])) z.forEach(r => r.shift()); while (z.length && z[0].length && z.every(r => !r.at(-1))) z.forEach(r => r.pop());
  if (!z.length || !z[0]?.length) return null; const zahl = F.map((_, k) => z.flat().filter(v => v === k + 1).length), rei = F.map((_, k) => k).filter(k => zahl[k]).sort((a, b) => zahl[b] - zahl[a]), zei = Object.fromEntries(rei.map((k, i) => [k + 1, '#ox+*='[i]])), g = Math.max(z.length, z[0].length);
  const r = { name: 'vorlage', titel: name, bild: z.map(l => l.map(v => v ? zei[v] : '.').join('')), farben: Object.fromEntries(rei.map((k, i) => ['#ox+*='[i], F[k]])), kachel: { form: 'rund', farbe: grund }, modul: Math.max(5, Math.min(M, Math.floor(94 / g * 4) / 4)), hand: 1 };
  const m = Kern.messen(r); return m && m.spiegel >= .999 && m.z.size > 12 ? Kern.beheben(r, 'schief') : r;
}
function grundFuer(F, G, platz = 0) {   // ohne eigene Kachel: der Grund, vor dem alle Farben stehen und der am besten dazu passt
  const l = []; for (const f of GRUENDE) { const L = vonHex(f), k = F.map(x => Kern.kontrast(x, f)), d = G.map((g, i) => Math.min(ab(vonHex(F[i]), L), .4)); const v = Math.min(...k.map((x, i) => Math.min(x, 4.5) * (G[i].n < .12 ? 1.5 : 1))) * .5 + Math.min(...d) * 5 + (f === LEINWAND ? -.5 : f === TINTE ? -.9 : 0) + (f === '#232a52' ? .3 : 0); l.push([v, f]); } return l.sort((a, b) => b[0] - a[0])[platz][1];
}
const satt = h => { const [, a, b] = vonHex(h); return Math.hypot(a, b); };
function toene(Z, G, o) {   // die Farben der App, so gelegt, dass jede vor ihrem Grund steht
  let F = G.map(g => ton(g.c)), grund = Z.kachel ? ton(Z.kachel) : grundFuer(F, G, o.platz);
  if (Z.kachel && Kern.kontrast(F[0], grund) < 1.9) { if (satt(F[0]) > .09 && satt(grund) < .05) grund = Kern.leucht(grund) < .4 && Kern.kontrast(F[0], TINTE) > 2.4 ? TINTE : LEINWAND; else F[0] = Kern.kontrast(LEINWAND, grund) > Kern.kontrast(TINTE, grund) ? LEINWAND : TINTE; }
  if (o.tausch) {   // die Farbe der App wird Kachel und die Figur hell, oder umgekehrt
    if (Z.kachel) { const alt = grund; if (satt(alt) < .05) return null; grund = Kern.kontrast(LEINWAND, alt) > 2.4 ? LEINWAND : TINTE; F = F.map(f => Kern.kontrast(f, grund) < 1.6 ? alt : f); }
    else { const i = F.reduce((b, f, j) => satt(f) * Math.sqrt(G[j].n) > satt(F[b]) * Math.sqrt(G[b].n) ? j : b, 0); if (satt(F[i]) < .06) return null; grund = F[i]; const hell = Kern.kontrast(LEINWAND, grund) > 2 ? LEINWAND : TINTE; F = F.map((f, j) => j === i || Kern.kontrast(f, grund) < 1.35 ? hell : f); if (new Set(F).size < F.length && F.length > 1) { /* zwei Teile in derselben Farbe: das kleinere bekommt die Gegenfarbe */ const k = F.lastIndexOf(hell); if (k !== i && F.indexOf(hell) !== k) F[k] = hell === LEINWAND ? TINTE : LEINWAND; } }
  }
  return { F, grund };
}
let fehler = 0;   // wie weit der letzte Entwurf von seiner Vorlage abweicht: ab etwa .27 lohnt ein zweiter Blick
function entwurf(Z0, name, o) {
  const w = [0, 1].map(k => { let a = 1e9, b = -1; Z0.F.forEach((v, i) => { if (v) { const p = k ? Math.floor(i / Z0.n) : i % Z0.n; a = Math.min(a, p); b = Math.max(b, p); } }); return b - a + 1; }), Z = dicker(Z0, Math.max(...w) / ((o.von + o.bis) / 2)), G = farben(Z0, o.farben), q = raster(Z, G, o)[0]; if (!q) return null; fehler = q.fehler;
  const W = toene(Z, G, o); return W && rezept(q, W.F, W.grund, name, o.modul);
}
// ---------- 5. Feinschliff: dieselbe Figur, aber auf feinem Raster und so aufgeraeumt, dass jede Farbe ein legbares Stueck ist ----------
// Der Umriss kommt aus dem Bild, geschliffen wird er spaeter von schliff.js. Hier faellt weg, was kein Stueck sein kann:
// Farbsaeume an Kanten, Glanzlichter, Kruemel, ein Ring am Rand der Kachel. Duenne Striche werden so breit, dass eine Fuge daneben passt.
// Klare, leuchtende Farben wie im Satz: Helligkeit und Kraft kommen aus der naechsten Farbfamilie, der Farbton bleibt der der App
const FAMILIEN = ['#ff4a55', '#fb6f4c', '#ff8a24', '#ffb52e', '#ffd83d', '#a5d93a', '#34c260', '#22bab8', '#5bbafc', '#2f7bf6', '#6064f2', '#8a50ff', '#c04df0', '#ee2864', '#d08847', '#3d4480'].map(h => vonHex(h)), winkel = (a, b) => Math.abs(Math.atan2(Math.sin(a - b), Math.cos(a - b)));
function klar(c) {
  const C = Math.hypot(c[1], c[2]), H = Math.atan2(c[2], c[1]); if (C < .045 || C < .07 && c[0] > .9) return c[0] > .8 ? '#ffffff' : c[0] < .36 ? '#2f2e39' : hex([Math.max(.5, Math.min(.8, c[0])), -.002, -.018]); if (c[0] < .24) return '#2f2e39';
  let b = 9, f = null; FAMILIEN.forEach((q, i) => { const d = winkel(H, Math.atan2(q[2], q[1])) * 1.1 + Math.abs(q[0] - c[0]) * .7 + Math.abs(Math.hypot(q[1], q[2]) - C) * (i > 13 ? 2.5 : .5); if (d < b) { b = d; f = q; } });
  const k = Math.hypot(f[1], f[2]), h = Math.atan2(f[2], f[1]), d = Math.atan2(Math.sin(H - h), Math.cos(H - h)) * .6, l = f[0] + Math.max(-.07, Math.min(.07, (c[0] - f[0]) * .4)); return hex([l, k * Math.cos(h + d), k * Math.sin(h + d)]);
}
const BUEHNEN = { '#5bbafc': 0, '#a6e8cb': .01, '#22bab8': .03, '#7538ec': .07, '#6064f2': .05, '#1f68ec': .03, '#ffc53d': .03, '#fb6f4c': .08, '#ee2864': .12, '#34c260': .1, '#ffffff': .05, '#3d4480': .12 };   // Farbe des Grundes und was gegen sie spricht
function klaretoene(Z, G, o) {
  let F = G.map(g => klar(g.c)), grund = Z.kachel ? klar(Z.kachel) : null; const d = (a, b) => ab(vonHex(a), vonHex(b));
  const buehne = F => Object.entries(BUEHNEN).map(([f, minus]) => [Math.min(...F.map((x, i) => Math.min(d(x, f), .42) + (G[i].n < .08 ? .12 : 0))) + .25 * F.reduce((s, x, i) => s + Math.min(d(x, f), .5) * G[i].n, 0) - minus, f]).sort((a, b) => b[0] - a[0])[o.platz || 0][1];
  if (!grund) grund = buehne(F); else if (d(F[0], grund) < .2) F[0] = d('#ffffff', grund) > .22 ? '#ffffff' : '#2f2e39';
  if (o.tausch) { if (Z.kachel) { if (satt(grund) < .05) return null; const alt = grund; grund = '#ffffff'; F = F.map(f => d(f, grund) < .2 ? alt : f); } else { const i = F.reduce((b, f, j) => satt(f) * Math.sqrt(G[j].n) > satt(F[b]) * Math.sqrt(G[b].n) ? j : b, 0); if (satt(F[i]) < .06) return null; grund = F[i]; F = F.map((f, j) => j === i || d(f, grund) < .16 ? '#ffffff' : f); } }
  F = F.map(f => d(f, grund) < .13 ? d('#ffffff', grund) > .22 ? '#ffffff' : '#2f2e39' : f); return { F, grund };
}
// Umriss ohne Umweg ueber Kaestchen: die Flaeche einmal weichzeichnen, dann genau auf halber Hoehe entlang. Das gibt ruhige Kurven
function umriss(n, F, s, mitte) {
  const r = Math.ceil(s * 3), g = Array.from({ length: 2 * r + 1 }, (_, i) => Math.exp(-((i - r) ** 2) / (2 * s * s))), sum = g.reduce((a, b) => a + b, 0), m = n + 2 * r + 2, rand = r + 1; let A = new Float32Array(m * m); for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) A[(y + rand) * m + x + rand] = F[y * n + x] ? 1 : 0;
  for (const schritt of [1, m]) { const B = new Float32Array(m * m); for (let i = 0; i < m * m; i++) { let v = 0; for (let k = -r; k <= r; k++) { const j = i + k * schritt; if (j >= 0 && j < m * m) v += g[k + r] * A[j]; } B[i] = v / sum; } A = B; }
  if (mitte != null) { const B = A.slice(); for (let y = 0; y < m; y++) for (let x = 0; x < m; x++) { const u = 2 * (mitte + rand) - 1 - x, a = Math.floor(u), t = u - a; if (a >= 0 && a + 1 < m) B[y * m + x] = (A[y * m + x] + A[y * m + a] * (1 - t) + A[y * m + a + 1] * t) / 2; } A = B; }
  const T = Einlegen.Tisch(1); return T.linie({ a: 0, b: 0, c: m, e: m, w: m, d: A.map(v => .5 - v) }, 0).map(z => z.map(([x, y]) => [x + 2 - rand + .5, y + 2 - rand + .5]));
}
const nachbarn = (i, n, l) => { const x = i % n; return [x ? i - 1 : -1, x < n - 1 ? i + 1 : -1, i - n, i + n].filter(j => j >= 0 && j < l); };
const offen = (F, n, r) => { const D = abstand(F, n), E = abstand(Uint8Array.from(D, d => d > r ? 0 : 1), n); return { D, O: Uint8Array.from(F, (v, i) => v && E[i] <= r * 1.1 ? 1 : 0) }; };   // was von der Flaeche bleibt, wenn ein Kreis mit Halbmesser r hineinpassen muss
function kraeftig(L, k, n, r, verwandt) {   // duenne Teile der Farbe k: auslaufende Schattierungen gehen im verwandten Nachbarn auf, echte Striche werden 2 r breit
  const q = Uint8Array.from(L, v => v === k ? 1 : 0), { D, O } = offen(q, n, r * .9), { T, l } = teile(n, Uint8Array.from(q, (v, i) => v && !O[i] ? 1 : 0)), S = l.map(() => ({ p: [], rand: [], grat: [], nb: {}, fest: 0 })), R2 = [];
  for (let i = 0; i < L.length; i++) if (T[i] >= 0) { const s = S[T[i]]; let aussen = 0, hoch = 1; s.p.push(i); for (const j of nachbarn(i, n, L.length)) { if (O[j]) s.fest++; if (L[j] !== k) { aussen = 1; s.nb[L[j]] = (s.nb[L[j]] || 0) + 1; } if (D[j] > D[i]) hoch = 0; } if (aussen) s.rand.push(i); if (hoch) s.grat.push(D[i]); }
  const zaehl = () => [teile(n, Uint8Array.from(L, v => v === k ? 1 : 0)).l.length, teile(n, Uint8Array.from(L, v => v ? 0 : 1)).l.length].join();
  for (const s of S) {
    const v = Object.entries(s.nb).filter(z => z[0] > 0 && verwandt(k, +z[0])).sort((a, b) => b[1] - a[1])[0]; if (v) { for (const i of s.p) L[i] = +v[0]; continue; }
    if (s.p.length < (s.fest ? 3 * r * r : 12)) continue; const m = s.grat.sort((a, b) => a - b)[Math.floor(s.grat.length * .6)] - .5, d = r - m; if (d > .7) R2.push([s, d]);
  }
  for (const [s, d] of R2) for (const f of [1, .6]) {   // nur so breit, dass nichts zusammenwaechst
    const e = d * f, R = Math.ceil(e), alt = L.slice(), vor = zaehl(); for (const i of s.rand) { const x = i % n, y = (i - x) / n; for (let b = -R; b <= R; b++) for (let a = -R; a <= R; a++) { const u = x + a, v = y + b; if (a * a + b * b <= e * e && u >= 0 && v >= 0 && u < n && v < n) L[v * n + u] = k; } } if (zaehl() === vor) break; L.set(alt);
  }
}
function kleines(Z, G) {   // kleine, klar andere Flecken (Augen, Knoepfe) hat farben() verschluckt; sind es nur wenige, bekommen sie ihre Farbe zurueck
  const { n, F, P } = Z, fl = F.reduce((a, b) => a + b, 0), { T, l } = teile(n, Uint8Array.from(F, (v, i) => v && Math.min(...G.map(g => ab(g.c, P[i]))) > .24 ? 1 : 0)), gut = l.map((g, t) => [g, t]).filter(q => q[0] > fl * .0022 && q[0] < fl * .06); if (!gut.length || gut.length > 3 || G.length > 4) return;
  let c = [0, 0, 0], m = 0; for (let i = 0; i < F.length; i++) if (T[i] >= 0 && gut.some(q => q[1] === T[i])) { for (let k = 0; k < 3; k++) c[k] += P[i][k]; m++; } G.push({ c: c.map(v => v / m), n: m / fl });
}
function feinschliff(Z, name, o) {
  const { n, P, A } = Z, l = n * n, gr = F => { let a = 1e9, b = 1e9, c = -1, d = -1; F.forEach((v, i) => { if (v) { const x = i % n, y = (i - x) / n; a = Math.min(a, x); c = Math.max(c, x); b = Math.min(b, y); d = Math.max(d, y); } }); return [a, b, c - a + 1, d - b + 1]; };
  const F0 = Z.F.slice(); if (Z.kachel) { const D = abstand(A, n), { T, l: st } = teile(n, F0), tief = st.map(() => 0), g = Math.max(...gr(A).slice(2)); F0.forEach((v, i) => { if (v) tief[T[i]] = Math.max(tief[T[i]], D[i]); }); if (tief.some(t => t > .16 * g)) F0.forEach((v, i) => { if (v && tief[T[i]] < .1 * g) F0[i] = 0; }); }
  const Q = { ...Z, F: F0 }, g0 = Math.max(...gr(F0).slice(2)), G = farben(Q, o.farben); kleines(Q, G); const W = klaretoene(Q, G, o); if (!W) return null;
  const gleich = W.F.map(f => W.F.indexOf(f)), K = G.length, L = Int8Array.from(F0, (v, i) => { if (!v) return 0; let b = 9, k = 0; G.forEach((q, j) => { const d = ab(q.c, P[i]); if (d < b) { b = d; k = j; } }); return gleich[k] + 1; });
  const fuellen = alt => { let front = []; for (let i = 0; i < l; i++) if (L[i] > 0) front.push(i); while (front.length) { const neu = []; for (const i of front) for (const j of nachbarn(i, n, l)) if (L[j] === -1) { L[j] = L[i]; neu.push(j); } front = neu; } for (let i = 0; i < l; i++) if (L[i] === -1) L[i] = alt ? alt[i] : 0; }, stuecke = k => teile(n, Uint8Array.from(L, v => v === k ? 1 : 0)), farbig = [...new Set(gleich)].map(k => k + 1);
  if (farbig.length > 1) { const alt = L.slice(), saum = g0 * o.weich; for (const k of farbig) { const { O } = offen(Uint8Array.from(alt, v => v === k ? 1 : 0), n, saum); alt.forEach((v, i) => { if (v === k && !O[i]) L[i] = -1; }); } fuellen(alt); }
  const fl = F0.reduce((a, b) => a + b, 0), ton_ = k => { const c = G[k - 1].c; return Math.hypot(c[1], c[2]) < .04 ? null : Math.atan2(c[2], c[1]); };
  for (const k of farbig) { const { T, l: st } = stuecke(k), rand = st.map(() => ({})); for (let i = 0; i < l; i++) if (T[i] >= 0) for (const j of nachbarn(i, n, l)) if (L[j] !== k) rand[T[i]][L[j]] = (rand[T[i]][L[j]] || 0) + 1;   // Kruemel und Glanzlichter gehen im Nachbarn auf
    st.forEach((g, t) => { const nb = Object.entries(rand[t]).filter(q => q[0] > 0).sort((a, b) => b[1] - a[1])[0], a = ton_(k), b = nb && ton_(+nb[0]), wieder = a != null && b != null && Math.abs(Math.atan2(Math.sin(a - b), Math.cos(a - b))) < .5; if (g < fl * (nb ? wieder ? o.schatten : .009 : .006)) for (let i = 0; i < l; i++) if (T[i] === t) L[i] = nb ? +nb[0] : 0; }); }
  { const { T, l: st } = teile(n, Uint8Array.from(L, v => v ? 0 : 1)); for (let i = 0; i < l; i++) if (T[i] >= 0 && st[T[i]] < fl * .005) L[i] = -1; fuellen(); }   // Nadelstiche im Grund schliessen
  const viel = k => L.reduce((s, v) => s + (v === k), 0), verwandt = (a, b) => { const p = ton_(a), q = ton_(b); return p == null || q == null ? p === q && Math.abs(G[a - 1].c[0] - G[b - 1].c[0]) < .3 : Math.abs(Math.atan2(Math.sin(p - q), Math.cos(p - q))) < .35; };
  for (const k of farbig.map(k => [viel(k), k]).sort((a, b) => b[0] - a[0])) if (k[0]) kraeftig(L, k[1], n, g0 * o.strich / o.gross / 2, verwandt);
  const [x0, y0, w, h] = gr(L); if (w < 1 || w > n) return null; const c = Math.max(w, h) / o.raster, nx = Math.min(64, Math.ceil(w / c - .01)), ny = Math.min(64, Math.ceil(h / c - .01)), B = [], ox = x0 - (nx * c - w) / 2, oy = y0 - (ny * c - h) / 2;
  for (let y = 0; y < ny; y++) for (let x = 0; x < nx; x++) { const z = new Float32Array(K + 1); for (let b = 0; b < 4; b++) for (let a = 0; a < 4; a++) { const u = Math.floor(ox + (x + (a + .5) / 4) * c), v = Math.floor(oy + (y + (b + .5) / 4) * c); z[u < 0 || v < 0 || u >= n || v >= n ? 0 : L[v * n + u]]++; } let k = 0; if (z[0] < 8) for (let j = 1; j <= K; j++) if (!k || z[j] > z[k]) k = j; B.push(k); }
  const F = W.F, zahl = F.map((_, k) => B.filter(v => v === k + 1).length), rei = F.map((_, k) => k).filter(k => zahl[k]).sort((a, b) => zahl[b] - zahl[a]), Zei = '#ox+*=', zei = Object.fromEntries(rei.map((k, i) => [k + 1, Zei[i]])); if (!rei.length) return null;
  const modul = Math.round((o.gross > 100 && Z.kachel && huelle(F0, n) > .88 ? 100 : o.gross) / Math.max(nx, ny) * 1000) / 1000, bild = Array.from({ length: ny }, (_, y) => B.slice(y * nx, y * nx + nx).map(v => v ? zei[v] : '.').join(''));
  // dieselben Flaechen als glatte Umrisse, in Kaestchen gemessen: so liegen sie auch nach dem Verschieben oder Vergroessern richtig
  const mx = (2 * x0 + w) / 2; let gleichauf = 0, summe = 0; for (let i = 0; i < l; i++) if (L[i]) { summe++; const u = Math.round(2 * mx - 1 - i % n); if (u >= 0 && u < n && L[i - i % n + u] === L[i]) gleichauf++; }
  const achse = gleichauf / summe > .955 ? mx : null, formen = {}; rei.forEach((k, i) => { const v = i ? Uint8Array.from(L, q => q === k + 1 ? 1 : 0) : Uint8Array.from(L, q => q ? 1 : 0); formen[Zei[i]] = umriss(n, v, n / 120, achse).map(z => 'M' + Einlegen.knapp(z, .16).map(([x, y]) => [(x - ox) / c, (y - oy) / c].map(q => Math.round(q * 100) / 100).join(' ')).join('L') + 'Z').join(''); });
  return { name: 'vorlage', titel: name, fassung: FASSUNG, formen: { zu: bild.join(), ...(achse != null ? { achse: 1 } : {}), d: formen }, bild, farben: Object.fromEntries(rei.map((k, i) => [Zei[i], F[k]])), kachel: { form: 'rund', farbe: W.grund }, modul, hand: 0, material: 'einlage', licht: 60 };
}
// Ein weiterer Stil haengt sich hier an: zerlegen() liefert Figur, Farben und Kachel ohne jeden Stil, eine Art mit eigenem
// zeichne(Z, name, art) macht daraus ihr Rezept. Ohne zeichne gilt entwurf(), also Heidis Hand.
const ARTEN = [
  { text: 'Wie der boskoop-Satz', von: 10, bis: 12, farben: 3 },
  { text: 'Farben getauscht', von: 10, bis: 12, farben: 2, tausch: 1 },
  { text: 'Große Kästchen', von: 7, bis: 9, farben: 2, modul: 10.5 },
  { text: 'Kleine Kästchen', von: 13, bis: 15, farben: 4, platz: 1 }
];
const FEIN = [
  { text: 'Wie der Feinschliff-Satz', zeichne: feinschliff, raster: 44, farben: 3, weich: .02, strich: 6, schatten: .16, gross: 92 },
  { text: 'Farben getauscht', zeichne: feinschliff, raster: 44, farben: 3, weich: .025, strich: 6, schatten: .16, gross: 92, tausch: 1 },
  { text: 'Randvoll', zeichne: feinschliff, raster: 44, farben: 3, weich: .02, strich: 6, schatten: .16, gross: 120 },
  { text: 'Ganz ruhig', zeichne: feinschliff, raster: 36, farben: 2, weich: .04, strich: 6.5, schatten: .3, gross: 88, platz: 1 }
];
return { zerlegen, entwurf, ARTEN, FEIN, FASSUNG, fehler: () => fehler };
}
const Vorlage = VorlageBau();
if (typeof module !== 'undefined') module.exports = Vorlage;
