// Vom Rezept zur Einlegearbeit. Zwei Wege: ein Motiv aus dem Satz „Feinschliff“ liegt schon von Hand gelegt da
// (einlage-satz.js), alles andere wird geschliffen: aus Kaestchen werden Kurven, aus Farben Stuecke, dazu Fugen,
// die durch das ganze Icon laufen, und genau ein rohes Pixel. Gezeichnet wird beides von einlage.js.
function SchliffBau() {
const E = typeof Einlage !== 'undefined' ? Einlage : require('./einlage.js'), S = typeof Feinsatz !== 'undefined' ? Feinsatz : require('./einlage-satz.js'), K = () => typeof Kern !== 'undefined' ? Kern : require('./kern.js');
const { F } = E, { eckig, kasten, dreh } = F, key = (x, y) => x + ',' + y, klemm = (v, a, b) => Math.max(a, Math.min(b, v));
const ab = (p, q) => { const a = E.lch(p), b = E.lch(q); return Math.hypot((a[0] - b[0]) * .8, 1.6 * (a[1] * Math.cos(a[2]) - b[1] * Math.cos(b[2])), 1.6 * (a[1] * Math.sin(a[2]) - b[1] * Math.sin(b[2]))); };   // wie verschieden zwei Farben wirken

// ---------- Schleifen: aus einem Zug von Kaestchenkanten wird eine Kurve ----------
// Nach P. Selinger, „Potrace: a polygon-based tracing algorithm“ (2003): laengste gerade Stuecke suchen, daraus das
// Vieleck mit den wenigsten Ecken, dann jede Ecke rund oder spitz. Neu: Ecken zwischen zwei laengeren Kanten stehen fest.
function glatt(p, fest) {
  const n = p.length, P = i => p[((i % n) + n) % n], kreuz = (a, b) => a[0] * b[1] - a[1] * b[0], minus = (a, b) => [a[0] - b[0], a[1] - b[1]], FE = i => fest.has(((i % n) + n) % n); if (n < 5) return p;
  const weit = p.map((_, i) => {   // bis wohin laesst sich von i aus eine Gerade legen, die hoechstens ein halbes Kaestchen danebenliegt?
    let lo = -1e9, hi = 1e9, basis = null, k = i + 1; const richt = new Set();
    for (; k < i + n; k++) {
      const s = minus(P(k), P(k - 1)); richt.add(s[0] * 2 + s[1]); if (richt.size > 3 || k > i + 1 && FE(k - 1)) break; const c = minus(P(k), P(i)); if (Math.abs(c[0]) <= 1 && Math.abs(c[1]) <= 1) continue;
      const w0 = Math.atan2(c[1], c[0]); basis ??= w0; const w = basis + Math.atan2(Math.sin(w0 - basis), Math.cos(w0 - basis)); if (w < lo - 1e-9 || w > hi + 1e-9) break;
      let a = 1e9, b = -1e9; for (const [x, y] of [[1, 1], [1, -1], [-1, 1], [-1, -1]]) { const v = Math.atan2(c[1] + y, c[0] + x) - w0, q = w + Math.atan2(Math.sin(v), Math.cos(v)); a = Math.min(a, q); b = Math.max(b, q); } lo = Math.max(lo, a); hi = Math.min(hi, b);
    }
    return k - 1 - i;
  });
  for (let i = 2 * n - 1; i >= 0; i--) { const q = i % n, z = weit[(q + 1) % n] + 1; if (z < weit[q] && !FE(q + 1)) weit[q] = z; }
  const reicht = (a, b) => b - a <= weit[((a % n) + n) % n], darf = (i, j) => { if (j - i > n - 3 && n > 6) return false; for (let k = i + 1; k < j; k++) if (FE(k)) return false; return j === i + 1 || reicht(FE(i) ? i : i - 1, FE(j) ? j : j + 1); };
  const strafe = (i, j) => { const a = P(i), d = minus(P(j), a), L = Math.hypot(...d) || 1; let s = 0; for (let k = i; k <= j; k++) s += (kreuz(d, minus(P(k), a)) / L) ** 2; return L * Math.sqrt(s / (j - i + 1)); };
  let best = null; const an = fest.size ? [[...fest][0]] : Array.from({ length: Math.max(1, Math.min(n, weit[0])) }, (_, i) => i);
  for (const s of an) {
    const W = Array(n + 1).fill(null); W[0] = [0, 0, -1];
    for (let i = 0; i < n; i++) if (W[i]) for (let l = 1; i + l <= n && darf(s + i, s + i + l); l++) { const z = W[i + l], c = W[i][1] + strafe(s + i, s + i + l), g = W[i][0] + 1; if (!z || g < z[0] || g === z[0] && c < z[1]) W[i + l] = [g, c, i]; }
    const e = W[n]; if (e && (!best || e[0] < best.e[0] || e[0] === best.e[0] && e[1] < best.e[1] - 1e-9)) { const v = []; for (let q = n; q > 0; q = W[q][2]) v.push(s + W[q][2]); best = { e, v: v.reverse() }; }
  }
  if (!best || best.v.length < 3) return p; const V = best.v, m = V.length;
  const G = V.map((a, k) => { const b = k + 1 < m ? V[k + 1] : V[0] + n, c = b - a + 1; let x = 0, y = 0, xx = 0, xy = 0, yy = 0; for (let i = a; i <= b; i++) { x += P(i)[0] / c; y += P(i)[1] / c; } for (let i = a; i <= b; i++) { const u = P(i)[0] - x, v = P(i)[1] - y; xx += u * u; xy += u * v; yy += v * v; } const w = .5 * Math.atan2(2 * xy, xx - yy); return { q: [x, y], N: [-Math.sin(w), Math.cos(w)] }; });   // ausgeglichene Gerade je Stueck
  const ecken = V.map((a, k) => {   // Schnitt der zwei Geraden, hoechstens ein halbes Kaestchen neben der alten Ecke
    const s = P(a); if (FE(a)) return s; const g = [G[(k + m - 1) % m], G[k]], f = q => g.reduce((z, l) => z + (l.N[0] * (q[0] - l.q[0]) + l.N[1] * (q[1] - l.q[1])) ** 2, 0), [l, r] = g, D = kreuz(l.N, r.N);
    if (Math.abs(D) > 1e-3) { const c = l.N[0] * l.q[0] + l.N[1] * l.q[1], e = r.N[0] * r.q[0] + r.N[1] * r.q[1], q = [(c * r.N[1] - e * l.N[1]) / D, (e * l.N[0] - c * r.N[0]) / D]; if (Math.abs(q[0] - s[0]) <= .5 && Math.abs(q[1] - s[1]) <= .5) return q; }
    let b = s, w = f(s); for (let i = 0; i <= 8; i++) for (const q of [[i / 8 - .5, -.5], [i / 8 - .5, .5], [-.5, i / 8 - .5], [.5, i / 8 - .5]]) { const z = [s[0] + q[0], s[1] + q[1]], v = f(z); if (v < w - 1e-9) { w = v; b = z; } } return b;
  });
  const aus = [], mi = (a, b, t = .5) => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t];
  ecken.forEach((e, k) => {
    const a = ecken[(k + m - 1) % m], b = ecken[(k + 1) % m], d = minus(b, a), q = Math.abs(d[0]) + Math.abs(d[1]), c = q ? Math.abs(kreuz(minus(e, a), d)) / q : 9, al = c > 1 ? (1 - 1 / c) / .75 : 0, s = mi(a, e), z = mi(e, b);
    if (al >= 1 || FE(V[k])) { aus.push(s, e); return; } const t = .5 + .5 * Math.max(.55, al), u = mi(a, e, t), v = mi(b, e, t); for (let i = 0; i < 8; i++) { const r = i / 8, o = 1 - r; aus.push([0, 1].map(j => o * o * o * s[j] + 3 * o * o * r * u[j] + 3 * o * r * r * v[j] + r * r * r * z[j])); }
  });
  return aus;
}
function kurve(zug, grob) {   // zug: Kanten aus Kern.umrisse; grob: grosse Kaestchen, da zaehlt jede Ecke
  const p = zug.map(e => e[0]), n = p.length, X = p.map(a => a[0]), Y = p.map(a => a[1]), x0 = Math.min(...X), y0 = Math.min(...Y), b = Math.max(...X) - x0, h = Math.max(...Y) - y0;
  const ecke = i => { const a = p[(i + n - 1) % n], c = p[(i + 1) % n], q = p[i]; return (q[0] - a[0]) * (c[1] - q[1]) - (q[1] - a[1]) * (c[0] - q[0]); }, E4 = p.map((_, i) => i).filter(ecke);
  if (b <= 2 && h <= 2) {   // ein, zwei Kaestchen werden eine Scheibe oder eine Pille
    let A = 0, sx = 0, sy = 0; p.forEach((a, i) => { const c = p[(i + 1) % n], w = a[0] * c[1] - c[0] * a[1]; A += w / 2; sx += (a[0] + c[0]) * w / 6; sy += (a[1] + c[1]) * w / 6; });
    const k = b * h === 1 ? 1.1 : 1, B = b * k, H = h * k, m = E4.length > 4 ? .5 : 0, cx = (x0 + b / 2) * (1 - m) + sx / A * m, cy = (y0 + h / 2) * (1 - m) + sy / A * m, z = kasten(cx - B / 2, cy - H / 2, B, H, Math.min(B, H) / 2).v[0]; return A < 0 ? z.reverse() : z;
  }
  if (E4.length === 4) return E4.map(i => p[i]); const fest = new Set();
  if (grob) E4.forEach((i, j) => { const l = (i - E4[(j + E4.length - 1) % E4.length] + n) % n, r = (E4[(j + 1) % E4.length] - i + n) % n; if (Math.min(l, r) >= 2 && Math.max(l, r) >= 3) fest.add(i); });
  return glatt(p, fest);
}

