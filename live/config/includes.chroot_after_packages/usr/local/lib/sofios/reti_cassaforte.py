"""Le reti Wi-Fi dentro la Cassaforte Password (cifrata e gia' sincronizzata), per ritrovarle sugli altri computer."""
import os, re, subprocess, tempfile

GRUPPO = "Reti Wi-Fi"

def _nmcli(*a, ingresso=None):
    r = subprocess.run(["nmcli"] + list(a), input=ingresso, capture_output=True, text=True, timeout=60)
    return r.returncode, r.stdout

def _senza_barre(s):
    return s.replace("\\:", ":").replace("\\\\", "\\")

def reti_di_qui():
    """[(nome, password)] delle reti salvate: di casa o senza password (quelle aziendali si saltano)"""
    codice, u = _nmcli("-t", "-f", "UUID,TYPE", "connection", "show")
    fuori = []
    for riga in u.splitlines() if not codice else []:
        uuid, _, tipo = riga.partition(":")
        if tipo != "802-11-wireless": continue
        def leggi(campo):
            return _senza_barre(_nmcli("-s", "-g", campo, "connection", "show", uuid)[1].rstrip("\n"))
        nome, chiave = leggi("802-11-wireless.ssid"), leggi("802-11-wireless-security.key-mgmt")
        if not nome or chiave not in ("", "wpa-psk", "sae"): continue
        password = leggi("802-11-wireless-security.psk") if chiave else ""
        if chiave and not password: continue
        fuori.append((nome, password))
    return fuori

def salva(kp, reti):
    """aggiunge o aggiorna le voci; restituisce quante sono cambiate (la Cassaforte va poi salvata)"""
    gruppo = kp.find_groups(name=GRUPPO, first=True) or kp.add_group(kp.root_group, GRUPPO)
    cambiate = 0
    for nome, password in reti:
        e = next((x for x in gruppo.entries if x.title == nome), None)
        if e is None:
            kp.add_entry(gruppo, nome, "", password); cambiate += 1
        elif (e.password or "") != password:
            e.save_history(); e.password = password; e.touch(modify=True); cambiate += 1
    return cambiate

def aggiungi_qui(kp):
    """mette nel computer le reti della Cassaforte che mancano; restituisce i nomi"""
    gruppo = kp.find_groups(name=GRUPPO, first=True)
    gia = {n for n, _ in reti_di_qui()}
    fatte = []
    for e in gruppo.entries if gruppo else []:
        password = e.password or ""
        if e.title in gia or "\n" in password: continue
        if _nmcli("connection", "add", "type", "wifi", "con-name", e.title, "ssid", e.title)[0]: continue
        if password:
            # la password passa da standard input, non si vede nell'elenco dei processi
            _nmcli("connection", "edit", "id", e.title,
                   ingresso="set wifi-sec.key-mgmt wpa-psk\nset wifi-sec.psk %s\nsave\nquit\n" % password)
        fatte.append(e.title)
    return fatte

GRUPPO_VPN = "VPN"

def salva_vpn(kp, percorso):
    """mette nella Cassaforte il file VPN del fornitore, se e' completo (certificati dentro il file)"""
    with open(percorso, encoding="utf-8", errors="replace") as f: testo = f.read(200000)
    if re.search(r"(?m)^\s*(ca|cert|key|tls-auth|tls-crypt|pkcs12|auth-user-pass)[ \t]+[^\s#;]", testo):
        raise ValueError("Questo file ne richiama altri: scarica dal fornitore la versione con tutto dentro, oppure importalo su ogni computer.")
    nome, est = os.path.splitext(os.path.basename(percorso))
    gruppo = kp.find_groups(name=GRUPPO_VPN, first=True) or kp.add_group(kp.root_group, GRUPPO_VPN)
    e = next((x for x in gruppo.entries if x.title == nome), None)
    if e is None: e = kp.add_entry(gruppo, nome, "", "")
    else: e.save_history()
    e.notes = testo; e.url = est.lower(); e.touch(modify=True)
    return nome

def aggiungi_vpn(kp, vpn):
    gruppo = kp.find_groups(name=GRUPPO_VPN, first=True)
    gia = {n for n, _, _ in vpn.elenco()}; fatte = []
    for e in gruppo.entries if gruppo else []:
        if e.title in gia or e.url not in (".ovpn", ".conf") or "/" in e.title: continue
        with tempfile.TemporaryDirectory() as d:      # cartella leggibile solo da te, sparisce subito
            f = os.path.join(d, e.title + e.url)
            with open(f, "w", encoding="utf-8") as h: h.write(e.notes or "")
            try: vpn.aggiungi(f)
            except ValueError: continue
        fatte.append(e.title)
    return fatte
