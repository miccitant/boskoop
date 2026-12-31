// Der Bauplan: Das Icon liegt gross auf einer technischen Zeichnung. Jedes Mass steht dort, wo es wirkt.
// Am Griff ziehen aendert es, auf die Zahl klicken laesst sie eintippen. Gezeichnet wird direkt im Icon.
{
const K = window.Knopfpresse, { el, uri, PALETTE, FORMNAMEN } = K, $ = id => document.getElementById(id), B = $('buehne');
const an = () => document.body.classList.contains('plan'), klemm = (v, a, b) => Math.max(a, Math.min(b, v)), de = (v, n = 1) => String(+(+v).toFixed(n)).replace('.', ',');
let GRUND = '#2357b6'; const FARBNAMEN = ['Rostrot', 'Orange', 'Sonnengelb', 'Creme', 'Weiß', 'Himmelblau', 'Hellblau', 'Blau', 'Nachtblau', 'Violett', 'Beere', 'Rosa', 'Petrol', 'Türkis', 'Grün', 'Hellgrün', 'Braun', 'Grau', 'Schiefer', 'Schwarzbraun'];
const zahlen = c => [1, 3, 5].map(i => parseInt(c.slice(i, i + 2), 16));
const farbname = c => { const a = zahlen(c), l = [...PALETTE.map((p, i) => [p, FARBNAMEN[i]]), ['#363c3d', 'Schwarz'], ['#1b2022', 'Schwarz'], ['#000000', 'Schwarz']].map(([p, n]) => [Math.hypot(...zahlen(p).map((v, i) => v - a[i])), n]).sort((x, y) => x[0] - y[0])[0]; return l[0] < 34 ? l[1] : c.toUpperCase(); };

// ---------- Buehne ----------
const NS = 'http://www.w3.org/2000/svg', plan = document.createElementNS(NS, 'svg'); plan.id = 'plan';
const bildLupe = el('img', { alt: '', draggable: false }), lupe = el('div', { id: 'lupe' }, bildLupe), echt = el('div', { id: 'inecht' }, el('span', { text: 'In echter Größe' }), el('div', {}, ...[64, 32, 16].map(g => el('img', { width: g, height: g, alt: g + ' Pixel' })))), schild = el('div', { id: 'schild' }), wahl = el('div', { id: 'wahl', hidden: true }), satz = el('div', { id: 'satzl', role: 'status' }), liste = el('div', { id: 'stueck' }), tipp = el('input', { id: 'zahl', type: 'text', inputMode: 'decimal', hidden: true }), hand = el('div', { id: 'zeiger', hidden: true });
hand.innerHTML = '<svg viewBox="0 0 24 34" width="34"><path d="M2 2V26L8 20.5L12 31L17 29L13 19H21Z" fill="#111" stroke="#fff" stroke-width="2.2" stroke-linejoin="round"/></svg>';
B.append(lupe, plan, echt, schild, satz, liste, wahl, tipp); document.body.append(hand);

// ---------- Masse: lesen, setzen, beschriften ----------
// Fuenf Schritte: Motiv, Farben, Material, Feinschliff, Fertig. Jeder zeigt nur die Masse, um die es gerade geht.
let nr = 4; const SICHT = { 1: ['breite'], 2: ['farben'], 3: ['rundung', 'licht', 'tiefe'], 5: [] }, sieht = m => nr === 4 || SICHT[nr].includes(m);
let zug = null, still = false;   // still: dieser Zug hat schon einen Schritt zum Widerrufen
let abgriff = null; const setze = a => { if (abgriff) return abgriff(a); K.setze(a, still); still = true; };
const Z = () => K.stand(), rundbar = k => k.form === 'rund' || k.form === 'kreis', radius = k => k.form === 'kreis' ? 228 : k.form === 'rund' ? klemm(k.radius ?? 104, 0, 228) : 104;
const apfel = R => !R.bild.some(z => /[^.]/.test(z)) && R.extra?.find(e => e.t === 'apfel');
const umfang = R => { const c = zellen(R); if (!c.length) return { b: 10, h: 11 }; const X = c.map(q => q[0]), Y = c.map(q => q[1]); return { b: Math.max(...X) - Math.min(...X) + 1, h: Math.max(...Y) - Math.min(...Y) + 1 }; };
const wort = (v, ...l) => l.find(q => v <= q[0])[1], INF = Infinity;
// wort: was die Zahl bedeutet. rast: Werte, an denen der Griff beim Ziehen kurz haengen bleibt.
const MASS = {
  breite: { name: 'Größe', min: 10, max: 140, schritt: 1, pro: .3, stellen: 0, einheit: ' %', les: R => apfel(R) ? 49 * apfel(R).k / 1.14 : R.modul * umfang(R).b / 1.14,
    setz: v => { const { rez, fertig } = Z(), a = apfel(fertig); if (!a) { let m = klemm(v * 1.14 / umfang(fertig).b, 2, 16); m = Math.abs(m - 8) < .09 ? 8 : +m.toFixed(3); return m === fertig.modul ? 0 : setze({ modul: m, ox: null, oy: null, dx: 0, dy: 0 }); } const k = v * 1.14 / 49, mx = a.x + 24.5 * a.k, my = a.y + 27 * a.k; setze({ extra: rez.extra.map(e => e.t === 'apfel' ? { ...e, k, x: mx - 24.5 * k, y: my - 27 * k } : e) }); },
    wort: (v, R) => { const u = umfang(R), g = v * Math.max(1, u.h / u.b); return wort(g, [44, 'viel Luft ringsum'], [61, 'luftig'], [84, !apfel(R) && R.material !== 'einlage' && Math.abs(R.modul - 8) < .01 ? 'sitzt, auch winzig scharf' : 'sitzt gut'], [100, 'fast randvoll'], [INF, 'ragt über den Rand']); }, rast: R => apfel(R) ? [] : [800 / 114 * umfang(R).b / 10], fang: 2 },
  rundung: { name: 'Rundung', min: 0, max: 100, schritt: 1, pro: .4, stellen: 0, les: R => radius(R.kachel) / 2.28, setz: v => { const { rez } = Z(); setze({ kachel: { ...rez.kachel, form: v > 99.4 ? 'kreis' : 'rund', radius: Math.round(v * 2.28) } }); }, wort: v => wort(v, [2, 'eckig'], [25, 'leicht gerundet'], [60, 'schön rund'], [97, 'stark gerundet'], [INF, 'ganz rund']), rast: () => [0, 46, 100], fang: 3 },
  licht: { name: 'Licht', min: 0, max: 359, rund: 360, schritt: 1, pro: .8, stellen: 0, einheit: '°', les: R => (540 - R.licht) % 360, setz: v => setze({ licht: (540 - v) % 360 }), wort: v => 'von ' + ['rechts', 'rechts oben', 'oben', 'links oben', 'links', 'links unten', 'unten', 'rechts unten'][Math.round(v / 45) % 8], rast: () => [0, 45, 90, 135, 180, 225, 270, 315, 360], fang: 4 },
  luecke: { name: 'Lücke', min: 0, max: 70, schritt: 1, pro: .35, stellen: 0, einheit: ' %', les: R => R.spalt * 100, setz: v => setze({ spalt: v / 100 }), wort: v => wort(v, [0, 'dicht an dicht'], [12, 'feine Fuge'], [35, 'klar getrennt'], [INF, 'weit auseinander']), rast: () => [0], fang: 2 },
  hand: { name: 'Heidis Hand', min: 0, max: 300, schritt: 5, pro: 1, stellen: 0, einheit: ' %', les: R => R.hand * 100, setz: v => setze({ hand: v / 100 }), wort: v => wort(v, [0, 'mit dem Lineal'], [69, 'fast gerade'], [130, 'wie am echten Button'], [205, 'zittrig'], [INF, 'ganz wild']), rast: () => [0, 100], fang: 9 },
  tiefe: { name: 'Tiefe', min: 0, max: 100, schritt: 1, pro: .5, stellen: 0, les: R => R.tiefe * 100, setz: v => setze({ tiefe: v / 100 }), wort: v => wort(v, [4, 'ganz flach'], [35, 'leicht erhaben'], [70, 'kräftig'], [INF, 'sehr tief']), rast: () => [0, 50, 100], fang: 2 }
};
// Eingelegt heissen zwei Masse anders: aus der Luecke wird die Fuge, unter der Lupe liegt der Schliff statt Heidis Hand
const EINLAGE = {
  luecke: { name: 'Fuge', min: 2, max: 24, schritt: 1, pro: .08, stellen: 0, les: R => R.fuge, setz: v => setze({ fuge: v }), wort: v => wort(v, [4, 'haarfein'], [6, 'schön schmal'], [10, 'wie im Satz „Feinschliff“'], [16, 'kräftig'], [INF, 'breit wie ein Steg']), rast: () => [8], fang: .7 },
  hand: { name: 'Schliff', min: 0, max: 100, schritt: 1, pro: .5, stellen: 0, einheit: ' %', les: R => R.schliff * 100, setz: v => setze({ schliff: v / 100 }), wort: v => wort(v, [0, 'rohe Kästchen'], [35, 'angeschliffen'], [75, 'halb glatt'], [99, 'fast glatt'], [INF, 'glatt poliert']), rast: () => [0, 100], fang: 4 }
};
const eingelegt = () => (probe?.R || Z().fertig)?.material === 'einlage', gelegt = R => R.material === 'einlage' && !!Schliff.motiv(R), gibt = (id, R) => !(gelegt(R) && (id === 'breite' || id === 'hand'));   // ein von Hand gelegtes Motiv hat keine Kaestchen
for (const n of ['luecke', 'hand']) { const alt = MASS[n]; Object.defineProperty(MASS, n, { get: () => eingelegt() ? EINLAGE[n] : alt }); }
const sinn = (id, v) => { const m = mass(id); return m?.wort ? m.wort(v ?? +m.les(R0 || Z().fertig), R0 || Z().fertig) : ''; }, raste = (id, v) => { const m = mass(id), z = m?.rast?.(Z().fertig).find(q => Math.abs(q - v) < m.fang); return z ?? v; };
const mass = id => MASS[id] || (() => { const r = Z().regler.find(q => 'p:' + q.name === id); return r && { name: r.name, min: r.min, max: r.max, schritt: r.schritt || 1, pro: (r.max - r.min) / 180, les: () => { const w = Z().rez.regler || {}; return r.name in w ? w[r.name] : r.vor; }, setz: v => setze({ regler: { ...Z().rez.regler, [r.name]: v } }) }; })();
const zeigt = (m, v) => de(v, m.stellen ?? 2) + (m.einheit || '');
const stell = (id, v) => { const m = mass(id); if (!m || !Number.isFinite(v)) return; v = m.rund ? ((v % m.rund) + m.rund) % m.rund : klemm(v, m.min, m.max); v = +(Math.round(v / m.schritt) * m.schritt).toFixed(4); if (v === +(+m.les(Z().fertig)).toFixed(4)) return; m.setz(m.rund ? v % m.rund : v); };
// Wirkt ein Mass bei diesem Material ueberhaupt? Ausprobieren statt aufzaehlen.
const merke = new Map(), wirkt = (R, n) => { const s = n + R.material + R.kachel.form + R.bild.some(z => /[^.]/.test(z)); if (!merke.has(s)) merke.set(s, R.material === 'einlage' || Kern.svg({ ...R, licht: 135, tiefe: .5 }) !== Kern.svg({ ...R, licht: n === 'licht' ? 20 : 135, tiefe: n === 'tiefe' ? 1 : .5 })); return merke.get(s); };

// ---------- Geometrie ----------
let G = null, stelle = null, frei = null, stelleName = '', gross = 6;
const zellen = R => R.bild.flatMap((z, y) => [...z].flatMap((c, x) => c !== '.' ? [[x, y, c]] : []));
function geometrie(R) {
  const W = B.clientWidth, H = B.clientHeight, breit = W >= 1000 && H >= 500, T = nr === 4 || !breit ? 0 : Math.round(klemm(W * .35, 372, 480)), F = W - T; let S, x0, y0;
  if (!breit) { S = Math.round(klemm(Math.min(W - 84, nr === 4 ? 380 : 236, nr === 4 ? 380 : H * .36), 150, 380)); x0 = Math.round((W - S) / 2); y0 = nr === 4 || nr === 3 ? 62 : nr === 1 ? 48 : 22; }
  else if (nr === 4) { S = Math.round(klemm(Math.min(H - 238, W * .4), 230, 680)); x0 = Math.round(W * .486 - S / 2); y0 = Math.round(88 + Math.max(0, H - 238 - S) * .4); }
  else { const [li, re] = { 1: [60, 60], 2: [250, 40], 3: [196, 176], 5: [60, 60] }[nr], fuss = nr === 3 ? 238 : 150; S = Math.round(klemm(Math.min(H - fuss, F - li - re), 230, 600)); x0 = Math.round(li + (F - li - re - S) / 2); y0 = Math.round(88 + Math.max(0, H - fuss - S) * .4); }
  const k = S / 512, P = (x, y) => [x0 + x * k, y0 + y * k], c = zellen(R), [ox, oy] = Kern.ursprung(R), M = R.modul, a = apfel(R); let kasten = null, sp = 0;
  if (c.length) { const X = c.map(q => q[0]), Y = c.map(q => q[1]), l = Math.min(...X), r = Math.max(...X) + 1, o = Math.min(...Y), u = Math.max(...Y) + 1; sp = r - l; kasten = [...P((ox + l * M) * 4, (oy + o * M) * 4), ...P((ox + r * M) * 4, (oy + u * M) * 4)]; } else if (a) { kasten = [...P(a.x * 4, a.y * 4), ...P((a.x + 49 * a.k) * 4, (a.y + 54 * a.k) * 4)]; sp = 10; }
  return { W, H, T, F, breit, S, x0, y0, k, P, c, ox, oy, M, kasten, sp, a, mx: x0 + S / 2, my: y0 + S / 2 };
}
const rand = (R, w) => { const r = radius(R.kachel), h = 228 - r; let d = 150; for (; d < 330; d += 1) { const x = Math.abs(d * Math.cos(w)) - h, y = Math.abs(d * Math.sin(w)) - h; if (Math.hypot(Math.max(x, 0), Math.max(y, 0)) + Math.min(Math.max(x, y), 0) > r) break; } return d; };
const kachelD = s => /<clipPath id="k"><path d="([^"]+)"/.exec(s)?.[1];

