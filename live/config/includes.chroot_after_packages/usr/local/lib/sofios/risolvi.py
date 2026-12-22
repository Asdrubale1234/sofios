"""«Prova a risolvere» di Assistenza: Internet, audio, stampante, spazio. Funziona senza Internet e senza password
di amministratore. Il cestino si svuota e le stampe in attesa si tolgono solo se lo chiedi dalla finestra.
Ogni controllo restituisce (a_posto, frasi, azione), dove azione e' None o (scritta del tasto, chiave)."""
import os, shutil, subprocess, time

POCO = 5 * 10**9                 # sotto questi byte liberi lo spazio e' poco

def fai(*comando, attesa=20):
    """(riuscito, uscita); riuscito e' None se il programma non c'e'"""
    if not shutil.which(comando[0]): return None, ""
    try:
        r = subprocess.run(comando, capture_output=True, text=True, errors="replace", timeout=attesa, env=dict(os.environ, LC_ALL="C.UTF-8"))
    except (OSError, subprocess.TimeoutExpired):
        return False, ""
    return r.returncode == 0, r.stdout.strip()

def internet(pausa=8):
    def va(): return fai("nmcli", "networking", "connectivity", "check")[1] == "full"
    if fai("nmcli", "-v")[0] is None: return False, ["Non trovo il programma della rete."], None
    if va(): return True, ["Internet funziona."], None
    passi = []
    fai("nmcli", "networking", "on")
    if fai("nmcli", "radio", "wifi")[1] == "disabled":
        passi.append("Il Wi-Fi era spento: l'ho acceso." if fai("nmcli", "radio", "wifi", "on")[0] else "Il Wi-Fi è spento e non riesco ad accenderlo.")
    else:
        fai("nmcli", "radio", "wifi", "off"); fai("nmcli", "radio", "wifi", "on"); passi.append("Ho spento e riacceso il Wi-Fi.")
    for _ in range(3):
        time.sleep(pausa)
        if va(): return True, passi + ["Ora Internet funziona."], None
    stato = fai("nmcli", "networking", "connectivity", "check")[1]
    if stato == "portal": passi.append("Questa rete chiede di accettare o accedere: apri il browser.")
    else: passi.append("Ancora niente. Spegni e riaccendi il router, aspetta due minuti e riprova.")
    return False, passi, ("Scegli la rete", "rete")

def audio():
    if shutil.which("wpctl"):
        uscita = "@DEFAULT_AUDIO_SINK@"
        ok, v = fai("wpctl", "get-volume", uscita)
        leggi = lambda: fai("wpctl", "get-volume", uscita)
        muto = lambda s: "MUTED" in s
        def volume(s):
            try: return float(s.split()[1])
            except (IndexError, ValueError): return 1.0
        togli = ("wpctl", "set-mute", uscita, "0"); alza = ("wpctl", "set-volume", uscita, "50%")
    elif shutil.which("pactl"):
        uscita = "@DEFAULT_SINK@"
        leggi = lambda: _pactl(uscita)
        muto = lambda s: "MUTED" in s
        volume = lambda s: float(s.split()[1])
        togli = ("pactl", "set-sink-mute", uscita, "0"); alza = ("pactl", "set-sink-volume", uscita, "50%")
    else:
        return False, ["Non trovo il programma dell'audio."], None
    passi = []
    ok, v = leggi()
    if not ok:
        fai("systemctl", "--user", "restart", "pipewire", "pipewire-pulse", "wireplumber"); time.sleep(3)
        passi.append("L'audio era fermo: l'ho riavviato.")
        ok, v = leggi()
        if not ok: return False, passi + ["Non vedo casse o cuffie. Riavvia il computer."], ("Apri le impostazioni audio", "audio")
    if muto(v): fai(*togli); passi.append("Il suono era disattivato: l'ho riattivato.")
    if volume(v) < 0.3: fai(*alza); passi.append("Il volume era basso: l'ho messo a metà.")
    if not passi: passi.append("Il volume è acceso e non è basso.")
    return True, passi + ["Se non senti niente, controlla quali casse o cuffie sono scelte."], ("Apri le impostazioni audio", "audio")

