"""Backup di SofiOS: copie cifrate su disco o chiavetta USB fatte con restic. Gira da amministratore (vedi backup-aiutante).
La destinazione si riconosce dall'identificativo (UUID) del disco, non dal nome, che puo' cambiare."""
import contextlib, datetime, json, os, shutil, socket, subprocess, time

ETC = os.environ.get("SOFIOS_BACKUP_ETC", "/etc/sofios")
CONFIG = os.path.join(ETC, "backup.json")
CHIAVE = os.path.join(ETC, "backup.key")          # solo l'amministratore la puo' leggere: serve al backup automatico
STATO = os.path.join(ETC, "backup-stato.json")
MONTA = "/run/sofios-backup"
CARTELLA_DISCO = "SofiOS-Backup"
FREQUENZE = {"giorno": 24 * 3600, "settimana": 7 * 24 * 3600, "mai": None}
# dopo quanti giorni senza backup si avvisa: quello settimanale ha un giorno di margine
GIORNI_AVVISO = {"giorno": 7, "settimana": 8}
# mai nel backup: cose ricreate dal sistema, altri dischi, istantanee
ESCLUSI = ["/proc/*", "/sys/*", "/dev/*", "/run/*", "/tmp/*", "/var/tmp/*", "/mnt/*", "/media/*", "/lost+found",
           "/.snapshots", "/home/.snapshots", "/boot/efi/*",     # l'avvio EFI lo rifa' il ripristino
           "/var/cache/apt/archives/*", "/swapfile", "/var/lib/sofios/ripristino"]

class Errore(Exception):
    """errore da mostrare cosi' com'e' all'utente"""

def leggi_json(percorso, predefinito):
    try:
        with open(percorso, encoding="utf-8") as f: return json.load(f)
    except (OSError, ValueError):
        return dict(predefinito)

def scrivi_privato(percorso, testo, modo=0o600):
    """scrittura intera o niente; di partenza leggibile solo da chi la scrive"""
    os.makedirs(os.path.dirname(percorso), exist_ok=True)
    tmp = percorso + ".tmp"
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f: f.write(testo)
    os.chmod(tmp, modo)
    os.replace(tmp, percorso)

def config():
    c = {"disco": "", "nome_disco": "", "cartelle": [], "tutto": False, "frequenza": "mai"}
    c.update(leggi_json(CONFIG, {}))
    return c

# ---------------- dischi ----------------
def dischi():
    """partizioni su dischi rimovibili o USB, con un sistema di file"""
    r = subprocess.run(["lsblk", "-J", "-b", "-o", "NAME,UUID,LABEL,FSTYPE,SIZE,MOUNTPOINT,RM,HOTPLUG,TRAN,MODEL"],
                       capture_output=True, text=True, check=True)
    trovati = []
    def visita(n, esterno, modello):
        esterno = esterno or bool(n.get("rm")) or bool(n.get("hotplug")) or n.get("tran") == "usb"
        modello = (n.get("model") or modello or "").strip()
        if esterno and n.get("uuid") and n.get("fstype") not in (None, "iso9660", "swap", "crypto_LUKS"):
            trovati.append({"uuid": n["uuid"], "nome": n.get("label") or modello or n["name"], "tipo": n["fstype"]})
        for f in n.get("children") or []: visita(f, esterno, modello)
    for d in json.loads(r.stdout)["blockdevices"]: visita(d, False, "")
    return trovati

def punto_di_montaggio(dev):
    r = subprocess.run(["findmnt", "-n", "-o", "TARGET", "--source", dev], capture_output=True, text=True)
    return r.stdout.splitlines()[0] if r.returncode == 0 and r.stdout.strip() else None

@contextlib.contextmanager
def disco_aperto(uuid):
    """da' la cartella del disco: se non e' gia' aperto lo apre e alla fine lo richiude"""
    prova = os.environ.get("SOFIOS_BACKUP_PROVA_DISCO")        # usata solo dalle prove
    if prova:
        yield prova; return
    dev = os.path.join("/dev/disk/by-uuid", os.path.basename(uuid))
    if not uuid or not os.path.exists(dev): raise Errore("Il disco del backup non è collegato.")
    gia = punto_di_montaggio(os.path.realpath(dev))
    if gia:
        yield gia; return
    os.makedirs(MONTA, mode=0o700, exist_ok=True)
    if subprocess.run(["mount", "-o", "nosuid,nodev", dev, MONTA], capture_output=True).returncode != 0:
        raise Errore("Non riesco ad aprire il disco del backup.")
    try:
        yield MONTA
    finally:
        subprocess.run(["umount", MONTA], capture_output=True)

