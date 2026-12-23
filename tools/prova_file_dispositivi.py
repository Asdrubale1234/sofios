#!/usr/bin/env python3
"""«Manda al tablet», file recuperati e scelta delle cartelle (Syncthing finto)."""
import os, sys, tempfile, time
sys.dont_write_bytecode = True
T = tempfile.mkdtemp()
os.environ.update(SOFIOS_CARTELLA=T + "/SofiOS", XDG_CONFIG_HOME=T + "/config")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "live/config/includes.chroot_after_packages/usr/local/lib/sofios"))
import manda_tablet as M, dispositivi as D
errori = 0
def ok(cosa, vero):
    global errori
    print(("ok  " if vero else "NO  ") + cosa); errori += 0 if vero else 1
f = T + "/lista.txt"; open(f, "w").write("uno")
d = M.manda(f); ok("copiato nella cartella File", open(d).read() == "uno" and d == T + "/SofiOS/File/lista.txt")
open(f, "w").write("due"); os.utime(f, (time.time() + 5,) * 2)
ok("resta aggiornato", M.aggiorna() == [d] and open(d).read() == "due" and M.aggiorna() == [])
g = T + "/altro"; os.mkdir(g); open(g + "/lista.txt", "w").write("x")
ok("stesso nome: non sovrascrive", M.manda(g + "/lista.txt") != d)
os.remove(d); M.aggiorna(); open(f, "w").write("tre"); M.aggiorna()
ok("tolto dal tablet: non torna", not os.path.exists(d))
os.makedirs(T + "/SofiOS/Note/.stversions"); open(T + "/SofiOS/Note/.stversions/n.txt", "w").write("persa")
v = D.cancellati(); ok("si trova il cancellato", [(x[1], x[2]) for x in v] == [("Note", "n.txt")])
r = D.recupera("Note", "n.txt", v[0][3]); r2 = D.recupera("Note", "n.txt", v[0][3])
ok("recuperato senza sovrascrivere", r != r2 and open(r2).read() == "persa")
stato = {fid: {"devices": [{"deviceID": "IO"}, {"deviceID": "TAB"}]} for fid, _, _ in D.CARTELLE}
def api(p, metodo="GET", corpo=None):
    if p == "stats/device": return {"TAB": {"lastSeen": "2026-12-23T10:15:00+01:00"}, "X": {"lastSeen": "1970-01-01T01:00:00+01:00"}}
    fid = p.split("/")[-1]
    if metodo == "PUT": stato[fid] = corpo
    return stato[fid]
D._api = api
D.scegli_cartella("TAB", "sofios-password", False)
ok("password solo sul computer", D.cartelle_di("TAB") == {"sofios-note": True, "sofios-password": False, "sofios-foto": True, "sofios-file": True})
ok("ultima volta", D.ultima_volta() == {"TAB": "23/12 alle 10:15"})
print("errori:", errori); sys.exit(1 if errori else 0)