def _pactl(uscita):
    """come «wpctl get-volume»: (riuscito, «Volume: 0.50 [MUTED]»)"""
    ok, v = fai("pactl", "get-sink-volume", uscita)
    if not ok or "%" not in v: return False, ""
    n = int(v.split("%")[0].split()[-1]) / 100
    return True, "Volume: %.2f%s" % (n, " [MUTED]" if "yes" in fai("pactl", "get-sink-mute", uscita)[1] else "")

def stampante():
    ok, elenco = fai("lpstat", "-e")
    if ok is None: return False, ["Non trovo il programma di stampa."], None
    nomi = elenco.split()
    if not nomi: return False, ["Non c'è nessuna stampante aggiunta. Accendila, collegala e aggiungila."], ("Aggiungi la stampante", "stampante")
    passi = []; bene = True
    for n in nomi:
        if "disabled" not in fai("lpstat", "-p", n)[1].split("\n")[0]: continue
        if fai("cupsenable", n)[0]: passi.append("La stampante «%s» era in pausa: l'ho riattivata." % n.replace("_", " "))
        else: bene = False; passi.append("La stampante «%s» è in pausa: riattivala dalle impostazioni." % n.replace("_", " "))
    azione = ("Apri le stampanti", "stampante")
    if fai("lpstat", "-o")[1]:
        passi.append("Ci sono stampe in attesa. Se restano ferme, toglile e ristampa."); azione = ("Togli le stampe in attesa", "coda")
    if not passi: passi.append("La stampante risulta pronta.")
    return bene, passi + ["Controlla che sia accesa, con carta e inchiostro."], azione

def togli_coda():
    fai("cancel", "-a")
    if fai("lpstat", "-o")[1]: return False, ["Non sono riuscito a toglierle tutte."], ("Apri le stampanti", "stampante")
    return True, ["Stampe in attesa tolte. Ristampa quello che ti serve."], None

def peso(cartella):
    totale = 0
    for radice, _, file in os.walk(cartella):
        for f in file:
            try: totale += os.lstat(os.path.join(radice, f)).st_size
            except OSError: pass
    return totale

def in_parole(byte):
    return "%.1f GB" % (byte / 1e9) if byte >= 10**9 else "%d MB" % (byte // 10**6)

def cestino():
    return os.path.join(os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share"), "Trash")

def spazio():
    anteprime = os.path.join(os.environ.get("XDG_CACHE_HOME") or os.path.expanduser("~/.cache"), "thumbnails")
    passi = []
    n = peso(anteprime)
    if n >= 10**6:
        shutil.rmtree(anteprime, ignore_errors=True)
        passi.append("Ho liberato %s di miniature delle foto (si rifanno da sole)." % in_parole(n))
    liberi = shutil.disk_usage(os.path.expanduser("~")).free
    passi.append("Spazio libero: %s." % in_parole(liberi))
    azione = None; nel_cestino = peso(cestino())
    if nel_cestino >= 10**6:
        passi.append("Nel cestino ci sono %s." % in_parole(nel_cestino)); azione = ("Svuota il cestino", "cestino")
    if liberi < POCO: passi.append("È poco: svuota il cestino o sposta foto e video su un disco.")
    return liberi >= POCO, passi, azione

def svuota_cestino():
    for parte in ("files", "info", "expunged"):
        shutil.rmtree(os.path.join(cestino(), parte), ignore_errors=True)
    os.makedirs(os.path.join(cestino(), "files"), exist_ok=True); os.makedirs(os.path.join(cestino(), "info"), exist_ok=True)

CONTROLLI = {"internet": ("Internet", internet), "audio": ("Audio", audio), "stampante": ("Stampante", stampante), "spazio": ("Spazio", spazio)}
IMPOSTAZIONI = {"rete": ["kcmshell6", "kcm_networkmanagement"], "audio": ["kcmshell6", "kcm_pulseaudio"], "stampante": ["system-config-printer"]}