// ---------- Zeichnen ----------
const esc = s => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/"/g, '&quot;'), r1 = v => Math.round(v * 10) / 10;
const pfeil = (x, y, w) => `<path class="p" d="M0 0L-14 5.5L-14 -5.5Z" transform="translate(${r1(x)} ${r1(y)}) rotate(${r1(w)})"/>`;
const breiteVon = (t, g) => t.length * g * .53;
let R0 = null, wartend = 0;
const plane = () => { if (!an() || wartend) return; wartend = requestAnimationFrame(() => { wartend = 0; male(); }); };
function text(id, x, y, anker, t, unter, art = 'zahl', extra = {}) {   // Beschriftung: grosse Zeile zum Ziehen und Tippen, kleine darunter
  const aktiv = zug?.weg && zug.id === id, m = mass(id), b = Math.max(breiteVon(t, 20), breiteVon(unter || '', 15.5)) + 16, l = anker === 'end' ? x - b + 8 : anker === 'middle' ? x - b / 2 : x - 8;
  if (aktiv && unter) unter = 'vorher ' + zeigt(m, zug.vorher);
  const a = m && art === 'zahl' ? `role="slider" aria-valuemin="${m.min}" aria-valuemax="${m.max}" aria-valuenow="${+(+m.les(R0)).toFixed(2)}" aria-valuetext="${esc(t)}"` : 'role="button"';
  G.schilder.push([l, y - 21, l + b, y + (unter ? 27 : 8)]);
  return `<g class="m t ${art}${aktiv ? ' aktiv' : ''}" data-m="${esc(id)}" data-art="${art}" tabindex="0" ${a} aria-label="${esc((m?.name || extra.name || t) + (unter ? ', ' + unter : ''))}"><rect class="fang" x="${r1(l)}" y="${r1(y - 24)}" width="${r1(b)}" height="${unter ? 54 : 34}" rx="8"/><text x="${r1(x)}" y="${r1(y)}" text-anchor="${anker}">${esc(t)}</text>${unter ? `<text class="k" x="${r1(x)}" y="${r1(y + 22)}" text-anchor="${anker}">${esc(unter)}</text>` : ''}</g>`;
}
function male() {
  const { rez, fertig: roh, fehler, regler } = Z(); if (!an() || !roh) return; const fertig = probe ? probe.R : roh; if (!wahl.hidden && wahlName !== rez.name) { vorschau = null; zu(); } const R = R0 = fertig; G = geometrie(R); G.schilder = []; const { W, H, S, x0, y0, k, P, c, ox, oy, M, kasten, breit } = G;
  Object.assign($('feld').style, { inset: 'auto', left: x0 - 14 + 'px', top: y0 - 6 + 'px', width: S + 28 + 'px', height: S + 12 + 'px' }); B.classList.toggle('schmal', !breit);
  const fokus = plan.contains(document.activeElement) ? document.activeElement.dataset.m + '|' + document.activeElement.dataset.art : null; let s = '';
  const g = (id, innen, art = 'griff', x = '') => `<g class="m griff${zug?.weg && zug.id === id ? ' aktiv' : ''}" data-m="${id}" data-art="${art}" ${x}>${innen}</g>`;
  // Papier: das Blau der Blaupause, nachtblau, sobald das Icon selbst so blau ist
  const nah = c => Math.hypot(...zahlen(c).map((v, i) => v - [35, 87, 182][i])) < 62, papier = (R.kachel.form !== 'keine' ? nah(R.kachel.farbe) : Object.keys(R.farben).some(z => nah(R.farben[z]) && R.bild.some(q => q.includes(z)))) ? '#142a5e' : '#2357b6'; if (papier !== GRUND || !B.style.getPropertyValue('--papier')) { GRUND = papier; B.style.setProperty('--papier', papier); }
  // Umriss, wenn sich die Kachel kaum vom Papier abhebt
  const svg = Kern.svg(R, true), D = R.material === 'einlage' ? Schliff.umriss(R.kachel) : kachelD(svg); if (R.kachel.form !== 'keine' && Kern.kontrast(R.kachel.farbe, GRUND) < 1.5) s += D ? `<path class="u" d="${D}" transform="translate(${x0} ${y0}) scale(${k})"/>` : `<rect class="u" x="${P(28, 0)[0]}" y="${P(0, 28)[1]}" width="${456 * k}" height="${456 * k}" rx="${104 * k}"/>`;
  // Groesse der Figur
  if (kasten && sieht('breite') && gibt('breite', R)) {
    const [l, o, r, u] = kasten, y = y0 - 24; if (zug?.weg && zug.id === 'breite' && zug.kasten) { const [a, b, e, f] = zug.kasten; s += `<rect class="d" x="${a}" y="${b}" width="${e - a}" height="${f - b}"/>`; }
    s += `<path class="h" d="M${r1(l)} ${r1(o - 8)}V${y - 12}M${r1(r)} ${r1(o - 8)}V${y - 12}"/>` + g('breite', `<path class="l" d="M${r1(l)} ${y}H${r1(r)}"/>${pfeil(l, y, 180)}${pfeil(r, y, 0)}<rect class="fang" x="${r1(l - 22)}" y="${y - 20}" width="44" height="40"/><rect class="fang" x="${r1(r - 22)}" y="${y - 20}" width="44" height="40"/>`, 'griff', 'style="cursor:ew-resize"');
    const steil = sieht('licht') && wirkt(R, 'licht') && Math.abs((((probe ? roh : R).licht + 180) % 360) - 270) < 32;   // steht die Sonne oben, rueckt die Schrift neben das Mass
    if (breit) s += text('breite', steil ? r + 24 : (l + r) / 2, steil ? y - 14 : y - 34, steil ? 'start' : 'middle', `Größe ${zeigt(MASS.breite, MASS.breite.les(R))}`, sinn('breite'));
  }
  // Rundung oder Form
  const kr = radius(R.kachel) * k, [tx, ty] = P(28, 28);
  if (!sieht('rundung')) ; else if (rundbar(R.kachel)) {
    const e = [tx + kr * (1 - Math.SQRT1_2), ty + kr * (1 - Math.SQRT1_2)], w = zug?.weg && zug.id === 'rundung'; if (w) s += `<rect class="d" x="${tx}" y="${ty}" width="${456 * k}" height="${456 * k}" rx="${zug.kr * k}"/>`;
    s += g('rundung', `${w ? `<path class="l bogen" d="M${tx} ${ty + kr}A${kr} ${kr} 0 0 1 ${tx + kr} ${ty}"/>` : ''}${breit ? `<path class="l" d="M${r1(e[0] - 9)} ${r1(e[1] - 9)}L${r1(x0 - 26)} ${y0 + 44}H${x0 - 48}"/>` : ''}<circle class="punkt" cx="${r1(e[0])}" cy="${r1(e[1])}" r="${w ? 12 : 9}"/><circle class="fang" cx="${r1(e[0])}" cy="${r1(e[1])}" r="26"/>`, 'griff', 'style="cursor:nwse-resize"');
    if (breit) s += text('rundung', x0 - 60, y0 + 50, 'end', `Rundung ${zeigt(MASS.rundung, MASS.rundung.les(R))}`, sinn('rundung'));
  } else if (breit) { const [qx, qy] = R.kachel.form === 'keine' ? [x0 + 40 * k, y0 + 60 * k] : P(256 - 214 * Math.SQRT1_2, 256 - 214 * Math.SQRT1_2); s += (R.kachel.form === 'keine' ? '' : `<path class="l" d="M${r1(qx)} ${r1(qy)}L${r1(x0 - 26)} ${y0 + 44}H${x0 - 48}"/><circle class="p" cx="${r1(qx)}" cy="${r1(qy)}" r="5"/>`) + text('kachel', x0 - 60, y0 + 50, 'end', R.kachel.form === 'keine' ? 'Kein Hintergrund' : 'Form ' + FORMNAMEN[R.kachel.form], nr === 4 ? 'andere Form wählen' : '', 'knopf'); }
  // Luecke zwischen den Modulen
  if (breit && c.length > 1 && sieht('luecke')) {
    const ziel = y0 + S * .42, q = c.filter(([x, y]) => R.bild[y + 1]?.[x] && R.bild[y + 1][x] !== '.').map(([x, y]) => [Math.abs(P(0, (oy + (y + 1) * M) * 4)[1] - ziel) + x * 9, x, y + 1]).sort((a, b) => a[0] - b[0])[0];
    if (q) { const el_ = R.material === 'einlage', [lx, ly] = el_ ? P(28 + (R.kachel.form === 'keine' ? 30 : 0), 215) : P((ox + q[1] * M) * 4, (oy + q[2] * M) * 4), h = Math.max(.6, el_ ? R.fuge * k / 2 : R.spalt * M * 4 * k / 2), x = x0 - 32; s += `<path class="h" d="M${r1(lx + 4)} ${r1(ly - h)}H${x - 10}M${r1(lx + 4)} ${r1(ly + h)}H${x - 10}"/>` + g('luecke', `<path class="l" d="M${x} ${r1(ly - h - 44)}V${r1(ly - h)}M${x} ${r1(ly + h)}V${r1(ly + h + 44)}"/>${pfeil(x, ly - h, 90)}${pfeil(x, ly + h, -90)}<rect class="fang" x="${x - 20}" y="${r1(ly - h - 50)}" width="40" height="${r1(2 * h + 100)}"/>`, 'griff', 'style="cursor:ns-resize"') + text('luecke', x - 28, ly + 2, 'end', `${MASS.luecke.name} ${zeigt(MASS.luecke, MASS.luecke.les(R))}`, sinn('luecke')); G.lueckeY = ly; }
  }
  // Farben
  if (breit && sieht('farben')) s += farben(rez, R);
  // Tiefe und Material: ein Schnitt durch das Icon
  if (breit && sieht('tiefe')) s += schnitt(R, g);
  // Heidis Hand unter der Lupe
  lupe.hidden = !sieht('hand'); if (breit && sieht('hand')) {
    const rr = Math.round(klemm(S * .235, 74, 132)), lx = Math.round(Math.min(W - rr - 34, x0 + S + Math.max(rr + 56, (W - x0 - S) * .56))), ly = Math.round(y0 + S * .98 - rr); G.lupe = [lx, ly, rr];
    const q = rr / gross; if (stelleName !== rez.name) { stelleName = rez.name; frei = null; }
    if (frei) stelle = [(ox + frei[0] * M) * 4, (oy + frei[1] * M) * 4]; else { const e = [...c].sort((a, b) => (b[0] - a[0]) || (b[1] - a[1]))[0], v = q / k * .22; const ort_ = gelegt(R) && Schliff.stelle(R); stelle = ort_ ? ort_ : e ? [(ox + (e[0] + 1) * M) * 4 - v, (oy + (e[1] + 1) * M) * 4 - v] : G.a ? [(G.a.x + 46 * G.a.k) * 4, (G.a.y + 26 * G.a.k) * 4] : [256, 256]; }   // von selbst an einer Ecke, bis jemand sie verschiebt
    const [px, py] = P(...stelle), w = Math.atan2(ly - py, lx - px);
    s += `<path class="l" d="M${r1(px + q * Math.cos(w))} ${r1(py + q * Math.sin(w))}L${r1(lx - rr * Math.cos(w))} ${r1(ly - rr * Math.sin(w))}"/>` + g('stelle', `<circle class="l" cx="${r1(px)}" cy="${r1(py)}" r="${r1(q)}"/><circle class="fang" cx="${r1(px)}" cy="${r1(py)}" r="${r1(Math.max(q, 16))}"/>`, 'griff', 'style="cursor:move"') + g('hand', `<circle class="l dick" cx="${lx}" cy="${ly}" r="${rr}"/><circle class="fang" cx="${lx}" cy="${ly}" r="${rr}"/>`, 'griff', 'style="cursor:ew-resize"') + (gibt('hand', R) ? text('hand', lx, ly - rr - 40, 'middle', G.a?.echt && !eingelegt() ? 'Heidis Hand, echt' : `${MASS.hand.name} ${zeigt(MASS.hand, MASS.hand.les(R))}`, G.a?.echt && !eingelegt() ? 'am Foto gemessen' : sinn('hand'), G.a?.echt && !eingelegt() ? 'knopf' : 'zahl') : text('hand', lx, ly - rr - 40, 'middle', 'Von Hand gelegt', 'lieber selbst zeichnen', 'knopf'));
    Object.assign(lupe.style, { left: lx - rr + 'px', top: ly - rr + 'px', width: 2 * rr + 'px', height: 2 * rr + 'px' }); const f = 2 * q / k; lupe.blick = `viewBox="${r1(stelle[0] - f / 2)} ${r1(stelle[1] - f / 2)} ${r1(f)} ${r1(f)}"`; bildLupe.src = uri(svg.replace('viewBox="0 0 512 512"', lupe.blick)); lupe.style.background = R.kachel.form === 'keine' ? GRUND : R.kachel.farbe;
  }
  // Eingelegt: das eine rohe Pixel laesst sich verschieben
  if (nr === 4 && R.material === 'einlage') { const p = Schliff.pixel(R); if (p) { const [px, py] = P(p[0], p[1]), h = Math.max(10, p[2] * k / 2 + 5); G.roh = p; s += g('roh', `<rect class="l strich" x="${r1(px - h)}" y="${r1(py - h)}" width="${r1(2 * h)}" height="${r1(2 * h)}" rx="4"/><rect class="fang" x="${r1(px - h - 4)}" y="${r1(py - h - 4)}" width="${r1(2 * h + 8)}" height="${r1(2 * h + 8)}"/>`, 'griff', 'style="cursor:move" role="button" tabindex="0" aria-label="' + 'Das rohe Pixel verschieben' + '"'); } }
  // Licht zuletzt: seine Schrift weicht den anderen und den festen Ecken aus
  if (breit && !zug && !probe) male.ecken = [schild, echt, satz, pro].filter(e => e.offsetWidth && !e.classList.contains('ruf')).map(e => [e.offsetLeft, e.offsetTop, e.offsetLeft + e.offsetWidth, e.offsetTop + e.offsetHeight]);
  G.schilder.push(...male.ecken || []);
  if (sieht('licht') && wirkt(R, 'licht')) s += licht(R, g); else if (breit && nr === 4) s += text('material', x0 + S + 26, y0 + 40, 'start', 'Kein Licht', `${Kern.MATERIALIEN[R.material]} wirft keinen Schatten`, 'knopf');
  const ph = breit ? H : y0 + S + 34; plan.setAttribute('viewBox', `0 0 ${W} ${ph}`); G.ph = ph; B.style.setProperty('--tafel', G.T + 'px'); B.style.setProperty('--unten', ph + 'px'); plan.style.height = ph + 'px'; satz.style.top = breit || satz.classList.contains('ruf') ? '' : ph + 'px'; liste.style.top = breit ? '' : ph + 62 + 'px'; plan.innerHTML = s; plan.classList.toggle('zieht', !!zug?.weg);
  if (fokus) [...plan.querySelectorAll('.m')].find(e => e.dataset.m + '|' + e.dataset.art === fokus)?.focus({ preventScroll: true });
  // Nebensachen erst, wenn die Hand ruht
  const fein = R.material === 'einlage' && !zug && !probe; clearTimeout(male.uhr); male.uhr = setTimeout(() => { const v = fein ? Kern.svg(R) : svg, u = uri(v); for (const i of echt.querySelectorAll('img')) i.src = u; if (fein && !lupe.hidden && lupe.blick) bildLupe.src = uri(v.replace('viewBox="0 0 512 512"', lupe.blick)); }, zug ? 160 : fein ? 270 : 0);
  schildern(rez, regler); if (!breit) stuecke(rez, R, regler); if (!zug?.weg && !probe) K.P.beiMale?.(rez, roh); if (fehler) sag(fehler); else if (sag.fehler || !!sag.leer !== !(c.length || G.a || rez.code) && !satz.classList.contains('ruf') || !!sag.hand !== gelegt(R) && !satz.classList.contains('ruf')) ruhig(); if (tipp.dataset.m && !tipp.hidden) tippOrt();
}
function licht(R, g) {
  const { S, k, mx, my, breit } = G, w = (R.licht + 180) * Math.PI / 180, d = rand(R, w) * k + 7, L = breit ? S * .17 : 34, cx = Math.cos(w), sy = Math.sin(w), a = [mx + d * cx, my + d * sy], b = [a[0] + L * cx, a[1] + L * sy], v = MASS.licht.les(R);
  let s = g('licht', `<path class="l" d="M${r1(b[0])} ${r1(b[1])}L${r1(a[0])} ${r1(a[1])}"/>${pfeil(a[0], a[1], (R.licht + 360) % 360)}<circle class="punkt" cx="${r1(b[0])}" cy="${r1(b[1])}" r="9"/><circle class="fang" cx="${r1(b[0])}" cy="${r1(b[1])}" r="25"/><path class="fang" style="stroke-width:26" d="M${r1(b[0])} ${r1(b[1])}L${r1(a[0])} ${r1(a[1])}"/>`, 'griff', 'style="cursor:grab"');
  if (!breit) return s;
  if (v > 4 && v < 356) { const q = L * .62, z = v > 180 ? 1 : 0, vv = v > 180 ? 360 - v : v; s += `<path class="h" d="M${r1(a[0])} ${r1(a[1])}h${r1(q + 14)}"/><path class="h" d="M${r1(a[0] + q)} ${r1(a[1])}A${r1(q)} ${r1(q)} 0 0 ${z} ${r1(a[0] + q * Math.cos(vv * Math.PI / 180))} ${r1(a[1] + (z ? 1 : -1) * q * Math.sin(vv * Math.PI / 180))}"/>`; }
  let t = `Licht ${zeigt(MASS.licht, v)}`, u = sinn('licht'); if (Math.abs(v - 90) < 32) { t += ' ' + u; u = ''; }
  let best = null; for (const kurz of [0, 1]) { if (kurz) { if (best && best[0] < 1000) break; u = ''; t = `Licht ${zeigt(MASS.licht, v)}`; best = null; } const bb = Math.max(breiteVon(t, 20), breiteVon(u, 15.5)) + 16;   // kein Platz: nur die Zahl
  for (const dy of [0, 26, -26, 52, -52, 78, -78, 110, -110, 150, -150, 200, -200, 250, -250, 300, -300]) for (const dx of [0, 50, 100, 150, -60, -110]) for (const r of cx >= -.1 ? [1, -1] : [-1, 1]) { const x = b[0] + r * (20 + dx), y = b[1] + 2 + dy, q = [r > 0 ? x - 8 : x - bb + 8, y - 24, r > 0 ? x + bb - 8 : x + 8, y + (u ? 28 : 9)]; if (dx < 0 && Math.abs(dy) < 50 || q[0] < 6 || q[2] > G.F - 6 || q[1] < 4) continue; if (q[2] > G.x0 + 10 && q[0] < G.x0 + S - 10 && q[3] > G.y0 && q[1] < G.y0 + S) continue; const st = G.schilder.some(o => o[0] < q[2] && o[2] > q[0] && o[1] < q[3] && o[3] > q[1]) || G.lupe && Math.hypot(klemm(G.lupe[0], q[0], q[2]) - G.lupe[0], klemm(G.lupe[1], q[1], q[3]) - G.lupe[1]) < G.lupe[2] + 6; const p = (st ? 1000 : 0) + Math.abs(dy) + Math.abs(dx) * .7; if (!best || p < best[0]) best = [p, x, y, r]; } }
  if (probe && licht.ort) best = licht.ort; else licht.ort = best ||= [0, b[0] + 20, b[1], 1];   // beim Vormachen bleibt die Schrift unter dem Zeiger stehen
  return s + text('licht', best[1], best[2], best[3] > 0 ? 'start' : 'end', t, u);
}
function schnitt(R, g) {
  const { P, H, W, k, ox, M, a } = G, y = H - 40, [x1] = P(28, 0), [x2] = P(484, 0), t = klemm(R.tiefe, 0, 1), m = R.material, wt = wirkt(R, 'tiefe'), reihen = R.bild.map((z, i) => [z.replace(/\./g, '').length, i]).sort((p, q) => q[0] - p[0])[0], z = reihen?.[0] ? R.bild[reihen[1]] : '', F = R.farben;
  const st = []; [...z].forEach((ch, i) => { if (ch !== '.') { const l = st[st.length - 1]; l && l[2] === ch && l[1] === i ? l[1]++ : st.push([i, i + 1, ch]); } }); const X = i => P((ox + i * M) * 4, 0)[0], stuecke = st.map(([p, q, ch]) => [X(p), X(q), F[ch] || '#fff', q - p]); if (a) stuecke.push([P(a.x * 4, 0)[0], P((a.x + 49 * a.k) * 4, 0)[0], a.farbe || '#fff', 10]);
  const ohne = R.kachel.form === 'keine', T = R.kachel.farbe, sock = ohne ? 0 : 9; let h = 5 + t * 34, s = '', oben;
  if (m === 'button') { const b = 8 + t * 44, q = x => 1 - ((2 * x - x1 - x2) / (x2 - x1)) ** 2, kurve = (p, r, d) => Array.from({ length: 13 }, (_, i) => { const x = p + (r - p) * i / 12; return `${i ? 'L' : 'M'}${r1(x)} ${r1(y - q(x) * b - d)}`; }).join(''); s = (ohne ? '' : `<path class="s" d="${kurve(x1, x2, 0)}L${x2} ${y}H${x1}Z" fill="${T}"/>`) + stuecke.map(([p, r, f]) => `<path d="${kurve(p, r, 1)}" fill="none" stroke="${f}" stroke-width="8"/>`).join(''); oben = y - b; }
  else if (m === 'einlage') {   // alles liegt in einer Ebene: Stuecke mit gebrochenen Kanten, dazwischen die Fugen
    const hh = 20 + t * 10, f = Math.max(2, R.fuge * k), c = 1 + t * 9, stein = (p, r, farbe) => r - p > 2 * c + 2 ? `<path class="s" d="M${r1(p)} ${y}V${r1(y - hh + c)}L${r1(p + c)} ${r1(y - hh)}H${r1(r - c)}L${r1(r)} ${r1(y - hh + c)}V${y}Z" fill="${farbe}"/>` : ''; let x = x1; const alle = [];
    for (const [p, r, farbe] of stuecke) { if (!ohne && p > x) alle.push([x, p, T]); alle.push([p, r, farbe]); x = r; } if (!ohne) alle.push([x, x2, T]); s = `<rect x="${r1(alle[0][0])}" y="${r1(y - hh + c)}" width="${r1(alle[alle.length - 1][1] - alle[0][0])}" height="${r1(hh - c)}" fill="#0b1530" opacity=".55"/>` + alle.map(([p, r, farbe], i) => stein(p + (i ? f / 2 : 0), r - (i < alle.length - 1 ? f / 2 : 0), farbe)).join(''); oben = y - hh;
  } else {
    const rx = m === 'knete' || m === 'glas' ? 6 : 1; if (!ohne) s += `<rect class="s" x="${r1(x1)}" y="${y - sock}" width="${r1(x2 - x1)}" height="${sock}" rx="${rx}" fill="${T}" ${m === 'glas' ? 'fill-opacity=".6"' : ''}/>`;
    const yo = y - sock; if (!wt) h = m === 'flach' || m === 'linol' ? 4 : 10;
    for (const [p, r, f, n] of stuecke) {
      const w = r - p, q = (d, x = '') => `<rect x="${r1(p)}" y="${r1(yo - d)}" width="${r1(w)}" height="${r1(d)}" fill="${f}" ${x}/>`;
      if (m === 'papier') s += `<rect x="${r1(p)}" y="${r1(yo - h)}" width="${r1(w)}" height="4" fill="${f}"/><path class="h" d="M${r1(p + 3)} ${yo}V${r1(yo - h + 4)}M${r1(r - 3)} ${yo}V${r1(yo - h + 4)}"/>`;
      else if (m === 'knete') s += `<rect x="${r1(p)}" y="${r1(yo - h)}" width="${r1(w)}" height="${r1(h)}" rx="${r1(Math.min(h, w) / 2.2)}" fill="${f}"/>`;
      else if (m === 'baustein') s += q(h) + Array.from({ length: n }, (_, i) => `<rect x="${r1(p + (i + .25) * w / n)}" y="${r1(yo - h - 5)}" width="${r1(w / n / 2)}" height="6" rx="1.5" fill="${f}"/>`).join('');
      else if (m === 'strick' || m === 'kreuzstich') s += `<path d="M${r1(p)} ${yo - 2}${Array.from({ length: n * 2 }, (_, i) => `q${r1(w / n / 4)} ${-h * 1.6} ${r1(w / n / 2)} 0`).join('')}" fill="none" stroke="${f}" stroke-width="4.5"/>`;
      else if (m === 'neon') s += [p + 5, r - 5].map(x => `<circle cx="${r1(x)}" cy="${r1(yo - h / 2 - 3)}" r="9" fill="${f}" opacity=".3"/><circle cx="${r1(x)}" cy="${r1(yo - h / 2 - 3)}" r="4.5" fill="${f}"/>`).join('');
      else s += q(h, m === 'glas' ? 'fill-opacity=".75" rx="4"' : '');
    }
    oben = yo - h;
  }
  const nx = Math.round(x2 + 34), name = Kern.MATERIALIEN[m]; let d = '';
  if (wt) d = `<path class="h" d="M${r1(x2 + 6)} ${y}H${nx + 10}M${r1(Math.min(x2 - 60, (x1 + x2) / 2 + 60))} ${r1(oben)}H${nx + 10}"/>` + g('tiefe', `<path class="l" d="M${nx} ${r1(oben - 34)}V${r1(oben)}M${nx} ${y}V${y + 26}"/>${pfeil(nx, oben, 90)}${pfeil(nx, y, -90)}<rect class="fang" x="${nx - 20}" y="${r1(oben - 40)}" width="40" height="${r1(y - oben + 70)}"/>`, 'griff', 'style="cursor:ns-resize"') + text('tiefe', nx + 24, nr === 4 ? y - 56 : y - 26, 'start', `Tiefe ${zeigt(MASS.tiefe, t * 100)}`, sinn('tiefe'));
  if (nr === 4) d += text('material', nx + 24, y + 4, 'start', name.length > 11 ? name : 'Material ' + name, name.length > 11 ? 'anderes Material' : 'anderes wählen', 'knopf');
  if (nr === 4 && W >= 1240 && G.farben < 5) d += `<text class="k" x="${r1(x1 - 20)}" y="${y - 2}" text-anchor="end">Schnitt durch das Icon</text>`;
  return `<g class="schnitt">${s}</g>` + d;
}
const teil = i => i ? i === 1 ? 'Zweite Farbe' : i === 2 ? 'Dritte Farbe' : `Farbe ${i + 1}` : 'Motiv';
function farben(rez, R) {
  const { x0, y0, S, P, c, ox, oy, M, H, a } = G, ks = Object.keys(rez.farben), l = []; const cc = nr === 2 ? (K.P.teil || '').slice(2) : K.farbe();
  for (const [i, z] of ks.entries()) { const e = c.filter(q => q[2] === z).map(([x, y]) => [P((ox + (x + .5) * M) * 4, (oy + (y + .5) * M) * 4)]).map(([p]) => [(p[0] - x0) + Math.abs(p[1] - (y0 + S * .72)) * .8, p]).sort((p, q) => p[0] - q[0]); const an = e.find(q => q[1][0] > x0 + S * .3) || e[0]; if (a && z === '#') l.push(['f:#', 'Motiv', a.farbe || rez.farben[z], P((a.x + 16 * a.k) * 4, (a.y + 36 * a.k) * 4)]); else if (!(a && !e.length)) l.push(['f:' + z, teil(i), R.farben[z] || rez.farben[z], an?.[1], z, !e.length]); }
  if (nr === 2) for (let i = l.length; i--;) if (l[i][5]) l.splice(i, 1);
  l.sort((p, q) => (p[3]?.[1] ?? 1e4) - (q[3]?.[1] ?? 1e4)); let kp = null; if (R.kachel.form !== 'keine') { for (const [w, r] of [[130, 190], [142, 190], [118, 190], [130, 208], [150, 200], [110, 200], [130, 150]]) { const p = [256 + r * Math.cos(w * Math.PI / 180), 256 + r * Math.sin(w * Math.PI / 180)], q = [Math.floor((p[0] / 4 - ox) / M), Math.floor((p[1] / 4 - oy) / M)]; if ((R.bild[q[1]]?.[q[0]] ?? '.') === '.' && !a) { kp = P(...p); break; } kp ||= P(...p); } if (a) kp = P(128, 400); }
  l.push(['kachel', 'Hintergrund', R.kachel.form === 'keine' ? null : R.kachel.farbe, kp]);
  G.farben = l.length; const oben = nr === 2 ? y0 + S * .24 : Math.max((G.lueckeY ?? y0 + S * .42) + 66, y0 + S * .5), unten = nr === 2 ? y0 + S * .92 : G.W < 1240 ? H - 152 : H - 74, sch = Math.min(nr === 2 ? 96 : 74, (unten - oben) / Math.max(1, l.length - 1)), start = l.length < 3 && nr === 4 ? Math.max(oben, unten - sch * l.length) : oben + Math.max(0, unten - oben - sch * (l.length - 1)) * .6, x = x0 - 84; let s = '';
  const gew = (id, z) => nr === 2 ? K.P.teil === id : z && z === cc; l.forEach(([id, n, f, p, z, frei], i) => { const y = Math.round(start + i * sch); if (p) s += `<path class="l" d="M${r1(p[0])} ${r1(p[1])}L${x + 52} ${y}H${x + 22}"/><circle class="p" cx="${r1(p[0])}" cy="${r1(p[1])}" r="5"/>`; s += `<g class="m farbf${gew(id, z) ? ' stift' : ''}" data-m="${esc(id)}" data-art="knopf">${gew(id, z) ? `<rect class="ring" x="${x - 27}" y="${y - 27}" width="54" height="54" rx="14"/>` : ''}<rect class="feld" x="${x - 20}" y="${y - 20}" width="40" height="40" rx="9" fill="${f || 'none'}"/></g>` + text(id, x - 38, y - 1, 'end', n, sch < 47 ? '' : frei ? 'noch nicht im Bild' : f ? farbname(f) : 'keine', 'knopf'); });
  return s;
}

