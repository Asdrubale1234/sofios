"""Collegamento dei dispositivi e sincronizzazione della cartella SofiOS, sulla sola rete di casa.
Sotto c'e' Syncthing (programma aperto, dati cifrati, nessun server nostro): all'utente non compare mai il suo nome.
Impostazioni fisse: niente scoperta globale, niente relay, niente attraversamento del router, niente statistiche d'uso, niente aggiornamenti da soli."""
import json, os, re, shutil, subprocess, urllib.request, urllib.error, xml.etree.ElementTree as ET
import cartella_sofios as CS

CASA = os.environ.get("SOFIOS_SYNC_CASA", os.path.expanduser("~/.config/sofios/sincronizza"))
PORTA = os.environ.get("SOFIOS_SYNC_PORTA", "8385")
INDIRIZZO = "127.0.0.1:" + PORTA
NOME_FILE = os.path.expanduser("~/.config/sofios/dispositivo.json")
CESTINO_GIORNI = "30"
# gli identificatori delle cartelle devono essere uguali su tutti i dispositivi
CARTELLE = (("sofios-note", "Note", "Note"), ("sofios-password", "Password", "Password"), ("sofios-foto", "Foto", "Foto"), ("sofios-file", "File", "File"),
            ("sofios-impostazioni", "Impostazioni", "Impostazioni"))

# le cartelle personali (Luca, 23/12: la sincronizzazione vale su tutto). (identificatore, nome, chiave XDG, nome se non scritto)
PERSONALI = (("sofios-documenti", "Documenti", "DOCUMENTS", "Documenti"), ("sofios-immagini", "Immagini", "PICTURES", "Immagini"),
             ("sofios-musica", "Musica", "MUSIC", "Musica"), ("sofios-video", "Video", "VIDEOS", "Video"),
             ("sofios-scrivania", "Scrivania", "DESKTOP", "Scrivania"), ("sofios-scaricati", "Scaricati", "DOWNLOAD", "Scaricati"))
IGNORA_PERSONALI = "// file lasciati a meta': non si sincronizzano\n*.tmp\n*.part\n*.crdownload\n"

def cartelle_personali(casa=None):
    """[(identificatore, nome, percorso)] delle cartelle personali. Se una coincide con la cartella personale intera,
    la contiene, sta dentro SofiOS o dentro un'altra gia' presa, si salta: non si manda mai in giro tutta la casa."""
    casa = os.path.realpath(casa or os.path.expanduser("~"))
    conf = os.environ.get("XDG_CONFIG_HOME") or os.path.join(casa, ".config")
    scritte = {}
    try:
        with open(os.path.join(conf, "user-dirs.dirs"), encoding="utf-8") as f:
            for riga in f:
                m = re.match(r'XDG_(\w+)_DIR="(.*)"', riga.strip())
                if m: scritte[m.group(1)] = m.group(2).replace("$HOME", casa)
    except OSError: pass
    sofios = os.path.realpath(CS.BASE); prese = []; fuori = []
    def dentro(a, b): return a == b or a.startswith(b.rstrip(os.sep) + os.sep)
    for fid, nome, chiave, predefinito in PERSONALI:
        p = os.path.realpath(scritte.get(chiave) or os.path.join(casa, predefinito))
        if dentro(casa, p) or dentro(p, sofios) or dentro(sofios, p) or any(dentro(p, q) or dentro(q, p) for q in prese): continue
        prese.append(p); fuori.append((fid, nome, p))
    return fuori

# per le personali il terzo campo e' il percorso intero: os.path.join(CS.BASE, percorso) lo lascia com'e'
CARTELLE = CARTELLE + tuple(cartelle_personali())

def _crea_cartella(percorso, personale):
    try:
        os.makedirs(percorso, exist_ok=True)
        p = os.path.join(percorso, ".stignore")
        if personale and not os.path.exists(p):
            with open(p, "w", encoding="utf-8") as f: f.write(IGNORA_PERSONALI)
    except OSError: pass

def nome_dispositivo():
    try: return json.load(open(NOME_FILE, encoding="utf-8"))["nome"]
    except Exception: return "PC di " + (os.environ.get("USER") or "casa").capitalize()

def salva_nome(nome):
    os.makedirs(os.path.dirname(NOME_FILE), exist_ok=True)
    json.dump({"nome": nome.strip()}, open(NOME_FILE, "w", encoding="utf-8"), ensure_ascii=False)

def _programma():
    return os.environ.get("SOFIOS_SYNC_BIN", "syncthing")

