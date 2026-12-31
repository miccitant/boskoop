// Programme zum Aufmachen und Veraendern. Jeder regler(...) wird in der App zum Schieber.
const BEISPIELE = [
{ titel: 'Zahnrad', name: 'p-zahnrad', kachel: { form: 'rund', farbe: '#44506a' }, farben: { '#': '#fff4dc', o: '#dc7a2f' }, hand: 1, material: 'papier', licht: 45, code: `// Ein Zahnrad, das sich selbst zeichnet
const zaehne = regler('Zähne', 8, 5, 14)
const radius = regler('Größe', 5, 3, 7)
const loch   = regler('Loch', 1.6, 0, 4, 0.1)

leinwand(16)
jedes((x, y) => {
  const dx = x - 7.5, dy = y - 7.5
  const weit = Math.hypot(dx, dy)
  const winkel = Math.atan2(dy, dx) + t * 2 * PI / zaehne
  const zahn = Math.cos(winkel * zaehne) > 0 ? 1.4 : 0
  return weit < radius + zahn && weit > loch
})` },
{ titel: 'Monogramm', name: 'p-monogramm', kachel: { form: 'kreis', farbe: '#a82a55' }, farben: { '#': '#fff4dc', o: '#f4bd45' }, hand: 1, material: 'button', licht: 135, modul: 9, code: `// Deine Buchstaben als Button
const text = eingabe('Buchstaben', 'MK')
leinwand(text.length * 5 + 1, 7)
const ende = schrift(text, 0, 0)
if (schalter('Unterstrich', true)) linie(0, 6, ende - 1, 6, 'o')
stil({ modul: regler('Größe', 9, 4, 16, 0.5) })` },
{ titel: 'Kleines Monster', name: 'p-monster', kachel: { form: 'weich', farbe: '#2f9a86' }, farben: { '#': '#241519', o: '#f4bd45' }, hand: 1, material: 'knete', licht: 45, code: `// Jede Nummer ist ein anderes Wesen
const nummer = regler('Nummer', 41, 1, 999)
const dicht  = regler('Dichte', 0.55, 0.3, 0.8)
leinwand(11, 10)
stil({ saat: 'monster' + nummer })
const r = rauschen
jedes((x, y) => {
  const s = Math.min(x, 10 - x)                       // links wie rechts
  const mitte = (5 - s) * 0.09 + Math.abs(y - 5) * 0.06
  return r(s * 0.8 + nummer * 7, y * 0.8) > mitte + 0.72 - dicht
})
rechteck(3, 3, 5, 3, '#')
punkt(3, 4, 'o'); punkt(7, 4, 'o')
punkt(4, 7, '.'); punkt(6, 7, '.')` },
{ titel: 'Uhr', name: 'p-uhr', kachel: { form: 'kreis', farbe: '#fff4dc' }, farben: { '#': '#2357b6', o: '#fff4dc', x: '#dc7a2f' }, hand: .8, material: 'flach', bewegung: 'keine', dauer: 4, code: `// Eine Uhr. Abspielen dreht den Zeiger
const stunde = regler('Stunde', 10, 0, 11)
leinwand(13)
kreis(6, 6, 6.2)
const zeiger = (anteil, lang, farbe) =>
  linie(6, 6, 6 + sin(anteil) * lang, 6 - cos(anteil) * lang, farbe)
zeiger(stunde / 12 + t / 12, 2.6, 'o')
zeiger(t + 0.03, 4.3, 'o')
punkt(6, 6, 'x')` },
{ titel: 'Klang', name: 'p-klang', kachel: { form: 'rund', farbe: '#232a52' }, farben: { '#': '#4a96e0', o: '#fff4dc' }, hand: .6, material: 'neon', dauer: 2, code: `// Säulen, die zur Musik hüpfen
const saeulen = regler('Säulen', 5, 3, 7)
const kraft   = regler('Kraft', 0.7, 0, 1)
leinwand(saeulen * 2 - 1, 10)
for (let i = 0; i < saeulen; i++) {
  const h = 2 + 7 * (0.5 + 0.5 * kraft * sin(t * (1 + i % 2) + i * 0.31))
  linie(i * 2, 9, i * 2, 10 - h)
  punkt(i * 2, 10 - h, 'o')
}` },
{ titel: 'Punktraster', name: 'p-raster', kachel: { form: 'rund', farbe: '#a8352a', teilung: 'verlauf', farbe2: '#dc7a2f' }, farben: { '#': '#fff4dc' }, hand: 0, modulform: 'kreis', material: 'papier', licht: 45, modul: 7, dauer: 3, code: `// Jeder Punkt bekommt seine eigene Größe
const wellen = regler('Wellen', 1.2, 0.2, 4, 0.1)
leinwand(14)
jedes(() => '#')
module((x, y) => {
  const weit = Math.hypot(x - 6.5, y - 6.5) / 7
  return { gross: weit > 1 ? 0 : 0.25 + 0.75 * (0.5 + 0.5 * cos(weit * wellen - t)) }
})` },
{ titel: 'Wachsende Blume', name: 'p-blume', kachel: { form: 'schild', farbe: '#2c7748' }, farben: { '#': '#fff4dc', o: '#f4bd45', x: '#dc7a2f' }, hand: 1.2, material: 'strick', code: `const blaetter = regler('Blütenblätter', 6, 3, 9)
const tief = regler('Tiefe', 0.45, 0, 1)
leinwand(15)
jedes((x, y) => {
  const a = Math.atan2(y - 5.5, x - 7), w = Math.hypot(x - 7, y - 5.5)
  return w < 5.2 * (1 - tief * (0.5 - 0.5 * Math.cos(a * blaetter)))
})
kreis(7, 5.5, 1.6, 'o')
linie(7, 10, 7, 14, 'x')
linie(8, 13, 10, 11, 'x')` },
{ titel: 'Bunter Vogel', name: 'p-vogel', kachel: { form: 'blatt', farbe: '#241519' }, farben: { '#': '#fff4dc', o: '#dc7a2f' }, hand: 1, material: 'klotz', licht: 45, dauer: 3, code: `// Ein Motiv aus dem boskoop-Satz, neu eingefärbt
motiv('teilen')
const start = regler('Farbton', 190, 0, 360)
const weite = regler('Farbweite', 14, 0, 40)
module((x, y, z) => z === '#' && ({
  farbe: hsl(start + (x + y) * weite + t * 360, 70, 62)
}))` },
{ titel: 'Ladekreis', name: 'p-laden', kachel: { form: 'keine' }, farben: { '#': '#2357b6' }, hand: .5, modulform: 'kreis', dauer: 1, code: `const punkte = regler('Punkte', 8, 5, 12)
leinwand(11)
for (let i = 0; i < punkte; i++) {
  const x = Math.round(5 + sin(i / punkte) * 4.4), y = Math.round(5 - cos(i / punkte) * 4.4)
  punkt(x, y)
  stil({})
}
module((x, y) => {
  const a = (Math.atan2(x - 5, -(y - 5)) / 2 / PI + 1) % 1
  return { gross: 0.35 + 0.95 * ((a - t + 1) % 1) }
})` },
];
if (typeof module !== 'undefined') module.exports = BEISPIELE;
