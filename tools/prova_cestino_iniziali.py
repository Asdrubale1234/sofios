#!/usr/bin/env python3
"""Cestino di 30 giorni e iniziali."""
import datetime, importlib.machinery, importlib.util, os, sys, tempfile
sys.dont_write_bytecode = True
B = os.path.join(os.path.dirname(__file__), "..", "live/config/includes.chroot_after_packages/usr/local/lib/sofios/")
def carica(n):
    l = importlib.machinery.SourceFileLoader(n.replace("-", "_"), B + n)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(l.name, l)); l.exec_module(m); return m
C, I = carica("cestino-30"), carica("iniziali")
errori = 0
def ok(cosa, vero):
    global errori
    print(("ok  " if vero else "NO  ") + cosa); errori += 0 if vero else 1
d = tempfile.mkdtemp(); os.makedirs(d + "/files/cartella"); os.makedirs(d + "/info")
open(d + "/files/nuovo", "w").close(); open(d + "/files/senzadata", "w").close()
for n, giorni in (("cartella", 40), ("nuovo", 3)):
    q = (datetime.datetime.now() - datetime.timedelta(days=giorni)).isoformat(timespec="seconds")
    open(d + "/info/%s.trashinfo" % n, "w").write("[Trash Info]\nPath=/x/%s%%20y\nDeletionDate=%s\n" % (n, q))
open(d + "/info/senzadata.trashinfo", "w").write("boh")
ok("toglie solo il vecchio", C.svuota(d) == 1 and sorted(os.listdir(d + "/files")) == ["nuovo", "senzadata"])
ok("iniziali", I.iniziali("Mario De Rossi") == "MR" and I.iniziali("luca") == "L" and I.iniziali("") == "?")
print("errori:", errori); sys.exit(1 if errori else 0)
