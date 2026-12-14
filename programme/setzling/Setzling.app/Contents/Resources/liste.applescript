-- Setzling: Stick-Auswahl. Texte als UTF-8-Dateien im Ordner (Argument 1): liste, liste.titel, liste.frage.
-- Antwort: Nummer des gewaehlten Eintrags, "" bei Abbrechen.
on lies(p)
	return read (POSIX file p) as «class utf8»
end lies
on run argv
	set o to item 1 of argv
	set l to paragraphs of lies(o & "/liste")
	if (count of l) > 0 and last item of l is "" then set l to items 1 thru -2 of l
	try
		if (system attribute "SETZLING_AUTO") is not "" then return "1"
	end try
	activate
	set w to choose from list l with title lies(o & "/liste.titel") with prompt lies(o & "/liste.frage") default items {item 1 of l}
	if w is false then return ""
	-- Nummer statt Text zurueck
	set x to item 1 of w
	repeat with i from 1 to count of l
		if (item i of l) is x then return (i as text)
	end repeat
	return ""
end run