// ---------- Icon zerlegen ----------
const GELB = '#ffd400', PIXEL = [GELB, '#1f7cf5', '#ff5a4d', '#3ddc5b', '#ffffff', '#ff7a1a'];
const halb = (x, y, w) => [[[-1600, -1600], [0, -1600], [0, 1600], [-1600, 1600]], [[0, -1600], [1600, -1600], [1600, 1600], [0, 1600]]].map(p => dreh(eckig(...p.map(([a, b]) => [a + x, b + y])), w, x, y));   // die zwei Seiten einer Geraden; w = 0 steht senkrecht
const POLITUR = { 0: [330, 30], 45: [225, 45], '-45': [315, 135], 90: [0, 180] };
function fugenton(T, figur) { const [L, C] = E.lch(T), f = L > .9 ? figur || '#6d7488' : T, [l, c] = E.lch(f); return E.ton(f, (L > .9 ? .4 : klemm(L - .2, .24, .42)) - l, c < .03 ? 1 : 1.1); }
function kachel(k) {   // Hintergrundform als Vielecke
  if (k.form !== 'rund') return { v: E.flach(K().kachelpfad(k)) }; const r = k.radius ?? 104; if (r === 104) return E.KACHEL;
  const p = Math.min(228, 1.5 * r), c = r <= 152 ? .281 * r : 42.7 + (r - 152) / 76 * (102.1 - 42.7), a = 28, z = 484;   // vom Quadrat ueber die weiche Ecke bis zum Kreis
  return F.pfad(`M${a + p} ${a}H${z - p}C${z - c} ${a} ${z} ${a + c} ${z} ${a + p}V${z - p}C${z} ${z - c} ${z - c} ${z} ${z - p} ${z}H${a + p}C${a + c} ${z} ${a} ${z - c} ${a} ${z - p}V${a + p}C${a} ${a + c} ${a + c} ${a} ${a + p} ${a}Z`);
}
function grundstuecke(k, w, x, y) {   // der Hintergrund, zerlegt nach seiner Teilung
  const T = k.farbe, U = k.farbe2 || E.ton(T, E.lch(T)[0] > .6 ? -.12 : .12), t = (f, c, s, m = {}) => ({ f, c, w: s, ...m }), alles = kasten(-400, -400, 1312, 1312);
  switch (k.teilung) {
    case 'halb': return halb(256, 256, 0).map((f, i) => t(f, i ? U : T, i ? 45 : 315));
    case 'quer': return halb(256, 256, 90).map((f, i) => t(f, i ? U : T, i ? 180 : 0)).reverse();
    case 'schraeg': return halb(256, 256, 45).map((f, i) => t(f, i ? T : U, i ? 45 : 225));
    case 'band': return [t(kasten(-400, -400, 1312, 400 + (k.band ?? 39) * 4), U, 0), t(alles, T, 180)];
    case 'verlauf': return [t(alles, T, 180, { bis: U })];
    case 'sonne': return Array.from({ length: 24 }, (_, i) => t(F.keil(256, 256, 90 + i * 15, 105 + i * 15, 900), i % 2 ? T : U, 90 + i * 15));
    case 'punkte': return [...Array.from({ length: 16 }, (_, i) => t(kasten(28 + 114 * (i % 4) + 29, 28 + 114 * (i >> 2) + 29, 56, 56), U, i * 45)), t(alles, T, 45)];
    default: { const P = POLITUR[w] || POLITUR[45], hell = E.lch(T)[0]; return halb(x, y, w).map((f, i) => t(f, E.ton(T, hell > .9 ? (i ? -.045 : 0) : (i ? -1 : 1) * (hell < .36 ? .035 : .05), 1), P[i])); }
  }
}
const fest = f => { const T = E.Tisch(3); return { v: T.linie(T.feld(f, 12), 0).map(z => E.knapp(z, .08)) }; };   // Verknuepfung ausrechnen, danach ist es wieder ein einfaches Vieleck
// Entwuerfe aus dem Icon einer App bringen ihre Umrisse schon glatt mit (vorlage.js), in Kaestchen gemessen. Was danach im
// Bauplan dazukommt oder wegfaellt, wird angesetzt oder herausgeschnitten, der Rest bleibt glatt. '#' steht fuer die ganze Figur
function umrissen(R, c, z, X, M) {
  const d = R.formen?.d[c]; if (!d) return null; const alt = R.formen.zu.split(','), war = (x, y) => { const q = alt[y]?.[x] || '.'; return c === '#' ? q !== '.' : q === c; }, minus = [], plus = [...z.values()].filter(([x, y]) => !war(x, y));
  alt.forEach((r, y) => [...r].forEach((_, x) => { if (war(x, y) && !z.has(key(x, y))) minus.push([x, y]); })); const n = plus.length + minus.length, f = { v: E.flach(d).map(q => q.map(X)) }; if (!n) return { f, sx: !!R.formen.achse }; if (n > .4 * z.size) return null;
  const k = l => ({ oder: l.map(p => kasten(...X(p), M, M)) }); let g = f; if (plus.length) g = { oder: [g, k(plus)] }; if (minus.length) g = { ohne: [g, k(minus)] }; return { f: fest(g), sx: false };
}
function schleifen(R) {
  const M = R.modul * 4, Kn = K(), schliff = klemm(R.schliff ?? 1, 0, 1), figur = [], alleZ = [];
  const lage = (bild, farben, ox, oy) => { const ks = Object.keys(farben), m = new Map(); for (const c of ks) { const z = Kn.zellen(bild, c); for (const k of z.keys()) if (R.mod?.[k]?.weg) z.delete(k); if (z.size) m.set(c, z); } return { m, farben, ox: ox * 4, oy: oy * 4 }; };
  const [ox, oy] = Kn.ursprung(R), lagen = [...R.extra.filter(e => e.t === 'bild' && !e.hinten).map(e => lage(e.bild, e.farben, e.ox, e.oy)), { ...lage(R.bild, R.farben, ox, oy), selbst: 1 }, ...R.extra.filter(e => e.t === 'bild' && e.hinten).map(e => lage(e.bild, e.farben, e.ox, e.oy))].filter(l => l.m.size);
  let roh = null; const einzel = [];
  for (const { m, farben, ox, oy, selbst } of lagen) {
    const alle = new Map(); for (const z of m.values()) for (const [k, p] of z) alle.set(k, p); let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9; for (const [x, y] of alle.values()) { x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); }
    const gross = Math.max(x1 - x0, y1 - y0) + 1, grob = gross <= 20, X = ([a, b]) => [ox + a * M, oy + b * M];
    const form = z => {
      const zuege = Kn.umrisse(z), roh = { v: zuege.map(q => q.map(e => X(e[0]))) };
      // Heidis Icons sind mit Absicht um ein Kaestchen schief. Beim Schleifen wird so etwas gerade gerichtet, echte Unterschiede bleiben
      const nah = (x, y) => z.has(key(x, y)) || z.has(key(x + 1, y)) || z.has(key(x - 1, y)) || z.has(key(x, y + 1)) || z.has(key(x, y - 1)), leer = (x, y) => !z.has(key(x, y)) || !z.has(key(x + 1, y)) || !z.has(key(x - 1, y)) || !z.has(key(x, y + 1)) || !z.has(key(x, y - 1));
      const spiegel = (g, genug) => { let n = 0; for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++) { const a = z.has(key(x, y)), q = g(x, y); if (a && z.has(key(...q))) n++; if (a ? !nah(...q) : !leer(...q)) return false; } return n / z.size > genug; };
      const sx = spiegel((x, y) => [x0 + x1 - x, y], grob ? .72 : .97), sy = spiegel((x, y) => [x, y0 + y1 - y], grob ? .86 : .97);
      if (!schliff) return { f: roh, sx }; let f = { v: zuege.map(q => kurve(q, grob).map(X)) };
      if (sx) { const a = X([(x0 + x1 + 1) / 2, 0])[0]; f = { misch: [f, F.bild(f, ([p, q]) => [2 * a - p, q])], t: .5 }; } if (sy) { const a = X([0, (y0 + y1 + 1) / 2])[1]; f = { misch: [f, F.bild(f, ([p, q]) => [p, 2 * a - q])], t: .5 }; }
      if (schliff < 1) f = { misch: [roh, f], t: schliff }; return { f: f.misch ? fest(f) : f, sx };
    };
    const l = [...m].sort((a, b) => a[1].size - b[1].size), haupt = l.pop(), glattes = (c, z) => selbst && haupt[0] === '#' ? umrissen(R, c, z, X, M) : null;
    for (const [c, z] of l) {
      if (z.size === 1 && !roh && M >= 26) { const [x, y] = z.values().next().value; roh = { x: ox + (x + .5) * M, y: oy + (y + .5) * M, s: klemm(M, 34, 60), c: farben[c], fest: 1 }; continue; }
      figur.push({ ...(glattes(c, z) || form(z)), c: farben[c], z, neben: 1 });
    }
    const h = glattes('#', alle) || form(alle); figur.push({ ...h, c: farben[haupt[0]], z: alle, haupt: 1, gross, X, mitte: X([(x0 + x1 + 1) / 2, (y0 + y1 + 1) / 2]), M });
  }
  for (const e of R.extra) if (e.t === 'apfel') {   // Heidis Apfel, eingelegt: zwei Haelften und ein Blatt
    const k = 49 * e.k * 4 / 316, b = q => F.bild(q, ([x, y]) => [(e.x + 24.5 * e.k) * 4 + (x - 256) * k, e.y * 4 + (y - 70) * k * (54 * 316 / 49 / 336)]), a = b(S.APFEL), x = (e.x + 24.5 * e.k) * 4, n = [{ f: b(S.BLATT), c: ab('#7be04a', R.kachel.farbe) > .2 ? '#7be04a' : '#fff6e8', w: 45, neben: 1 }, { f: a, c: e.farbe, haupt: 1, sx: true, ganz: 1, mitte: [x, (e.y + 30 * e.k) * 4], M: 32 }];
    e.hinten ? figur.push(...n) : figur.unshift(...n);
  }
  return { figur, roh };
}
function platz(form, ohne, mitte, achse) {   // wo ist am meisten Platz fuer das Pixel?
  const T = E.Tisch(8), A = T.feld(ohne.length ? { ohne: [form, ...ohne] } : form, 150); let b = null;
  for (let j = A.b; j < A.e; j++) for (let i = A.a; i < A.c; i++) { const d = -A.d[(j - A.b) * A.w + i - A.a]; if (d < 8) continue; const x = (i - 2) * 8, y = (j - 2) * 8, v = d - .16 * Math.hypot(x - mitte[0], y - mitte[1]) + (achse != null && Math.abs(x - achse) < 5 ? 9 : 0); if (!b || v > b.v) b = { v, d, x: achse != null && Math.abs(x - achse) < 5 ? achse : x, y }; }
  return b;
}
function icon(R) {
  const { figur, roh } = schleifen(R), ohne = R.kachel.form === 'keine', T = R.kachel.farbe, alle = figur.map(q => q.f), haupt = figur.filter(q => q.haupt).sort((a, b) => (b.z?.size || 60) - (a.z?.size || 60))[0]; let px = roh, imMotiv = !!roh;
  const eigen = Object.entries(R.farben).filter(([z]) => !R.bild.some(q => q.includes(z))).map(q => q[1]), auffaellig = (...c) => { const l = [...eigen, ...PIXEL].map(f => [Math.min(...c.map(q => ab(q, f))), f]); return (l.find(q => q[0] > .2) || l.sort((a, b) => b[0] - a[0])[0])[1]; };   // eine unbenutzte Farbe des Icons, sonst Gelb, Blau, Koralle ...
  if (haupt && !px) {
    const p = platz(haupt.f, figur.filter(q => q.neben).map(q => ({ dick: q.f, r: 8 })), haupt.mitte, haupt.sx ? haupt.mitte[0] : null);
    if (p && p.d >= 31) { px = { x: p.x, y: p.y, s: klemm(p.d * .95, 32, 60) }; imMotiv = true; }
    else if (!ohne) { const q = platz({ ohne: [kachel(R.kachel), ...alle.map(f => ({ dick: f, r: 12 }))] }, [], [370, 390]); if (q && q.d >= 26) px = { x: q.x, y: q.y, s: klemm(q.d * 1.1, 32, 52) }; }
    if (!px) { px = { x: haupt.mitte[0], y: haupt.mitte[1], s: 32 }; imMotiv = true; }
  }
  if (R.roh && px) { px = { ...px, x: R.roh[0], y: R.roh[1], fest: 0 }; imMotiv = !!haupt && innen(alle, px); }
  if (!px) px = { x: 256, y: 256, s: 56 }; if (R.dreh && !R.roh) { const w = R.dreh * Math.PI / 180, a = px.x - 256, b = px.y - 256; px.x = 256 + a * Math.cos(w) - b * Math.sin(w); px.y = 256 + a * Math.sin(w) + b * Math.cos(w); }
  px.c ||= auffaellig(...imMotiv && haupt ? [haupt.c] : [], ...ohne ? [] : [T]); const teile = [{ pixel: [Math.round(px.x), Math.round(px.y), Math.round(px.s)], c: px.c }], dr = f => R.dreh ? dreh(f, R.dreh) : f;
  // Die Fuge durch das Motiv laeuft durch das Pixel und auf beiden Seiten bis an den Rand weiter
  let schnitt = null; const drin = haupt && imMotiv; if (haupt?.ganz) schnitt = 0; else if (drin && haupt.z.size > 5) {
    const seiten = w => { const a = w * Math.PI / 180, t = [[], []]; for (const [x, y] of haupt.z.values()) { const [u, v] = haupt.X([x + .5, y + .5]), s = (u - px.x) * Math.cos(a) + (v - px.y) * Math.sin(a); t[s < 0 ? 0 : 1].push([x, y]); } const n = haupt.z.size; return t.every(z => { if (z.length < .2 * n) return false; const r = new Set(z.map(p => key(...p))); while (r.size) { const st = [r.values().next().value]; r.delete(st[0]); let g = 0; while (st.length) { const [x, y] = st.pop().split(',').map(Number); g++; for (const q of [key(x + 1, y), key(x - 1, y), key(x, y + 1), key(x, y - 1)]) if (r.delete(q)) st.push(q); } if (g < Math.max(3, .035 * n)) return false; } return true; }); };
    const wahl = haupt.sx && Math.abs(px.x - haupt.mitte[0]) < 6 ? [0, 45, -45, 90] : [45, -45, 0, 90]; schnitt = wahl.find(seiten) ?? null;
  }
  figur.forEach((q, i) => {
    if (q === haupt && schnitt !== null) { const x = q.ganz ? q.mitte[0] : px.x, hell = E.lch(q.c)[0]; halb(x, q.ganz ? q.mitte[1] : px.y, schnitt).forEach((h, j) => teile.push({ f: dr({ und: [q.f, h] }), c: j ? hell > .93 ? E.misch(q.c, ohne || E.lch(T)[0] > .9 ? '#8f9bd0' : T, .17) : E.ton(q.c, -.075, 1.04) : q.c, w: POLITUR[schnitt][j] })); }
    else teile.push({ f: dr(q.f), c: q.c, w: q.w ?? (q.haupt ? 330 : 45 + 90 * i), ...(R.modul * 4 < 26 || q.z?.size < 5 ? { r: 5 } : {}) });
  });
  if (ohne) return { fuge: fugenton('#ffffff', haupt?.c), teile, form: alle.length ? dr({ oder: alle }) : kasten(px.x - px.s / 2, px.y - px.s / 2, px.s, px.s) };
  teile.push(...grundstuecke(R.kachel, schnitt ?? 45, drin || haupt?.ganz ? px.x : 256, drin || haupt?.ganz ? px.y : 256)); return { fuge: fugenton(T, haupt?.c), teile, form: kachel(R.kachel) };
}
const innen = (formen, p) => { const T = E.Tisch(8), A = T.feld({ oder: formen }, 40), i = Math.round(p.x / 8) + 2, j = Math.round(p.y / 8) + 2; return i >= A.a && i < A.c && j >= A.b && j < A.e && A.d[(j - A.b) * A.w + i - A.a] < 0; };

