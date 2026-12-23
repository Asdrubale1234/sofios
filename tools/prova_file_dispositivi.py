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
ok("password solo sul computer", D.cartelle_di("TAB") == dict({f: True for f, _, _ in D.CARTELLE}, **{"sofios-password": False}))
ok("ultima volta", D.ultima_volta() == {"TAB": "23/12 alle 10:15"})
casa = T + "/casa"; os.makedirs(casa + "/.config")
os.environ["XDG_CONFIG_HOME"] = casa + "/.config"
ok("sei cartelle personali", [n for _, n, _ in D.cartelle_personali(casa)] == ["Documenti", "Immagini", "Musica", "Video", "Scrivania", "Scaricati"])
open(casa + "/.config/user-dirs.dirs", "w").write('XDG_DOCUMENTS_DIR="$HOME/Carte"\nXDG_DESKTOP_DIR="$HOME/"\nXDG_MUSIC_DIR="$HOME/Carte/dentro"\n')
pp = {n: p for _, n, p in D.cartelle_personali(casa)}
ok("nome scelto dal computer", pp["Documenti"] == os.path.realpath(casa) + "/Carte")
ok("mai tutta la casa, mai una dentro l'altra", "Scrivania" not in pp and "Musica" not in pp)
D.CARTELLE = (("sofios-note", "Note", "Note"), ("sofios-documenti", "Documenti", casa + "/Carte"))
D.il_mio_codice = lambda: "IO"; messe = {}
def api2(p, metodo="GET", corpo=None):
    if p == "config/folders": return [{"id": "sofios-note"}]
    if p == "config/devices": return [{"deviceID": "IO"}, {"deviceID": "TAB"}]
    messe[p] = corpo
D._api = api2
ok("chi era gia' collegato riceve le cartelle nuove", D.completa() == ["Documenti"] and [d["deviceID"] for d in messe["config/folders/sofios-documenti"]["devices"]] == ["IO", "TAB"])
ok("file a meta' esclusi", "*.part" in open(casa + "/Carte/.stignore").read())
print("errori:", errori); sys.exit(1 if errori else 0)
