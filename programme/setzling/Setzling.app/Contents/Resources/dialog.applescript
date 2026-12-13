-- Setzling-Dialog: Text kommt als Argument, Antwort ist die NUMMER des Knopfs (1, 2, ...), "" bei Zeitablauf.
on run argv
	try
		return zeigen(argv)
	on error m number n
		log "Dialog-Fehler aussen: " & n & " " & m
		return ""
	end try
end run


on zeigen(argv)
	set {txt, kn, std, sek, art, titel, sym} to argv
	set AppleScript's text item delimiters to "|"
	set knoepfe to text items of kn
	set sek to sek as integer
	if sek < 1 then set sek to 86400
	activate
	-- 1. Versuch: mit Symbol und Standardknopf; bei Fehler einfacher nochmal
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
				set r to display dialog (txt as text) buttons {"OK"}
				return ""
			end if
			if gave up of r then return ""
			set b to button returned of r
			repeat with i from 1 to count of knoepfe
				if (item i of knoepfe as text) is (b as text) then return (i as text)
			end repeat
			return ""
		on error m number n
			if n is -128 then return "1"
			log "Dialog Stufe " & stufe & ": " & n & " " & m
		end try
	end repeat
	return ""
end zeigen