// ---------- Motive aus dem Satz: von Hand gelegt, die Farben des Rezepts wirken als Verschiebung ----------
const NAME = { finder: 'spuernase' }, bekannt = n => { const t = /^kalender(\d+)$/.exec(n || ''); return t ? ['kalender', +t[1]] : S[NAME[n] || n] && /^[a-z-]+$/.test(n) ? [NAME[n] || n] : null; };
const satzRezept = n => typeof BIBLIOTHEK !== 'undefined' ? BIBLIOTHEK.find(r => r.name === n) : null;
const lose = n => satzRezept(n)?.kachel?.form === 'keine';   // Ordner, Papierkorb: keine Kachel, das Motiv selbst ist der Grund
function motiv(R) {   // welches Motiv des Satzes steckt in diesem Rezept? null: keines, dann wird geschliffen
  if (R.frei || R.code?.trim()) return null; const n = R.gelegt || R.name; if (!bekannt(n) || lose(n) !== (R.kachel?.form === 'keine')) return null;   // ohne Hintergrund bleibt nur die Figur, und die gibt es nur als Kaestchen
  if (R.gelegt || /^kalender/.test(n)) return n; const r = satzRezept(n); return !r || r.bild.join() === R.bild.join() ? n : null;
}
const rollen = new Map();
function rolle(n) {   // Grundfarbe, Motiv und zweite Farbe eines gelegten Motivs, an den Stuecken abgelesen
  if (rollen.has(n)) return rollen.get(n); const [m, t] = bekannt(n), i = S[m](t), st = i.teile.filter(q => !q.pixel), px = i.teile.find(q => q.pixel), grau = c => E.lch(c)[1] < .045, nah = (a, b) => { const p = E.lch(a), q = E.lch(b); if (grau(a) || grau(b)) return grau(a) === grau(b) && Math.abs(p[0] - q[0]) < .22; return Math.abs(Math.atan2(Math.sin(p[2] - q[2]), Math.cos(p[2] - q[2]))) < .5; };
  const grund = st.at(-1).c, hell = c => E.lch(c)[0] > .84 && E.lch(c)[1] < .06, rest = st.map(q => q.c).filter(c => !nah(c, grund)), figur = (hell(grund) ? [...rest].sort((a, b) => E.lch(a)[0] - E.lch(b)[0])[0] : rest.find(hell)) || rest[0] || grund, zweite = rest.find(c => !nah(c, figur) && !(hell(c) && hell(figur))) || px?.c, zu = c => nah(c, grund) ? 'k' : nah(c, figur) || hell(c) && hell(figur) ? '#' : zweite && nah(c, zweite) ? 'o' : '';
  const r = { icon: i, grund, figur, zweite, zu: new Map(st.map(q => [q.c, zu(q.c)])) }; rollen.set(n, r); return r;
}
const farben = n => { const r = rolle(n); return lose(n) ? { '#': r.grund, o: r.figur, k: null } : { '#': r.figur, o: r.zweite || '#ffd400', k: r.grund }; };   // Farben, mit denen ein Motiv des Satzes geoeffnet wird
const ruecken = (c, von, nach) => { const [a, b, h] = E.lch(c), [L, C, H] = E.lch(von), [l, d, w] = E.lch(nach); return E.farbe(klemm(l + (a - L) * (l > .8 || l < .25 ? .6 : 1), .08, .99), Math.max(0, d + (b - C) * .6), d < .02 ? h : w + ((h - H + 5 * Math.PI) % (2 * Math.PI) - Math.PI) * klemm((Math.min(b, C) - .03) / .05, 0, 1)); };   // der Farbton blasser Farben ist Zufall und zaehlt nicht
function gelegt(R, n) {
  const r = rolle(n), eigen = farben(n), satz = satzRezept(/^kalender/.test(n) ? 'kalender16' : n), neu = {}, gilt = (z, wert) => { if (!wert) return; const alt = z === 'k' ? satz?.kachel.farbe : satz?.farben[z]; if (eigen[z] && wert.toLowerCase() !== alt?.toLowerCase() && wert.toLowerCase() !== eigen[z].toLowerCase()) neu[z] = wert; };
  gilt('k', R.kachel.form === 'keine' ? null : R.kachel.farbe); gilt('#', R.farben['#']); gilt('o', R.farben.o); const um = lose(n) ? { k: '#', '#': 'o' } : null, faerbe = c => { const q = r.zu.get(c), z = um ? um[q] : q; return z && neu[z] ? ruecken(c, eigen[z], neu[z]) : c; }, dr = f => R.dreh ? dreh(f, R.dreh) : f;
  const form = r.icon.form || (R.kachel.form === 'keine' ? null : kachel(R.kachel)), teile = r.icon.teile.map(q => q.pixel ? { ...q, pixel: R.roh ? [...R.roh.map(Math.round), q.pixel[2]] : q.pixel, c: neu.o && !r.zu.size ? neu.o : q.c } : { ...q, c: faerbe(q.c), f: dr(q.f) });
  return { fuge: neu.k ? fugenton(neu.k, neu['#'] || eigen['#']) : um && neu['#'] ? fugenton(neu['#']) : r.icon.fuge, teile, form: r.icon.form ? dr(r.icon.form) : form || E.KACHEL };
}

