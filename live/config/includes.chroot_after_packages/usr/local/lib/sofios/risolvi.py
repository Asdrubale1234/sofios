"""«Che problema hai?» di Assistenza: capisce la frase, fa il controllo (Internet, audio, stampante, spazio) o mostra una guida. Funziona senza Internet e senza password
di amministratore. Il cestino si svuota e le stampe in attesa si tolgono solo se lo chiedi dalla finestra.
Ogni controllo restituisce (a_posto, frasi, azione), dove azione e' None o (scritta del tasto, chiave)."""
import difflib, os, shutil, subprocess, time
from mascotte_comandi import norm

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
IMPOSTAZIONI = {"rete": ["kcmshell6", "kcm_networkmanagement"], "audio": ["kcmshell6", "kcm_pulseaudio"], "stampante": ["kcmshell6", "kcm_printer_manager"]}

# ------------------------------------------------------------------ capire la frase (senza intelligenza artificiale e senza Internet)
# per ogni problema: titolo, parole che lo fanno riconoscere (bastano le iniziali), guida breve
PROBLEMI = {
    "internet": ("Internet non va", "internet wifi rete router modem collegamento connessione navig sito online", ""),
    "audio": ("Non si sente", "audio sento sente suono volume casse cuffie muto microfono altoparlant", ""),
    "stampante": ("La stampante non stampa", "stampa stampante stampare foglio inchiostro toner", ""),
    "spazio": ("Spazio finito", "spazio pieno memoria disco cestino liberare", ""),
    "bluetooth": ("Il Bluetooth non si collega", "bluetooth auricolari abbinare accoppiare",
        "1. Accendi l'apparecchio e tienilo vicino al computer.\n2. Mettilo in modalità abbinamento (di solito si tiene premuto il suo tasto).\n3. In Impostazioni, Bluetooth, toglilo e aggiungilo di nuovo."),
    "lento": ("Il computer è lento", "lento lentissimo lentezza rallenta scatti pesante impiega",
        "1. Chiudi i programmi e le pagine che non usi.\n2. Riavvia il computer.\n3. Controlla che ci sia spazio libero sul disco."),
    "usb": ("La chiavetta o il disco non si vede", "chiavetta pendrive usb disco esterno",
        "1. Stacca e riattacca, meglio in un'altra presa.\n2. Apri File e guarda nella colonna a sinistra.\n3. Prova la chiavetta su un altro computer. Non formattarla: perderesti i file."),
    "bloccato": ("Un programma è bloccato", "bloccato bloccata blocca freeze impallato inchiodato risponde fermo",
        "1. Aspetta un minuto.\n2. Premi insieme Ctrl, tasto Windows ed Esc, poi clicca sulla finestra bloccata: si chiude.\n3. Il lavoro non salvato in quella finestra si perde."),
    "schermo": ("Schermo o scritte piccole", "schermo monitor scritte piccole grandi risoluzione proiettore televisore luminosita sfarfalla",
        "1. Apri Impostazioni, Schermo.\n2. Per le scritte piccole aumenta la «Scala».\n3. Per il secondo schermo controlla il cavo e che lo schermo sia acceso."),
    "tastiera": ("Tastiera, mouse o touchpad", "tastiera mouse touchpad tasti tasto scrive puntatore freccia clic",
        "1. Se è senza fili, cambia le pile o ricaricalo.\n2. Stacca e riattacca il ricevitore.\n3. In Impostazioni controlla la lingua della tastiera e che il touchpad sia acceso."),
    "batteria": ("La batteria dura poco", "batteria carica ricarica scarica alimentatore",
        "1. Abbassa la luminosità.\n2. Spegni Bluetooth se non lo usi e chiudi i programmi.\n3. In Informazioni su SofiOS guarda la salute della batteria, se il computer la comunica."),
    "caldo": ("Computer caldo o rumoroso", "caldo calda scotta bollente ventola rumore rumoroso surriscalda",
        "1. Appoggialo su un piano rigido, non su letto o divano.\n2. Libera le prese d'aria.\n3. Chiudi i programmi. Se si spegne da solo, scrivi all'assistenza."),
    "file": ("Un file non si apre", "file documento allegato apre aprire zip rar formato",
        "1. Tasto destro sul file, «Apri con», e scegli un altro programma.\n2. Se è uno ZIP o RAR, aprilo con Archivi ed estrai.\n3. Se è arrivato rotto, fattelo rimandare."),
    "password": ("Password dimenticata", "password dimenticata dimenticato accesso entrare codice",
        "1. Controlla che il tasto Maiusc bloccato sia spento.\n2. Per la Cassaforte usa il foglio che hai stampato: senza la password non si recupera.\n3. Per la password del computer avvia dalla chiavetta SofiOS e premi «Ho dimenticato la password»."),
    "installare": ("Un programma non si installa", "installa installare installazione scaricare store sostore",
        "1. Controlla che Internet funzioni e che ci sia spazio.\n2. Riprova da SoStore.\n3. Riavvia il computer e riprova."),
    "avvio": ("Il computer non si accende o non parte", "accende accendere accensione avvia avvio parte schermata nera",
        "1. Collega l'alimentatore e aspetta dieci minuti.\n2. Stacca chiavette e dischi.\n3. Tieni premuto il tasto di accensione per dieci secondi, poi riaccendi."),
    "cerca": ("Trovare un programma o un file", "trovare trovo cercare cerco ricerca",
        "1. Premi Alt e la barra spaziatrice.\n2. Scrivi il nome del programma o del file.\n3. Premi Invio per aprirlo."),
    "appunti": ("Ritrovare una cosa copiata", "copiato copiata copiare incolla incollare appunti",
        "1. Premi il tasto Windows e V.\n2. Scegli la cosa che avevi copiato.\n3. Incollala con Ctrl e V."),
    "ingrandire": ("Ingrandire lo schermo", "ingrandire ingrandimento zoom piccole piccolo leggere",
        "1. Tieni premuto il tasto Windows e premi più per ingrandire.\n2. Windows e meno rimpicciolisce, Windows e zero torna normale.\n3. Per scritte sempre più grandi: Benvenuto, «Come lo vuoi vedere»."),
    "emoji": ("Scrivere le faccine (emoji)", "emoji faccine faccina simboli emoticon",
        "1. Metti il cursore dove vuoi scrivere.\n2. Premi il tasto Windows e il punto.\n3. Scegli la faccina: viene copiata, poi incollala con Ctrl e V."),
    "senzapassword": ("Chiedere o no la password all'accensione", "automatico automaticamente chiede chiedere togliere",
        "1. Apri Impostazioni e cerca «Schermata di accesso».\n2. Spunta o togli «Accedi automaticamente».\n3. Senza password chiunque accenda il computer entra nei tuoi file."),
}
# parole che da sole non dicono quale problema e'
DEBOLI = {"file", "disco", "apre", "aprire", "fermo", "parte", "carica", "accesso", "codice", "memoria", "sito", "foglio", "scarica"}

def capisci(frase):
    """i problemi che somigliano alla frase, il piu' probabile per primo (al massimo 3); tollera errori di battitura"""
    dette = norm(frase.replace("-", "")).split()
    punti = {}
    for chiave, (_, parole, _) in PROBLEMI.items():
        totale = 0
        for p in parole.split():
            forza = 1 if p in DEBOLI else 3
            if any(d == p or (len(p) > 4 and d.startswith(p)) for d in dette): totale += forza
            elif len(p) > 4 and difflib.get_close_matches(p, dette, 1, 0.8): totale += forza - 0.5
        if totale: punti[chiave] = totale
    return sorted(punti, key=lambda c: -punti[c])[:3]
