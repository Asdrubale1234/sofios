"""Backup di SofiOS: copie cifrate su disco o chiavetta USB fatte con restic. Gira da amministratore (vedi backup-aiutante).
La destinazione si riconosce dall'identificativo (UUID) del disco, non dal nome, che puo' cambiare."""
import contextlib, datetime, fcntl, json, os, shutil, signal, socket, subprocess, tempfile, threading, time

ETC = os.environ.get("SOFIOS_BACKUP_ETC", "/etc/sofios")
CONFIG = os.path.join(ETC, "backup.json")
CHIAVE = os.path.join(ETC, "backup.key")          # solo l'amministratore la puo' leggere: serve al backup automatico
STATO = os.path.join(ETC, "backup-stato.json")
MONTA = "/run/sofios-backup"
CARTELLA_DISCO = "SofiOS-Backup"
# spazio tenuto da parte sul disco: a disco pieno si libera, cosi' restic riesce ancora a togliere le copie vecchie
RISERVA = int(os.environ.get("SOFIOS_BACKUP_RISERVA", 200 * 1024 * 1024))
INTOCCABILI = 3              # le ultime copie non si tolgono mai per fare spazio
OGNI_CONTROLLO = 30 * 86400
PARTI_CONTROLLO = 12         # una parte al mese: in un anno si rileggono tutte
MESI = "gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre".split()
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
    c = {"disco": "", "nome_disco": "", "cartelle": [], "tutto": False, "frequenza": "mai", "archivio": ""}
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

def nome_computer():
    return os.environ.get("SOFIOS_BACKUP_NOME") or socket.gethostname()

def nome_archivio(nome):
    """un nome di cartella e basta: niente percorsi"""
    nome = os.path.basename(nome or "")
    if nome in (".", ".."): raise Errore("Archivio non valido.")
    return nome

def archivio(radice, nome=""):
    """la cartella delle copie: quella chiesta, quella scelta per questo computer, o col suo nome"""
    return os.path.join(radice, CARTELLA_DISCO, nome_archivio(nome) or config()["archivio"] or nome_computer())

def archivi(radice):
    """i computer che hanno un backup su questo disco"""
    base = os.path.join(radice, CARTELLA_DISCO)
    if not os.path.isdir(base): return []
    return sorted(n for n in os.listdir(base) if os.path.isfile(os.path.join(base, n, "config")))

# ---------------- restic ----------------
def restic(repo, argomenti, chiave, controlla=True):
    """la password passa solo nell'ambiente del processo, mai sulla riga di comando"""
    amb = dict(os.environ, RESTIC_PASSWORD=chiave, RESTIC_REPOSITORY=repo, RESTIC_CACHE_DIR=os.environ.get("RESTIC_CACHE_DIR", "/var/cache/sofios-backup"))
    r = subprocess.run(["restic"] + argomenti, env=amb, capture_output=True, text=True)
    if controlla and r.returncode != 0: raise Errore(spiega(r.stderr))
    return r

OCCUPATO = "C'è già un backup in corso."
FERMATO = "Backup fermato."
PIENO = "Disco pieno anche dopo aver tolto le copie vecchie. Serve un disco più grande."

def restic_diretta(repo, argomenti, chiave, riga, ferma=None):
    """come restic(), ma passa le righe man mano; «ferma» (un Event) lo interrompe"""
    amb = dict(os.environ, RESTIC_PASSWORD=chiave, RESTIC_REPOSITORY=repo, RESTIC_PROGRESS_FPS=os.environ.get("RESTIC_PROGRESS_FPS", "1"),
               RESTIC_CACHE_DIR=os.environ.get("RESTIC_CACHE_DIR", "/var/cache/sofios-backup"))
    with tempfile.TemporaryFile("w+") as errori:
        p = subprocess.Popen(["restic"] + argomenti, env=amb, stdout=subprocess.PIPE, stderr=errori, text=True)
        finito = threading.Event()
        def sentinella():
            while not finito.wait(0.2):
                if ferma.is_set():
                    p.send_signal(signal.SIGINT)
                    if not finito.wait(20): p.kill()
                    return
        if ferma: threading.Thread(target=sentinella, daemon=True).start()
        for r in p.stdout: riga(r)
        p.wait(); finito.set(); errori.seek(0)
        return subprocess.CompletedProcess(argomenti, p.returncode, "", errori.read())

