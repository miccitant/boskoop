-- boskoop: PreSonus Studio 1810 (2016, USB 194f:0106)
--
-- Das Studio 1810 haengt sich auf, sobald es mit 44,1 oder 48 kHz geoeffnet wird: kein Ton mehr,
-- bis man es am Netzschalter aus- und wieder einschaltet. Der Linux-Kern kennt diese Eigenart nur
-- fuer die Geschwister Studio 1810c, 1824 und 1824c (sound/usb/format.c, s1810c_valid_sample_rate).
-- Mit 96 kHz und dem Profil "Pro Audio" laeuft es (getestet 2026-12-13 auf einem MacBook Pro 2012
-- mit boskoop 22.3.3). Deshalb: Pro Audio von selbst, und Wiedergabe wie Aufnahme immer mit 96 kHz.
-- Kanaele: Im Profil Pro Audio meldet PipeWire 1.0 beim Ausgang manchmal 0 Kanaele und eine
-- kaputte Kanalliste (gesehen 2026-12-18 nach dem Anstecken). Dann wurde Musik als Mono nur auf
-- Ausgang 1 (linker Monitor) gespielt. Deshalb legen wir die Kanaele fest: 1/2 = Links/Rechts
-- (Main Out, Kopfhoerer), 3-8 = AUX2-AUX7; beim Eingang 1/2 = Links/Rechts, 3-14 = AUX2-AUX13.
-- Abschalten: diese Datei in /etc/wireplumber/main.lua.d/ mit leerem Inhalt ueberdecken.

-- Geraet: Profil Pro Audio (8 Ausgaenge, 14 Eingaenge bei 96 kHz einzeln statt falschem "Surround")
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
    -- 1024 Werte sind bei 96 kHz nur 10,7 ms; auf aelteren Macs setzte Spotify dann ab und zu aus.
    -- 8192 (85 ms) als Vorgabe, damit Musik auch bei Last (Softwareaktualisierung, Auslagern) nicht
    -- aussetzt; Musikprogramme, die weniger verlangen, bekommen weiterhin weniger.
    ["node.latency"] = "8192/96000",
  },
})

-- Ausgang: 8 Kanaele, 1/2 sind das Stereo-Paar (Main Out und Kopfhoerer am Geraet).
table.insert(alsa_monitor.rules, {
  matches = {
    {
      { "node.name", "matches", "alsa_output.*" },
      { "api.alsa.card.longname", "matches", "PreSonus Studio 1810 at *" },
    },
  },
  apply_properties = {
    ["node.description"] = "Studio 1810",
    -- Ausgang gibt den Takt vor (sonst der Eingang mit 2500; dessen Aussetzer liessen Musik stocken).
    ["priority.driver"] = 3000,
    ["audio.channels"] = 8,
    ["audio.position"] = "[ FL FR AUX2 AUX3 AUX4 AUX5 AUX6 AUX7 ]",
  },
})

-- Eingang: Bei 96 kHz liefert das Geraet 14 Kanaele (8 Mikrofon/Line, 2 S/PDIF, 4 ADAT per S/MUX,
-- USB-Altset 2). Linux bietet auch 18 und 8 Kanaele an, die gehoeren aber zu 44,1/48 bzw. 176,4/192 kHz
-- und scheitern bei 96 kHz (usb_set_interface failed -32, Aufnahme bleibt stumm). Deshalb fest 14.
table.insert(alsa_monitor.rules, {
  matches = {
    {
      { "node.name", "matches", "alsa_input.*" },
      { "api.alsa.card.longname", "matches", "PreSonus Studio 1810 at *" },
    },
  },
  apply_properties = {
    ["node.description"] = "Studio 1810",
    ["audio.channels"] = 14,
    ["audio.position"] = "[ FL FR AUX2 AUX3 AUX4 AUX5 AUX6 AUX7 AUX8 AUX9 AUX10 AUX11 AUX12 AUX13 ]",
  },
})