// ---------- Schriftfeld rechts unten, Stueckliste am Telefon ----------
let schildAlt = ''; const bewegt = r => r.bewegung && r.bewegung !== 'keine' ? Kern.BEWEGUNGEN[r.bewegung] : 'steht still';
function schildern(rez, regler) {
  const zahlR = regler.filter(r => r.art === 'zahl'), t = JSON.stringify([bewegt(rez), !!rez.code?.trim(), regler.map(r => [r.name, rez.regler?.[r.name] ?? r.vor]), G.breit]); if (t === schildAlt && !zug) return; schildAlt = t;
  const zeile = (n, w, f) => el('button', { onclick: f }, el('span', { text: n }), el('b', { text: w })); schild.classList.toggle('links', G.W < 1240);
  schild.replaceChildren(zeile('Bewegung', bewegt(rez), e => oeffneWahl('bewegung', e.currentTarget)), ...rez.code?.trim() ? [zeile('Programm', 'läuft mit', () => { schalte(false); K.tab('code'); })] : [], el('button', { className: 'weiter', text: 'Weiter: Fertig', onclick: () => K.P.geh(5) }));
  satz.classList.toggle('mitpro', !!zahlR.length && G.breit); if (zug?.weg && zug.id.startsWith('p:')) { const o = pro.querySelector(`[data-m="${CSS.escape(zug.id)}"] b`); if (o) o.textContent = zeigt(mass(zug.id), mass(zug.id).les()); return; }
  pro.hidden = !zahlR.length || !G.breit; pro.replaceChildren(el('span', { text: 'Maße aus dem Programm' }), ...zahlR.slice(0, 6).map(r => reihe('p:' + r.name)));
}
const pro = el('div', { id: 'pro', hidden: true }); B.append(pro);
const reihe = id => { const m = mass(id), d = el('div', { className: 'reihe', tabIndex: 0, role: 'slider', 'aria-label': m.name, 'aria-valuemin': m.min, 'aria-valuemax': m.max, 'aria-valuenow': +(+m.les(Z().fertig)).toFixed(2) }, el('span', { text: m.name }), el('small', { text: sinn(id) }), el('b', { text: zeigt(m, m.les(Z().fertig)) })); d.dataset.m = id; d.dataset.art = 'zahl'; return d; };
function stuecke(rez, R, regler) {   if (nr !== 4) { liste.replaceChildren(); return; }
    // schmale Fenster: dieselben Masse als Liste unter der Zeichnung
  if (zug?.weg) { for (const e of liste.querySelectorAll('[data-m]')) { const m = mass(e.dataset.m); if (m) { e.querySelector('b').textContent = zeigt(m, m.les(R)); e.querySelector('small').textContent = sinn(e.dataset.m); } } return; }
  const knopf = (n, w, id, f) => { const b = el('button', { className: 'reihe', onclick: () => oeffneWahl(id, b) }, el('span', { text: n }), el('b', { text: w })); if (f) { const q = el('i'); q.style.background = f; b.lastChild.prepend(q); } return b; };
  liste.replaceChildren(...['breite', 'rundung', 'hand', 'luecke'].filter(q => gibt(q, R)), ...[...wirkt(R, 'licht') ? ['licht'] : [], ...wirkt(R, 'tiefe') ? ['tiefe'] : [], ...regler.filter(r => r.art === 'zahl').map(r => 'p:' + r.name)].map(reihe), knopf('Material', Kern.MATERIALIEN[R.material], 'material'), knopf('Bewegung', bewegt(rez), 'bewegung'), ...Object.entries(rez.farben).map(([z, f], i) => knopf(teil(i), farbname(f), 'f:' + z, f)), knopf('Hintergrund', FORMNAMEN[R.kachel.form], 'kachel', R.kachel.farbe));
}

