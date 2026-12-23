#!/usr/bin/env python3
"""Avviso prima di installare e motivo se fallisce."""
import os, sys, tempfile
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "live/config/includes.chroot_after_packages/usr/local/lib/sofios"))
import installa_controlli as C
errori = 0
def ok(cosa, vero):
    global errori
    print(("ok  " if vero else "NO  ") + cosa); errori += 0 if vero else 1
d = [{"type": "disk", "size": 512e9, "rm": False, "model": "SSD", "children": [{"fstype": "vfat", "size": 3e8}, {"fstype": "BitLocker", "size": 4e11}]},
     {"type": "disk", "size": 16e9, "rm": True, "model": "Chiavetta", "children": []}]
w, b, f = C.analizza(d)
ok("Windows con BitLocker, chiavetta ignorata", w and b and len(f) == 1 and "BitLocker" in f[0])
ok("disco vuoto: niente Windows", C.analizza([{"type": "disk", "size": 5e11, "rm": False, "model": "X"}])[:2] == (False, False))
log = "username: mario\nERROR: grub-install failed\n/home/mario/x\nInstallation failed"
ok("fallita e motivo", C.fallita(log) and "avvia" in C.motivo(log) and not C.fallita("All jobs done"))
ok("rapporto senza nomi", "mario" not in C.pulisci(log))
casa = tempfile.mkdtemp(); p, chiavetta = C.salva_rapporto(log, ["/non/esiste"], casa)
ok("senza chiavetta va in Documenti", p.startswith(casa + "/Documenti/") and not chiavetta)
print("errori:", errori); sys.exit(1 if errori else 0)
