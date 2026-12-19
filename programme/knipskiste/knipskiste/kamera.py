"""Kamera: findet Kameras, baut die GStreamer-Kette und liefert Bilder und Videos.

Drei Arten von Kette, alle mit derselben Quelle (Kamera, auf höchstens 1280 Pixel Breite verkleinert, gespiegelt
wie ein Spiegel):
  live     Quelle ! Effekt ! Bild im Fenster              (Effekt lässt sich im Lauf tauschen, ohne Neustart)
  raster   Quelle ! klein ! 9 Effekte nebeneinander ! Bild (die Effekt-Übersicht)
  video    wie live, dazu ein Zweig in eine Datei (H.264/MP4, sonst VP8/WebM) mit Ton
"""
import os

import gi
gi.require_version("Gst", "1.0")
gi.require_version("GstVideo", "1.0")
from gi.repository import Gst, GstVideo, GLib, GObject  # noqa: E402

from . import effekte  # noqa: E402

Gst.init(None)

ZELLE_B, ZELLE_H = 212, 160      # ein Feld der Effekt-Übersicht (4:3), alle neun zusammen 636 x 480
MAX_BREITE = 1280
TESTBILD = os.environ.get("KNIPSKISTE_TESTBILD")    # zum Ausprobieren ohne Kamera


def da(*namen):
    return all(Gst.ElementFactory.find(n) is not None for n in namen)


class Kameras(GObject.GObject):
    """Liste der Kameras, mit Meldung, wenn eine dazukommt oder verschwindet."""
    __gsignals__ = {"geaendert": (GObject.SignalFlags.RUN_LAST, None, ())}

    def __init__(self):
        super().__init__()
        self.mon = Gst.DeviceMonitor()
        self.mon.add_filter("Video/Source", None)
        bus = self.mon.get_bus()
        bus.add_watch(GLib.PRIORITY_DEFAULT, self._nachricht)
        try:
            self.mon.start()
        except GLib.Error:
            pass

    def _nachricht(self, bus, m):
        if m.type in (Gst.MessageType.DEVICE_ADDED, Gst.MessageType.DEVICE_REMOVED):
            self.emit("geaendert")
        return True

    def liste(self):
        """[(Name, Quelle)], eingebaute Kamera zuerst. Quelle ist ein Gerätepfad (/dev/videoN) oder,
        wenn keiner bekannt ist, das Gst.Device. Ohne Kamera, aber mit KNIPSKISTE_TESTBILD: ein Testbild."""
        geraete, pfade = [], set()
        for d in self.mon.get_devices() or []:
            p = d.get_properties()
            # Nur echte Kameras: v4l2-Ausgänge (Metadaten-Knoten) weglassen
            if p and p.get_value("device.api") not in (None, "v4l2"):
                continue
            # PipeWire versteckt die v4l2-Geräte und liefert eigene Einträge, deren pipewiresrc oft
            # „target not found“ meldet. Darum die Kamera immer direkt über ihren /dev/video-Pfad öffnen.
            pfad = None
            for k in ("api.v4l2.path", "device.path"):
                v = p.get_value(k) if p else None
                if isinstance(v, str) and v.startswith("/dev/video"):
                    pfad = v
                    break
            if pfad and pfad in pfade:
                continue
            if pfad:
                pfade.add(pfad)
            geraete.append((d.get_display_name(), pfad or d))
        eingebaut = ("isight", "facetime", "built-in", "integrated", "eingebaut")
        geraete.sort(key=lambda g: (not any(w in g[0].lower() for w in eingebaut), g[0]))
        # Gleiche Namen (zwei gleiche USB-Kameras) unterscheidbar machen
        gesehen = {}
        for i, (n, q) in enumerate(geraete):
            gesehen[n] = gesehen.get(n, 0) + 1
            if gesehen[n] > 1:
                geraete[i] = ("%s (%d)" % (n, gesehen[n]), q)
        if TESTBILD:
            geraete.append(("Testbild", None))
        return geraete