// ---------- Rezept -> Bild ----------
const masse = R => ({ fuge: klemm(R.fuge ?? 8, 2, 24), rund: 7 + 30 * (R.ecke || 0), fase: 10 * klemm(R.tiefe ?? .5, 0, 1), glanz: .4 + 1.2 * klemm(R.tiefe ?? .5, 0, 1), licht: R.licht ?? 60 });
const bauen = R => { const n = motiv(R); return n ? gelegt(R, n) : icon(R); };
let raster = 4, dauer = 20;   // eilige Bilder: braucht ein alter Mac dafuer zu lange, werden sie etwas groeber gerechnet
const lager = new Map();   // die letzten Bilder bleiben liegen: dieselbe Ansicht wird oft mehrmals gebraucht
function hol(rezept, eilig) {
  const R = K().voll(rezept), s = JSON.stringify([R.bild, R.farben, R.kachel, R.modul, R.ox, R.oy, R.dx, R.dy, R.licht, R.tiefe, R.ecke, R.fuge, R.schliff, R.roh, R.frei, R.gelegt, R.dreh, R.extra, R.formen, Object.entries(R.mod).filter(([, m]) => m.weg).map(m => m[0]), motiv(R)]); let b = lager.get(s);
  if (b) lager.delete(s); else { const i = bauen(R); b = { i, px: i.teile.find(q => q.pixel)?.pixel }; } lager.set(s, b); if (lager.size > 160) lager.delete(lager.keys().next().value);
  if (!eilig) b.fein ||= E.svg(b.i, masse(R), 2, .14);
  else if (!b.grob) { const t = performance.now(); b.grob = E.svg(b.i, masse(R), raster, .3); dauer += (performance.now() - t - dauer) * .2; if (dauer > 40) raster = 6; } return b;
}
const svg = (rezept, eilig) => { const b = hol(rezept, eilig); return eilig ? b.grob : b.fein; };   // eilig: groberes Raster, waehrend jemand zieht oder viele kleine Bilder entstehen
const pixel = R => hol(R, true).px;   // Mitte und Seite des rohen Pixels, 512 Einheiten