def archivio(radice):
    return os.path.join(radice, CARTELLA_DISCO, os.environ.get("SOFIOS_BACKUP_NOME", socket.gethostname()))

# ---------------- restic ----------------
def restic(repo, argomenti, chiave, controlla=True):
    """la password passa solo nell'ambiente del processo, mai sulla riga di comando"""
    amb = dict(os.environ, RESTIC_PASSWORD=chiave, RESTIC_REPOSITORY=repo, RESTIC_CACHE_DIR=os.environ.get("RESTIC_CACHE_DIR", "/var/cache/sofios-backup"))
    r = subprocess.run(["restic"] + argomenti, env=amb, capture_output=True, text=True)
    if controlla and r.returncode != 0: raise Errore(spiega(r.stderr))
    return r

OCCUPATO = "C'è già un backup in corso."

def spiega(err):
    e = err.lower()
    if "wrong password" in e: return "Password del backup sbagliata."
    if "no space left" in e: return "Il disco del backup è pieno."
    if "already locked" in e: return OCCUPATO
    return "Il backup non è riuscito: " + (err.strip().splitlines() or ["errore sconosciuto"])[-1][:200]

def prepara(disco, nome_disco, password):
    """sceglie il disco: crea l'archivio se non c'e', altrimenti controlla la password di quello che c'e'"""
    if len(password) < 8: raise Errore("La password deve avere almeno 8 caratteri.")
    with disco_aperto(disco) as radice:
        repo = archivio(radice)
        if os.path.exists(os.path.join(repo, "config")):
            restic(repo, ["snapshots", "--json"], password)
        else:
            os.makedirs(repo, exist_ok=True)
            restic(repo, ["init"], password)
    c = config(); c["disco"], c["nome_disco"] = disco, nome_disco
    scrivi_privato(CHIAVE, password)
    scrivi_privato(CONFIG, json.dumps(c), 0o644)

def imposta(cartelle, tutto, frequenza):
    if frequenza not in FREQUENZE: raise Errore("Scelta non valida.")
    buone = []
    for p in cartelle:
        if not isinstance(p, str) or not os.path.isabs(p): raise Errore("Cartella non valida.")
        p = os.path.normpath(p)
        if p not in buone: buone.append(p)
    c = config(); prima = c["frequenza"]; c.update(cartelle=buone, tutto=bool(tutto), frequenza=frequenza)
    scrivi_privato(CONFIG, json.dumps(c), 0o644)
    if frequenza != "mai":
        if prima == "mai": segna_stato(da=time.time())
        else: segna_inizio()

def chiave_salvata():
    try:
        with open(CHIAVE, encoding="utf-8") as f: return f.read()
    except OSError:
        raise Errore("Scegli prima il disco del backup.")

def sorgenti(c, radice_sistema="/"):
    """cosa copiare. Con «tutto il computer» bastano le radici: il resto ci sta dentro."""
    if c["tutto"]: return [radice_sistema]
    return [p for p in c["cartelle"] if os.path.exists(p)]

def esegui():
    c = config(); chiave = chiave_salvata()
    da_copiare = sorgenti(c)
    if not da_copiare: raise Errore("Non hai scelto niente da salvare.")
    with disco_aperto(c["disco"]) as radice:
        repo = archivio(radice)
        if not os.path.exists(os.path.join(repo, "config")): raise Errore("Sul disco non c'è più l'archivio del backup.")
        args = ["backup", "--tag", "tutto" if c["tutto"] else "cartelle"]
        if c["tutto"]:                      # solo qui: una cartella scelta su un altro disco deve entrare
            for x in ESCLUSI: args += ["--exclude", x]
        args += ["--exclude", os.path.join(radice, CARTELLA_DISCO)]
        restic(repo, ["unlock"], chiave, controlla=False)        # toglie solo i blocchi rimasti da un backup interrotto
        r = restic(repo, args + da_copiare, chiave, controlla=False)
        # 3 = copia fatta, ma qualche file non si e' potuto leggere
        if r.returncode not in (0, 3): raise Errore(spiega(r.stderr))
        # le copie vecchie si diradano, altrimenti il disco si riempie
        restic(repo, ["forget", "--group-by", "host,tags", "--keep-last", "3", "--keep-daily", "7", "--keep-weekly", "4",
                      "--keep-monthly", "6", "--prune"], chiave, controlla=False)
    esito = {"ultimo": time.time(), "incompleto": r.returncode == 3}
    segna_stato(errore="", **esito)
    return esito