class Kette(GObject.GObject):
    """Eine laufende Kette. Signale: erstes-bild, fehler(Text, Art), fertig (Video geschrieben)."""
    __gsignals__ = {
        "erstes-bild": (GObject.SignalFlags.RUN_LAST, None, ()),
        "fehler": (GObject.SignalFlags.RUN_LAST, None, (str, str)),
        "fertig": (GObject.SignalFlags.RUN_LAST, None, (str,)),
    }

    def __init__(self, geraet, art="live", effekt="normal", seite=None, ziel=None, ton=True):
        super().__init__()
        self.art, self.effekt, self.ziel = art, effekt, ziel
        self.pipe = Gst.Pipeline.new("knipskiste")
        self._erstes = False
        self._ende_warten = None
        q = self._quelle(geraet)
        kette = [q]
        conv = Gst.ElementFactory.make("videoconvert")
        scale = Gst.ElementFactory.make("videoscale")
        caps = Gst.ElementFactory.make("capsfilter")
        if art == "raster":
            caps.set_property("caps", Gst.Caps.from_string(
                "video/x-raw,width=%d,height=%d,pixel-aspect-ratio=1/1" % (ZELLE_B, ZELLE_H)))
            scale.set_property("add-borders", True)
        else:
            caps.set_property("caps", Gst.Caps.from_string(
                "video/x-raw,width=[16,%d],pixel-aspect-ratio=1/1" % MAX_BREITE))
        flip = Gst.ElementFactory.make("videoflip")
        flip.set_property("video-direction", GstVideo.VideoOrientationMethod.HORIZ)
        kette += [conv, scale, caps, flip]
        for e in kette:
            self.pipe.add(e)
        self._verbinden(kette)
        self.sink = self._sink()
        if art == "raster":
            self._raster(flip, seite)
        else:
            self.vor = flip
            self.slot = effekte.baustein(effekt)
            nach = Gst.ElementFactory.make("videoconvert")
            tee = Gst.ElementFactory.make("tee")
            qa = Gst.ElementFactory.make("queue")
            qa.set_property("leaky", 2)
            qa.set_property("max-size-buffers", 2)
            for e in (self.slot, nach, tee, qa, self.sink):
                self.pipe.add(e)
            flip.link(self.slot)
            self.slot.link(nach)
            self.nach = nach
            self._verbinden([nach, tee, qa, self.sink])
            if art == "video":
                self._aufnahme(tee, ton)
        sinkpad = self.sink.get_static_pad("sink")
        sinkpad.add_probe(Gst.PadProbeType.BUFFER, self._bild_da)
        bus = self.pipe.get_bus()
        bus.add_signal_watch()
        self._watch = bus.connect("message", self._nachricht)

    # ------------------------------------------------------------------ Bausteine
    def _quelle(self, geraet):
        if geraet is None:
            if TESTBILD and os.path.isfile(TESTBILD):
                b = ("filesrc location=\"%s\" ! pngdec ! videoconvert ! videoscale ! "
                     "capsfilter caps=video/x-raw,width=640,height=480 ! imagefreeze is-live=true ! "
                     "capsfilter caps=video/x-raw,framerate=30/1" % TESTBILD)
            else:
                b = ("videotestsrc is-live=true pattern=ball ! "
                     "capsfilter caps=video/x-raw,width=640,height=480,framerate=30/1")
            return Gst.parse_bin_from_description(b, True)
        if isinstance(geraet, str):
            src = Gst.ElementFactory.make("v4l2src")
            src.set_property("device", geraet)
        else:
            src = geraet.create_element(None)
        b = Gst.Bin.new("quelle")
        dec = Gst.ElementFactory.make("decodebin")
        conv = Gst.ElementFactory.make("videoconvert")
        b.add(src)
        b.add(dec)
        b.add(conv)
        src.link(dec)

        def neu(_d, pad):
            if pad.query_caps(None).to_string().startswith("video/") and not conv.get_static_pad("sink").is_linked():
                pad.link(conv.get_static_pad("sink"))
        dec.connect("pad-added", neu)
        b.add_pad(Gst.GhostPad.new("src", conv.get_static_pad("src")))
        return b

    def _sink(self):
        s = Gst.ElementFactory.make("gtksink")
        if s is None:
            raise RuntimeError("gtksink fehlt (gstreamer1.0-gtk3)")
        s.set_property("enable-last-sample", True)
        return s

    @staticmethod
    def _verbinden(elemente):
        for a, b in zip(elemente, elemente[1:]):
            if not a.link(b):
                raise RuntimeError("%s ! %s" % (a.get_name(), b.get_name()))

    def _raster(self, vor, seite):
        comp = Gst.ElementFactory.make("compositor")
        comp.set_property("background", 1)   # schwarz
        tee = Gst.ElementFactory.make("tee")
        self.pipe.add(tee)
        self.pipe.add(comp)
        vor.link(tee)
        for i, (k, _n, _b) in enumerate(effekte.SEITEN[seite][1]):
            q = Gst.ElementFactory.make("queue")
            q.set_property("leaky", 2)
            q.set_property("max-size-buffers", 1)
            e = effekte.baustein(k)
            c = Gst.ElementFactory.make("videoconvert")
            for x in (q, e, c):
                self.pipe.add(x)
            tee.link(q)
            q.link(e)
            e.link(c)
            pad = comp.request_pad_simple("sink_%u")
            pad.set_property("xpos", (i % 3) * ZELLE_B)
            pad.set_property("ypos", (i // 3) * ZELLE_H)
            c.get_static_pad("src").link(pad)
        q2 = Gst.ElementFactory.make("queue")
        q2.set_property("leaky", 2)
        q2.set_property("max-size-buffers", 2)
        self.pipe.add(q2)
        self.pipe.add(self.sink)
        comp.link(q2)
        q2.link(self.sink)

    def _aufnahme(self, tee, ton):
        if da("x264enc", "mp4mux", "h264parse"):
            venc = ("x264enc speed-preset=ultrafast tune=zerolatency bitrate=3000 key-int-max=60 ! "
                    "video/x-h264,profile=high ! h264parse")
            mux = "mp4mux"
            aenc = next((e for e in ("avenc_aac", "voaacenc", "fdkaacenc") if da(e)), None)
            if aenc and da("aacparse"):
                aenc += " ! aacparse"
        else:
            venc = "vp8enc deadline=1 cpu-used=8 threads=2 target-bitrate=2500000 keyframe-max-dist=60"
            mux = "webmmux"
            aenc = next((e for e in ("opusenc", "vorbisenc") if da(e)), None)
        v = Gst.parse_bin_from_description(
            "queue max-size-time=3000000000 max-size-buffers=0 max-size-bytes=0 ! videoconvert ! "
            "video/x-raw,format=I420 ! " + venc, True)
        m = Gst.ElementFactory.make(mux)
        f = Gst.ElementFactory.make("filesink")
        self._v_eingang = v.get_static_pad("sink")
        self._tonquelle = None
        f.get_static_pad("sink").add_probe(Gst.PadProbeType.EVENT_DOWNSTREAM, self._datei_eos)
        f.set_property("location", self.ziel)
        for x in (v, m, f):
            self.pipe.add(x)
        tee.link(v)
        v.link(m)
        m.link(f)
        if ton and aenc and da("pulsesrc"):
            a = Gst.parse_bin_from_description(
                "pulsesrc name=mikro ! queue max-size-time=3000000000 max-size-buffers=0 max-size-bytes=0 ! audioconvert ! "
                "audioresample ! audio/x-raw,channels=2 ! " + aenc, True)
            self.pipe.add(a)
            a.link(m)
            self._tonquelle = a.get_by_name("mikro")

    # ------------------------------------------------------------------ Lauf
    def starten(self):
        r = self.pipe.set_state(Gst.State.PLAYING)
        if r == Gst.StateChangeReturn.FAILURE:
            GLib.idle_add(self._fehler_melden, "", "start")

    def anhalten(self):
        bus = self.pipe.get_bus()
        if self._watch:
            bus.disconnect(self._watch)
            self._watch = None
            bus.remove_signal_watch()
        self.pipe.set_state(Gst.State.NULL)

    def aufnahme_beenden(self):
        """Video sauber abschließen: Ende-Zeichen (EOS) nur in den Aufnahme-Zweig und ins Mikrofon, das Bild im
        Fenster läuft weiter. Sobald die Datei fertig ist, kommt "fertig"."""
        if self._ende_warten is not None:
            return
        self._ende_warten = GLib.timeout_add(6000, self._eos_haengt)
        if self._tonquelle is not None:
            self._tonquelle.send_event(Gst.Event.new_eos())
        self._v_eingang.send_event(Gst.Event.new_eos())

    def _datei_eos(self, pad, info):
        if info.get_event().type == Gst.EventType.EOS:
            GLib.idle_add(self._datei_fertig)
        return Gst.PadProbeReturn.OK

    def _datei_fertig(self):
        if self._ende_warten is not None:
            GLib.source_remove(self._ende_warten)
            self._ende_warten = None
            self.anhalten()
            self.emit("fertig", self.ziel or "")
        return False

    def _eos_haengt(self):
        self._ende_warten = None
        self.anhalten()
        self.emit("fertig", self.ziel or "")
        return False

    def _bild_da(self, pad, info):
        if not self._erstes:
            self._erstes = True
            GLib.idle_add(lambda: self.emit("erstes-bild") and False)
        return Gst.PadProbeReturn.OK

    def _fehler_melden(self, text, art):
        self.emit("fehler", text, art)
        return False

    def _nachricht(self, bus, m):
        if m.type == Gst.MessageType.ERROR:
            err, dbg = m.parse_error()
            art = "belegt" if ("busy" in (err.message or "").lower() or "busy" in (dbg or "").lower()) else "fehler"
            if m.src and m.src.get_name() == "mikro":
                art = "ton"
            self._fehler_melden(err.message, art)

    # ------------------------------------------------------------------ Effekt tauschen (ohne Neustart)
    def effekt_setzen(self, kennung):
        if self.art == "raster" or kennung == self.effekt:
            return
        self.effekt = kennung
        pad = self.vor.get_static_pad("src")

        def tauschen(pad, info):
            alt = self.slot
            neu = effekte.baustein(kennung)
            self.vor.unlink(alt)
            alt.unlink(self.nach)
            alt.set_state(Gst.State.NULL)
            self.pipe.remove(alt)
            self.pipe.add(neu)
            self.vor.link(neu)
            neu.link(self.nach)
            neu.sync_state_with_parent()
            self.slot = neu
            return Gst.PadProbeReturn.REMOVE
        if self.pipe.get_state(0)[1] == Gst.State.PLAYING:
            pad.add_probe(Gst.PadProbeType.BLOCK_DOWNSTREAM, tauschen)
        else:
            tauschen(pad, None)

    # ------------------------------------------------------------------ Bild holen
    def bild(self):
        """Das Bild, das gerade im Fenster steht, als GdkPixbuf (oder None)."""
        from gi.repository import GdkPixbuf
        sample = self.sink.get_property("last-sample")
        if sample is None:
            return None
        s = sample.get_caps().get_structure(0)
        ok, b = s.get_int("width")
        ok2, h = s.get_int("height")
        if not (ok and ok2):
            return None
        try:
            rgb = GstVideo.video_convert_sample(sample, Gst.Caps.from_string(
                "video/x-raw,format=RGB,width=%d,height=%d,pixel-aspect-ratio=1/1" % (b, h)), Gst.SECOND)
        except GLib.Error:
            return None
        puf = rgb.get_buffer()
        ok, info = puf.map(Gst.MapFlags.READ)
        if not ok:
            return None
        try:
            daten = bytes(info.data)
        finally:
            puf.unmap(info)
        meta = GstVideo.buffer_get_video_meta(puf)
        zeile = meta.stride[0] if meta else (b * 3 + 3) & ~3
        return GdkPixbuf.Pixbuf.new_from_bytes(GLib.Bytes.new(daten), GdkPixbuf.Colorspace.RGB, False, 8, b, h,
                                               zeile)


def endung():
    return ".mp4" if da("x264enc", "mp4mux", "h264parse") else ".webm"
