-- Setzling-Dialog. Alle Texte kommen als UTF-8-Dateien aus dem Ordner im 1. Argument
-- (text, knoepfe, std, titel, symbol), nie als Kommandozeilen-Text: so kann unterwegs kein Zeichen verbogen werden.
-- 2. Argument: Sekunden bis zum Aufgeben (0 = nie), 3.: "warnung" fuer das Warn-Symbol.
-- Antwort: NUMMER des Knopfs (1, 2, ...), "" bei Zeitablauf.
-- SETZLING_AUTO (nur Probelauf auf dem Test-Mac): gibt nach 2 s selbst eine Antwort.

on lies(ordner, n)
	try
		return read (POSIX file (ordner & "/" & n)) as «class utf8»
	on error
		return ""
	end try
end lies

on run argv
	try
		return zeigen(argv)
	on error m number n
		log "Dialog-Fehler: " & n & " " & m
		return ""
	end try
end run

on zeigen(argv)
	set ordner to item 1 of argv
	set sek to (item 2 of argv) as integer
	set art to item 3 of argv
	set txt to lies(ordner, "text")
	set std to lies(ordner, "std")
	set titel to lies(ordner, "titel")
	set sym to lies(ordner, "symbol")
	set AppleScript's text item delimiters to "|"
	set knoepfe to text items of lies(ordner, "knoepfe")
	set AppleScript's text item delimiters to ""
	set auto to ""
	try
		set auto to system attribute "SETZLING_AUTO"
	end try
	if auto is not "" then set sek to 2
	if sek < 1 then set sek to 86400
	activate
	repeat with stufe from 1 to 3
		try
			if stufe is 1 and art is "warnung" then
				if std is "" then
					set r to display dialog txt with title titel buttons knoepfe with icon caution giving up after sek
				else
					set r to display dialog txt with title titel buttons knoepfe default button std with icon caution giving up after sek
				end if
			else if stufe is 1 then
				set ic to (POSIX file sym) as alias
				if std is "" then
					set r to display dialog txt with title titel buttons knoepfe with icon ic giving up after sek
				else
					set r to display dialog txt with title titel buttons knoepfe default button std with icon ic giving up after sek
				end if
			else if stufe is 2 then
				set r to display dialog txt with title titel buttons knoepfe giving up after sek
			else
				display dialog txt buttons {"OK"}
				return ""
			end if
			if gave up of r then
				if auto is "" then return ""
				-- Probelauf: Standardknopf, sonst der letzte (bei der Loesch-Frage "Loeschen und schreiben")
				log "AUTO-Antwort (Textlaenge " & (count of txt) & "): " & txt
				repeat with i from 1 to count of knoepfe
					if (item i of knoepfe) is std then return (i as text)
				end repeat
				return ((count of knoepfe) as text)
			end if
			set b to button returned of r
			repeat with i from 1 to count of knoepfe
				if (item i of knoepfe) is b then return (i as text)
			end repeat
			return ""
		on error m number n
			if n is -128 then return "1"
			log "Dialog Stufe " & stufe & ": " & n & " " & m
		end try
	end repeat
	return ""
end zeigen
