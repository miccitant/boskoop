// Verbindung zum boskoop-Programm (knopfpresse/app.py). Im Browser gibt es sie nicht, dann bleibt window.Heimat leer.
// Muss als erstes geladen werden: hier wird auch der Merkzettel (localStorage) auf eine Datei im Konto umgelenkt.
{
const draht = window.webkit?.messageHandlers?.heimat, mit = window.HEIMAT_START || null;
if (draht && mit) {
  const offen = new Map(); let nr = 0;
  const ruf = (was, daten = {}) => new Promise((ok, no) => { offen.set(++nr, [ok, no]); draht.postMessage(JSON.stringify({ nr, was, ...daten })); });
  window.heimatAntwort = (n, fehler, wert) => { const p = offen.get(n); offen.delete(n); if (p) fehler ? p[1](Object.assign(Error(fehler), { code: fehler === 'declined' ? 'declined' : 'heimat' })) : p[0](wert); };
  const zettel = new Map(Object.entries(mit.zettel || {}));
  Object.defineProperty(window, 'localStorage', { configurable: true, value: {
    getItem: k => zettel.has(String(k)) ? zettel.get(String(k)) : null,
    setItem: (k, v) => { k = String(k); v = String(v); if (zettel.get(k) === v) return; zettel.set(k, v); ruf('merken', { k, v }).catch(() => {}); },
    removeItem: k => { if (zettel.delete(String(k))) ruf('merken', { k: String(k), v: null }).catch(() => {}); },
  } });
  const b64 = b => { let s = ''; for (let i = 0; i < b.length; i += 32768) s += String.fromCharCode(...b.subarray(i, i + 32768)); return btoa(s); };
  window.Heimat = { ruf, b64, pixel: mit.pixel, sprache: mit.sprache,
    sichern: (name, daten) => ruf('sichern', { name, daten: b64(typeof daten === 'string' ? new TextEncoder().encode(daten) : daten) }),
    kopieren: text => ruf('kopieren', { text }) };
}
}
