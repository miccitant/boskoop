// Setzling: ein Fortschrittsfenster mit Balken, das offen bleibt (JavaScript for Automation, macOS 10.10+).
// Aufruf: osascript -l JavaScript fortschritt.js STANDDATEI TITEL fest|offen de|en RESSOURCEN VON BIS
// VON/BIS: Wachstumsstufen (0..9), zwischen denen der Baum mit 0..100 % waechst.
// Links waechst ein Pixel-Setzling mit dem Fortschritt (baum/baum-STUFE-WIND.png) und wiegt sich im Wind;
// unten wechseln kurze Saetze ueber boskoop (tipps.de.txt / tipps.en.txt).
// STANDDATEI: 1. Zeile Prozent (-1 = unbestimmt), danach der Text; "ENDE" schliesst das Fenster.
// Ohne "fest" hat das Fenster einen Schliessknopf: Schliessen = Abbrechen (Rueckgabe "abbruch").
ObjC.import('Cocoa');

function lesen(datei) {
	var s = $.NSString.stringWithContentsOfFileEncodingError(datei, $.NSUTF8StringEncoding, null);
	if (!s || s.isNil()) return null;
	return ObjC.unwrap(s);
}

function run(argv) {
	var datei = argv[0], titel = argv[1], fest = argv[2] === 'fest', sprache = argv[3] || 'de', res = argv[4] || '';
	function zahl(x, sonst) { var n = parseInt(String(x), 10); return isNaN(n) ? sonst : Math.max(0, Math.min(9, n)); }
	var von = zahl(argv[5], 0), bis = zahl(argv[6], 9);
	var tipps = (lesen(res + '/tipps.' + sprache + '.txt') || '').split('\n').filter(function (z) { return z.length > 0; });
	var bilder = {};
	function baum(stufe, wind) {
		var k = stufe + '-' + wind;
		if (!bilder[k]) {
			bilder[k] = $.NSImage.alloc.initWithContentsOfFile($(res + '/baum/baum-' + k + '.png'));
			if (!bilder[k] || bilder[k].isNil()) console.log('Bild fehlt: ' + res + '/baum/baum-' + k + '.png');
		}
		return bilder[k];
	}
	var app = $.NSApplication.sharedApplication;
	app.setActivationPolicy(1);                       // Accessory: kein eigenes Dock-Symbol
	var stil = 1 | (fest ? 0 : 2);                    // Titled | Closable
	var win = $.NSWindow.alloc.initWithContentRectStyleMaskBackingDefer($.NSMakeRect(0, 0, 560, 200), stil, 2, false);
	win.title = titel;
	win.releasedWhenClosed = false;
	win.level = 3;                                    // schwebt ueber anderen Fenstern
	var bildfeld = $.NSImageView.alloc.initWithFrame($.NSMakeRect(20, 40, 128, 128));
	bildfeld.imageScaling = 3;                       // NSImageScaleNone: in Originalgroesse (128 px)
	var text = $.NSTextField.alloc.initWithFrame($.NSMakeRect(168, 96, 372, 84));
	text.bezeled = false; text.drawsBackground = false; text.editable = false; text.selectable = false;
	text.font = $.NSFont.systemFontOfSize(13);
	var balken = $.NSProgressIndicator.alloc.initWithFrame($.NSMakeRect(168, 70, 372, 20));
	balken.indeterminate = false; balken.minValue = 0; balken.maxValue = 100;
	var tipp = $.NSTextField.alloc.initWithFrame($.NSMakeRect(168, 14, 372, 48));
	tipp.bezeled = false; tipp.drawsBackground = false; tipp.editable = false; tipp.selectable = false;
	tipp.font = $.NSFont.systemFontOfSize(11);
	tipp.textColor = $.NSColor.colorWithCalibratedRedGreenBlueAlpha(0.80, 0.45, 0.20, 1);   // boskoop-Rost
	win.contentView.addSubview(bildfeld);
	win.contentView.addSubview(text);
	win.contentView.addSubview(balken);
	win.contentView.addSubview(tipp);
	var stufe = von, wind = 0, takt = 0, tippNr = 0;
	if (tipps.length) tipp.stringValue = tipps[0];
	bildfeld.image = baum(von, 0);
	win.center;
	win.makeKeyAndOrderFront(null);
	app.activateIgnoringOtherApps(true);

	var maske = $.NSAnyEventMask !== undefined ? $.NSAnyEventMask : $.NSEventMaskAny;
	var zuletzt = '';
	while (true) {
		var s = lesen(datei);
		if (s !== null && s !== zuletzt) {
			zuletzt = s;
			if (s.indexOf('ENDE') === 0) break;
			var nl = s.indexOf('\n');
			var p = parseInt(nl < 0 ? s : s.slice(0, nl), 10);
			text.stringValue = nl < 0 ? '' : s.slice(nl + 1);
			if (isNaN(p) || p < 0) { balken.indeterminate = true; balken.startAnimation(null); }
			else {
				balken.stopAnimation(null); balken.indeterminate = false; balken.doubleValue = p;
				var neu = von + Math.floor(p / 100 * (bis - von + 0.999));
				if (!isNaN(neu)) stufe = Math.max(stufe, Math.min(bis, neu));    // waechst nur, schrumpft nie
			}
		}
		// Animation: alle 0,5 s ein Windbild, alle 7 s ein neuer Satz
		takt++;
		wind = (takt % 3 === 0) ? 1 - wind : wind;
		bildfeld.image = baum(stufe, wind);
		if (tipps.length && takt % 14 === 0) { tippNr = (tippNr + 1) % tipps.length; tipp.stringValue = tipps[tippNr]; }
		if (!win.isVisible) return 'abbruch';
		// Ereignisse (Klicks, Schliessknopf) eine halbe Sekunde lang abarbeiten
		var bis = $.NSDate.dateWithTimeIntervalSinceNow(0.5);
		while (true) {
			var ev = app.nextEventMatchingMaskUntilDateInModeDequeue(maske, bis, $.NSDefaultRunLoopMode, true);
			if (!ev || ev.isNil()) break;
			app.sendEvent(ev);
		}
	}
	win.close;
	return 'ok';
}