def prepara():
    """crea la configurazione la prima volta (chiavi, impostazioni di sola rete di casa, cartelle con cestino a 30 giorni)"""
    CS.prepara(); os.makedirs(CASA, mode=0o700, exist_ok=True)
    conf = os.path.join(CASA, "config.xml")
    if not os.path.exists(conf):
        subprocess.run([_programma(), "generate", "--home=" + CASA, "--no-default-folder"], capture_output=True, timeout=120, check=True)
    t = ET.parse(conf); r = t.getroot(); o = r.find("options"); g = r.find("gui")
    def imposta(nodo, nome, valore):
        x = nodo.find(nome)
        if x is None: x = ET.SubElement(nodo, nome)
        x.text = valore
    for k, v in (("globalAnnounceEnabled", "false"), ("relaysEnabled", "false"), ("natEnabled", "false"), ("localAnnounceEnabled", "true"),
                 ("urAccepted", "-1"), ("urSeen", "3"), ("autoUpgradeIntervalH", "0"), ("startBrowser", "false"), ("crashReportingEnabled", "false")):
        imposta(o, k, v)
    g.set("tls", "false"); imposta(g, "address", INDIRIZZO)
    mio = r.find("device").get("id")
    d0 = r.find("device"); d0.set("name", nome_dispositivo())
    for fid, nome, sotto in CARTELLE:
        _crea_cartella(os.path.join(CS.BASE, sotto), os.path.isabs(sotto))
        f = next((x for x in r.findall("folder") if x.get("id") == fid), None)
        if f is None:
            f = ET.SubElement(r, "folder", {"id": fid, "label": nome, "path": os.path.join(CS.BASE, sotto), "type": "sendreceive", "fsWatcherEnabled": "true", "fsWatcherDelayS": "5"})
            ET.SubElement(f, "device", {"id": mio})
            v = ET.SubElement(f, "versioning", {"type": "trashcan"}); ET.SubElement(v, "param", {"key": "cleanoutDays", "val": CESTINO_GIORNI})
    ET.indent(t); t.write(conf, encoding="utf-8", xml_declaration=True); os.chmod(conf, 0o600)
    return mio

def _chiave():
    return ET.parse(os.path.join(CASA, "config.xml")).getroot().find("gui").findtext("apikey")

def _api(percorso, metodo="GET", corpo=None):
    rq = urllib.request.Request("http://%s/rest/%s" % (INDIRIZZO, percorso), method=metodo, headers={"X-API-Key": _chiave(), "Content-Type": "application/json"},
                                data=None if corpo is None else json.dumps(corpo).encode())
    with urllib.request.urlopen(rq, timeout=5) as r:
        t = r.read().decode(); return json.loads(t) if t.strip() else {}

def acceso():
    try: _api("system/ping"); return True
    except Exception: return False

def avvia():
    prepara()
    subprocess.run(["systemctl", "--user", "enable", "--now", "sofios-sincronizza.service"], capture_output=True)

def ferma():
    subprocess.run(["systemctl", "--user", "disable", "--now", "sofios-sincronizza.service"], capture_output=True)

def il_mio_codice():
    return ET.parse(os.path.join(CASA, "config.xml")).getroot().find("device").get("id")

def valido(codice):
    return bool(re.fullmatch(r"([A-Z2-7]{7}-){7}[A-Z2-7]{7}", (codice or "").strip().upper()))

def collegati():
    """[(codice, nome, stato)] stato: 'collegato' | 'non in casa'"""
    mio = il_mio_codice(); conf = _api("config/devices"); conn = _api("system/connections").get("connections", {})
    return [(d["deviceID"], d.get("name") or d["deviceID"][:7], "collegato" if conn.get(d["deviceID"], {}).get("connected") else "non in casa") for d in conf if d["deviceID"] != mio]

def in_attesa():
    """dispositivi che hanno chiesto di collegarsi e aspettano il tuo ok: [(codice, nome)]"""
    try: p = _api("cluster/pending/devices")
    except Exception: return []
    return [(k, (v or {}).get("name") or k[:7]) for k, v in p.items()]

def completa():
    """a sincronizzazione gia' accesa, aggiunge le cartelle che mancano e le da' ai dispositivi di cui ci si fida;
    restituisce i nomi di quelle aggiunte"""
    gia = {f["id"] for f in _api("config/folders")}
    mio = il_mio_codice(); altri = [d["deviceID"] for d in _api("config/devices") if d["deviceID"] != mio]
    aggiunte = []
    for fid, nome, sotto in CARTELLE:
        if fid in gia: continue
        percorso = os.path.join(CS.BASE, sotto)
        _crea_cartella(percorso, os.path.isabs(sotto))
        _api("config/folders/" + fid, "PUT", {"id": fid, "label": nome, "path": percorso, "type": "sendreceive", "fsWatcherEnabled": True, "fsWatcherDelayS": 5,
             "devices": [{"deviceID": c} for c in [mio] + altri], "versioning": {"type": "trashcan", "params": {"cleanoutDays": CESTINO_GIORNI}}})
        aggiunte.append(nome)
    return aggiunte