def da_fare(adesso=None):
    """vero se e' ora del backup automatico (il disco si controlla dopo)"""
    c = config(); ogni = FREQUENZE.get(c["frequenza"])
    if not ogni or not c["disco"]: return False
    return (adesso or time.time()) - leggi_json(STATO, {}).get("ultimo", 0) >= ogni

def automatico():
    """chiamato ogni pochi minuti: se e' ora e il disco c'e', fa il backup"""
    c = config()
    if FREQUENZE.get(c["frequenza"]) and c["disco"]: segna_inizio()
    if not da_fare(): return False
    if not os.environ.get("SOFIOS_BACKUP_PROVA_DISCO") and not os.path.exists(os.path.join("/dev/disk/by-uuid", c["disco"])):
        return False
    try:
        esegui()
    except Errore as e:
        if str(e) != OCCUPATO: segna_errore(str(e))      # un backup fatto a mano nello stesso momento non e' un guasto
        raise
    except Exception as e:
        segna_errore("Errore inatteso (%s)." % type(e).__name__)
        raise
    return True

# ---------------- avvisi ----------------
def segna_stato(**novita):
    s = leggi_json(STATO, {}); s.update(novita)
    scrivi_privato(STATO, json.dumps(s), 0o644)

def segna_inizio():
    """da quando si aspetta il primo backup da solo"""
    if "da" not in leggi_json(STATO, {}): segna_stato(da=time.time())

def segna_errore(testo):
    segna_stato(errore=testo)

def avviso(adesso=None, collegati=None):
    """la frase da mostrare se il backup automatico ha un problema, altrimenti stringa vuota"""
    c = config()
    if not c["disco"] or not FREQUENZE.get(c["frequenza"]): return ""
    s = leggi_json(STATO, {})
    errore = s.get("errore", "")
    partenza = max(s.get("ultimo", 0), s.get("da", 0))
    giorni = int(((adesso or time.time()) - partenza) // 86400) if partenza else 0
    motivo = errore.replace("Il backup non è riuscito: ", "")
    if giorni >= GIORNI_AVVISO[c["frequenza"]]:
        if collegati is not None and c["disco"] not in collegati: rimedio = "Collega il disco."
        else: rimedio = motivo or "Apri Backup e riprova."
        return "Non fai un backup da %d giorni. %s" % (giorni, rimedio)
    if not errore: return ""
    return "Backup non riuscito: " + motivo[:1].lower() + motivo[1:]

def disco_collegato(uuid):
    return os.path.exists(os.path.join("/dev/disk/by-uuid", os.path.basename(uuid)))

# ---------------- recupero ----------------
def copie(repo, chiave):
    """le copie dalla piu' recente"""
    elenco = json.loads(restic(repo, ["snapshots", "--json"], chiave).stdout or "[]") or []
    return [{"id": s["id"], "quando": s["time"][:16].replace("T", " "), "tutto": "tutto" in (s.get("tags") or []),
             "percorsi": s.get("paths", [])} for s in reversed(elenco)]

def contenuto(repo, chiave, copia, cartella):
    """cosa c'e' dentro una cartella di una copia (un livello)"""
    cartella = os.path.normpath(cartella)
    r = restic(repo, ["ls", "--json", copia, cartella], chiave)
    voci = []
    for riga in r.stdout.splitlines():
        n = json.loads(riga)
        if n.get("struct_type") == "node" and os.path.dirname(n["path"]) == cartella and n["path"] != cartella:
            voci.append({"nome": n["name"], "percorso": n["path"], "cartella": n["type"] == "dir"})
    return sorted(voci, key=lambda v: (not v["cartella"], v["nome"].lower()))

def recupera(repo, chiave, copia, percorso, destinazione):
    """rimette un file o una cartella in una cartella NUOVA: non sovrascrive mai niente"""
    percorso = os.path.normpath(percorso)
    if percorso == "/" or not os.path.isabs(percorso): raise Errore("Scegli un file o una cartella.")
    os.makedirs(destinazione, exist_ok=True)
    nome = os.path.basename(percorso)
    fine = os.path.join(destinazione, datetime.datetime.now().strftime("%Y-%m-%d %H.%M.%S"))
    os.makedirs(fine, exist_ok=False)
    # «copia:cartella» rimette solo quello che sta nella cartella, senza ricreare tutto il percorso
    restic(repo, ["restore", "%s:%s" % (copia, os.path.dirname(percorso)), "--target", fine, "--include", "/" + nome], chiave)
    risultato = os.path.join(fine, nome)
    if not os.path.lexists(risultato): raise Errore("In quella copia non ho trovato «%s»." % nome)
    return risultato
