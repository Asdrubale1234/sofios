#!/usr/bin/env python3
"""VPN con un nmcli finto."""
import os, sys, tempfile
sys.dont_write_bytecode = True
T = tempfile.mkdtemp()
open(T + "/nmcli", "w").write('''#!/bin/sh
echo "$*" >> %s/chiamate
case "$*" in
  *"show"*) printf 'Casa:802-11-wireless:activated\\nLavoro\\\\: uno:vpn:activated\\nwg:wireguard:\\n' ;;
  *"import"*) echo "Connection 'wg0' (abc) successfully added." ;;
  *"--ask"*) cat > %s/ingresso ;;
esac
''' % (T, T)); os.chmod(T + "/nmcli", 0o755)
os.environ["PATH"] = T + ":" + os.environ["PATH"]
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "live/config/includes.chroot_after_packages/usr/local/lib/sofios"))
import vpn as V
errori = 0
def ok(cosa, vero):
    global errori
    print(("ok  " if vero else "NO  ") + cosa); errori += 0 if vero else 1
ok("solo le VPN, con lo stato", V.elenco() == [("Lavoro: uno", "vpn", True), ("wg", "wireguard", False)])
w = T + "/a.conf"; open(w, "w").write("[Interface]\nPrivateKey = x\n"); o = T + "/b.ovpn"; open(o, "w").write("client\nremote a.example 1194\n")
ok("riconosce i due tipi", V.tipo_del_file(w) == "wireguard" and V.tipo_del_file(o) == "openvpn")
ok("importa e non la accende da sola", V.aggiungi(w) == "wg0" and "connection.autoconnect no" in open(T + "/chiamate").read())
V.accendi("wg0", password="segreta")
ok("la password non e' nel comando", "segreta" not in open(T + "/chiamate").read() and open(T + "/ingresso").read() == "segreta\n")
x = T + "/x.conf"; open(x, "w").write("ciao")
try: V.aggiungi(x); ok("file sbagliato", False)
except ValueError: ok("file sbagliato: lo dice", True)
print("errori:", errori); sys.exit(1 if errori else 0)