def spiega(err):
    e = err.lower()
    if "wrong password" in e: return "Password del backup sbagliata."
    if "no space left" in e: return "Il disco del backup è pieno."
    if "already locked" in e: return OCCUPATO
    return "Il backup non è riuscito: " + (err.strip().splitlines() or ["errore sconosciuto"])[-1][:200]

def prepara(disco, nome_disco, password, esistente="", nuovo=False):
    """sceglie il disco. «esistente»: continua le copie di quel computer. «nuovo»: non tocca quelle che ci sono.
    Altrimenti crea l'archivio se non c'e', o controlla la password di quello che c'e'."""
    if len(password) < 8: raise Errore("La password deve avere almeno 8 caratteri.")
    with disco_aperto(disco) as radice:
        nome = nome_archivio(esistente) or nome_computer()
        if nuovo:
            base, n = nome, 2
            while os.path.exists(os.path.join(radice, CARTELLA_DISCO, nome)): nome, n = "%s-%d" % (base, n), n + 1
        repo = os.path.join(radice, CARTELLA_DISCO, nome)
        if esistente and not os.path.exists(os.path.join(repo, "config")): raise Errore("Quelle copie non ci sono più.")
        if os.path.exists(os.path.join(repo, "config")):
            restic(repo, ["snapshots", "--json"], password)
        else:
            os.makedirs(repo, exist_ok=True)
            restic(repo, ["init"], password)
    c = config()
    if (c["disco"], c["archivio"]) != (disco, nome):          # altre copie: controllo e avvisi di prima non valgono
        for k in ("controllo", "controllo_da", "nota", "errore"): togli_stato(k)
    c["disco"], c["nome_disco"], c["archivio"] = disco, nome_disco, nome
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

@contextlib.contextmanager
def uno_alla_volta():
    """un solo lavoro sull'archivio per volta: a mano, automatico o controllo"""
    os.makedirs(ETC, exist_ok=True)
    with open(os.path.join(ETC, "backup.lock"), "a") as f:
        try: fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError: raise Errore(OCCUPATO)
        yield

def riserva(radice, serve):
    """tiene (o libera) lo spazio di scorta sul disco"""
    f = os.path.join(radice, CARTELLA_DISCO, "riserva")
    try:
        if not serve:
            if os.path.exists(f): os.remove(f)
        elif not os.path.exists(f) and shutil.disk_usage(radice).free > 3 * RISERVA:
            with open(f, "wb") as x:                   # scritto davvero: su exFAT e btrfs un file «vuoto» non occupa
                resta = RISERVA
                while resta > 0:
                    pezzo = os.urandom(min(resta, 1 << 20)); x.write(pezzo); resta -= len(pezzo)
    except OSError:
        pass

def libera_spazio(repo, chiave, piu_vecchia=None):
    """toglie la copia piu' vecchia (se indicata) e i dati che non servono piu'"""
    if piu_vecchia: restic(repo, ["forget", piu_vecchia["id"]], chiave)
    restic(repo, ["prune", "--max-repack-size", "0" if not piu_vecchia else "100M"], chiave)

def data_a_parole(quando):
    d = datetime.date.fromisoformat(quando[:10])
    return "%d %s" % (d.day, MESI[d.month - 1])

def nota_tolte(tolte):
    if not tolte: return ""
    cosa = "1 copia vecchia" if len(tolte) == 1 else "%d copie vecchie" % len(tolte)
    return "Disco pieno: ho tolto %s, la più recente tolta era del %s." % (cosa, data_a_parole(tolte[-1]["quando"]))

