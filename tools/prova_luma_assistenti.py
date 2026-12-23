#!/usr/bin/env python3
"""Aggiunte di Luma e assistenti online."""
import os, sys, tempfile
sys.dont_write_bytecode = True
T = tempfile.mkdtemp()
os.environ.update(XDG_DATA_HOME=T + "/dati", XDG_CONFIG_HOME=T + "/config", SOFIOS_APPLICAZIONI=T + "/sistema")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "live/config/includes.chroot_after_packages/usr/local/lib/sofios"))
import luma_extra as X, assistenti as A, mascotte_comandi as C
errori = 0
def ok(cosa, vero):
    global errori
    print(("ok  " if vero else "NO  ") + cosa); errori += 0 if vero else 1
ok("dove si cambia lo sfondo", X.dove(C.norm("Dove si cambia lo sfondo?")) == ("Sfondo", "kcm_wallpaper"))
ok("cerca un file non e' una domanda sulle impostazioni", X.dove("cerca fattura") is None)
ok("spegni bluetooth, accendi wifi", X.radio("spegni il bluetooth") == ("bluetooth", False) and X.radio(C.norm("accendi il Wi-Fi")) == ("wifi", True))
ok("errore di battitura", X.forse("volme al 40") == "volume al 40" and X.forse("apri firefox", ["firefox"]) is None)
os.makedirs(T + "/sistema"); open(T + "/sistema/sofios-web-claude.desktop", "w").write("[Desktop Entry]\nExec=x\n")
ok("messo dall'installazione: presente", A.presente("claude"))
A.scegli_preferito("claude"); A.togli("claude")
ok("tolto: nascosto e non piu' preferito", not A.presente("claude") and A.preferito() == "")
ok("avviso una volta", not A.avvisato() and (A.segna_avvisato() or A.avvisato()))
print("errori:", errori); sys.exit(1 if errori else 0)
