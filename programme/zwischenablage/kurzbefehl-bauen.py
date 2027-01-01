#!/usr/bin/env python3
"""Baut den Kurzbefehl "An boskoop kopieren" fuers iPhone (unsigniert): Zwischenablage lesen, an diesen Mac schicken,
Antwort als Mitteilung zeigen. Die Adresse (mit Schluessel) fragt das iPhone beim Hinzufuegen, sie steht nie hier drin.
iOS nimmt nur signierte Kurzbefehle; das Signieren geht nur an einem Mac mit macOS 12 oder neuer:

  python3 programme/zwischenablage/kurzbefehl-bauen.py ORDNER
  shortcuts sign --mode anyone --input "ORDNER/An boskoop kopieren.shortcut" --output kurzbefehl-de.shortcut
  shortcuts sign --mode anyone --input "ORDNER/Copy to boskoop.shortcut" --output kurzbefehl-en.shortcut
"""
import os
import plistlib
import sys

ADRESSE, ABLAGE, ANTWORT = ("B05C0000-0001-4000-8000-000000000001", "B05C0000-0002-4000-8000-000000000002",
                            "B05C0000-0003-4000-8000-000000000003")
TEXTE = {"An boskoop kopieren": ("Adresse von der Einrichten-Seite einsetzen", "Adresse", "Zwischenablage", "Antwort"),
         "Copy to boskoop": ("Paste the address from the setup page", "Address", "Clipboard", "Response")}


def ausgabe(uuid, name):
    return {"Value": {"string": "\ufffc", "attachmentsByRange": {"{0, 1}": {
        "Type": "ActionOutput", "OutputUUID": uuid, "OutputName": name}}}, "WFSerializationType": "WFTextTokenString"}


def fester_text(t):
    return {"Value": {"string": t}, "WFSerializationType": "WFTextTokenString"}


def kurzbefehl(frage, adresse, ablage, antwort):
    def tat(art, **werte):
        return {"WFWorkflowActionIdentifier": "is.workflow.actions." + art, "WFWorkflowActionParameters": werte}
    return {
        "WFWorkflowClientVersion": "2607.0.3", "WFWorkflowMinimumClientVersion": 900,
        "WFWorkflowMinimumClientVersionString": "900", "WFWorkflowHasOutputFallback": False,
        "WFWorkflowHasShortcutInputVariables": False, "WFWorkflowTypes": [], "WFQuickActionSurfaces": [],
        "WFWorkflowInputContentItemClasses": [], "WFWorkflowOutputContentItemClasses": [],
        "WFWorkflowIcon": {"WFWorkflowIconStartColor": 4251333119, "WFWorkflowIconGlyphNumber": 61440},
        "WFWorkflowImportQuestions": [{"ActionIndex": 0, "Category": "Parameter", "DefaultValue": "",
                                       "ParameterKey": "WFTextActionText", "Text": frage}],
        "WFWorkflowActions": [
            tat("gettext", UUID=ADRESSE, CustomOutputName=adresse, WFTextActionText=""),
            tat("getclipboard", UUID=ABLAGE, CustomOutputName=ablage),
            tat("downloadurl", UUID=ANTWORT, CustomOutputName=antwort, WFURL=ausgabe(ADRESSE, adresse),
                ShowHeaders=False, WFHTTPMethod="POST", WFHTTPBodyType="JSON",
                WFJSONValues={"Value": {"WFDictionaryFieldValueItems": [
                    {"WFItemType": 0, "WFKey": fester_text("text"), "WFValue": ausgabe(ABLAGE, ablage)}]},
                    "WFSerializationType": "WFDictionaryFieldValue"}),
            tat("notification", WFNotificationActionBody=ausgabe(ANTWORT, antwort), WFNotificationActionSound=False),
        ]}


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    for name, texte in TEXTE.items():
        with open(os.path.join(sys.argv[1], name + ".shortcut"), "wb") as f:
            plistlib.dump(kurzbefehl(*texte), f)