// ---------- Ein Satz oben links: Hinweis, Antwort, Fehler ----------
let kann = {}; try { kann = JSON.parse(localStorage.getItem('knopfpresse-plankann')) || {}; } catch {} let satzUhr = 0;
const gelernt = id => { if (kann[id]) return; const t = Object.keys(kann).length; kann[id] = 1; try { localStorage.setItem('knopfpresse-plankann', JSON.stringify(kann)); } catch {} if (Object.keys(kann).length !== t && !sag.fehler) ruhig(); };
const TIPPS = [['ziehen', 'Zieh an einem Maß, zum Beispiel an der Größe über dem Icon.', 'breite'], ['tippen', 'Du willst es genau? Klick auf eine Zahl und tipp eine andere ein.', 'tippen'], ['malen', 'Klick ins Icon: Jeder Klick setzt ein Kästchen oder nimmt es weg.', 'malen'], ['waehlen', 'Klick auf eine Farbe oder das Material, dann öffnet sich die Auswahl.', 'material']];
function ruhig() { sag.fehler = false; satz.classList.remove('ruf'); const leer = !apfel(Z().fertig || Kern.VORGABE) && !Z().rez?.code && !Z().rez?.bild.some(z => /[^.]/.test(z)), t0 = leer ? TIPPS[2] : TIPPS.find(q => !kann[q[0]]), t = t0 && !gibt(t0[2] === 'malen' ? 'hand' : t0[2], Z().fertig || Kern.VORGABE) ? t0[2] === 'malen' ? TIPPS[3] : ['ziehen', 'Zieh an einem Maß, zum Beispiel an der Rundung.', 'rundung'] : t0; sag.leer = leer; sag.hand = !!Z().fertig && gelegt(Z().fertig); satz.replaceChildren(...t ? [t[1], el('button', { text: 'Zeig es mir', onclick: () => fuehreVor(t[2]) })] : []); }
function sag(t, ...k) { sag.fehler = t === Z().fehler && !!t; satz.classList.add('ruf'); satz.replaceChildren(t, ...k); clearTimeout(satzUhr); if (!sag.fehler) satzUhr = setTimeout(ruhig, k.length ? 12000 : 5000); }
K.beiStarr = () => { if (an()) sag(K.gelegt() ? 'Dieses Icon ist von Hand gelegt. Als Zeichnung wird es wieder aus Kästchen geschliffen.' : 'Dieses Icon zeichnet ein Programm.', el('button', { text: 'Als Zeichnung übernehmen', onclick: () => { K.abmalen(); ruhig(); } })); };

