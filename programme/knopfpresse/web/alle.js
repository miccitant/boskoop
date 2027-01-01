// Alle Apps umwandeln: jede App mit Original und Entwurf nebeneinander. Haken weg heisst weglassen, ein Klick aufs Icon
// zeigt andere Entwuerfe, der Knopf unten setzt alles auf einmal ein. Gerechnet wird nebenher in einem eigenen Arbeiter,
// damit das Fenster auch auf einem alten Mac nie stockt. Nur im boskoop-Programm.
if (window.Heimat) {
const K = window.Knopfpresse, H = window.Heimat, { el, fenster, sag, tue, uri } = K, $ = id => document.getElementById(id);
const ist = r => JSON.stringify([r.bild, r.farben, r.kachel, r.material, r.modul, r.gelegt]), STILE = { hand: 'Mit Heidis Hand', fein: 'Im Feinschliff' }, stilVon = r => r.material === 'einlage' ? 'fein' : 'hand', kurz = r => JSON.stringify(K.pruefRezept(r)), GENAU = .27;
let A = null, stil = '', geht = '', rechnet = false, dran = null;   // A: die Apps, geht: Text auf dem Knopf, solange eingesetzt wird, dran: wessen Entwurf gerade entsteht
const merk = (() => { try { return JSON.parse(localStorage.getItem('knopfpresse-alleapps')) || {}; } catch { return {}; } })(); merk.ohne ||= []; merk.wahl ||= {};   // was jemand weggelassen oder selbst ausgesucht hat
const merke = () => localStorage.setItem('knopfpresse-alleapps', JSON.stringify(merk));

// ---------- der Arbeiter ----------
let arbeiter = null, nr = 0, feilt = false; const offen = new Map();
const quelle = () => `"use strict";const Kern=(${KernBau})(),Einlage=(${EinlageBau})(),Feinsatz=(${FeinsatzBau})(),BIBLIOTHEK=${JSON.stringify(BIBLIOTHEK.map(({ _b, ...r }) => r))},Schliff=(${SchliffBau})(),Vorlage=(${VorlageBau})();
onmessage=e=>{const{nr,d,n,stil,name,kennung,rezept}=e.data;try{let r=rezept,f=0;if(d){const Z=Vorlage.zerlegen(d,n),a=(stil==='fein'?Vorlage.FEIN:Vorlage.ARTEN)[0];r=Z&&(a.zeichne||Vorlage.entwurf)(Z,name,a);if(r){r.name=kennung;if(!a.zeichne)f=Vorlage.fehler()}}postMessage({nr,ok:r?{r,f,svg:Kern.svg(r)}:null})}catch(x){postMessage({nr,fehler:String(x&&x.message||x)})}}`;
const ende = () => { if (offen.size || feilt) return; arbeiter?.terminate(); arbeiter = null; };
function frag(auftrag, mit = []) {
  if (!arbeiter) {
    arbeiter = new Worker(URL.createObjectURL(new Blob([quelle()], { type: 'text/javascript' })));
    arbeiter.onmessage = e => { const [ok, no] = offen.get(e.data.nr); offen.delete(e.data.nr); e.data.fehler ? no(Error(e.data.fehler)) : ok(e.data.ok); };
    arbeiter.onerror = e => { e.preventDefault(); for (const [, no] of offen.values()) no(Error(e.message)); offen.clear(); ende(); };
  }
  return new Promise((ok, no) => { offen.set(++nr, [ok, no]); arbeiter.postMessage({ nr, ...auftrag }, mit); });
}

// ---------- eilige Bilder nachfeilen ----------
// Nebenher, eines nach dem anderen, zuerst was man sieht. So stockt das Fenster auch auf einem alten Mac nicht
K.feile = async () => {
  if (feilt) return; feilt = true;
  for (;;) {
    await new Promise(r => setTimeout(r, 120)); if (rechnet || geht) { await new Promise(r => setTimeout(r, 400)); continue; }
    const l = [...document.images].filter(i => K.grob.has(i.getAttribute('src'))), i = l.find(i => i.getClientRects().length) || l[0]; if (!i) break;
    const u = i.getAttribute('src'), [r, q] = K.grob.get(u); K.grob.delete(u);
    try { const { _b, ...z } = r, n = uri((await frag({ rezept: z })).svg), b = new Image(); b.src = n; await b.decode(); if (q._b === u) q._b = n; for (const j of document.images) if (j.getAttribute('src') === u) j.src = n; } catch { /* dann bleibt das eilige Bild */ }
  }
  feilt = false; if (!geht && !rechnet && !$('fenster').open) ende();
};

// Fertige Bildpunkte statt SVG: sonst malt das Fenster beim Rollen jedes Mal alle Icons neu, das ueberfordert alte Macs.
// Genau so gross wie auf der Karte (.neu in stil.css), verkleinert waeren die schmalen Fugen verwaschen
const punktbild = async svg => 'data:image/png;base64,' + H.b64(await Ausgabe.png(svg, Math.round(80 * (window.devicePixelRatio || 1))));

// ---------- was zu welcher App gehoert ----------
const satzVon = e => K.bekannt([...e.namen, ...e.auch || []], e.id);
// Entwuerfe aus einer frueheren Fassung der Knopfpresse werden neu gemacht, ausser jemand hat im Bauplan daran gearbeitet
const veraltet = r => r && stilVon(r) === 'fein' && !r.gelegt && r.fassung !== Vorlage.FASSUNG && /^(vorlage$|a-)/.test(r.name || '');
const art = e => e.fest ? 'fest' : e.stand && !e.stand.apps && !e.stand.satz ? 'eigen' : !e.stand && e.von === stil ? 'passt' : 'los';   // eigen: einzeln ausgesucht, das bleibt. passt: boskoop zeichnet es schon in diesem Stil
const dabei = () => A.filter(e => art(e) === 'los' || art(e) === 'eigen' && e.doch), an = e => e.r[stil] !== null && !merk.ohne.includes(e.id);
const neu = e => an(e) && (!e.drin || !e.r[stil] || e.drin !== kurz(e.r[stil])), weg = e => !an(e) && !!e.stand?.apps;
async function entwurf(e) {
  const s = stil, { satz, fein, nur } = satzVon(e), fertig = s !== 'fein' ? satz : nur ? { ...fein, titel: e.name.slice(0, 40) } : fein; let gewaehlt = merk.wahl[s + ':' + e.id], q = null; if (veraltet(gewaehlt)) gewaehlt = null;
  let r = gewaehlt || fertig || e.stand?.apps && e.stand.rezept && stilVon(e.stand.rezept) === s && !veraltet(e.stand.rezept) && e.stand.rezept; try { r = r && K.pruefRezept(r); } catch { r = null; }
  try { if (r) q = await frag({ rezept: r }); else { const { bild } = await H.ruf('vorbild', { programm: e.id }), d = await K.punkte(bild); q = await frag({ d, n: K.GROSS, stil: s, name: e.name.slice(0, 40), kennung: 'a-' + e.id.replace(/\.desktop$/, '').replace(/[^\w-]/g, '-').slice(-36) }, [d.buffer]); } if (q) q.u = await punktbild(q.svg); } catch { q = null; }
  e.r[s] = q?.r || null; e.u[s] = q?.u || ''; e.s[s] = q?.svg || ''; e.genau[s] = !gewaehlt && !fertig && q?.f > GENAU;   // viele kleine Einzelheiten: da lohnt ein zweiter Blick
}
async function entwickle() {   // ein Entwurf nach dem anderen, solange das Fenster offen ist
  if (rechnet) return; rechnet = true;
  try { let e; while (($('fenster').open || geht) && (e = dabei().find(e => e.r[stil] === undefined))) { dran = e; male(e); await entwurf(e); dran = null; male(e); unten(); } } finally { rechnet = false; dran = null; if (!geht) ende(); }
}

// ---------- Uebersicht ----------
const karten = new Map();
function karte(e) {
  const vor = el('img', { src: e.bild, alt: '' }), nach = el('span', { className: 'neu' }), text = el('small'), b = el('button', { className: 'paar', onclick: () => genauer(e).catch(x => sag(x?.message || 'Das hat nicht geklappt')) }, vor, nach, el('b', { text: e.name }), text), haken = el('button', { className: 'haken', role: 'checkbox', onclick: () => { schalte(e, !an(e)); male(e); unten(); } });
  const k = el('div', { className: 'app' }, b, haken); karten.set(e.id, { k, nach, text, b, haken }); male(e); return k;
}
function male(e) {
  const t = karten.get(e.id); if (!t) return; const ja = an(e), u = e.u[stil], fertig = e.r[stil] !== undefined; t.k.className = 'app' + (ja ? '' : ' ohne') + (fertig ? '' : ' wartet') + (dran === e ? ' dran' : ''); t.haken.setAttribute('aria-checked', ja); t.haken.setAttribute('aria-label', `${e.name} umwandeln`); t.haken.disabled = !!geht || fertig && !e.r[stil]; t.b.disabled = !!geht || !e.r[stil];
  if (u && t.nach.firstChild?.src !== u) t.nach.replaceChildren(el('img', { src: u, alt: '' })); if (!u) t.nach.replaceChildren(); t.b.title = [e.name, ...e.mit].join(', ');
  t.text.textContent = e.fehler ? 'Hat nicht geklappt' : !fertig ? 'Entwurf kommt …' : !e.r[stil] ? 'Kein Entwurf möglich' : !ja ? e.stand?.apps ? 'Bekommt das Original zurück' : 'Bleibt, wie es ist' : !neu(e) ? 'Umgewandelt' : e.genau[stil] ? 'Genauer ansehen' : ''; t.text.className = e.fehler ? 'fehler' : e.genau[stil] && ja && neu(e) ? 'rat' : '';
}
function schalte(l, ja) { l = [l].flat().map(e => e.id); merk.ohne = merk.ohne.filter(i => !l.includes(i)); if (!ja) merk.ohne.push(...l); merke(); }
function unten() {
  const z = $('alleunten'); if (!z) return; const l = dabei(), n = l.filter(neu), w = l.filter(weg), offene = n.filter(e => !e.r[stil]).length, mit = l.some(e => e.stand?.apps), k = $('allelos'), warten = !geht && offene > 0;
  $('allezahl').textContent = `${l.filter(an).length} von ${l.length} Apps ausgewählt`; $('alleja').disabled = !!geht || !l.some(e => !an(e) && e.r[stil] !== null); $('allenein').disabled = !!geht || !l.some(an); $('allezurueck').hidden = !mit; $('allezurueck').disabled = !!geht; for (const b of $('allestil').children) b.disabled = !!geht;
  k.disabled = !!geht || warten || !n.length && !w.length;
  k.textContent = geht || (warten ? offene === 1 ? 'Noch 1 Entwurf …' : `Noch ${offene} Entwürfe …` : n.length && w.length ? `${n.length} umwandeln, ${w.length} zurück` : n.length === 1 ? '1 App umwandeln' : n.length ? `${n.length} Apps umwandeln` : w.length ? `${w.length} zurück zum Original` : mit ? 'Alles umgewandelt' : 'Nichts ausgewählt');
}
const reihe = l => el('div', { className: 'kleine' }, ...l.map(e => el('img', { src: e.jetzt || e.bild, alt: e.name, title: e.name })));
function zeige(oben) {
  const l = dabei(), g = a => A.filter(e => art(e) === a && !e.doch), passt = g('passt'), eigen = g('eigen'), fest = g('fest'); karten.clear();
  fenster('Alle Apps umwandeln', el('div', { id: 'alleapp' }, el('p', { text: 'Links steht das Original, rechts der Entwurf. Klick auf ein Icon, um einen anderen Entwurf zu nehmen oder nachzubessern. Nimm den Haken weg, wenn eine App bleiben soll, wie sie ist.' }),
    el('div', { className: 'chips', id: 'allestil', role: 'group', 'aria-label': 'Stil' }, ...Object.entries(STILE).map(([s, n]) => el('button', { text: n, 'aria-pressed': s === stil, onclick: () => { stil = s; merk.stil = s; merke(); zeige(); } }))),
    l.length ? el('div', { className: 'apps' }, ...l.map(karte)) : el('p', { text: 'Hier gibt es nichts umzuwandeln.' }),
    ...(eigen.length ? [el('h3', { text: 'Bleiben, weil du ihr Icon selbst ausgesucht hast' }), el('div', { className: 'kleine' }, ...eigen.map(e => el('button', { title: `${e.name} doch umwandeln`, 'aria-label': `${e.name} doch umwandeln`, disabled: !!geht, onclick: () => { e.doch = 1; schalte(e, true); zeige(true); } }, el('img', { src: e.jetzt || e.bild, alt: '' }))))] : []),
    ...(passt.length ? [el('h3', { text: 'Passen schon, die zeichnet boskoop selbst' }), reihe(passt)] : []),
    ...(fest.length ? [el('h3', { text: 'Gehen nicht, ihr Icon ist eine feste Datei' }), reihe(fest)] : []),
    el('div', { id: 'alleunten' }, el('span', { id: 'allezahl', role: 'status' }), el('button', { id: 'alleja', className: 'still', text: 'Alle', 'aria-label': 'Alle auswählen', onclick: () => alle(true) }), el('button', { id: 'allenein', className: 'still', text: 'Keine', 'aria-label': 'Keine auswählen', onclick: () => alle(false) }), el('i'), el('button', { id: 'allezurueck', text: 'Alle wieder zurück', title: 'Gibt allen umgewandelten Apps ihr Original-Icon wieder', onclick: e => tue(e.currentTarget, zurueck) }), el('button', { id: 'allelos', className: 'blau', onclick: los }))));
  if (oben !== true) $('fenster').scrollTop = 0; unten(); entwickle();
}
const alle = ja => { schalte(dabei().filter(e => e.r[stil] !== null), ja); for (const e of dabei()) male(e); unten(); };

// ---------- eine App genauer: anderer Entwurf, nachbessern, weglassen ----------
async function genauer(e) {
  const pos = $('fenster').scrollTop, { bild: gross } = await H.ruf('vorbild', { programm: e.id }), heim = () => { zeige(true); $('fenster').scrollTop = pos; }, bild = el('img', { src: e.s[stil] ? uri(e.s[stil]) : e.u[stil], alt: '' });
  const nimm = (r, u) => { const s = stil; e.r[s] = r; e.u[s] = u; e.s[s] = ''; bild.src = u; frag({ rezept: r }).then(async q => { const p = await punktbild(q.svg); if (e.r[s] !== r) return; e.s[s] = q.svg; e.u[s] = p; bild.src = uri(q.svg); if (s === stil) male(e); }).catch(() => {}).finally(() => { if (!geht && !rechnet) ende(); }); e.genau[stil] = false; e.fehler = 0; merk.wahl[stil + ':' + e.id] = e.r[stil]; schalte(e, true); };
  const bessern = () => { const r = e.r[stil], m = Schliff.motiv(Kern.voll(r)); $('fenster').close(); K.P.nachbessern({ ...r, name: 'e' + Date.now().toString(36), saat: r.saat ?? r.name, titel: e.name.slice(0, 40), symbole: undefined, ...(m ? { gelegt: m } : {}), fuer: { id: e.id, name: e.name } }, gross, () => genauer(e), () => {
    const { rez, fertig } = K.stand(), { fuer, _b, ...q } = rez.code?.trim() && fertig ? { ...fertig, titel: rez.titel, code: '', regler: {} } : rez; nimm(q, uri(Kern.svg(q, true))); heim(); }); };
  K.entwerfen({ bild: gross, name: e.name, namen: [...e.namen, ...e.auch || []], id: e.id, zurueck: heim, anders: 'Zurück zu allen Apps', waehl: nimm, ist: r => { const a = e.r[stil]; return ist(K.pruefRezept(r)) === ist(K.pruefRezept(a)); },
    seite: el('figure', { className: 'vornach' }, el('div', {}, el('img', { src: gross, alt: 'Original' }), bild), el('figcaption', { text: e.name }), el('button', { text: 'Im Bauplan nachbessern', onclick: bessern }), el('button', { text: 'Diese App weglassen', onclick: () => { schalte(e, false); heim(); } })) });
}

// ---------- einsetzen und zurueck ----------
async function los() {
  const l = dabei(), n = l.filter(neu), w = l.filter(weg); let fertig = 0, ging = true; const schief = [], schritt = () => { geht = `${fertig} von ${n.length} …`; unten(); };
  schritt(); for (const e of l) male(e);
  try {
    if (w.length) { await H.ruf('zurueck', { namen: w.flatMap(e => e.namen) }); for (const e of w) { e.stand = null; e.drin = ''; } }
    for (const e of n) {
      const r = e.r[stil], titel = e.name, { satz } = satzVon(e); e.fehler = 0;
      try {
        if (satz?.name === 'kalender16' && r.bild.join() === satz.bild.join()) await K.kalender({ ...r, gelegt: undefined }, { namen: e.namen, titel, gruppe: 'apps', rezept: r });
        else { const svg = e.s[stil] || (await frag({ rezept: r })).svg; await H.ruf('einsetzen', { namen: e.namen, bilder: await K.bildsatz(svg), titel, ziel: titel, rezept: r, eintrag: e.eintrag || null, gruppe: 'apps', frisch: false }); }
        e.stand = { apps: 1, rezept: r }; e.drin = kurz(r); e.jetzt = e.u[stil];
      } catch { e.fehler = 1; schief.push(titel); }
      fertig++; schritt(); male(e);
    }
    await H.ruf('auffrischen');
  } catch (x) { sag(x?.message || 'Das hat nicht geklappt'); ging = false; }
  geht = ''; ende(); for (const e of l) male(e); unten(); if (ging) sag(schief.length ? `Nicht geklappt hat es bei: ${schief.join(', ')}` : n.length ? 'Deine Apps tragen jetzt ihre neuen Icons' : 'Die Originale sind wieder da');
}
async function zurueck() { await H.ruf('zurueck', { namen: 'apps' }); for (const e of A) if (e.stand?.apps) { e.stand = null; e.drin = ''; } await lade(); zeige(true); sag('Alle umgewandelten Apps haben wieder ihr Original-Icon'); }

async function lade() {
  const { apps, bereit, thema } = await H.ruf('sammlung'), alt = new Map((A || []).map(e => [e.id + e.bild, e])); if (!bereit) return false;
  A = apps.map(q => { const e = alt.get(q.id + q.bild), { r = {}, u = {}, s = {}, genau = {}, doch } = e || {}, n = { ...q, r, u, s, genau, doch, drin: '' }; if (q.stand?.apps && q.stand.rezept) try { n.drin = kurz(q.stand.rezept); } catch { /* dann gilt es als neu */ } return n; });
  const da = A.find(e => e.stand?.apps && e.stand.rezept); stil ||= da ? stilVon(da.stand.rezept) : merk.stil || (/feinschliff/i.test(thema) ? 'fein' : 'hand'); return true;
}
async function alleApps() {
  if (!A) fenster('Alle Apps umwandeln', el('p', { className: 'klein', text: 'Moment, ich hole die Icons deiner Programme …' })); if (!geht && !await lade()) return fenster('Alle Apps umwandeln', el('p', { className: 'fehler', text: K.KEINTHEMA })); zeige();
}
$('fenster').addEventListener('close', () => { if (!geht && !rechnet) ende(); });
K.alleApps = () => alleApps().catch(x => sag(x?.message || 'Das hat nicht geklappt'));
}
