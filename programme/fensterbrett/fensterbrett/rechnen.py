"""Rechnen und Umrechnen, ohne Fenster prüfbar"""
from decimal import Decimal, DivisionByZero, InvalidOperation, localcontext

from .kern import _, KOMMA


class Rechenwerk:
    """Rechnet wie ein Taschenrechner: der Reihe nach, ohne Punkt vor Strich, wie der Rechner im Dashboard."""

    def __init__(self):
        self.eingabe, self.wert, self.op, self.neu = "0", None, None, True
        self.zeile = ""                 # die letzte fertige Rechnung, für den Streifen

    def taste(self, t):
        self.zeile = ""
        if t.isdigit():
            if self.neu or self.eingabe == "0":
                self.eingabe, self.neu = t, False
            elif len(self.eingabe) < 14:
                self.eingabe += t
        elif t == ".":
            if self.neu:
                self.eingabe, self.neu = "0.", False
            elif "." not in self.eingabe:
                self.eingabe += "."
        elif t == "C":
            self.__init__()
        elif t == "weg":
            if not self.neu:
                self.eingabe = self.eingabe[:-1] if len(self.eingabe.lstrip("-")) > 1 else "0"
        elif t == "pm":
            if self.zahl():
                self.eingabe = self.eingabe[1:] if self.eingabe.startswith("-") else "-" + self.eingabe
        elif t == "%":
            z = self.zahl()
            # 200 + 10 % = 220
            self.setzen(self.wert * z / 100 if self.op in ("+", "-") and self.wert is not None else z / 100)
            self.neu = False
        elif t in "+-*/=":
            if self.op and not self.neu:
                a, op, b = self.text(self.wert), self.op, self.eingabe
                self.rechnen()
                self.zeile = "%s %s %s = %s" % (a, op, b, self.eingabe)
            self.wert = self.zahl()
            self.op, self.neu = (None if t == "=" else t), True
        return self.eingabe

    def zahl(self):
        try:
            return Decimal(self.eingabe)
        except InvalidOperation:
            return Decimal(0)

    @staticmethod
    def text(z):
        with localcontext() as c:
            c.prec = 12
            z = +(z or Decimal(0))
        s = format(z.normalize(), "f") if z == 0 or Decimal("1e-9") <= abs(z) < Decimal("1e13") else "%.6e" % z
        return "0" if s in ("-0", "") else s

    def setzen(self, z):
        self.eingabe = self.text(z)

    def rechnen(self):
        a, b = self.wert or Decimal(0), self.zahl()
        try:
            self.setzen({"+": a.__add__, "-": a.__sub__, "*": a.__mul__, "/": a.__truediv__}[self.op](b))
        except (DivisionByZero, InvalidOperation):
            self.__init__()
            self.eingabe = "?"


# je Groesse: (Name, Umrechnung in die Grundeinheit); Temperatur eigens
EINHEITEN = [
    (_("Länge"), [("cm", .01), (_("Zoll (″)"), .0254), ("m", 1), (_("Fuß"), .3048), ("km", 1000), (_("Meilen"), 1609.344), ("mm", .001),
                  (_("Yard"), .9144)]),
    (_("Gewicht"), [("kg", 1), (_("Pfund (lb)"), .45359237), ("g", .001), (_("Unzen (oz)"), .028349523125), ("dag", .01), ("t", 1000)]),
    (_("Volumen"), [("l", 1), (_("Tassen (US)"), .2365882365), ("ml", .001), (_("Gallonen (US)"), 3.785411784),
                    (_("Esslöffel"), .015), (_("Teelöffel"), .005)]),
    (_("Temperatur"), [("°C", "c"), ("°F", "f"), ("K", "k")]),
    (_("Tempo"), [("km/h", 1), (_("Meilen/h"), 1.609344), ("m/s", 3.6), (_("Knoten"), 1.852)]),
    (_("Fläche"), [("m²", 1), (_("Fuß²"), .09290304), (_("Hektar"), 1e4), (_("Acre"), 4046.8564224), ("km²", 1e6)]),
    (_("Daten"), [("MB", 1), ("GB", 1000), ("MiB", 1.048576), ("GiB", 1073.741824), ("TB", 1e6), ("KB", .001)]),
    (_("Energie"), [("kcal", 4.1868), ("kJ", 1), ("kWh", 3600), (_("PS·h"), 2647.796)]),
]


def umrechnen(wert, von, nach):
    if isinstance(von, str):
        k = {"c": wert + 273.15, "f": (wert + 459.67) * 5 / 9, "k": wert}[von]
        return {"c": k - 273.15, "f": k * 9 / 5 - 459.67, "k": k}[nach]
    return wert * von / nach


def zahl_text(z):
    s = "%.6g" % z
    if "e" in s:
        s = "%.0f" % z if abs(z) >= 1 else ("%.9f" % z).rstrip("0").rstrip(".")
    return s.replace(".", KOMMA)
