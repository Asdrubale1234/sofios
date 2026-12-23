#!/usr/bin/env python3
"""Impostazioni, programmi e reti Wi-Fi tra computer (con programmi finti)."""
import os, sys, tempfile
sys.dont_write_bytecode = True
T = tempfile.mkdtemp()
os.environ.update(SOFIOS_CARTELLA=T + "/SofiOS", XDG_CONFIG_HOME=T + "/a")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "live/config/includes.chroot_after_packages/usr/local/lib/sofios"))
import impostazioni_sync as S, reti_cassaforte as R
errori = 0
def ok(cosa, vero):
    global errori
    print(("ok  " if vero else "NO  ") + cosa); errori += 0 if vero else 1
def pc(nome, stato):
    os.environ["XDG_CONFIG_HOME"] = T + "/" + nome
    return S.allinea([("scritte", lambda: stato["v"], lambda v: stato.update(v=v))])
a, b = {"v": 10}, {"v": 12}
pc("a", a); ok("il secondo computer prende quello che c'e'", pc("b", b) == ["scritte"] and b["v"] == 10)
b["v"] = 14; pc("b", b); ok("la modifica arriva", pc("a", a) == ["scritte"] and a["v"] == 14)
ok("poi niente si muove", pc("a", a) == [] and pc("b", b) == [])
S.pubblica_programmi({"vlc": {"pacchetto": "vlc", "nome": "VLC"}}, "PC di Luca")
ok("programmi di un altro computer", [x["pacchetto"] for x in S.programmi_altrove({})] == ["vlc"] and S.programmi_altrove({"vlc": {}}) == [])
try:
    from pykeepass import create_database
except ImportError:
    print("salto le reti: manca pykeepass")
else:
    kp = create_database(T + "/c.kdbx", password="prova")
    ok("reti nella cassaforte", R.salva(kp, [("Casa:1", "uno"), ("Bar", "")]) == 2 and R.salva(kp, [("Casa:1", "uno")]) == 0 and R.salva(kp, [("Casa:1", "due")]) == 1)
    comandi = []
    def finto(*x, ingresso=None):
        comandi.append((x, ingresso))
        if x[:4] == ("-t", "-f", "UUID,TYPE", "connection"): return 0, "u1:802-11-wireless\nu2:vpn\n"
        if x[:2] == ("-s", "-g"): return 0, {"802-11-wireless.ssid": "Bar", "802-11-wireless-security.key-mgmt": ""}[x[2]] + "\n"
        return 0, ""
    R._nmcli = finto
    ok("legge le reti di qui", R.reti_di_qui() == [("Bar", "")])
    ok("aggiunge solo quelle che mancano", R.aggiungi_qui(kp) == ["Casa:1"])
    ok("la password non e' nel comando", all("due" not in x for x, _ in comandi) and any("due" in (i or "") for _, i in comandi))
print("errori:", errori); sys.exit(1 if errori else 0)