def copia_con_spazio(radice, repo, args, chiave, passo, ferma, tolte):
    """fa la copia; a disco pieno toglie le copie piu' vecchie, una alla volta, e riprova"""
    while True:
        if ferma and ferma.is_set(): raise Errore(FERMATO)
        def riga(r):
            try: d = json.loads(r)
            except ValueError: return
            if isinstance(d, dict) and d.get("message_type") == "status":
                passo({"percento": int(100 * d.get("percent_done", 0)), "resta": d.get("seconds_remaining", 0)})
        r = restic_diretta(repo, args, chiave, riga, ferma)
        if ferma and ferma.is_set(): raise Errore(FERMATO)
        if "no space left" not in r.stderr.lower(): return r
        passo({"testo": "Disco pieno: tolgo le copie più vecchie…"})
        riserva(radice, False)
        restic(repo, ["unlock"], chiave, controlla=False)
        elenco = copie(repo, chiave)          # dalla piu' recente
        if len(elenco) <= INTOCCABILI:
            libera_spazio(repo, chiave)       # butta almeno i pezzi della copia non riuscita
            raise Errore(PIENO)
        libera_spazio(repo, chiave, elenco[-1]); tolte.append(elenco[-1])

def esegui(passo=lambda d: None, ferma=None):
    c = config(); chiave = chiave_salvata()
    da_copiare = sorgenti(c)
    if not da_copiare: raise Errore("Non hai scelto niente da salvare.")
    with uno_alla_volta(), disco_aperto(c["disco"]) as radice:
        repo = archivio(radice)
        if not os.path.exists(os.path.join(repo, "config")): raise Errore("Sul disco non c'è più l'archivio del backup.")
        args = ["backup", "--json", "--tag", "tutto" if c["tutto"] else "cartelle"]
        if c["tutto"]:                      # solo qui: una cartella scelta su un altro disco deve entrare
            for x in ESCLUSI: args += ["--exclude", x]
        args += ["--exclude", os.path.join(radice, CARTELLA_DISCO)]
        restic(repo, ["unlock"], chiave, controlla=False)        # toglie solo i blocchi rimasti da un backup interrotto
        tolte = []
        try:
            r = copia_con_spazio(radice, repo, args + da_copiare, chiave, passo, ferma, tolte)
        finally:
            if tolte: segna_stato(nota=nota_tolte(tolte))
        # 3 = copia fatta, ma qualche file non si e' potuto leggere
        if r.returncode not in (0, 3): raise Errore(spiega(r.stderr))
        passo({"testo": "Sistemo le copie…"})
        # le copie vecchie si diradano, altrimenti il disco si riempie (l'archivio e' di un solo computer, anche se cambia nome)
        restic(repo, ["forget", "--group-by", "tags", "--keep-last", "3", "--keep-daily", "7", "--keep-weekly", "4",
                      "--keep-monthly", "6", "--prune"], chiave, controlla=False)
        riserva(radice, True)
    esito = {"ultimo": time.time(), "incompleto": r.returncode == 3}
    segna_stato(errore="", **esito)
    if not tolte: togli_stato("nota")
    return dict(esito, nota=nota_tolte(tolte))

# ---------------- controllo mensile ----------------
def controllo_da_fare(adesso=None):
    s = leggi_json(STATO, {})
    da = s.get("controllo", {}).get("quando") or s.get("controllo_da")
    return bool(da) and (adesso or time.time()) - da >= OGNI_CONTROLLO

