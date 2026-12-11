#!/usr/bin/python3
# Prueft "boskoop-pflege anpassen" und "entruempeln" ohne root und ohne echtes System (alle Pfade in einem
# Wegwerf-Ordner, systemctl nachgebildet):   python3 programme/abstimmung/pruefen.py
import importlib.machinery, importlib.util, sys, os
sys.dont_write_bytecode = True
l=importlib.machinery.SourceFileLoader("pflege",os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "besser", "boskoop-pflege"))
spec=importlib.util.spec_from_loader("pflege",l); m=importlib.util.module_from_spec(spec); l.exec_module(m)
P=m.firefox_plan
hsw=dict(akku=True,rapl=True,ram=3.8,vp9=False,av1=False)
assert P(hsw)=={"browser.tabs.unloadOnLowMemory":True,"media.av1.enabled":False,"media.mediasource.vp9.enabled":False,"dom.ipc.processCount.webIsolated":2,"browser.sessionhistory.max_total_viewers":2},P(hsw)
skl=dict(akku=True,rapl=True,ram=16,vp9=True,av1=False); assert P(skl)=={"browser.tabs.unloadOnLowMemory":True,"media.av1.enabled":False}
imac=dict(akku=False,rapl=True,ram=8,vp9=False,av1=False); assert "media.mediasource.vp9.enabled" not in P(imac)
c2d=dict(akku=False,rapl=False,ram=2,vp9=None,av1=None); assert P(c2d)=={"browser.tabs.unloadOnLowMemory":True,"dom.ipc.processCount.webIsolated":2,"browser.sessionhistory.max_total_viewers":2},P(c2d)
c2d2=dict(akku=False,rapl=False,ram=2,vp9=False,av1=False); assert P(c2d2)["media.mediasource.vp9.enabled"] is False
# anpassen mit falschen Pfaden
import tempfile, json
t=tempfile.mkdtemp(); m.FF=t+"/ff/policies.json"; m.ANPASSUNG=t+"/var/anp.json"; m.ENTRUEMPELT=t+"/var/ent.json"; m.CHROME_RICHTLINIEN=[t+"/c0/policies"]; m.lauf=lambda *c, timeout=0: (1,"")
os.makedirs(t+"/ff"); json.dump({"policies":{"DNSOverHTTPS":{"Enabled":False,"Locked":True},"Preferences":{"media.av1.enabled":{"Value":True,"Status":"locked"}}}},open(m.FF,"w"))
m.geraet_fakten=lambda: hsw
r=m.anpassen(); d=json.load(open(m.FF))
assert d["policies"]["DNSOverHTTPS"]["Locked"] is True
assert d["policies"]["Preferences"]["media.av1.enabled"]=={"Value":True,"Status":"locked"}   # fremder Wert bleibt
assert d["policies"]["Preferences"]["media.mediasource.vp9.enabled"]=={"Value":False,"Status":"default"}
assert "media.av1.enabled" not in r["firefox"]
m.geraet_fakten=lambda: skl
r=m.anpassen(); d=json.load(open(m.FF))
assert "media.mediasource.vp9.enabled" not in d["policies"]["Preferences"], d   # nach Hardware-Wechsel wieder weg
assert d["policies"]["Preferences"]["media.av1.enabled"]["Status"]=="locked"
print("pflege ok", r)
# vainfo-Auswertung
os.environ["BOSKOOP_TEST_VAINFO"]="      VAProfileH264High               :\tVAEntrypointVLD\n      VAProfileVP9Profile0 : VAEntrypointVLD\n"
l.exec_module(m); g=m.geraet_fakten(); assert g["vp9"] is True and g["av1"] is False, g
os.environ["BOSKOOP_TEST_VAINFO"]="      VAProfileH264High               :\tVAEntrypointVLD\n      VAProfileH264High               :\tVAEntrypointEncSlice\n"
g=m.geraet_fakten(); assert g["vp9"] is False, g; print("vainfo ok", g)
# ---- Chrome, Chromium, Brave
l.exec_module(m)
t=tempfile.mkdtemp(); m.FF=t+"/ff/policies.json"; m.ANPASSUNG=t+"/var/anp.json"; m.ENTRUEMPELT=t+"/var/ent.json"
m.CHROME_RICHTLINIEN=[t+"/chrome/policies", t+"/brave/policies"]; m.CHROME_ORDNER=[t+"/chrome/policies/managed"]
rufe=[]
def falsch(*cmd, timeout=0):
    rufe.append(cmd)
    if cmd[1]=="is-enabled": return (0,"enabled\n") if cmd[2] in ("irqbalance.service","rsyslog.service","ModemManager.service","NetworkManager-wait-online.service") else (1,"not-found\n")
    return 0,""
