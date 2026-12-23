#!/usr/bin/env python3
"""Prova delle pagine del Benvenuto con comandi finti: Wi-Fi, scritte, chiaro/scuro, copia dei vecchi file, impronta."""
import os, sys, tempfile, runpy
RADICE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "live/config/includes.chroot_after_packages")
d = tempfile.mkdtemp(); casa = os.path.join(d, "casa"); usb = os.path.join(d, "usb"); os.makedirs(casa)
def finto(nome, corpo):
    p = os.path.join(d, nome); open(p, "w").write("#!/bin/sh\n" + corpo + "\n"); os.chmod(p, 0o755)
finto("nmcli", f'''case "$*" in
  *"wifi list"*) printf '*:80:WPA2:Casa\\n :40::Bar\\\\:Sport\\n :90:WPA2:Casa\\n';;
  *"general"*) echo connected;;
  *) echo "$*" >> {d}/chiamate; cat >> {d}/ingresso;; esac''')
for n in ("kwriteconfig6", "dbus-send", "plasma-apply-lookandfeel", "busctl", "kreadconfig6"):
    finto(n, f'echo "$@" >> {d}/{n}.log' + ('; echo "ao 0"' if n == "busctl" else ""))
os.environ.update(PATH=d + ":" + os.environ["PATH"], HOME=casa, XDG_CONFIG_HOME=d + "/conf", XDG_CACHE_HOME=d + "/cache",
                  QT_QPA_PLATFORM="offscreen", SOFIOS_LIVE="0", SOFIOS_LIB=os.path.join(RADICE, "usr/local/lib/sofios"))
os.environ.setdefault("SOFIOS_DATI", os.path.join(RADICE, "usr/share/sofios/benvenuto"))
sys.path.insert(0, os.environ["SOFIOS_LIB"]); sys.dont_write_bytecode = True
import benvenuto_passi as P
errori = 0
def controlla(cosa, ok):
    global errori; errori += not ok; print("ok " if ok else "NO ", cosa)
def letto(n):
    p = os.path.join(d, n); return open(p).read() if os.path.exists(p) else ""

r = P.reti()
controlla("reti: senza doppioni, quella in uso per prima, nomi con i due punti", [x["nome"] for x in r] == ["Casa", "Bar:Sport"] and r[0]["usata"])
controlla("collega: la password non è nel comando", P.collegati("Casa", "segreta") and "segreta" not in letto("chiamate") and "segreta" in letto("ingresso"))
P.imposta_grandezza(12); controlla("scritte grandi", "Inter,12," in letto("kwriteconfig6.log") and "int32:1" in letto("dbus-send.log"))
P.scegli_tema("auto", "0700", "1900"); controlla("automatico salvato", P.tema_auto() == ("0700", "1900"))
q = runpy.run_path(os.path.join(os.environ["SOFIOS_LIB"], "tema-orario"), run_name="prova")["quale"]
controlla("orari", [q("0700", "1900", o) for o in ("0659", "0700", "1859", "1900")] == ["scuro", "chiaro", "chiaro", "scuro"])
controlla("orari a cavallo di mezzanotte", q("2000", "0600", "0100") == "chiaro" and q("2000", "0600", "1200") == "scuro")
P.scegli_tema("scuro"); controlla("scelta a mano spegne l'automatico", P.tema_auto() is None and "org.sofios.desktop" in letto("plasma-apply-lookandfeel.log"))

for p, x in (("Documents/a.txt", "uno"), ("Pictures/mare.jpg", "foto"), ("Documents/desktop.ini", "x")):
    os.makedirs(os.path.dirname(os.path.join(usb, p)), exist_ok=True); open(os.path.join(usb, p), "w").write(x)
os.symlink("/etc/passwd", os.path.join(usb, "Documents/collegamento"))
dest = os.path.join(casa, "Documenti", "Dal vecchio computer")
controlla("copia: due file, niente collegamenti", P.copia(usb, casa) == (2, 0) and sorted(os.listdir(dest)) == ["a.txt"])
open(os.path.join(dest, "a.txt"), "w").write("mio, cambiato")
P.copia(usb, casa); controlla("seconda copia: non sovrascrive", open(os.path.join(dest, "a.txt")).read() == "mio, cambiato" and "a (2).txt" in os.listdir(dest))
for sbagliata in (casa, d):
    try: P.copia(sbagliata, casa); controlla("cartella del computer rifiutata", False)
    except ValueError: controlla("cartella del computer rifiutata", True)
controlla("senza lettore niente impronta", not P.c_e_impronta())

from PyQt6.QtWidgets import QApplication
m = runpy.run_path(os.path.join(RADICE, "usr/local/bin/sofios-benvenuto"), run_name="prova")
app = QApplication(sys.argv)
w = m["Benvenuto"](); w.show()
for i in range(len(w.nomi)): w.mostra(i); app.processEvents()
controlla("sei pagine senza lettore", len(w.nomi) == 6 and w.avanti.text() == "Inizia")
w.close()
print("errori:", errori); sys.exit(1 if errori else 0)
