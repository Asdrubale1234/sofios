"""Le reti Wi-Fi dentro la Cassaforte Password (cifrata e gia' sincronizzata), per ritrovarle sugli altri computer."""
import subprocess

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
