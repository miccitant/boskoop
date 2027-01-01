// Dateien bauen: PNG, ICO, ICNS, APNG, ZIP. Ohne fremde Bibliotheken.
const Ausgabe = (() => {
const te = new TextEncoder(), T = (() => { const t = new Uint32Array(256); for (let i = 0; i < 256; i++) { let c = i; for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ c >>> 1 : c >>> 1; t[i] = c >>> 0; } return t; })();
const crc = b => { let c = ~0; for (const v of b) c = T[(c ^ v) & 255] ^ c >>> 8; return ~c >>> 0; };
const zus = l => { l = l.map(x => typeof x === 'string' ? te.encode(x) : x); const r = new Uint8Array(l.reduce((s, x) => s + x.length, 0)); let o = 0; for (const x of l) { r.set(x, o); o += x.length; } return r; };
const be = (...v) => { const r = new Uint8Array(v.length * 4), d = new DataView(r.buffer); v.forEach((x, i) => d.setUint32(i * 4, x)); return r; };
const le = (...p) => { const r = []; for (const [n, v] of p) for (let i = 0; i < n; i++) r.push(v / 2 ** (8 * i) & 255); return new Uint8Array(r); };
const laden = svg => new Promise((ok, no) => { const i = new Image(); i.onload = () => ok(i); i.onerror = () => no(Error('Bild lässt sich nicht zeichnen')); i.src = 'data:image/svg+xml,' + encodeURIComponent(svg); });
async function png(svg, g) {
  const i = await laden(svg.replace('<svg ', `<svg width="${g}" height="${g}" `)), c = document.createElement('canvas'); c.width = c.height = g; c.getContext('2d', { willReadFrequently: true }).drawImage(i, 0, 0, g, g);   // gleich im Arbeitsspeicher malen, nicht erst im Grafikchip
  return new Uint8Array(await (await new Promise(r => c.toBlob(r, 'image/png'))).arrayBuffer());
}
function zip(dateien) {   // [{name, daten}] ohne Kompression
  const teil = [], ver = []; let o = 0; const j = new Date(), z = j.getHours() << 11 | j.getMinutes() << 5 | j.getSeconds() >> 1, d = j.getFullYear() - 1980 << 9 | j.getMonth() + 1 << 5 | j.getDate();
  for (const f of dateien) {
    const n = te.encode(f.name), b = typeof f.daten === 'string' ? te.encode(f.daten) : f.daten, k = [[2, 20], [2, 0x800], [2, 0], [2, z], [2, d], [4, crc(b)], [4, b.length], [4, b.length], [2, n.length], [2, 0]];
    teil.push(le([4, 0x04034b50], ...k), n, b); ver.push(le([4, 0x02014b50], [2, 20], ...k, [2, 0], [2, 0], [2, 0], [4, 0], [4, o]), n); o += 30 + n.length + b.length;
  }
  const v = zus(ver); return zus([...teil, v, le([4, 0x06054b50], [2, 0], [2, 0], [2, dateien.length], [2, dateien.length], [4, v.length], [4, o], [2, 0])]);
}
const ico = l => { let o = 6 + 16 * l.length; const k = l.map(([g, b]) => { const r = le([1, g % 256], [1, g % 256], [2, 0], [2, 1], [2, 32], [4, b.length], [4, o]); o += b.length; return r; }); return zus([le([2, 0], [2, 1], [2, l.length]), ...k, ...l.map(x => x[1])]); };
const icns = m => { const l = Object.entries({ icp4: 16, icp5: 32, ic07: 128, ic08: 256, ic09: 512, ic10: 1024, ic11: 32, ic12: 64, ic13: 256, ic14: 512 }).map(([t, g]) => zus([t, be(m[g].length + 8), m[g]])), g = l.reduce((s, x) => s + x.length, 8); return zus(['icns', be(g), ...l]); };
function stuecke(b) { const d = new DataView(b.buffer, b.byteOffset), r = []; let o = 8; while (o < b.length) { const n = d.getUint32(o); r.push([String.fromCharCode(...b.subarray(o + 4, o + 8)), b.subarray(o + 8, o + 8 + n)]); o += 12 + n; } return r; }
const st = (t, b) => { const i = zus([t, b]); return zus([be(b.length), i, be(crc(i))]); };
function apng(bilder, ms) {   // bewegtes PNG aus fertigen PNGs gleicher Groesse
  const a = stuecke(bilder[0]), ihdr = a.find(x => x[0] === 'IHDR')[1], w = new DataView(ihdr.buffer, ihdr.byteOffset), g = w.getUint32(0), h = w.getUint32(4); let n = 0;
  const aus = [new Uint8Array([137, 80, 78, 71, 13, 10, 26, 10]), st('IHDR', ihdr), st('acTL', be(bilder.length, 0))];
  bilder.forEach((b, i) => { aus.push(st('fcTL', zus([be(n++, g, h, 0, 0), new Uint8Array([ms >> 8, ms & 255, 3, 232, 1, 0])]))); for (const [t, d] of stuecke(b)) if (t === 'IDAT') aus.push(i ? st('fdAT', zus([be(n++), d])) : st('IDAT', d)); });
  aus.push(st('IEND', new Uint8Array())); return zus(aus);
}
let laeuft = null;
async function sichern(filename, data) {
  if (window.Heimat) { await window.Heimat.sichern(filename, data); return true; }
  if (window.claude?.use) { laeuft ||= window.claude.use('downloads'); const d = await laeuft; if (d) { await d.save({ filename, data: typeof data === 'string' ? data : new Blob([data]) }); return true; } throw Error('In dieser Ansicht lassen sich keine Dateien sichern'); }
  const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([data])); a.download = filename; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 9000); return true;
}
return { png, zip, ico, icns, apng, laden, sichern, crc };
})();
