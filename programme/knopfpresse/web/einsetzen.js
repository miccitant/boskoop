// Das fertige Icon im System benutzen: ein Programm, einen Ordner oder den ganzen Satz (nur im boskoop-Programm).
if (window.Heimat) {
const K = window.Knopfpresse, H = window.Heimat, { el, fenster, sag, tue } = K;
const ORTE = ['ordner', 'ordner-schreibtisch', 'ordner-dokumente', 'ordner-downloads', 'ordner-bilder', 'ordner-musik', 'ordner-videos', 'ordner-start', 'ordner-oeffentlich', 'ordner-vorlagen', 'ordner-netz', 'papierkorb', 'papierkorb-voll', 'computer', 'zuletzt'].map(n => BIBLIOTHEK.find(r => r.name === n)).filter(Boolean);
const KEINTHEMA = 'Du benutzt gerade ein Symbolthema, das keine eigenen Icons kennt. Wähl in den Systemeinstellungen unter Erscheinungsbild „Pixel“ oder „Feinschliff“, dann klappt es.';
const pause = () => new Promise(r => setTimeout(r));
async function bildsatz(svg) { const b = {}; for (const p of H.pixel) b[p] = H.b64(await Ausgabe.png(svg, p)); return b; }
const orte = () => ORTE.map(r => ({ id: 'ort:' + r.name, name: r.titel, namen: r.symbole }));

async function auswahl(gleich) {   // gleich: das Programm, von dem die Vorlage stammt; es bekommt das Icon ohne weitere Frage
  const liste = el('div', { className: 'ziele' }), suche = el('input', { type: 'search', placeholder: 'Programm oder Ordner suchen', 'aria-label': 'Programm oder Ordner suchen' }), svg = K.svgJetzt(), mein = K.uri(svg), antwort = el('div', { id: 'eingesetzt', role: 'status' });
  liste.append(el('p', { className: 'klein', text: 'Moment, ich schaue nach, was auf deinem Mac installiert ist …' }));
  fenster('Wer bekommt dein Icon?', el('div', { className: 'zielkopf' }, el('img', { src: mein, alt: 'Dein Icon' }), el('p', { text: 'Klick an, was so aussehen soll. Das geht sofort und lässt sich jederzeit zurücknehmen. Andere Benutzer dieses Computers merken davon nichts.' })), antwort, suche, liste);
  const z = await H.ruf('ziele', { orte: orte() }); let l = z.ziele, satz = null, geht = false;
  const nimm = async (q, karte = el('i')) => {
    if (geht) return; geht = true; karte.classList.add('geht');
    try { satz ||= await bildsatz(svg); const st = K.stand(); await H.ruf('einsetzen', { namen: q.namen, bilder: satz, titel: st.rez.titel, ziel: q.name, rezept: st.rez, eintrag: q.eintrag || null, frisch: true }); for (const x of l) if (x.namen[0] === q.namen[0]) { x.bild = mein; x.eigen = 1; } melde(q); zeige(); }
    catch (x) { antwort.replaceChildren(el('p', { className: 'fehler', text: x?.message || 'Das hat nicht geklappt' })); }
    geht = false; karte.classList.remove('geht');
  };
  const zurueck = async q => { await H.ruf('zurueck', { namen: q.namen }); const n = await H.ruf('ziele', { orte: orte() }); l = n.ziele; antwort.replaceChildren(el('p', {}, el('b', { text: q.name }), ' hat wieder das Original-Icon.')); zeige(); };
  const melde = q => antwort.replaceChildren(el('p', {}, el('b', { text: q.name }), ' trägt jetzt dein Icon.'), el('button', { text: 'Zurück zum Original', onclick: e => tue(e.currentTarget, () => zurueck(q)) }));
  const karte = q => { const b = el('button', { className: 'ziel', title: q.fest ? 'Dieses Programm bringt sein Icon als feste Datei mit. Das lässt sich nicht tauschen.' : q.name, onclick: () => nimm(q, b) }, el('img', { src: q.bild || 'data:,', alt: '', loading: 'lazy' }), el('span', { text: q.name })); b.disabled = !!q.fest; return b; };
  const zeige = () => {
    const s = suche.value.trim().toLowerCase(), p = l.filter(q => !s || q.name.toLowerCase().includes(s) || q.namen.some(n => n.toLowerCase().includes(s))), eigen = p.filter(q => q.eigen);
    const teil = (t, w, mehr) => w.length ? [el('h3', { text: t }), el('div', { className: 'zielwand' }, ...w.map(mehr || karte))] : [];
    liste.replaceChildren(...teil('Mit eigenem Icon', eigen, q => el('div', { className: 'ziel hat' }, el('img', { src: q.bild || 'data:,', alt: '' }), el('span', { text: q.name }), el('button', { text: 'Original', 'aria-label': 'Zurück zum Original: ' + q.name, title: 'Zurück zum Original', onclick: e => tue(e.currentTarget, () => zurueck(q)) }))),
      ...teil('Programme', p.filter(q => !q.id.startsWith('ort:'))), ...teil('Ordner, Papierkorb und Schreibtisch', p.filter(q => q.id.startsWith('ort:'))), ...(p.length ? [] : [el('p', { className: 'klein', text: 'Nichts gefunden.' })]));
  };
  if (!z.bereit) return liste.replaceChildren(el('p', { className: 'fehler', text: KEINTHEMA }));
  suche.addEventListener('input', zeige); suche.addEventListener('keydown', e => { if (e.key === 'Enter' && suche.value.trim()) { e.preventDefault(); liste.querySelector('button.ziel:not(:disabled)')?.click(); } }); zeige(); if (matchMedia('(hover:hover)').matches) suche.focus();
  const q = gleich && l.find(q => q.id === gleich.id); if (q?.fest) antwort.replaceChildren(el('p', { className: 'fehler', text: `${q.name} bringt sein Icon als feste Datei mit. Das lässt sich nicht tauschen.` })); else if (q) { suche.value = q.name; zeige(); await nimm(q); }
}

// ---------- der ganze Satz ----------
const blatt = (r, tag) => ({ ...r, name: 'kalender' + tag, bild: Array.from({ length: 7 }, (_, i) => [...String(tag)].map(c => ZIFFERN[c][i]).join('.').replaceAll(' ', '.')) });
async function kalender(r, mehr, weiter) { for (let t = 1; t <= 31; t++) { await H.ruf('kalenderblatt', { tag: t, bilder: await bildsatz(Kern.svg(blatt(r, t))) }); await weiter?.(); } await H.ruf('kalender', mehr); }   // jeden Tag ein anderes Blatt
async function ganzerSatz(liste, knopf) {
  const { stand, bereit } = await H.ruf('stand'); if (!bereit) throw Error('Dein Symbolthema kennt keine eigenen Icons');
  const einzeln = new Set(Object.entries(stand).filter(([, w]) => !w.satz && !w.apps).map(([n]) => n)), l = liste.map(q => ({ ...q, namen: (q.r.symbole || []).filter(n => !einzeln.has(n)) })).filter(q => q.namen.length);
  const kal = l.find(q => q.r.name === 'kalender16'), alles = l.length + (kal ? 30 : 0); let n = 0; const weiter = async () => { knopf.textContent = `${++n} von ${alles} …`; await pause(); };
  for (const q of l) if (q !== kal) { await H.ruf('einsetzen', { namen: q.namen, bilder: await bildsatz(Kern.svg(q.s)), titel: q.r.titel, ziel: q.r.titel, gruppe: 'satz', frisch: false }); await weiter(); }
  if (kal) await kalender(kal.s, { namen: kal.namen, titel: kal.r.titel }, weiter);
  await H.ruf('auffrischen'); sag('Dein ganzes System trägt jetzt diesen Stil');
}
const alleZurueck = async () => { const n = await H.ruf('zurueck', { namen: null }); sag(n ? 'Alle Icons sind wieder die Originale' : 'Es war kein eigenes Icon eingesetzt'); return n; };
Object.assign(K, { bildsatz, kalender, KEINTHEMA, auswahl: gleich => auswahl(gleich).catch(x => sag(x?.message || 'Das hat nicht geklappt')), ganzerSatz, alleZurueck });
}