// ---------- Ziehen ----------
const ort = e => { const r = B.getBoundingClientRect(); return [e.clientX - r.left, e.clientY - r.top]; };
function greif(id, art, x, y) {
  endeProbe(); zu(); tippWeg(true); const { fertig } = Z(), m = mass(id); still = false; zug = { id, art, x, y, weg: false, wert: m ? +m.les(fertig) : 0, vorher: m ? +m.les(fertig) : 0, kr: radius(fertig.kachel), kasten: G.kasten, stelle: [...(stelle || [256, 256])], spiel: K.laeuft() };
}
function schieb(x, y) {
  const q = zug; if (!q) return; if (!q.weg) { if (Math.hypot(x - q.x, y - q.y) < 4) return; q.weg = true; if (q.spiel) K.ruhe(); }
  const { k, mx, my, x0, y0, S, P } = G, dx = x - q.x, dy = y - q.y, m = mass(q.id);
  if (q.id === 'stelle') { stelle = [klemm(q.stelle[0] + dx / k, 20, 492), klemm(q.stelle[1] + dy / k, 20, 492)]; frei = [(stelle[0] / 4 - G.ox) / G.M, (stelle[1] / 4 - G.oy) / G.M]; return plane(); }
  if (q.id === 'roh') { q.roh ||= [...G.roh]; setze({ roh: [Math.round(klemm(q.roh[0] + dx / k, 40, 472)), Math.round(klemm(q.roh[1] + dy / k, 40, 472))] }); return plane(); }
  if (!m) return; let v = q.wert;
  if (q.art === 'griff' && q.id === 'breite') { const mitte = (q.kasten[0] + q.kasten[2]) / 2, halb = (q.kasten[2] - q.kasten[0]) / 2; v = q.wert * (halb + (q.x > mitte ? dx : -dx)) / halb; }
  else if (q.art === 'griff' && q.id === 'rundung') { const [tx, ty] = P(28, 28), f = 1 - Math.SQRT1_2; v = q.wert + (dx + dy) / 2 / f / k / 2.28; }
  else if (q.art === 'griff' && q.id === 'licht') v = -Math.atan2(y - my, x - mx) * 180 / Math.PI;
  else if (q.art === 'griff' && q.id === 'luecke') v = q.wert + (q.y > (G.lueckeY ?? q.y) ? dy : -dy) * 1.1;
  else if (q.art === 'griff' && q.id === 'tiefe') v = q.wert - dy * 1.4;
  else v = q.wert + dx * m.pro;
  v = raste(q.id, m.rund ? ((v % m.rund) + m.rund) % m.rund : v); stell(q.id, v); plane(); if (q.art === 'griff') requestAnimationFrame(() => { if (zug !== q) return; const w = m.les(Z().fertig || R0), s = m.wort?.(+w, Z().fertig || R0); { const l = G.breit && plan.querySelector(`.t[data-m="${CSS.escape(q.id)}"]`)?.getBoundingClientRect(), b = B.getBoundingClientRect(); if (l && Math.hypot(klemm(x + b.left, l.left, l.right) - x - b.left, klemm(y + b.top, l.top, l.bottom) - y - b.top) < 110) return blase(); } blase(x, y, zeigt(m, w), s); });
}
function lass() { const q = zug; zug = null; still = false; blase(); if (!q) return; if (q.weg) { gelernt('ziehen'); if (!laeuft) gelernt('u:' + q.id); if (q.spiel) K.spiele(); plane(); } return q; }
const amZug = e => { const t = e.target.closest?.('[data-m]'); if (!t || e.button) return; const id = t.dataset.m, art = t.dataset.art, w = e.currentTarget; e.preventDefault(); t.focus?.({ preventScroll: true }); greif(id, art, ...ort(e)); try { w.setPointerCapture(e.pointerId); } catch {} };
const amEnde = e => { const q = lass(); if (!q || q.weg || e.type === 'pointercancel') return; if (q.art === 'knopf') { if (!K.P.beiKnopf?.(q.id)) oeffneWahl(q.id); } else if (q.id === 'hand' && q.art === 'griff' || q.id === 'roh') oeffneWahl('hand'); else if (q.art === 'zahl') tippe(q.id); };
for (const w of [plan, liste, pro]) { w.addEventListener('pointerdown', amZug); w.addEventListener('pointermove', e => zug && schieb(...ort(e))); w.addEventListener('pointerup', amEnde); w.addEventListener('pointercancel', amEnde); }
for (const w of [plan, liste, pro]) w.addEventListener('keydown', e => {
  const t = e.target.closest('[data-m]'); if (!t) return; const id = t.dataset.m, m = mass(id), r = { ArrowRight: 1, ArrowUp: 1, ArrowLeft: -1, ArrowDown: -1 }[e.key];
  if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); return id === 'roh' ? oeffneWahl('hand') : t.dataset.art === 'knopf' ? K.P.beiKnopf?.(id) || oeffneWahl(id) : m && tippe(id); }
  if (r && id === 'roh') { e.preventDefault(); const w = e.shiftKey ? 20 : 4, [x, y] = G.roh, senkrecht = e.key === 'ArrowUp' || e.key === 'ArrowDown'; clearTimeout(tasteUhr); setze({ roh: [klemm(x + (senkrecht ? 0 : r * w), 40, 472), klemm(y - (senkrecht ? r * w : 0), 40, 472)] }); tasteUhr = setTimeout(() => still = false, 700); return; }
  if (r && m && t.dataset.art !== 'knopf') { e.preventDefault(); const v = +m.les(Z().fertig) + r * m.schritt * (e.shiftKey ? 10 : 1); clearTimeout(tasteUhr); stell(id, v); tasteUhr = setTimeout(() => still = false, 700); }
});
let tasteUhr = 0;
plan.addEventListener('wheel', e => { if (!e.target.closest('[data-m=hand],[data-m=stelle]')) return; e.preventDefault(); gross = klemm(Math.round(gross * Math.exp(-e.deltaY * .003) + (e.deltaY < 0 ? .5 : -.5)), 3, 24); plane(); blase(...ort(e), gross + '-fach', 'vergrößert'); }, { passive: false });
$('gitter').addEventListener('pointerdown', () => { if (an()) { zu(); tippWeg(true); if (K.gezeichnet()) gelernt('malen'); } });