def controlla_copie():
    """rilegge un dodicesimo dei dati salvati e segna com'e' andata"""
    c = config(); chiave = chiave_salvata()
    parte = leggi_json(STATO, {}).get("controllo", {}).get("parte", 0) % PARTI_CONTROLLO + 1
    with uno_alla_volta(), disco_aperto(c["disco"]) as radice:
        repo = archivio(radice)
        if not os.path.exists(os.path.join(repo, "config")): raise Errore("Sul disco non c'è più l'archivio del backup.")
        restic(repo, ["unlock"], chiave, controlla=False)
        r = restic(repo, ["check", "--read-data-subset", "%d/%d" % (parte, PARTI_CONTROLLO)], chiave, controlla=False)
        # disco staccato a meta' o archivio occupato: non e' un guasto delle copie, si riprova
        if r.returncode != 0 and ("already locked" in r.stderr.lower() or not os.path.exists(os.path.join(repo, "config"))):
            raise Errore(OCCUPATO)
    esito = {"quando": time.time(), "parte": parte, "bene": r.returncode == 0}
    segna_stato(controllo=esito)
    return esito

def da_fare(adesso=None):
    """vero se e' ora del backup automatico (il disco si controlla dopo)"""
    c = config(); ogni = FREQUENZE.get(c["frequenza"])
    if not ogni or not c["disco"]: return False
    return (adesso or time.time()) - leggi_json(STATO, {}).get("ultimo", 0) >= ogni

def automatico():
    """chiamato ogni pochi minuti: se il disco c'e', fa il backup quando e' ora e il controllo una volta al mese"""
    c = config()
    if not c["disco"]: return False
    if FREQUENZE.get(c["frequenza"]): segna_inizio()
    s = leggi_json(STATO, {})
    if s.get("ultimo") and "controllo_da" not in s: segna_stato(controllo_da=time.time())
    if not os.environ.get("SOFIOS_BACKUP_PROVA_DISCO") and not disco_collegato(c["disco"]): return False
    fatto = False
    if da_fare():
        try:
            esegui(); fatto = True
        except Errore as e:
            if str(e) != OCCUPATO: segna_errore(str(e))      # un backup fatto a mano nello stesso momento non e' un guasto
            raise
        except Exception as e:
            segna_errore("Errore inatteso (%s)." % type(e).__name__)
            raise
    if controllo_da_fare():
        controlla_copie()
    return fatto

# ---------------- avvisi ----------------
def segna_stato(**novita):
    s = leggi_json(STATO, {}); s.update(novita)
    scrivi_privato(STATO, json.dumps(s), 0o644)

def togli_stato(chiave):
    s = leggi_json(STATO, {})
    if s.pop(chiave, None) is not None: scrivi_privato(STATO, json.dumps(s), 0o644)

def segna_inizio():
    """da quando si aspetta il primo backup da solo"""
    if "da" not in leggi_json(STATO, {}): segna_stato(da=time.time())

def segna_errore(testo):
    segna_stato(errore=testo)

