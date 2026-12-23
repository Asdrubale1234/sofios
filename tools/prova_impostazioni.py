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
import preferiti_sync as F
def br(nome, elenco, t):
    os.environ["XDG_CONFIG_HOME"] = T + "/" + nome
    return F.allinea(elenco, nome, t)
x = {"c": ["toolbar_____"], "u": "https://a.it", "t": "A"}
br("p1", [x], 1); ok("il preferito arriva", br("p2", [], 2) == ([x], []))
br("p2", [x], 3); br("p2", [], 4); ok("tolto di la', tolto di qua", br("p1", [x], 5)[1] == [{"c": x["c"], "u": x["u"]}])
br("p1", [], 6); ok("rimesso: torna", br("p1", [x], 7) == ([], []) and br("p2", [], 8)[0] == [x])
os.environ["XDG_CONFIG_HOME"] = T + "/s1"; os.makedirs(T + "/s1")
open(T + "/s1/kglobalshortcutsrc", "w").write("[kwin]\n_k_friendly_name=KWin\nChiudi=Alt+F4,Alt+F4,Chiudi\n"); S.allinea_scorciatoie()
os.environ["XDG_CONFIG_HOME"] = T + "/s2"; os.makedirs(T + "/s2")
open(T + "/s2/kglobalshortcutsrc", "w").write("[kwin]\nChiudi=Meta+Q,Alt+F4,Chiudi\n"); S.allinea_scorciatoie(); S.allinea_scorciatoie()
ok("scorciatoia in attesa dell'accesso", "Meta+Q" in open(T + "/s2/kglobalshortcutsrc").read())
S.applica_scorciatoie(); S.allinea_scorciatoie()
ok("applicata all'accesso", "Chiudi=Alt+F4," in open(T + "/s2/kglobalshortcutsrc").read() and "Alt+F4" in open(T + "/SofiOS/Impostazioni/scorciatoie.json").read() and "Meta+Q" not in open(T + "/SofiOS/Impostazioni/scorciatoie.json").read())
try:
    from pykeepass import create_database
except ImportError:
    pass
else:
    kp = create_database(T + "/v.kdbx", password="prova")
    open(T + "/casa.ovpn", "w").write("client\nremote x 1194\nauth-user-pass\n<ca>\nA\n</ca>\n")
    open(T + "/rotto.ovpn", "w").write("client\nca ca.crt\n")
    R.salva_vpn(kp, T + "/casa.ovpn")
    try: R.salva_vpn(kp, T + "/rotto.ovpn"); no = False
    except ValueError: no = True
    ok("VPN: solo file completi", no)
    viste = []
    class V:
        elenco = staticmethod(lambda: [])
        aggiungi = staticmethod(lambda f: viste.append((os.path.basename(f), open(f).read()[:6])))
    ok("VPN rimessa da un file temporaneo", R.aggiungi_vpn(kp, V) == ["casa"] and viste == [("casa.ovpn", "client")])
print("errori:", errori); sys.exit(1 if errori else 0)