// ---------- Griffe, die sich selbst erklaeren ----------
// Wer kurz auf einem Mass verweilt, sieht im Icon, was es tut. Das Rezept bleibt dabei unberuehrt, nur das Bild schwingt einmal hin und zurueck.
const blasen = el('div', { id: 'blase', hidden: true }); B.append(blasen); let letzt = [0, 0], probe = null, probeUhr = 0, probeId = '', probeOrt = [-99, -99]; const ruht = e => { const [x, y] = ort(e); return Math.hypot(x - probeOrt[0], y - probeOrt[1]) < 5; };
function blase(x, y, t, u) { if (!t) { blasen.hidden = true; return; } blasen.replaceChildren(el('b', { text: t }), ...u ? [' ' + u] : []); blasen.hidden = false; const b = blasen.offsetWidth; Object.assign(blasen.style, { left: klemm(x + 20 + b > G.F - 8 ? x - b - 18 : x + 20, 6, G.F - b - 6) + 'px', top: Math.max(6, y - 48) + B.scrollTop + 'px' }); }
const mitWert = (R, id, v) => { let n = null; abgriff = a => n = a; try { MASS[id].setz(v); } finally { abgriff = null; } return n ? { ...R, ...n } : R; };
const HIN = { breite: v => v > 78 ? -22 : 20, rundung: v => v > 50 ? -48 : 48, licht: () => 100, luecke: v => eingelegt() ? v > 14 ? 8 - v : 10 : v > 30 ? -v : 26, hand: v => eingelegt() ? v > 50 ? -v : 100 - v : v > 150 ? -v : 190, tiefe: v => v > 50 ? -v : 55 };
function endeProbe() { clearTimeout(probeUhr); probeId = ''; if (!probe) return; cancelAnimationFrame(probe.bahn); probe = null; K.frisch(); plane(); }
function starteProbe(id) {
  const roh = Z().fertig, v = +MASS[id].les(roh), d = HIN[id](v), t0 = performance.now(), p = probe = { R: roh, bahn: 0 };
  (function lauf() { if (probe !== p) return; const t = (performance.now() - t0) / 1150; if (t >= 1) return endeProbe(); let w = v + d * Math.sin(Math.PI * t) ** 1.4; const m = MASS[id]; w = m.rund ? (w + m.rund) % m.rund : klemm(w, m.min, m.max); p.R = mitWert(roh, id, w); $('bild').src = uri(Kern.svg(p.R, true)); male(); p.bahn = requestAnimationFrame(lauf); })();
}
const darf = id => MASS[id] && !kann['u:' + id] && !ruhigeAugen() && !laeuft && !zug && !K.laeuft() && wahl.hidden && tipp.hidden && !Z().rez.code?.trim();
plan.addEventListener('pointermove', e => {
  if (e.pointerType !== 'mouse' || zug || laeuft || ruht(e)) return; probeOrt = [-99, -99]; const t = e.target.closest?.('[data-m]'), id = t?.dataset.m || ''; if (id && MASS[id] && !kann['u:' + id]) { const l = t.getBoundingClientRect(), b = B.getBoundingClientRect(), z = t.dataset.art === 'zahl'; z ? blase(l.left - b.left - 12, l.top - b.top + 6, 'Ziehen', 'oder klicken und Zahl tippen') : blase(...ort(e), 'Ziehen'); } else blase();
  letzt = ort(e); if (id === probeId) return; if (probe) endeProbe(); clearTimeout(probeUhr); probeId = id; if (id && darf(id)) { const o = ort(e); probeUhr = setTimeout(() => { if (darf(id) && probeId === id) { probeOrt = letzt; starteProbe(id); } }, 380); letzt = o; }
});
plan.addEventListener('pointerleave', e => { if (!zug && !ruht(e)) { blase(); endeProbe(); } });
$('gitter').addEventListener('pointermove', e => { if (!an() || e.pointerType !== 'mouse' || laeuft || zug) return; if (![1, 4].includes(nr)) return blase(); if (kann.malen || e.buttons || !K.gezeichnet()) return blase(); const { fertig } = Z(); if (!fertig) return; const [x, y] = ort(e), i = (x - G.x0) / G.k / 4, j = (y - G.y0) / G.k / 4, z = fertig.bild[Math.floor((j - G.oy) / G.M)]?.[Math.floor((i - G.ox) / G.M)] ?? '.'; if (i < 0 || j < 0 || i > 128 || j > 128) return blase(); blase(x, y, 'Klick', z === '.' ? 'setzt ein Kästchen' : z === K.farbe() ? 'nimmt es weg' : 'färbt es um'); });
$('gitter').addEventListener('pointerleave', () => blase());
// In den Schritten 2, 3 und 5 zeichnet ein Klick ins Icon nicht
B.addEventListener('pointerdown', e => { if (!an() || e.target !== $('gitter') || nr === 1 || nr === 4) return; e.stopPropagation(); e.preventDefault(); if (nr !== 2) return; const [x, y] = ort(e), { fertig } = Z(), i = (x - G.x0) / G.k / 4, j = (y - G.y0) / G.k / 4, z = fertig.bild[Math.floor((j - G.oy) / G.M)]?.[Math.floor((i - G.ox) / G.M)] ?? '.'; if (i > 0 && j > 0 && i < 128 && j < 128) K.P.beiKnopf?.(z !== '.' ? 'f:' + z : G.a && i > G.a.x && i < G.a.x + 49 * G.a.k ? 'f:#' : 'kachel'); }, true);

