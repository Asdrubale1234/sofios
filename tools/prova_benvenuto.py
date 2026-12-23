#!/usr/bin/env python3
"""Prova della domanda «schermo più caldo la sera» nel Benvenuto, con kreadconfig6/kwriteconfig6 finti."""
import os, runpy, sys, tempfile

RADICE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "live/config/includes.chroot_after_packages")
d = tempfile.mkdtemp()
def finto(nome, corpo):
    p = os.path.join(d, nome); open(p, "w").write("#!/bin/sh\n" + corpo + "\n"); os.chmod(p, 0o755)
finto("kreadconfig6", "exit 0")
finto("kwriteconfig6", f'echo "$@" >> {d}/scritti')
os.environ.update(PATH=d + ":" + os.environ["PATH"], QT_QPA_PLATFORM="offscreen", XDG_CONFIG_HOME=d, SOFIOS_LIVE="0",
                  SOFIOS_LIB=os.path.join(RADICE, "usr/local/lib/sofios"))
os.environ.setdefault("SOFIOS_DATI", os.path.join(RADICE, "usr/share/sofios/benvenuto"))
sys.path.insert(0, os.environ["SOFIOS_LIB"])
from PyQt6.QtCore import QTime
from PyQt6.QtWidgets import QApplication
m = runpy.run_path(os.path.join(RADICE, "usr/local/bin/sofios-benvenuto"), run_name="prova")
app = QApplication(sys.argv)

def scritti():
    p = f"{d}/scritti"
    t = open(p).read() if os.path.exists(p) else ""
    if t: os.remove(p)
    return t

errori = 0
def controlla(cosa, ok):
    global errori; errori += not ok; print("ok " if ok else "NO ", cosa)

w = m["Benvenuto"](); w.close()
controlla("senza spunta non cambia niente", scritti() == "")
w = m["Benvenuto"]()
controlla("orari spenti finché non si attiva", not w.sera.ore[0].isEnabled())
w.sera.si.setChecked(True); w.sera.ore[0].setTime(QTime(22, 30)); w.sera.ore[1].setTime(QTime(6, 15))
if os.environ.get("FOTO"):
    w.show(); app.processEvents(); w.grab().save(os.environ["FOTO"])
w.close(); s = scritti()
controlla("scrive gli orari scelti", "EveningBeginFixed 2230" in s and "MorningBeginFixed 0615" in s)
controlla("accende a orari fissi, senza posizione", "Active true" in s and "Mode Times" in s and "itude" not in s)
w = m["Benvenuto"](); w.sera.si.setChecked(True); w.sera.ore[1].setTime(w.sera.ore[0].time()); w.close()
controlla("orari uguali: non salva", scritti() == "")
print("errori:", errori); sys.exit(1 if errori else 0)