def fidati(codice, nome):
    """approva un dispositivo e gli condivide le cartelle SofiOS"""
    codice = codice.strip().upper()
    _api("config/devices/" + codice, "PUT", {"deviceID": codice, "name": nome or codice[:7], "addresses": ["dynamic"], "autoAcceptFolders": False})
    for fid, _, _ in CARTELLE:
        f = _api("config/folders/" + fid)
        if not any(d["deviceID"] == codice for d in f["devices"]):
            f["devices"].append({"deviceID": codice, "introducedBy": "", "encryptionPassword": ""}); _api("config/folders/" + fid, "PUT", f)

def rimuovi(codice):
    for fid, _, _ in CARTELLE:
        f = _api("config/folders/" + fid); f["devices"] = [d for d in f["devices"] if d["deviceID"] != codice]; _api("config/folders/" + fid, "PUT", f)
    _api("config/devices/" + codice, "DELETE")

def sincronizzato():
    """percentuale media di completamento verso i dispositivi collegati, o None"""
    try:
        tot = []
        for cod, _, st in collegati():
            if st != "collegato": continue
            for fid, _, _ in CARTELLE: tot.append(_api("db/completion?device=%s&folder=%s" % (cod, fid)).get("completion", 100))
        return sum(tot) / len(tot) if tot else None
    except Exception: return None

def ultima_volta():
    """{codice: "23/12 alle 10:15"} dell'ultima volta che ogni dispositivo si e' visto"""
    fuori = {}
    for k, v in _api("stats/device").items():
        m = re.match(r"(\d{4})-(\d\d)-(\d\d)T(\d\d:\d\d)", (v or {}).get("lastSeen", ""))
        if m and m.group(1) > "2000": fuori[k] = "%s/%s alle %s" % (m.group(3), m.group(2), m.group(4))
    return fuori

def spiega_errore(errore):
    e = errore.lower()
    if "no space" in e or "insufficient space" in e: return "non c'è abbastanza spazio"
    if "permission denied" in e: return "manca il permesso di leggerlo o scriverlo"
    if "name too long" in e: return "il nome è troppo lungo"
    if "invalid" in e and ("name" in e or "character" in e): return "il nome ha caratteri che l'altro dispositivo non accetta"
    if "in use" in e or "busy" in e: return "è aperto da un altro programma"
    return errore[:120]

def non_passati():
    """[(cartella, file, perche')] i file che non riescono a passare"""
    fuori = []
    for fid, nome, _ in CARTELLE:
        for x in (_api("folder/errors?folder=" + fid).get("errors") or []):
            fuori.append((nome, x.get("path", ""), spiega_errore(x.get("error", ""))))
    return fuori

def cancellati():
    """[(quando, cartella, percorso dentro la cartella, file conservato)] cancellati o sostituiti negli ultimi 30 giorni, dal piu' recente"""
    fuori = []
    for _, nome, sotto in CARTELLE:
        base = os.path.join(CS.BASE, sotto, ".stversions")
        for dove, _d, files in os.walk(base):
            for f in files:
                p = os.path.join(dove, f)
                fuori.append((os.path.getmtime(p), nome, os.path.relpath(p, base), p))
    return sorted(fuori, reverse=True)

def recupera(nome_cartella, percorso, conservato):
    """rimette il file al suo posto senza sovrascrivere quello che c'e' adesso; restituisce dove"""
    sotto = next(s for _, n, s in CARTELLE if n == nome_cartella)
    dest = os.path.join(CS.BASE, sotto, percorso)
    base, est = os.path.splitext(dest); n = 1
    while os.path.exists(dest):
        n += 1; dest = "%s (recuperato %d)%s" % (base, n, est)
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    shutil.copy2(conservato, dest)
    return dest

def cartelle_di(codice):
    """{identificatore: True/False} quali cartelle vanno su quel dispositivo"""
    return {fid: any(d["deviceID"] == codice for d in _api("config/folders/" + fid)["devices"]) for fid, _, _ in CARTELLE}

def scegli_cartella(codice, fid, si):
    f = _api("config/folders/" + fid)
    f["devices"] = [d for d in f["devices"] if d["deviceID"] != codice]
    if si: f["devices"].append({"deviceID": codice, "introducedBy": "", "encryptionPassword": ""})
    _api("config/folders/" + fid, "PUT", f)