// ---------- Zahl eintippen ----------
function tippOrt() { const id = tipp.dataset.m, e = [...B.querySelectorAll('[data-art=zahl]')].find(q => q.dataset.m === id); if (!e) return tippWeg(); const r = (e.querySelector('text,b') || e).getBoundingClientRect(), b = B.getBoundingClientRect(); Object.assign(tipp.style, { left: klemm(r.right - b.left - 44, 6, G.W - 96) + 'px', top: r.top - b.top - 7 + B.scrollTop + 'px' }); }
function tippe(id) { const m = mass(id); if (!m) return; tipp.dataset.m = id; tipp.value = de(m.les(Z().fertig), m.stellen ?? 2); tipp.setAttribute('aria-label', `${m.name}, ${de(m.min)} bis ${de(m.max)}`); tipp.hidden = false; tippOrt(); tipp.focus(); tipp.select(); }
function tippWeg(nimm) { if (tipp.hidden) return; const id = tipp.dataset.m, v = parseFloat(tipp.value.replace(',', '.')); tipp.hidden = true; delete tipp.dataset.m; if (nimm && Number.isFinite(v)) { still = false; stell(id, v); still = false; gelernt('tippen'); } }
tipp.addEventListener('keydown', e => { if (e.key === 'Enter') { e.preventDefault(); tippWeg(true); } if (e.key === 'Escape') { e.stopPropagation(); tippWeg(); } }); tipp.addEventListener('blur', () => tippWeg(true));

