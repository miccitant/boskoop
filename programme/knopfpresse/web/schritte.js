// Der rote Faden: fuenf Schritte vom leeren Blatt bis zum fertigen Icon. Jeder Schritt stellt eine Frage,
// die Antworten sind Bilder des eigenen Icons. Links steht immer die Zeichnung, dort wirkt alles sofort.
{
const K = window.Knopfpresse, P = K.P, { el, uri } = K, $ = id => document.getElementById(id), B = P.B, Z = () => K.stand();
const NAMEN = ['Motiv', 'Farben', 'Material', 'Feinschliff', 'Fertig'], nav = el('nav', { id: 'schritte', 'aria-label': 'Schritte' }), tafel = el('section', { id: 'tafelp', 'aria-label': 'Auswahl zum Schritt' });
nav.append(...NAMEN.map((n, i) => { const b = el('button', { onclick: () => geh(i + 1) }, el('i', { text: i + 1 }), n); return b; })); $('marke').after(nav); B.append(tafel);
const maus = matchMedia('(hover:hover)').matches, lies = k => { try { return localStorage.getItem(k); } catch { return null; } }, merk = (k, v) => { try { localStorage.setItem(k, v); } catch {} };
let bilder = [], druecker = [], schluessel = '', teil = 'f:#', leerlauf = false, vorbild = null; Object.defineProperty(P, 'teil', { get: () => teil });
const bild = f => { const i = el('img', { alt: '' }); bilder.push([i, f]); return i; }, druck = (b, f) => { druecker.push([b, f]); b.setAttribute('aria-pressed', !!f()); return b; };
const sicher = R => { try { return uri(Kern.svg(R, true)); } catch { return ''; } }, neuName = () => 'e' + Date.now().toString(36);
const schweb = (b, a) => { b.addEventListener('pointerenter', e => e.pointerType === 'mouse' && P.probiere(a())); b.addEventListener('pointerleave', e => e.pointerType === 'mouse' && P.zurueck()); return b; };

// ---------- 1 Motiv ----------
// Ein neues Motiv behaelt Material, Licht, Hand und Form, die gerade eingestellt sind.
function imStil(m) {
  const R = Z().fertig || Kern.voll(Z().rez), f = R.kachel.form, r = { ...K.mitStil(m, K.stil(), f), foto: 0 }; r.kachel = { ...r.kachel, form: f }; if (f === 'rund' && Z().rez.kachel?.radius != null) r.kachel.radius = Z().rez.kachel.radius;
  if (m.name.startsWith('m-')) { const b = Math.max(m.bild.length, ...m.bild.map(z => z.length)), M = Math.min(m.gross || 8, (f === 'kreis' || f === 'keine' ? 86 : 94) / b); Object.assign(r, { modul: M > 7.8 && M < 8.2 ? 8 : +M.toFixed(2), saat: m.name }); }
  return r;
}
const nimmMotiv = m => { P.zurueck(); textName = ''; const r = imStil(m); K.oeffne({ ...r, name: m.name.startsWith('m-') ? neuName() : r.name }); P.gelernt('waehlen'); leerlauf = false; };
let textName = '';
function schreib(t) {
  const b = lettern(t); if (!b) return; const m = { name: 'm-text', titel: t.toUpperCase(), bild: b, gross: 14, farben: Z().rez.farben, kachel: Z().rez.kachel }, r = imStil(m); if (!m.farben['#']) r.farben = { '#': '#fff4dc', ...m.farben };
  if (textName && Z().rez.name === textName) return K.zug({ bild: r.bild, modul: r.modul, titel: r.titel, ox: null, oy: null }); textName = neuName(); K.oeffne({ ...r, name: textName, extra: [], code: '', regler: {}, bewegung: 'keine', ox: null, oy: null, dx: 0, dy: 0 }); leerlauf = false;
}
const VORRAT = ['finder', 'musik', 'fotos', 'wolke', 'browser'];
function motiv(k) {
  const feld = el('input', { type: 'text', id: 'lettern', maxLength: 3, placeholder: 'AB', autocomplete: 'off', spellcheck: false, 'aria-label': 'Ein bis drei Buchstaben' }); feld.addEventListener('input', () => { const t = [...feld.value.toUpperCase()].filter(c => LETTERN[c] || 'ÄÖÜ'.includes(c)).join(''); if (t !== feld.value) feld.value = t; schreib(t); }); if (Z().rez.name === textName && textName) feld.value = Z().rez.titel;
  const brett = l => el('div', { className: 'brett' }, ...l.map(([r, f, titel, akt]) => druck(el('button', { title: titel, 'aria-label': titel, onclick: f }, bild(r)), akt)));
  const eigen = K.eigene(); if (eigen.length) k.append(el('h3', { text: 'Deine Icons' }), brett(eigen.slice(0, 8).map(r => [() => r._b ||= K.bildchen(r), () => { textName = ''; leerlauf = false; P.oeffne(r); }, r.titel, () => Z().rez.name === r.name])));
  if (leerlauf) return zeichnen(k);
  k.append(el('label', { className: 'letter', htmlFor: 'lettern' }, el('span', {}, el('b', { text: 'Buchstaben' }), ' Tipp ein bis drei ein.'), feld));
  k.append(el('h3', { text: 'Oder ein Motiv' }), brett(MOTIVE_START.map(m => [() => sicher(Kern.voll(imStil(m))), () => nimmMotiv(m), m.titel, () => Z().rez.saat === m.name])));
  k.append(el('div', { className: 'wege' }, ...(window.Heimat ? [el('button', { id: 'vonapp', onclick: () => K.vonApp() }, bildKlein('app'), 'Eine App als Vorlage'), el('button', { id: 'alleapps', onclick: () => K.alleApps() }, bildKlein('apps'), 'Alle Apps umwandeln')] : []), el('button', { onclick: leer }, bildKlein('stift'), 'Selbst zeichnen'), el('button', { onclick: () => K.ausBild() }, bildKlein('foto'), 'Aus einem Bild')));
  if (K.claude()) { const w = el('textarea', { rows: 2, id: 'beschreib', placeholder: 'z. B. ein Leuchtturm bei Nacht', 'aria-label': 'Beschreib dein Icon' }), b = el('button', { className: 'breit', text: 'Claude zeichnen lassen', onclick: () => K.frage(b, w.value, false) }); k.append(el('h3', { text: 'Oder beschreib es' }), w, b); }
  k.append(el('h3', { text: 'Aus dem boskoop-Satz' }), brett([K.APFEL, ...VORRAT.map(n => BIBLIOTHEK.find(r => r.name === n)).filter(Boolean)].map(r => [() => sicher(Kern.voll(imStil(r))), () => nimmMotiv(r), r.titel, () => Z().rez.name === r.name])), el('button', { className: 'breit', text: 'Alle Icons ansehen', onclick: P.auswahl }));
}
const bildKlein = n => el('img', { alt: '', src: K.svgBild(n === 'apps' ? [['###.ooo.###', '###.ooo.###', '###.ooo.###', '...........', 'ooo.###.ooo', 'ooo.###.ooo', 'ooo.###.ooo', '...........', '###.ooo.###', '###.ooo.###', '###.ooo.###'], { '#': '#10181b', o: '#dc7a2f' }] : n === 'app' ? [['.###...###.', '#####.#####', '#####.#####', '.###...###.', '...........', '.###...ooo.', '#####.ooooo', '#####.ooooo', '.###...ooo.'], { '#': '#10181b', o: '#dc7a2f' }] : n === 'stift' ? [['......##.', '.....#oo#', '....#oo#.', '...#oo#..', '..#oo#...', '..#o#....', '..##.....', '.........'], { '#': '#10181b', o: '#dc7a2f' }] : [['.........', '..###....', '#########', '##.ooo.##', '##ooooo##', '##.ooo.##', '#########', '.........'], { '#': '#10181b', o: '#5fb0dc' }], 34) });
function leer() { P.zurueck(); textName = ''; vorbild = null; const R = Z().fertig, f = Z().rez.kachel; K.oeffne({ ...structuredClone(K.LEER), ...K.stil(), name: neuName(), titel: 'Mein Icon', kachel: R.kachel.form === 'keine' ? { form: 'rund', farbe: '#2357b6' } : structuredClone(f), farben: { '#': Object.values(Z().rez.farben)[0] || '#fff4dc', o: Object.values(Z().rez.farben)[1] || '#dc7a2f' }, modul: 8, foto: 0 }); K.werk('stift'); leerlauf = true; zeige(); }
// Ein Entwurf nach einer Vorlage ist offen: die Vorlage bleibt daneben stehen, und jede Farbe des Entwurfs ist ein Stift
// fertig: es war eine von allen Apps, danach geht es zurueck in die Uebersicht (alle.js)
P.nachbessern = (r, bild, nochmal, fertig) => { if (fertig && !P.an()) $('ansicht').click(); P.zurueck(); textName = ''; K.oeffne(r); vorbild = { name: r.name, bild, nochmal, fertig }; if (!P.an()) return; leerlauf = true; geh(1); };
const zuAllen = k => vorbild?.fertig && vorbild.name === Z().rez.name ? [el('button', { className: k, text: 'Fertig, zurück zu allen Apps', onclick: vorbild.fertig })] : [], beimVorbild = () => leerlauf && vorbild?.name === Z().rez.name ? vorbild : null, STIFTE = ['Motiv', 'Zweite Farbe', 'Dritte Farbe', 'Vierte Farbe', 'Fünfte Farbe', 'Sechste Farbe'];
function zeichnen(k) {   // leeres Blatt: Stift in zwei Farben, mehr braucht es nicht
  const v = beimVorbild(), fs = el('div', { className: 'stifte' }), male = () => fs.replaceChildren(...Object.entries(Z().rez.farben).slice(0, v ? 6 : 2).map(([z, f], i) => { const b = el('button', { 'aria-pressed': K.farbe() === z, onclick: () => { K.farb(z); male(); } }, el('i'), STIFTE[i]); b.firstChild.style.background = f; return b; })); male();
  if (v) k.append(el('div', { className: 'vorher' }, el('img', { src: v.bild, alt: 'Die Vorlage' }), el('p', { text: 'Das ist die Vorlage. Fehlt etwas Wichtiges, zeichnest du es einfach dazu.' })));
  k.append(el('div', { className: 'zettel' }, el('b', { text: `${maus ? 'Klick' : 'Tipp'} ${P.geometrie()?.breit ? 'links' : 'oben'} ins Feld.` }), el('p', { text: maus ? 'Jeder Klick setzt ein Kästchen. Noch ein Klick nimmt es wieder weg. Mit gedrückter Maustaste ziehst du eine ganze Linie.' : 'Jeder Tipp setzt ein Kästchen. Noch einmal tippen nimmt es wieder weg. Wischen zeichnet eine ganze Linie.' }), fs), ...zuAllen('breit stark'), ...(v ? [el('button', { className: 'breit', text: 'Anderen Entwurf nehmen', onclick: v.nochmal })] : []), el('button', { className: 'breit', text: 'Doch lieber ein fertiges Motiv', onclick: () => { leerlauf = false; zeige(); } }));
}

// ---------- 2 Farben ----------
function klang([, f, a, k]) {
  const { rez } = Z(), basis = rez, c = Object.keys(basis.farben), farben = { ...basis.farben }; c.forEach((z, i) => { if (i === 0) farben[z] = f; else if (i === 1) farben[z] = a; else if (Kern.kontrast(farben[z], k) < 1.7) farben[z] = a; });
  return { farben, kachel: { ...basis.kachel, farbe: k, ...(basis.kachel?.farbe2 ? { farbe2: Kern.hell(k, Kern.leucht(k) > .5 ? -.16 : .18) } : {}) }, ...(basis.extra?.some(e => e.t === 'apfel') ? { extra: basis.extra.map(e => e.t === 'apfel' ? { ...e, farbe: f } : e) } : {}) };
}
function farben(k) {
  const gleich = q => { const { rez } = Z(), c = Object.values(rez.farben); return c[0] === q[1] && rez.kachel?.farbe === q[3]; };
  k.append(el('div', { className: 'karten bunt' }, ...FARBKLANG.map(q => schweb(druck(el('button', { title: q[0], 'aria-label': q[0], onclick: () => P.nimm(klang(q)) }, bild(() => sicher({ ...Z().fertig, ...voll(klang(q)) }))), () => gleich(q)), () => klang(q)))));
  k.append(el('button', { className: 'breit', text: 'Überrasch mich', onclick: () => { P.zurueck(); const v = K.variante(); P.nimm({ farben: v.farben, extra: v.extra, kachel: { ...Z().rez.kachel, farbe: v.kachel.farbe } }); } }));
  k.append(el('h3', { text: 'Einzeln ändern' }), el('div', { id: 'teile', className: 'stifte' }), el('div', { id: 'toene' })); setTimeout(teile, 0); teile();
}
const voll = a => ({ ...a, kachel: { ...Z().fertig.kachel, ...a.kachel } });
function teile() {
  const w = $('teile') || tafel.querySelector('#teile'), t = $('toene') || tafel.querySelector('#toene'); if (!w) return; const { rez, fertig } = Z(), a = P.apfel(fertig), da = new Set(fertig.bild.join('')), l = [...Object.keys(rez.farben).map((z, i) => ['f:' + z, P.teile(i), rez.farben[z], da.has(z) || a && z === '#']).filter(q => q[3]), ...fertig.kachel.form === 'keine' ? [] : [['kachel', 'Hintergrund', fertig.kachel.farbe]]];
  if (!l.some(q => q[0] === teil)) teil = l[0]?.[0] || 'kachel'; w.replaceChildren(...l.map(([id, n, f]) => { const b = el('button', { 'aria-pressed': id === teil, onclick: () => waehleTeil(id) }, el('i'), n); b.firstChild.style.background = f; return b; }));
  const z = teil[2], apfel = a && z === '#' && teil !== 'kachel'; t.replaceChildren(...teil === 'kachel' ? P.palette(fertig.kachel.farbe, f => ({ kachel: { ...Z().rez.kachel, farbe: f } })) : P.palette(apfel ? a.farbe || rez.farben[z] : rez.farben[z], f => ({ farben: { ...Z().rez.farben, [z]: f }, ...(apfel ? { extra: Z().rez.extra.map(e => e.t === 'apfel' ? { ...e, farbe: f } : e) } : {}) })));
}
const waehleTeil = id => { P.zurueck(); teil = id; teile(); P.plane(); };
P.beiKnopf = id => { const n = P.nr(); if (n === 2 && (id.startsWith('f:') || id === 'kachel')) { waehleTeil(id); $('toene').scrollIntoView({ block: 'nearest', behavior: P.ruhigeAugen() ? 'auto' : 'smooth' }); return true; } if (n === 3 && id === 'kachel') { $('formen')?.scrollIntoView({ block: 'start', behavior: P.ruhigeAugen() ? 'auto' : 'smooth' }); return true; } return false; };

// ---------- 3 Material und Form ----------
function material(k) {
  const karten = (l, akt, a) => el('div', { className: 'karten' }, ...Object.entries(l).map(([id, n]) => schweb(druck(el('button', { onclick: () => P.nimm(a(id)) }, bild(() => sicher({ ...Z().fertig, ...voll(a(id)) })), n), () => akt() === id), () => a(id))));
  k.append(karten(Kern.MATERIALIEN, () => Z().fertig.material, m => Schliff.wechsel(P.basis(), m)), el('h3', { id: 'formen', text: 'Welche Form hat der Hintergrund?' }), karten(K.FORMNAMEN, () => Z().fertig.kachel.form, f => ({ kachel: { ...Z().rez.kachel, form: f } })), el('button', { className: 'breit', text: 'Zwölf Varianten würfeln', onclick: () => $('wuerfeln').click() }));
}

// ---------- 5 Fertig ----------
const RAT = {   // was Heidis Regeln in einfachen Worten sagen
  kontrast: 'Motiv und Hintergrund sind fast gleich hell. Im Dock geht dein Icon unter.', modul: 'Die Kästchen sind sehr klein. In kleinen Größen verschwimmt das Motiv.', masse: 'Das Motiv zerfällt in viele Teile. Aus einem Stück wirkt es kräftiger.', gerade: 'Eine lange gerade Kante wirkt starr. Eine kleine Kerbe macht sie lebendig.',
  schief: 'Links und rechts sind genau gleich. Ein Kästchen Unterschied wirkt lebendiger.', farbe: 'Das sind viele Farben für ein kleines Icon.' };
let ratWeg = '';
function rat() {
  const { rez, fertig } = Z(), p = Kern.pruefen(fertig), g = p.find(q => q.id === 'gewicht'), z = g && parseFloat(g.wert.replace(/\D+/, '')); const s = ['kontrast', 'gewicht', 'modul', 'masse', 'gerade', 'schief', ...(rez.fuer ? [] : ['farbe'])].map(id => p.find(q => q.id === id)).find(q => q && q.stufe === 0 && ratWeg !== rez.name + q.id); if (!p.length) return [];
  const c0 = Object.keys(rez.farben)[0]; if (fertig.material === 'neon' && Kern.leucht(rez.farben[c0]) < .22 && !P.apfel(fertig)) return [el('p', { text: 'Neon leuchtet nur in hellen Farben. Dein Motiv ist dafür zu dunkel.' }), el('div', { className: 'zweier' }, el('button', { text: 'Für mich richten', onclick: () => { const { rez } = Z(), k = rez.kachel?.farbe; K.setze(k && Kern.leucht(k) > .3 ? { farben: { ...rez.farben, [c0]: k }, kachel: { ...rez.kachel, farbe: rez.farben[c0] } } : { farben: { ...rez.farben, [c0]: '#f4bd45' } }); } }))];
  if (!s) return [el('p', { className: 'gut', text: 'Kontrast und Größe passen. Dein Icon ist auch klein gut zu erkennen.' })];
  const t = s.id === 'gewicht' ? z < 26 ? 'Das Motiv ist recht klein. Neben anderen Icons wirkt es verloren.' : 'Das Motiv ist sehr groß. Es braucht etwas Luft zum Rand.' : RAT[s.id], f = K.gezeichnet() ? Kern.beheben(rez, s.id) : rez;
  return [el('p', { text: t }), el('div', { className: 'zweier' }, ...JSON.stringify(f) !== JSON.stringify(rez) ? [el('button', { text: 'Für mich richten', onclick: () => K.setze(Kern.beheben(Z().rez, s.id)) })] : [], el('button', { className: 'still', text: 'So lassen', onclick: () => { ratWeg = rez.name + s.id; frisch(true); } }))];
}
function fertig(k) {
  const name = el('input', { type: 'text', id: 'iname', maxLength: 40, value: Z().rez.titel, spellcheck: false, 'aria-label': 'Name des Icons' }); name.addEventListener('input', () => { $('titel').value = name.value; K.zug({ titel: name.value }); });
  const nachbar = ['finder', 'mail', 'musik', 'papierkorb'].map(n => BIBLIOTHEK.find(r => r.name === n)).filter(Boolean), dock = art => el('div', { className: 'dock ' + art, role: 'img', 'aria-label': `Dein Icon im ${art === 'hell' ? 'hellen' : 'dunklen'} Dock` }, ...[nachbar[0], nachbar[1], null, nachbar[2], nachbar[3]].map(r => r ? el('img', { alt: '', src: Z().fertig.material === 'einlage' ? sicher({ ...r, ...Schliff.wechsel(r, 'einlage') }) : r._b ||= K.bildchen(r) }) : bild(() => sicher(Z().fertig))));
  k.append(dock('hell'), dock('dunkel'), ...zuAllen('breit blau'), ...(window.Heimat && Z().rez.fuer && !zuAllen('').length ? [el('button', { className: 'breit blau', id: 'gleich', text: `Für ${Z().rez.fuer.name} benutzen`, onclick: () => K.auswahl(Z().rez.fuer) })] : []), el('div', { id: 'rat' }, ...rat()), el('label', { className: 'letter lang', htmlFor: 'iname' }, el('span', {}, el('b', { text: 'Name' })), name),
    ...(window.Heimat ? [el('button', { className: 'breit' + (Z().rez.fuer ? '' : ' blau'), id: 'benutzen', text: Z().rez.fuer ? 'Für etwas anderes benutzen' : 'Im System benutzen', title: 'Für ein Programm, einen Ordner oder den Papierkorb', onclick: () => K.auswahl() })] : []),
    el('button', { className: 'breit', text: 'Als Datei mitnehmen', title: 'Alle Größen für Mac, Windows und Linux', onclick: e => K.mitnehmen(e.currentTarget) }),
    el('button', { className: 'breit', text: 'Alle boskoop-Icons in diesem Stil', onclick: () => $('satz').click() }), el('button', { className: 'breit', text: 'Noch ein Icon machen', onclick: () => geh(1) }));
}

const sichern = () => { const b = el('button', { className: 'weiter', id: 'isichern', text: 'Icon sichern', onclick: () => { K.sichern(); b.textContent = 'Gesichert ✓'; b.parentNode.querySelector('.gut') || b.parentNode.prepend(el('p', { className: 'gut', role: 'status', text: 'Du findest es ab jetzt bei „Motiv“ unter „Deine Icons“.' })); setTimeout(() => b.textContent = 'Icon sichern', 2600); } }); return b; };

// ---------- Tafel und Wechsel ----------
const FRAGE = { 1: [() => beimVorbild() ? 'Willst du noch etwas nachbessern?' : 'Was soll es werden?', () => 'Alles lässt sich später noch ändern.', motiv], 2: ['Welche Farben?', () => maus ? 'Fahr mit der Maus darüber, dann probiert dein Icon sie an.' : 'Tipp auf einen Farbklang.', farben], 3: ['Woraus ist es gemacht?', () => P.geometrie()?.breit ? 'Links ziehst du Licht, Tiefe und Rundung.' : 'Tipp auf ein Material.', material], 5: ['Dein Icon ist fertig', () => 'So sieht es im Dock aus.', fertig] };
function zeige() {
  const n = P.nr(), F = FRAGE[n]; bilder = []; druecker = []; [...nav.children].forEach((b, i) => { b.classList.toggle('war', i + 1 < n); i + 1 === n ? b.setAttribute('aria-current', 'step') : b.removeAttribute('aria-current'); }); tafel.hidden = !F; if (!F) return tafel.replaceChildren();
  const k = el('div', { className: 'inhalt' }), alt = tafel.querySelector('.inhalt')?.scrollTop || 0, gleich = tafel.dataset.n === String(n); tafel.dataset.n = n; k.append(el('h2', { text: typeof F[0] === 'function' ? F[0]() : F[0], tabIndex: -1 }), el('p', { className: 'lead', text: F[1]() })); F[2](k);
  tafel.replaceChildren(k, el('div', { className: 'fuss' }, ...n > 1 ? [el('button', { className: 'still', text: 'Zurück', onclick: () => geh(n - 1) })] : [], n < 5 ? el('button', { className: 'weiter', text: 'Weiter: ' + NAMEN[n], onclick: () => geh(n + 1) }) : sichern())); if (gleich) k.scrollTop = alt; schluessel = kennung(); entwickle();
}
const kennung = () => { const { rez, fertig: R } = Z(), n = P.nr(); return JSON.stringify([n, rez.name, n === 1 ? [K.stil(), R?.kachel.form, rez.kachel?.radius, K.eigene().length] : n === 2 ? [R?.bild, rez.farben, rez.kachel, R?.material, R?.modul, R?.tiefe, R?.licht] : [rez, 0]]); };
let uhr = 0; function frisch(zwang) { const s = kennung(); if (s === schluessel && !zwang) return; schluessel = s; const n = P.nr(); if (n === 5) { $('rat')?.replaceChildren(...rat()); const i = $('iname'); if (i && document.activeElement !== i) i.value = Z().rez.titel; } if (n === 2) teile(); for (const [b, f] of druecker) b.setAttribute('aria-pressed', !!f()); entwickle(); }
let lauf = 0; function entwickle() { const n = ++lauf, l = bilder; let i = 0; (function weiter() { if (n !== lauf) return; const t = performance.now(); while (i < l.length && performance.now() - t < 8) { const [b, f] = l[i++], u = f(); if (b.src !== u) b.src = u; } if (i < l.length) requestAnimationFrame(weiter); })(); }   // Bilder nach und nach, damit nichts stockt
let zuletzt = ''; P.beiMale = rez => { if (P.nr() === 4 || P.schwebt?.()) return; if (rez.name !== zuletzt) { zuletzt = rez.name; if (P.nr() !== 1) { zeige(); return; } } clearTimeout(uhr); uhr = setTimeout(frisch, 130); };
function geh(n, sofort) {
  n = Math.max(1, Math.min(5, n)); P.zu(); K.ruhe(); K.werk('stift'); const f = $('feld'), vor = f.getBoundingClientRect(), von = P.nr(); P.nr(n); merk('knopfpresse-schritt', n); if (n !== 1) leerlauf = false; B.scrollTop = 0; P.male(); zeige(); K.neu(); P.ruhig();
  if (!sofort && von !== n) (tafel.hidden ? nav.children[n - 1] : tafel.querySelector('h2')).focus({ preventScroll: true });   // Vorleser und Tabulator gehen im neuen Schritt weiter
  if (sofort || P.ruhigeAugen() || von === n) return; const nach = f.getBoundingClientRect(); if (nach.width && vor.width) f.animate([{ transformOrigin: '0 0', transform: `translate(${vor.left - nach.left}px,${vor.top - nach.top}px) scale(${vor.width / nach.width})` }, { transformOrigin: '0 0', transform: 'none' }], { duration: 340, easing: 'cubic-bezier(.2,.8,.3,1)' });
  for (const q of [$('plan'), $('lupe')]) q.animate([{ opacity: 0 }, { opacity: 0, offset: .45 }, { opacity: 1 }], { duration: 460 }); if (!tafel.hidden) tafel.firstChild.animate([{ opacity: 0, transform: `translateX(${n > von ? 22 : -22}px)` }, { opacity: 1, transform: 'none' }], { duration: 260, easing: 'ease-out' });
}
P.geh = geh; P.zeige = zeige; K.geh = geh; $('marke').addEventListener('click', e => { if (P.an()) { e.stopImmediatePropagation(); geh(1); } }, true);
let von = +lies('knopfpresse-schritt') || 1; const los = () => { geh(von, true); document.body.classList.remove('laedt'); if (P.an() && !P.ruhigeAugen()) $('plan').animate([{ clipPath: 'circle(12% at 40% 45%)', opacity: .2 }, { clipPath: 'circle(120% at 40% 45%)', opacity: 1 }], { duration: 800, easing: 'ease-out' }); };
(function wart() { Z().fertig ? los() : setTimeout(wart, 40); })();
window.claude?.use?.('sample').then(s => s && setTimeout(() => P.nr() === 1 && zeige(), 60)).catch(() => {});
}
