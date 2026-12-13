// Setzling: ein Fortschrittsfenster mit Balken, das offen bleibt (JavaScript for Automation, macOS 10.10+).
// Aufruf: osascript -l JavaScript fortschritt.js STANDDATEI TITEL [fest]
// STANDDATEI: 1. Zeile Prozent (-1 = unbestimmt), danach der Text; "ENDE" schliesst das Fenster.
// Ohne "fest" hat das Fenster einen Schliessknopf: Schliessen = Abbrechen (Rueckgabe "abbruch").
ObjC.import('Cocoa');

function lesen(datei) {
	var s = $.NSString.stringWithContentsOfFileEncodingError(datei, $.NSUTF8StringEncoding, null);
	if (!s || s.isNil()) return null;
	return ObjC.unwrap(s);
}

function run(argv) {
	var datei = argv[0], titel = argv[1], fest = argv[2] === 'fest';
	var app = $.NSApplication.sharedApplication;
	app.setActivationPolicy(1);                       // Accessory: kein eigenes Dock-Symbol
	var stil = 1 | (fest ? 0 : 2);                    // Titled | Closable
	var win = $.NSWindow.alloc.initWithContentRectStyleMaskBackingDefer($.NSMakeRect(0, 0, 480, 150), stil, 2, false);
	win.title = titel;
	win.releasedWhenClosed = false;
	win.level = 3;                                    // schwebt ueber anderen Fenstern
	var text = $.NSTextField.alloc.initWithFrame($.NSMakeRect(20, 52, 440, 84));
	text.bezeled = false; text.drawsBackground = false; text.editable = false; text.selectable = false;
	var balken = $.NSProgressIndicator.alloc.initWithFrame($.NSMakeRect(20, 20, 440, 20));
	balken.indeterminate = false; balken.minValue = 0; balken.maxValue = 100;
	win.contentView.addSubview(text);
	win.contentView.addSubview(balken);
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
			else { balken.stopAnimation(null); balken.indeterminate = false; balken.doubleValue = p; }
		}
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
