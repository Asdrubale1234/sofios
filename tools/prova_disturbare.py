#!/usr/bin/env python3
"""Prova di «Non disturbare»: regole, scritture in KDE (kwriteconfig6 finto), monitor D-Bus vero e finestra."""
import datetime as dt, json, os, runpy, subprocess, sys, tempfile, time

RADICE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "live/config/includes.chroot_after_packages")
d = tempfile.mkdtemp()
p = os.path.join(d, "kwriteconfig6"); open(p, "w").write(f'#!/bin/sh\necho "$@" >> {d}/scritti\n'); os.chmod(p, 0o755)
os.environ.update(PATH=d + ":" + os.environ["PATH"], XDG_CONFIG_HOME=d, XDG_STATE_HOME=d, QT_QPA_PLATFORM="offscreen",
                  SOFIOS_LIB=os.path.join(RADICE, "usr/local/lib/sofios"))
sys.path.insert(0, os.environ["SOFIOS_LIB"])
import disturbare as D

errori = 0
def controlla(cosa, ok):
    global errori; errori += not ok; print("ok " if ok else "NO ", cosa)
def scritti():
    f = f"{d}/scritti"; t = open(f).read() if os.path.exists(f) else ""
    if t: os.remove(f)
    return t
def alle(h, m=0): return dt.datetime(2027, 3, 10, h, m)

c = D.leggi()
controlla("spento di partenza", not D.attivo(c, alle(3)) and not D.applica(c, alle(3)) and scritti() == "")
c["orario"] = {"si": True, "dalle": "23:00", "alle": "07:00"}
controlla("orario a cavallo della mezzanotte", D.attivo(c, alle(23)) and D.attivo(c, alle(6, 59)) and not D.attivo(c, alle(7)) and not D.attivo(c, alle(12)))
c["persone"] = [{"nome": "Mario Rossi", "si": True}, {"nome": "Ada", "si": True, "dalle": "06:00", "alle": "07:00"}]
c["applicazioni"] = [{"id": "thunderbird", "nome": "Posta", "si": True, "dalle": "06:00", "alle": "07:00"}, {"id": "firefox-esr", "nome": "Browser", "si": False}]
D.applica(c, alle(23, 30)); s = scritti()
controlla("attiva fino alle 7 del giorno dopo", "Until 2027,3,11,7,0,0" in s and "thunderbird" not in s and "firefox" not in s)
D.applica(c, alle(23, 31)); controlla("non riscrive se non cambia", scritti() == "")
D.applica(c, dt.datetime(2027, 3, 11, 6, 30)); s = scritti()
controlla("applicazione ammessa nel suo orario", "thunderbird --key ShowPopupsInDndMode true" in s)
D.applica(c, dt.datetime(2027, 3, 11, 8, 0)); s = scritti()
controlla("alla fine toglie solo ciò che aveva messo", "Until --delete" in s and "thunderbird --key ShowPopupsInDndMode --delete" in s)
controlla("persona: nome intero nel titolo", D.persona_nel_titolo(c, "Nuovo messaggio da MARIO ROSSI", alle(2)) == "Mario Rossi")
controlla("persona: non un pezzo di parola", D.persona_nel_titolo(c, "Adagio", alle(6, 30)) is None)
controlla("persona con orario", D.persona_nel_titolo(c, "Ada", alle(6, 30)) == "Ada" and D.persona_nel_titolo(c, "Ada", alle(2)) is None)

S = runpy.run_path(os.path.join(RADICE, "usr/local/lib/sofios/disturbare-servizio"), run_name="prova")
c["adesso"] = True
prova = f"""
import subprocess, time, json
m = subprocess.Popen({S['MONITOR']!r}, stdout=open({d!r} + '/monitor', 'w')); time.sleep(1)
for titolo, u in (('Mario Rossi', 1), ('Sconosciuto', 1)):
    subprocess.run(['busctl','--user','call','--','org.freedesktop.Notifications','/org/freedesktop/Notifications','org.freedesktop.Notifications','Notify',
      'susssasa{{sv}}i','x','0','',titolo,'ciao','0','1','urgency','y',str(u),'-1'], capture_output=True)
time.sleep(1); m.terminate()
"""
subprocess.run(["dbus-run-session", "--", sys.executable, "-c", prova], timeout=40)
righe = open(d + "/monitor").read().splitlines()
blocchi = list(S["messaggi"](x + "\n" for x in righe))
passati = [r for r in (S["da_far_passare"](x, c, alle(12)) for x in blocchi) if r]
controlla(f"dal monitor D-Bus vero passa solo la persona scelta ({len(blocchi)} avvisi letti)", passati == [("Mario Rossi", "ciao")])

from PyQt6.QtCore import QTime
from PyQt6.QtWidgets import QApplication, QCheckBox
D.salva(c)
A = runpy.run_path(os.path.join(RADICE, "usr/local/bin/sofios-nondisturbare"), run_name="prova")
app = QApplication(sys.argv)
if os.environ.get("SCURO"):
    from PyQt6.QtGui import QPalette, QColor
    app.setStyle("Fusion"); pal = QPalette()
    for r, col in (("Window", "#1c1c1e"), ("Base", "#2c2c2e"), ("Button", "#3a3a3c"), ("WindowText", "#f2f2f7"), ("Text", "#f2f2f7"), ("ButtonText", "#f2f2f7")):
        pal.setColor(getattr(QPalette.ColorRole, r), QColor(col))
    app.setPalette(pal)
A["CARTELLE"] = ()
w = A["Finestra"](); w.show(); app.processEvents()
righe = w.findChildren(A["Riga"])
righe[0].quando.setCurrentIndex(1); righe[0].dalle.setTime(QTime(10, 0))
controlla("orario per persona salvato", D.leggi()["persone"][0].get("dalle") == "10:00")
righe[0].quando.setCurrentIndex(0)
controlla("«Sempre» toglie l'orario", "dalle" not in D.leggi()["persone"][0])
righe[0].quando.setCurrentIndex(1)
w.cambia_adesso(); controlla("il tasto spegne", not D.leggi()["adesso"])
w.cambia_adesso()
if os.environ.get("FOTO"):
    app.processEvents(); w.grab().save(os.environ["FOTO"])
print("errori:", errori); sys.exit(1 if errori else 0)