// ---------- Hin und zurueck zwischen den Materialien ----------
const gleich = (a, b) => a?.toLowerCase() === b?.toLowerCase();
function hausfarben(r, aus) {   // ein Motiv des Satzes traegt je nach Material die Farben des einen oder des anderen Satzes, solange niemand eigene gewaehlt hat
  const R = { ...r, kachel: r.kachel || {} }, n = motiv({ ...R, frei: 0, extra: r.extra || [] }), satz = n && satzRezept(/^kalender/.test(n) ? 'kalender16' : n); if (!satz) return {}; const haus = farben(n), alt = { '#': satz.farben['#'], o: satz.farben.o, k: satz.kachel.form === 'keine' ? null : satz.kachel.farbe }, [von, nach] = aus ? [haus, alt] : [alt, haus];
  const f = { ...r.farben }, a = {}; for (const z of ['#', 'o']) if (f[z] && von[z] && nach[z] && gleich(f[z], von[z])) { f[z] = nach[z]; a.farben = f; } if (von.k && nach.k && R.kachel.form !== 'keine' && gleich(R.kachel.farbe, von.k)) a.kachel = { ...r.kachel, farbe: nach.k }; return a;
}
function wechsel(r, material) {   // was sich am Rezept aendert, wenn jemand dieses Material waehlt
  const auf = material === 'einlage', war = r.material === 'einlage', a = { material }, licht = r.licht ?? 135; if (auf === war) return a;
  if (licht === (auf ? 135 : 60)) a.licht = auf ? 60 : 135; return { ...a, ...hausfarben(r, war) };
}
const BEWEGT = { gelegt: ['keine', 'licht', 'schaukeln'], frei: ['keine', 'licht', 'schaukeln', 'atmen', 'aufbau'] }, bewegungen = R => R.material !== 'einlage' ? Object.keys(K().BEWEGUNGEN) : BEWEGT[motiv(R) ? 'gelegt' : 'frei'];
const umriss = k => (kachel(k).v || []).map(z => 'M' + z.map(p => p.map(v => Math.round(v * 10) / 10).join(' ')).join('L') + 'Z').join('');   // Rand der Kachel
function stelle(R) {   // eine Stelle, an der sich unter der Lupe etwas zeigt: untere rechte Ecke des obersten Stuecks, aber nicht am rohen Pixel
  const { i, px } = hol(R, true), T = E.Tisch(6), l = i.teile.filter(q => !q.pixel).slice(0, 4).flatMap(q => T.linie(T.feld(q.f, 20), 0)).flat().filter(([x, y]) => x > 50 && x < 462 && y > 50 && y < 462 && (!px || Math.hypot(x - px[0], y - px[1]) > px[2] + 40)); return l.length ? l.reduce((a, b) => a[0] + a[1] > b[0] + b[1] ? a : b) : null;
}
// Ein Motiv des Satzes als Rezept. Die Kaestchen sieht erst, wer es als Zeichnung uebernimmt: je Feld das oberste Stueck, der Grund bleibt leer
function rezept(n) {
  const r = rolle(n), { k, ...f } = farben(n), T = E.Tisch(8), Z = ['x', '+', '*', '='], N = 28, B = Array.from({ length: N }, () => Array(N).fill(null)), zei = new Map();
  for (const q of r.icon.teile) if (!q.pixel) {
    let z = r.zu.get(q.c); if (!z) { z = zei.get(q.c) || Object.keys(f).find(z => !'#o'.includes(z) && ab(f[z], q.c) < .09); if (!z && Z.length) { z = Z.shift(); f[z] = q.c; } z ||= Object.keys(f).sort((a, b) => ab(f[a], q.c) - ab(f[b], q.c))[0]; zei.set(q.c, z); }
    const A = T.feld(q.f, 8); for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) { const i = 7 + 2 * x, j = 7 + 2 * y; if (!B[y][x] && i >= A.a && i < A.c && j >= A.b && j < A.e && A.d[(j - A.b) * A.w + i - A.a] < 0) B[y][x] = z === 'k' ? '.' : z; }
  }
  return { bild: B.map(z => z.map(c => c || '.').join('')), farben: f, kachel: { form: 'rund', farbe: k }, modul: 4, ox: 8, oy: 8, hand: 0, material: 'einlage', licht: 60, gelegt: n };
}
return { svg, rezept, pixel, umriss, stelle, bauen, masse, motiv, farben, hausfarben, wechsel, bewegungen, glatt, kurve, schleifen };
}
const Schliff = SchliffBau();
if (typeof module !== 'undefined') module.exports = Schliff;
