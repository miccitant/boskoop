-- boskoop: PreSonus Studio 1810 (2016, USB 194f:0106)
--
-- Das Studio 1810 haengt sich auf, sobald es mit 44,1 oder 48 kHz geoeffnet wird: kein Ton mehr,
-- bis man es am Netzschalter aus- und wieder einschaltet. Der Linux-Kern kennt diese Eigenart nur
-- fuer die Geschwister Studio 1810c, 1824 und 1824c (sound/usb/format.c, s1810c_valid_sample_rate).
-- Mit 96 kHz und dem Profil "Pro Audio" laeuft es (getestet 2026-12-13 auf einem MacBook Pro 2012
-- mit boskoop 22.3.3). Deshalb: Pro Audio von selbst, und Wiedergabe wie Aufnahme immer mit 96 kHz.
-- Abschalten: diese Datei in /etc/wireplumber/main.lua.d/ mit leerem Inhalt ueberdecken.

-- Geraet: Profil Pro Audio (8 Ausgaenge, 18 Eingaenge einzeln statt falschem "Surround")
table.insert(alsa_monitor.rules, {
  matches = {
    {
      { "device.name", "matches", "alsa_card.*" },
      { "device.vendor.id", "equals", "0x194f" },
      { "device.product.id", "equals", "0x0106" },
    },
  },
  apply_properties = {
    ["device.profile"] = "pro-audio",
  },
})

-- Ein- und Ausgaenge: Geraet nur mit 96 kHz oeffnen; solange es spielt, rechnet PipeWire mit 96 kHz.
-- (Das Studio 1810c heisst "PreSonus Studio 1810c at ..." und passt hier nicht.)
table.insert(alsa_monitor.rules, {
  matches = {
    {
      { "node.name", "matches", "alsa_*" },
      { "api.alsa.card.longname", "matches", "PreSonus Studio 1810 at *" },
    },
  },
  apply_properties = {
    ["audio.rate"] = 96000,
    ["node.force-rate"] = 96000,
  },
})