def avviso_backup(c, s, adesso, collegati):
    if not FREQUENZE.get(c["frequenza"]): return ""
    errore = s.get("errore", "")
    partenza = max(s.get("ultimo", 0), s.get("da", 0))
    giorni = int((adesso - partenza) // 86400) if partenza else 0
    motivo = errore.replace("Il backup non è riuscito: ", "")
    if giorni >= GIORNI_AVVISO[c["frequenza"]]:
        if collegati is not None and c["disco"] not in collegati: rimedio = "Collega il disco."
        else: rimedio = motivo or "Apri Backup e riprova."
        return "Non fai un backup da %d giorni. %s" % (giorni, rimedio)
    if not errore: return ""
    return "Backup non riuscito: " + motivo[:1].lower() + motivo[1:]

def avviso(adesso=None, collegati=None):
    """quello che l'utente deve sapere (una riga per cosa), altrimenti stringa vuota"""
    c = config()
    if not c["disco"]: return ""
    s = leggi_json(STATO, {})
    righe = []
    if s.get("controllo", {}).get("bene") is False:
        righe.append("Il controllo ha trovato copie che non si leggono. Scegli un altro disco e fai un nuovo backup.")
    righe += [avviso_backup(c, s, adesso or time.time(), collegati), s.get("nota", "")]
    return "\n".join(r for r in righe if r)

def stato_controllo():
    e = leggi_json(STATO, {}).get("controllo")
    if not e: return ""
    return "Ultimo controllo: %s, %s" % (datetime.datetime.fromtimestamp(e["quando"]).strftime("%d/%m"),
                                         "tutto bene" if e["bene"] else "ci sono problemi")

def disco_collegato(uuid):
    return os.path.exists(os.path.join("/dev/disk/by-uuid", os.path.basename(uuid)))

# ---------------- recupero ----------------
def copie(repo, chiave):
    """le copie dalla piu' recente"""
    elenco = json.loads(restic(repo, ["snapshots", "--json"], chiave).stdout or "[]") or []
    return [{"id": s["id"], "quando": s["time"][:16].replace("T", " "), "ora": s["time"], "tutto": "tutto" in (s.get("tags") or []),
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

def alla_lettera(nome):
    """restic legge i nomi come modelli: [ ] * ? vanno presi per quello che sono"""
    return "".join("\\" + x if x in "*?[]\\" else x for x in nome)

def cerca(repo, chiave, parola, massimo=200):
    """file e cartelle col nome che contiene la parola, con le versioni salvate (dalla piu' recente)"""
    parola = parola.strip()
    if len(parola) < 2: raise Errore("Scrivi almeno due lettere.")
    modello = "*%s*" % alla_lettera(parola)
    r = restic(repo, ["find", "--json", "--ignore-case", modello], chiave)
    quando = {x["id"]: x["ora"] for x in copie(repo, chiave)}
    trovati = {}
    for gruppo in json.loads(r.stdout or "[]") or []:
        copia = next((i for i in quando if i.startswith(gruppo["snapshot"]) or gruppo["snapshot"].startswith(i)), None)
        if not copia: continue
        for n in gruppo.get("matches") or []:
            cartella = n.get("type") == "dir"
            # la stessa versione sta in tante copie: si tiene la copia piu' recente che la contiene
            versione = "" if cartella else "%s|%s" % (n.get("mtime", ""), n.get("size", 0))
            v = trovati.setdefault(n["path"], {}).get(versione)
            if not v or quando[copia] > v["ora"]:
                trovati[n["path"]][versione] = {"percorso": n["path"], "cartella": cartella, "copia": copia, "salvato": quando[copia][:16].replace("T", " "), "ora": quando[copia],
                                               "modificato": "" if cartella else n.get("mtime", "")[:16].replace("T", " ")}
    voci = []
    for percorso in sorted(trovati, key=lambda p: (os.path.basename(p).lower(), p)):
        voci += sorted(trovati[percorso].values(), key=lambda v: v["ora"], reverse=True)
    return voci[:massimo]

def recupera(repo, chiave, copia, percorso, destinazione):
    """rimette un file o una cartella in una cartella NUOVA: non sovrascrive mai niente"""
    percorso = os.path.normpath(percorso)
    if percorso == "/" or not os.path.isabs(percorso): raise Errore("Scegli un file o una cartella.")
    os.makedirs(destinazione, exist_ok=True)
    nome = os.path.basename(percorso)
    fine = os.path.join(destinazione, datetime.datetime.now().strftime("%Y-%m-%d %H.%M.%S"))
    os.makedirs(fine, exist_ok=False)
    # «copia:cartella» rimette solo quello che sta nella cartella, senza ricreare tutto il percorso
    restic(repo, ["restore", "%s:%s" % (copia, os.path.dirname(percorso)), "--target", fine, "--include", "/" + alla_lettera(nome)], chiave)
    risultato = os.path.join(fine, nome)
    if not os.path.lexists(risultato): raise Errore("In quella copia non ho trovato «%s»." % nome)
    return risultato