m.lauf=falsch
assert m.chrome_plan(hsw)==({"HighEfficiencyModeEnabled":True,"BackgroundModeEnabled":False,"MemorySaverModeSavings":2},True)
assert m.chrome_plan(skl)==({"HighEfficiencyModeEnabled":True,"BackgroundModeEnabled":False},True)
assert m.chrome_plan(imac)[1] is False and m.chrome_plan(c2d)[1] is True
# alter Werbeblocker (eigene Datei) wandert in die gemeinsame Datei
os.makedirs(t+"/chrome/policies/managed"); json.dump({"ExtensionSettings":{m.UBOL:m.UBOL_EINTRAG}},open(t+"/chrome/policies/managed/"+m.CHROME_WB,"w"))
assert m.status()["werbeblocker_chrome"] is True
m.geraet_fakten=lambda: hsw
r=m.anpassen()
assert r["entruempelt"] is True and r["chrome"]["h264"] is True
e=json.load(open(t+"/chrome/policies/managed/"+m.CHROME_ERW))["ExtensionSettings"]
assert set(e)=={m.UBOL,m.H264} and e[m.H264]["runtime_allowed_hosts"][0]=="*://*.youtube.com", e
assert not os.path.exists(t+"/chrome/policies/managed/"+m.CHROME_WB)
assert set(json.load(open(t+"/brave/policies/managed/"+m.CHROME_ERW))["ExtensionSettings"])=={m.H264}
assert json.load(open(t+"/chrome/policies/recommended/"+m.CHROME_ABST))["MemorySaverModeSavings"]==2
assert m.status()["werbeblocker_chrome"] is True
m.werbeblocker(False); assert set(m.erw_lesen(t+"/chrome/policies/managed"))=={m.H264}; assert m.status()["werbeblocker_chrome"] is False
m.werbeblocker(True);  assert set(m.erw_lesen(t+"/chrome/policies/managed"))=={m.UBOL,m.H264}
m.geraet_fakten=lambda: imac
r=m.anpassen(); assert r["entruempelt"] is False
assert set(m.erw_lesen(t+"/chrome/policies/managed"))=={m.UBOL} and not os.path.exists(t+"/brave/policies/managed/"+m.CHROME_ERW)
assert "MemorySaverModeSavings" not in json.load(open(t+"/chrome/policies/recommended/"+m.CHROME_ABST))
# ---- entruempeln
ent=json.load(open(m.ENTRUEMPELT)); assert ent["gewollt"] and ent["aus"]==["irqbalance.service","rsyslog.service","ModemManager.service","NetworkManager-wait-online.service"], ent
if os.path.isdir("/run/systemd/system"):
    assert ("systemctl","stop","syslog.socket","rsyslog.service") in rufe, rufe
assert not any(c[:2]==("systemctl","stop") and "NetworkManager-wait-online.service" in c for c in rufe)
st=m.status(); assert st["entruempelt"] is True and len(st["entruempelt_dienste"])==4
rufe.clear(); m.entruempeln(zurueck=True)
assert ("systemctl","enable","rsyslog.service") in rufe and m.status()["entruempelt"] is False and m.status()["entruempelt_dienste"]==[]
rufe.clear(); m.anpassen(); assert not any(c[1]=="disable" for c in rufe)       # wer zurueckgestellt hat, bleibt dabei
m._mobilfunk_da=lambda: True; m._kerne=lambda: 12; rufe.clear(); m.entruempeln()
assert json.load(open(m.ENTRUEMPELT))["aus"]==["rsyslog.service","NetworkManager-wait-online.service"]
print("chrome + entruempeln ok")
