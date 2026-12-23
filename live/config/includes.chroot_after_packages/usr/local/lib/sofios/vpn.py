"""VPN di qualsiasi fornitore: si importa il file che da' il fornitore (OpenVPN .ovpn o WireGuard .conf). Fa tutto NetworkManager."""
import os, subprocess

def _nmcli(*a, ingresso=None, attesa=60):
    r = subprocess.run(["nmcli"] + list(a), input=ingresso, capture_output=True, text=True, timeout=attesa, env=dict(os.environ, LC_ALL="C.UTF-8"))
    return r.returncode, (r.stdout + r.stderr) if r.returncode else r.stdout

def _campi(riga):
    fuori, c, i = [], "", 0
    while i < len(riga):
        if riga[i] == "\\" and i + 1 < len(riga): c += riga[i + 1]; i += 2; continue
        if riga[i] == ":": fuori.append(c); c = ""
        else: c += riga[i]
        i += 1
    return fuori + [c]

def elenco():
    """[(nome, tipo, accesa)]"""
    codice, u = _nmcli("-t", "-f", "NAME,TYPE,STATE", "connection", "show")
    if codice:
        return []
    return [(c[0], c[1], c[2] == "activated") for c in map(_campi, u.splitlines()) if len(c) == 3 and c[1] in ("vpn", "wireguard")]

def tipo_del_file(f):
    with open(f, encoding="utf-8", errors="replace") as h:
        t = h.read(200000)
    if "[Interface]" in t and "PrivateKey" in t:
        return "wireguard"
    if any(l.strip().startswith(("remote ", "client")) for l in t.splitlines()):
        return "openvpn"
    return None

def aggiungi(f):
    tipo = tipo_del_file(f)
    if not tipo:
        raise ValueError("Questo non è un file VPN. Scarica dal sito del tuo fornitore il file OpenVPN (.ovpn) o WireGuard (.conf).")
    codice, u = _nmcli("connection", "import", "type", tipo, "file", os.path.abspath(f))
    if codice:
        raise ValueError("Non riesco a importare il file: " + u.strip().splitlines()[-1][:160])
    nome = u.split("'")[1] if u.count("'") >= 2 else None
    if nome:
        _nmcli("connection", "modify", nome, "connection.autoconnect", "no")     # si accende solo quando lo chiedi
        _nmcli("connection", "down", nome)
    return nome

def accendi(nome, utente="", password=""):
    if utente:
        _nmcli("connection", "modify", nome, "+vpn.data", "username=" + utente)
    if password:
        codice, u = _nmcli("--ask", "connection", "up", "id", nome, ingresso=password + "\n")
    else:
        codice, u = _nmcli("connection", "up", "id", nome)
    if codice:
        testo = u.lower()
        raise ValueError("Nome utente o password sbagliati, oppure mancano." if "secret" in testo or "auth" in testo or "login" in testo
                         else "Non si collega: controlla Internet e riprova.")

def spegni(nome):
    _nmcli("connection", "down", "id", nome)

def togli(nome):
    codice, _ = _nmcli("connection", "delete", "id", nome)
    if codice:
        raise ValueError("Non riesco a toglierla.")
