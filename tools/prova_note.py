#!/usr/bin/env python3
"""Prova cestino, versioni, caselle, fissate e promemoria delle Note."""
import os, sys, tempfile, time
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "live/config/includes.chroot_after_packages/usr/local/lib/sofios"))
import note_motore as M
errori = 0
def ok(cosa, vero):
    global errori
    print(("ok  " if vero else "NO  ") + cosa)
    errori += 0 if vero else 1
d = tempfile.mkdtemp()
p = os.path.join(d, "a.txt")
open(p, "w").write("Spesa\nlatte")
M.fissa(d, "a.txt", True); ok("fissata", "a.txt" in M.fissate(d))
ok("versione messa da parte", M.conserva_versione(d, p, "uno", ora=1000))
ok("non troppo spesso", not M.conserva_versione(d, p, "due", ora=1100))
ok("dopo 10 minuti si'", M.conserva_versione(d, p, "due", ora=1700) and len(M.versioni(d, p)) == 2)
ok("casella e spunta", M.casella("latte") == "☐ latte" and M.spunta("☐ latte") == "☑ latte" and M.casella("☑ latte") == "latte")
M.metti_promemoria(d, "a.txt", 5000)
ok("promemoria non ancora", M.scaduti(d, ora=4000) == [])
ok("promemoria arrivato, una volta sola", M.scaduti(d, ora=5001) == [("a.txt", "Spesa")] and M.scaduti(d, ora=5002) == [])
c = M.nel_cestino(d, p); ok("nel cestino", not os.path.exists(p) and M.cestino(d) == [c])
ok("dopo 29 giorni resta", M.svuota_vecchie(d, ora=time.time() + 29 * 86400) == 0)
r = M.ripristina(d, c); ok("ripristinata", os.path.exists(r))
M.nel_cestino(d, r); ok("dopo 31 giorni sparisce", M.svuota_vecchie(d, ora=time.time() + 31 * 86400) == 1)
print("errori:", errori)
sys.exit(1 if errori else 0)
