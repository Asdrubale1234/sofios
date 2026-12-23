#!/usr/bin/env python3
"""SoStore: motivo degli errori e scritta dello spazio."""
import os, sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "live/config/includes.chroot_after_packages/usr/local/lib/sofios"))
import store_coda as C
errori = 0
def ok(cosa, vero):
    global errori
    print(("ok  " if vero else "NO  ") + cosa); errori += 0 if vero else 1
ok("spazio", "spazio" in C.motivo("E: You don't have enough free space in /var"))
ok("internet", "Internet" in C.motivo("Fatal error: Cannot download packages"))
ok("altro: si vede il motivo vero", C.motivo("Percentage: 10\nFatal error: pacchetto rotto").endswith("pacchetto rotto"))
ok("peso", C.scritta_peso(1_250_000_000) == "1,2 GB" or C.scritta_peso(1_250_000_000) == "1,3 GB")
ok("peso piccolo", C.scritta_peso(5_400_000) == "5 MB" and C.scritta_peso(0) == "")
print("errori:", errori); sys.exit(1 if errori else 0)
