"""Adressen für Einladungen: aus den Kontakten der Konten und aus früheren Terminen"""
import threading

import gi
from gi.repository import GLib

_liste, _wartet = None, []


def holen(daten, fertig):
    """fertig([(Name, Adresse)]) im Hauptfaden; die Kontakte werden einmal gelesen"""
    if _liste is not None:
        fertig(_liste)
        return
    _wartet.append(fertig)
    if len(_wartet) > 1:
        return
    da = {}
    for fach in daten.cache.values():
        for ts in fach.values():
            for t in ts:
                for g in t.gaeste or ():
                    da.setdefault(g[1], g[0] if g[0] != g[1] else "")

    def lauf():
        try:
            gi.require_version("EBook", "1.2")
            gi.require_version("EBookContacts", "1.2")
            from gi.repository import EBook
            for q in daten.registry.list_sources("Address Book"):
                if not daten.registry.check_enabled(q):
                    continue
                try:
                    c = EBook.BookClient.connect_sync(q, 5, None)
                    ok, ks = c.get_contacts_sync('(exists "email")', None)
                except GLib.Error:
                    continue
                for k in ks or []:
                    name = k.get_property("full-name") or ""
                    for f in ("email-1", "email-2", "email-3", "email-4"):
                        m = k.get_property(f)
                        if m and "@" in m:
                            da[m.strip().lower()] = name or da.get(m.strip().lower(), "")
        except (ValueError, ImportError, AttributeError, TypeError):
            pass
        GLib.idle_add(ende)

    def ende():
        global _liste
        _liste = sorted(((n, m) for m, n in da.items()), key=lambda x: (not x[0], x[0].casefold(), x[1]))
        for f in _wartet:
            f(_liste)
        _wartet.clear()
        return False
    threading.Thread(target=lauf, daemon=True).start()