// ---------- Auswahl: Farbe, Kachel, Material, Bewegung, Feinheiten der Hand ----------
let vorschau = null, wahlName = '';   // Zustand vor dem Darueberfahren
const probiere = a => { vorschau ||= structuredClone(Z().rez); K.setze({ ...vorschau, ...a }, true); }, zurueck = () => { if (!vorschau) return; const v = vorschau; vorschau = null; K.ersetze(v); };
const nimm = a => { zurueck(); K.setze(a); gelernt('waehlen'); };
const zuPass = (R, x) => { try { return uri(Kern.svg({ ...R, ...x }, true)); } catch { return ''; } };
function kacheln(l, akt, bild, a, danach) { return el('div', { className: bild ? 'karten' : 'karten nur' }, ...Object.entries(l).map(([k, n]) => { const b = el('button', { 'aria-pressed': k === akt, onclick: () => { nimm(a(k)); for (const q of b.parentNode.children) q.setAttribute('aria-pressed', q === b); danach?.(k); } }, ...bild ? [el('img', { src: bild(k), alt: '' })] : [], n); if (bild) { b.addEventListener('pointerenter', e => e.pointerType === 'mouse' && probiere(a(k))); b.addEventListener('pointerleave', e => e.pointerType === 'mouse' && zurueck()); } return b; })); }
function palette(wert, a) {
  const h = el('input', { type: 'text', value: wert, maxLength: 7, 'aria-label': 'Farbe als Zahl', spellcheck: false }), c = el('input', { type: 'color', value: wert, 'aria-label': 'Eigene Farbe' }); c.addEventListener('input', () => { zurueck(); h.value = c.value; K.zug(a(c.value)); }); h.addEventListener('input', () => { if (/^#[0-9a-f]{6}$/i.test(h.value)) { zurueck(); c.value = h.value; K.zug(a(h.value)); } });
  return [el('div', { className: 'pal' }, ...PALETTE.map((f, i) => { const b = el('button', { title: FARBNAMEN[i], 'aria-label': FARBNAMEN[i], 'aria-pressed': f === wert, onclick: () => { nimm(a(f)); c.value = h.value = f; for (const q of b.parentNode.children) q.setAttribute('aria-pressed', q === b); } }); b.style.background = f; b.addEventListener('pointerenter', e => e.pointerType === 'mouse' && probiere(a(f))); b.addEventListener('pointerleave', e => e.pointerType === 'mouse' && zurueck()); return b; })), el('div', { className: 'eigen' }, c, h, el('span', { text: 'eigene Farbe' }))];
}
function oeffneWahl(id, von) {
  zu(); const { rez, fertig: R } = Z(), k = []; let titel = '';
  if (id.startsWith('f:')) { const z = id[2]; K.farb(z); titel = 'Farbe: ' + teil(Math.max(0, Object.keys(rez.farben).indexOf(z))); if (G.a && z === '#') k.push(...palette(G.a.farbe || rez.farben[z], f => ({ farben: { ...Z().rez.farben, '#': f }, extra: Z().rez.extra.map(e => e.t === 'apfel' ? { ...e, farbe: f } : e) }))); else { k.push(...palette(rez.farben[z], f => ({ farben: { ...Z().rez.farben, [z]: f } })), el('p', { text: 'Mit dieser Farbe zeichnest du jetzt im Icon.' })); if (Object.keys(rez.farben).length < 6) k.push(el('button', { className: 'breit', text: 'Noch eine Farbe', onclick: () => { const n = [...Kern.ZEICHEN].find(q => !Z().rez.farben[q]); K.setze({ farben: { ...Z().rez.farben, [n]: PALETTE[(Object.keys(Z().rez.farben).length * 7) % 20] } }); oeffneWahl('f:' + n); } })); } }
  else if (id === 'kachel') { titel = 'Hintergrund'; k.push(kacheln(FORMNAMEN, R.kachel.form, f => zuPass(R, { kachel: { ...R.kachel, form: f } }), f => ({ kachel: { ...(vorschau || Z().rez).kachel, form: f } })), ...palette(R.kachel.farbe, f => ({ kachel: { ...(vorschau || Z().rez).kachel, farbe: f } }))); }
  else if (id === 'material') { titel = 'Material'; k.push(kacheln(Kern.MATERIALIEN, R.material, m => zuPass(R, Schliff.wechsel(R, m)), m => Schliff.wechsel(vorschau || Z().rez, m))); }
  else if (id === 'bewegung') { titel = 'Bewegung'; k.push(kacheln(Object.fromEntries(Schliff.bewegungen(R).map(b => [b, b === 'keine' ? 'Steht still' : Kern.BEWEGUNGEN[b]])), rez.bewegung || 'keine', null, b => ({ bewegung: b }), b => { K.ruhe(); if (b !== 'keine') K.spiele(); })); }
  else if (id === 'hand' && R.material === 'einlage') {
    titel = 'Schliff'; k.push(el('p', { text: gelegt(R) ? 'Dieses Motiv stammt aus dem Satz „Feinschliff“ und ist Stück für Stück von Hand gelegt. Willst du es selbst weiterzeichnen, wird es wieder aus Kästchen geschliffen.' : 'Aus jedem Kästchen, das du zeichnest, wird ein Stück mit glatter Kante. Bei 0 % bleiben die Kästchen roh.' }));
    if (gelegt(R)) k.push(el('button', { className: 'breit', text: 'Als Zeichnung übernehmen', onclick: () => { K.abmalen(); zu(); } })); else k.push(el('div', { className: 'zweier' }, el('button', { text: 'Rohe Kästchen', onclick: () => K.setze({ schliff: 0 }) }), el('button', { text: 'Glatt polieren', onclick: () => K.setze({ schliff: 1 }) })));
    k.push(el('p', { text: 'Ein Pixel bleibt immer roh und flach. Zieh es im Icon dorthin, wo es dir gefällt.' })); if (rez.roh) k.push(el('button', { className: 'breit', text: 'Pixel wieder von selbst setzen', onclick: () => { K.setze({ roh: undefined }); zu(); } }));
  }
  else if (id === 'hand') { titel = 'Heidis Hand im Detail'; const f = rez.fein || {}; for (const [n, t] of [['rund', 'Runde Ecken'], ['kipp', 'Kippen'], ['welle', 'Zittern'], ['beule', 'Beulen']]) { const o = el('output', { text: Math.round((f[n] ?? 1) * 100) + ' %' }), i = el('input', { type: 'range', min: 0, max: 3, step: .05, 'aria-label': t }); i.value = f[n] ?? 1; i.addEventListener('input', () => { o.textContent = Math.round(i.value * 100) + ' %'; K.zug({ fein: { ...Z().rez.fein, [n]: +i.value }, hand: Z().rez.hand || 1 }); }); k.push(el('label', { className: 'zeile' }, el('span', { text: t }), i, o)); } k.push(el('div', { className: 'zweier' }, el('button', { text: 'Neu von Hand', onclick: () => K.setze({ saat: 'h' + Math.random().toString(36).slice(2, 8), hand: Z().rez.hand || 1 }) }), el('button', { text: 'Mit dem Lineal', onclick: () => { K.setze({ hand: 0, versatz: 0, ecke: 0 }); } }))); }
  else return;
  wahl.replaceChildren(el('div', { className: 'kopfz' }, el('b', { text: titel }), el('button', { text: 'Fertig', onclick: () => zu(true) })), ...k); wahl.hidden = false; wahl.dataset.m = id; wahlName = rez.name; plane();
  const b = B.getBoundingClientRect(), e = von || [...plan.querySelectorAll('.t')].find(q => q.dataset.m === id) || (id === 'hand' ? lupe : B), r = e.getBoundingClientRect(), w = wahl.offsetWidth, h = wahl.offsetHeight; if (!G.breit) { wahl.removeAttribute('style'); return; }
  const x = r.left - b.left > G.W / 2 ? Math.max(G.x0 + G.S + 14, Math.min(r.left - b.left - 30, G.W - w - 12)) : G.x0 - w - 16, y = r.top - b.top + r.height / 2 - h / 2;   // neben dem Icon, damit man sieht, was passiert
  Object.assign(wahl.style, { left: klemm(x, 12, G.W - w - 12) + 'px', top: klemm(y, 12, Math.max(12, G.H - h - 12)) + 'px' });
}
function zu(auf) { zurueck(); if (wahl.hidden) return; wahl.hidden = true; const id = wahl.dataset.m; delete wahl.dataset.m; if (auf) [...plan.querySelectorAll('.t')].find(q => q.dataset.m === id)?.focus({ preventScroll: true }); }
document.addEventListener('pointerdown', e => { if (an() && !wahl.hidden && !wahl.contains(e.target)) zu(); }, true);
addEventListener('keydown', e => { if (!an() || $('fenster').open) return; if (e.key === 'Escape') { if (!hand.hidden) abbruch = true; zu(true); } });

// ---------- Vormachen ----------
let abbruch = false, laeuft = false; const warte = ms => new Promise(f => setTimeout(f, ms)), ruhigeAugen = () => matchMedia('(prefers-reduced-motion:reduce)').matches;
const punkt = (x, y) => { const b = B.getBoundingClientRect(); hand.style.transform = `translate(${b.left + x}px,${b.top + y}px)`; }; let hx = 0, hy = 0;
async function fahr(x, y, ms, unterwegs) { const a = hx, b = hy, t0 = performance.now(); if (ruhigeAugen()) ms = Math.min(ms, 120); for (;;) { if (abbruch) throw 0; const t = klemm((performance.now() - t0) / ms, 0, 1), s = t * t * (3 - 2 * t); hx = a + (x - a) * s; hy = b + (y - b) * s; punkt(hx, hy); unterwegs?.(hx, hy); if (t === 1) return; await new Promise(requestAnimationFrame); } }
const mitteVon = e => { const r = e.getBoundingClientRect(), b = B.getBoundingClientRect(); return [r.left - b.left + r.width / 2, r.top - b.top + r.height / 2]; };
const GESTEN = [['breite', 'Größe ziehen'], ['rundung', 'Ecken runden'], ['luecke', 'Kästchen auseinanderziehen'], ['licht', 'Licht drehen'], ['tiefe', 'Tiefe ziehen'], ['hand', 'Heidis Hand verstärken'], ['stelle', 'Lupe verschieben'], ['tippen', 'Zahl eintippen'], ['malen', 'Kästchen zeichnen'], ['material', 'Material wählen'], ['kachel', 'Hintergrund wählen'], ['bewegung', 'Icon bewegen']];
const VOR = { breite: [70, 0], rundung: [46, 46], luecke: [0, 34], tiefe: [0, -30], hand: [130, 0], stelle: [-150 / 1, 40] };
async function fuehreVor(id) {
  if (laeuft) return; if (!an()) schalte(true); endeProbe(); if (nr !== 4) { K.P.geh(4); await warte(380); } zu(); tippWeg(); K.ruhe(); laeuft = true; abbruch = false; const vor = structuredClone(Z().rez), hoch = K.stapel();
  if (id === 'rundung' && !rundbar(vor.kachel) || !G?.c.length && id !== 'rundung' || !gibt(id === 'stelle' || id === 'malen' ? 'hand' : id, Z().fertig) || !wirkt(Z().fertig, 'licht') && id === 'licht' || !wirkt(Z().fertig, 'tiefe') && id === 'tiefe') { K.ersetze(structuredClone(K.APFEL)); await warte(120); }
  try {
    male(); hx = G.mx; hy = G.H - 60; punkt(hx, hy); hand.hidden = false; const halt = structuredClone(Z().rez);
    if (VOR[id] || id === 'licht') {
      if (!G.breit) { const e = liste.querySelector(`[data-m=${id}]`) || liste.firstChild; e.scrollIntoView({ block: 'center' }); const [x, y] = mitteVon(e); await fahr(x, y, 500); await warte(200); greif(id === 'stelle' ? 'hand' : id, 'zahl', x, y); await fahr(x + 60, y, 700, schieb); await fahr(x, y, 700, schieb); }
      else {
        const [x, y] = id === 'rundung' ? (() => { const q = radius(R0.kachel) * G.k * (1 - Math.SQRT1_2), p = G.P(28, 28); return [p[0] + q, p[1] + q]; })() : id === 'breite' ? [G.kasten[2], G.y0 - 24] : id === 'licht' ? mitteVon(plan.querySelector('.griff[data-m=licht] circle.fang')) : id === 'luecke' ? [G.x0 - 32, G.lueckeY + 26] : id === 'hand' ? [G.lupe[0] - 60, G.lupe[1]] : id === 'stelle' ? G.P(...stelle) : (() => { const r = mitteVon(plan.querySelector('.griff[data-m=tiefe] .fang')); return r; })();
        await fahr(x, y, 650); await warte(260); greif(id, 'griff', x, y);
        if (id === 'licht') { const w0 = Math.atan2(y - G.my, x - G.mx), r = Math.hypot(x - G.mx, y - G.my), t0 = performance.now(), ms = 2600; for (;;) { if (abbruch) throw 0; const t = klemm((performance.now() - t0) / ms, 0, 1), w = w0 - Math.sin(t * Math.PI) * 1.5; hx = G.mx + r * Math.cos(w); hy = G.my + r * Math.sin(w); punkt(hx, hy); schieb(hx, hy); if (t === 1) break; await new Promise(requestAnimationFrame); } }
        else { let [dx, dy] = VOR[id]; if (id === 'hand' && eingelegt() && MASS.hand.les(R0) > 50) dx = -dx; if (id === 'rundung' && MASS.rundung.les(R0) > 55) { dx = -dx; dy = -dy; } if (id === 'breite' && MASS.breite.les(R0) > 78) dx = -dx; await fahr(x + dx, y + dy, 1000, schieb); await warte(420); await fahr(x, y, 900, schieb); }
      }
      lass();
    } else if (id === 'tippen') { const e = G.breit ? plan.querySelector('.t.zahl[data-m=rundung]') || plan.querySelector('.t.zahl[data-m=breite]') : liste.querySelector('[data-m]'), [x, y] = mitteVon(e); await fahr(x, y, 700); await warte(250); tippe(e.dataset.m); tipp.value = ''; for (const z of '30') { await warte(420); if (abbruch) throw 0; tipp.value += z; } if (e.dataset.m === 'breite') tipp.value = '45'; await warte(500); tippWeg(true); await warte(1100); }
    else if (id === 'malen') { const [l, o, r, u] = G.kasten, q = G.M * 4 * G.k, x = r + q / 2, y = o + q * 5.5; await fahr(x, y, 700); await warte(250); for (let i = 0; i < 2; i++) { const b = B.getBoundingClientRect(), a = { clientX: b.left + x, clientY: b.top + y, pointerId: 78, button: 0, bubbles: true }; K.farb('#'); $('gitter').dispatchEvent(new PointerEvent('pointerdown', a)); $('gitter').dispatchEvent(new PointerEvent('pointerup', a)); await warte(900); if (abbruch) throw 0; } }
    else { const e = id === 'bewegung' ? schild.firstChild : [...B.querySelectorAll('.t')].find(q => q.dataset.m === id); const [x, y] = e ? mitteVon(e) : [G.mx, G.my]; await fahr(x, y, 700); await warte(250); oeffneWahl(id, id === 'bewegung' ? schild.firstChild : null); await warte(400); }
    if (!['material', 'kachel', 'bewegung'].includes(id) && JSON.stringify(Z().rez) !== JSON.stringify(halt)) K.ersetze(halt);
  } catch (x) { lass(); tippWeg(); if (x) console.error(x); K.ersetze(vor); }
  K.stapel(hoch);
  if (['tippen', 'malen'].includes(id)) gelernt(id); if (VOR[id] || id === 'licht') gelernt('ziehen'); if (['material', 'kachel', 'bewegung'].includes(id)) gelernt('waehlen'); hand.hidden = true; laeuft = false; plane();
}
addEventListener('pointerdown', e => { if (laeuft && e.isTrusted) abbruch = true; }, true);

// ---------- Icons, Sichern, Ansicht ----------
const oeffne = r => { K.oeffne((({ _b, ...q }) => q)(r)); if (r.bewegung && r.bewegung !== 'keine' || r.code && /\bt\b/.test(r.code)) setTimeout(() => K.spiele(), 250); };
const auswahl = () => { const { rez } = Z(), brett = l => el('div', { className: 'brett' }, ...l.map(r => { r._b ||= K.bildchen(r); return el('button', { title: r.titel, 'aria-label': r.titel, 'aria-pressed': r.name === rez.name, onclick: () => { $('fenster').close(); oeffne(r); } }, el('img', { src: r._b, alt: '' })); }));
  K.fenster('Icons', el('div', { className: 'zweier' }, el('button', { className: 'blau', text: 'Leeres Blatt', onclick: () => { $('fenster').close(); K.oeffne({ ...structuredClone(K.LEER), name: 'e' + Date.now().toString(36) }); } }), el('button', { text: 'Aus einem Bild …', onclick: () => { $('fenster').close(); $('foto').click(); } })), ...[['Deine Icons', K.eigene()], ['Heidis Original', [K.HEIDI[1], K.HEIDI[0]]], ['Icons mit Programm', BEISPIELE], ['Der boskoop-Satz', BIBLIOTHEK]].flatMap(([n, l]) => l.length ? [el('h3', { text: n }), brett(l)] : [])); };
$('icons').addEventListener('click', auswahl);
K.P = { B, wahl, schwebt: () => !!vorschau, basis: () => vorschau || Z().rez, geometrie: () => G, probiere, zurueck, nimm, kacheln, palette, zuPass, farbname, sag, ruhig, gelernt, auswahl, oeffne, wirkt, apfel, zellen, umfang, plane, male, zu: () => { zu(); tippWeg(true); endeProbe(); blase(); }, an, ruhigeAugen, klemm, teile: teil, nr: n => { if (n) { nr = n; B.dataset.schritt = n; } return nr; } };
$('sichern').addEventListener('click', () => { if (an()) $('meldung').classList.remove('an'); });
function schalte(w) {
  if (laeuft) abbruch = true; zu(); tippWeg(); endeProbe(); blase(); K.ruhe(); document.body.classList.toggle('plan', w); $('ansicht').textContent = w ? 'Genaue Regler' : 'Zum Bauplan'; try { localStorage.setItem('knopfpresse-plan', w ? '1' : '0'); } catch {}
  if (w) { K.werk('stift'); ruhig(); male(); K.neu(); K.P.zeige?.(); } else { $('feld').removeAttribute('style'); K.neu(); K.frisch(); K.male(); }
}
$('ansicht').addEventListener('click', () => schalte(!an()));
Object.assign(K, { schalte, fuehreVor, gesten: GESTEN, beiBild: plane });
new ResizeObserver(() => { if (an()) { zu(); male(); } }).observe(B);
document.fonts?.ready.then(plane);
let w = true; try { w = localStorage.getItem('knopfpresse-plan') !== '0'; } catch {}
if (w) { schalte(true); const auf = () => { const r = Z().rez; if (r?.name === 'original') { K.oeffne(structuredClone(K.APFEL)); } plane(); }; Z().fertig ? auf() : setTimeout(auf, 60); }
}
