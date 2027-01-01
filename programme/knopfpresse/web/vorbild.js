// Ein fertiges Icon als Vorlage: App oder Bilddatei waehlen, einen Entwurf aussuchen, dann im Bauplan nachbessern.
// Die Entwuerfe rechnet vorlage.js, einer nach dem anderen, damit das Fenster nie stockt.
{
const K = window.Knopfpresse, { el, fenster, sag } = K, GROSS = 192, pause = () => new Promise(r => setTimeout(r, 20)), zu = () => document.getElementById('fenster').close();
let lauf = 0;
async function punkte(url) {
  const i = new Image(); i.src = url; await i.decode(); const b = i.naturalWidth || GROSS, h = i.naturalHeight || GROSS, v = Math.min(GROSS / b, GROSS / h), c = el('canvas', { width: GROSS, height: GROSS }), g = c.getContext('2d', { willReadFrequently: true });
  g.imageSmoothingQuality = 'high'; g.drawImage(i, (GROSS - b * v) / 2, (GROSS - h * v) / 2, b * v, h * v); return g.getImageData(0, 0, GROSS, GROSS).data;
}
// Gibt es im Satz schon ein Motiv fuer dieses Programm? Erkannt wird es am Symbolnamen, an der Bilddatei oder am Eintrag im Menue.
// satz: eins der Pixel-Icons, fein: dazu das von Hand gelegte Motiv
const kern = n => String(n || '').split('/').pop().replace(/\.(desktop|svg|png|xpm)$/i, '').toLowerCase(), SATZ = new Map(), NUR = new Map(); for (const r of BIBLIOTHEK) for (const n of r.symbole || []) SATZ.set(kern(n), r); for (const [m, l] of Object.entries(NURFEIN)) for (const n of l) NUR.set(kern(n), m);
function bekannt(namen, id = '') {
  const i = kern(id), l = [i, ...namen.map(kern), i.split('.').pop(), i.replace(/-(gtk|gui|qt)$/, '')].filter(n => n.length > 2); let satz = null, nur = null; for (const n of l) { if (SATZ.has(n)) { satz = SATZ.get(n); break; } if (NUR.has(n)) { nur = NUR.get(n); break; } }
  if (!satz && !nur) return {}; const { _b, ...z } = satz || {}; return { satz, fein: satz ? { ...z, ...Schliff.wechsel(z, 'einlage'), gelegt: satz.name } : Schliff.rezept(nur), nur };
}
// waehl, ist, seite: aus „Alle Apps umwandeln“ (alle.js). Dort bleibt das Fenster offen, der Klick waehlt nur aus.
async function entwerfen({ bild, name, fuer, namen = [], id = fuer?.id, zurueck, anders, waehl, ist = () => false, seite }) {
  const ich = ++lauf, wahl = el('div', { className: 'stile' }), nochmal = () => entwerfen({ bild, name, fuer, namen, zurueck, anders });
  const stile = [['Mit Heidis Hand', Vorlage.ARTEN], ['Im Feinschliff', Vorlage.FEIN]].map(([text, arten]) => ({ text, arten, felder: arten.map(() => el('div', { className: 'entwurf leer' })) })); if (K.stil().material === 'einlage') stile.reverse();   // zuerst der Stil, der gerade offen ist
  for (const s of stile) { s.reihe = el('div', { className: 'wahl' }, ...s.felder); wahl.append(el('h3', { text: s.text }), s.reihe); }
  fenster('Welcher Entwurf gefällt dir?', el('div', { className: 'entwuerfe' }, seite || el('figure', {}, el('img', { src: bild, alt: '' }), el('figcaption', { text: name })), wahl), el('p', { className: 'klein', text: 'Nachbessern kannst du danach jedes Kästchen. Icons mit vielen kleinen Einzelheiten brauchen meistens etwas Hilfe.' }), el('button', { className: waehl ? 'blau' : '', text: anders, onclick: zurueck }));
  const nimm = r => { zu(); K.P.nachbessern({ ...r, name: 'e' + Date.now().toString(36), titel: name.slice(0, 40), symbole: undefined, ...(fuer ? { fuer } : {}) }, bild, nochmal); };
  const karte = (r, text) => { const u = K.eilig(r), b = el('button', { className: 'entwurf', onclick: () => { if (!waehl) return nimm(r); for (const x of wahl.querySelectorAll('.entwurf')) x.setAttribute('aria-pressed', x === b); waehl(r, u); } }, el('img', { src: u, alt: '' }), text); if (waehl) b.setAttribute('aria-pressed', ist(r)); return b; };
  let Z = null; try { const d = await punkte(bild); await pause(); Z = Vorlage.zerlegen(d, GROSS); } catch { /* unten */ }
  const gesehen = new Set(); let n = 0;
  for (const s of stile) for (const [i, art] of s.arten.entries()) {
    await pause(); if (ich !== lauf) return; let r = null; if (Z) try { r = (art.zeichne || Vorlage.entwurf)(Z, name, art); } catch { r = null; }
    const t = r && JSON.stringify([r.bild, r.farben, r.kachel, r.material, r.material && r.modul]); if (!r || gesehen.has(t)) { s.felder[i].remove(); continue; } gesehen.add(t); n++; s.felder[i].replaceWith(karte(r, art.text));
  }
  const { satz, fein } = bekannt(namen, id); for (const s of stile) { const r = s.arten === Vorlage.FEIN ? fein : satz; if (r) s.reihe.prepend(karte(r, s.arten === Vorlage.FEIN ? 'Von Hand gelegt' : 'Aus dem boskoop-Satz')); } for (const s of stile) if (!s.reihe.children.length) { s.reihe.previousSibling.remove(); s.reihe.remove(); }
  if (!n && !fein) wahl.append(el('p', { text: 'In diesem Bild erkenne ich keine Figur. Nimm eines mit einem klaren Umriss.' }));
}

async function vonApp() {
  const H = window.Heimat; if (!H) return ausBild(); const ich = ++lauf, liste = el('div', { className: 'ziele' }, el('p', { className: 'klein', text: 'Moment, ich hole die Icons deiner Programme …' })), suche = el('input', { type: 'search', placeholder: 'Programm suchen', 'aria-label': 'Programm suchen' });
  fenster('Welche App ist die Vorlage?', el('p', { text: 'Klick eine App an. Die Knopfpresse zeichnet ihr Icon nach, mit Heidis Hand und im Feinschliff.' }), suche, liste); if (matchMedia('(hover:hover)').matches) suche.focus();
  const { programme } = await H.ruf('vorbilder'); if (ich !== lauf) return;
  const nimm = async q => { const { bild, namen } = await H.ruf('vorbild', { programm: q.id }); if (ich === lauf) entwerfen({ bild, namen, name: q.name, fuer: { id: q.id, name: q.name }, zurueck: () => K.vonApp(), anders: 'Andere App nehmen' }); };
  const zeige = () => { const s = suche.value.trim().toLowerCase(), l = programme.filter(q => !s || q.name.toLowerCase().includes(s) || q.namen.some(n => n.toLowerCase().includes(s))); liste.replaceChildren(l.length ? el('div', { className: 'zielwand' }, ...l.map(q => el('button', { className: 'ziel', title: q.name, onclick: () => nimm(q).catch(x => sag(x?.message || 'Das hat nicht geklappt')) }, el('img', { src: q.bild, alt: '', loading: 'lazy' }), el('span', { text: q.name })))) : el('p', { className: 'klein', text: 'Nichts gefunden.' })); };
  suche.addEventListener('input', zeige); suche.addEventListener('keydown', e => { if (e.key === 'Enter' && suche.value.trim()) { e.preventDefault(); liste.querySelector('button.ziel')?.click(); } }); zeige();
}
const ausBild = () => waehle('image/*', f => { const l = new FileReader(); l.onload = () => entwerfen({ bild: l.result, name: f.name.replace(/\.[^.]*$/, '') || 'Aus einem Bild', zurueck: ausBild, anders: 'Anderes Bild nehmen' }); l.readAsDataURL(f); });
Object.assign(K, { bekannt, punkte, GROSS, vonApp: () => vonApp().catch(x => sag(x?.message || 'Das hat nicht geklappt')), ausBild, entwerfen });
}
