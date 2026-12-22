"""Aggiornamenti di SofiOS: un solo giro per SofiOS, sistema e programmi. Gira da amministratore (vedi aggiorna-aiutante).
SofiOS passa sempre da /usr/local/bin/sofios-aggiorna, che controlla la firma."""
import json, os, re, signal, subprocess, tempfile, threading, time

SOFIOS = os.environ.get("SOFIOS_AGGIORNA", "/usr/local/bin/sofios-aggiorna")
ELENCO = os.environ.get("SOFIOS_AGGIORNAMENTI", "/var/lib/sofios/aggiornamenti.json")
ULTIMO = os.environ.get("SOFIOS_ULTIMO", "/var/lib/sofios/ultimo-aggiornamento")     # lo legge «Informazioni su SofiOS»
APT = os.environ.get("SOFIOS_APT", "apt-get")
FERMO_DOPO = int(os.environ.get("SOFIOS_AGGIORNA_FERMO", 600))       # secondi senza segni di vita
OPZIONI = ["-o", "DPkg::Lock::Timeout=300", "-o", "Acquire::Retries=3", "-o", "Dpkg::Options::=--force-confdef", "-o", "Dpkg::Options::=--force-confold"]
RIAVVIO = re.compile(r"^(linux-image|linux-firmware|firmware-|libc6$|systemd$|dbus$|intel-microcode|amd64-microcode)")

class Errore(Exception):
    """motivo da mostrare cosi' com'e'"""

def motivo(uscita):
    e = uscita.lower()
    if "no space left" in e or "not enough free space" in e or "enough free space" in e: return "Sul disco non c'è abbastanza spazio."
    if any(x in e for x in ("temporary failure resolving", "could not resolve", "failed to fetch", "network is unreachable", "connection timed out", "could not connect")):
        return "Manca il collegamento a Internet."
    if "could not get lock" in e or "unable to acquire" in e: return "Un altro programma sta già installando qualcosa. Riprova tra poco."
    righe = [x for x in uscita.splitlines() if x.startswith(("E:", "dpkg:"))] or [x for x in uscita.splitlines() if x.strip()]
    return (righe[-1] if righe else "Errore sconosciuto.")[:200]

def lancia(comando, riga=lambda r: None, si_puo_fermare=True, lento=lambda: None, stato=False):
    """(codice, uscita). Se non da' segni di vita: dove si puo' lo ferma, dove si rischia di rompere il sistema avvisa soltanto."""
    amb = dict(os.environ, DEBIAN_FRONTEND="noninteractive", LC_ALL="C.UTF-8")
    leggi, scrivi = os.pipe()
    if stato: comando = comando[:1] + ["-o", "APT::Status-Fd=%d" % scrivi] + comando[1:]
    try:
        p = subprocess.Popen(comando, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace", env=amb,
                             pass_fds=(scrivi,), start_new_session=True, stdin=subprocess.DEVNULL)
    except OSError:
        os.close(leggi); os.close(scrivi); raise Errore("Manca un programma per aggiornare (%s)." % os.path.basename(comando[0]))
    os.close(scrivi)
    uscita, ultimo, fermato = [], [time.time()], []
    def ascolta(flusso, fai):
        for r in flusso:
            ultimo[0] = time.time(); fai(r.rstrip("\n"))
    filo = [threading.Thread(target=ascolta, args=(p.stdout, uscita.append), daemon=True),
            threading.Thread(target=ascolta, args=(os.fdopen(leggi), riga), daemon=True)]
    for f in filo: f.start()
    avvisato = False
    while p.poll() is None:
        time.sleep(0.2)
        if time.time() - ultimo[0] > FERMO_DOPO:
            if si_puo_fermare:
                fermato.append(True); os.killpg(p.pid, signal.SIGTERM)
                try: p.wait(20)
                except subprocess.TimeoutExpired: os.killpg(p.pid, signal.SIGKILL)
                break
            if not avvisato: avvisato = True; lento()
    p.wait()
    for f in filo: f.join(5)
    if fermato: raise Errore("Si era bloccato e l'ho fermato. Controlla Internet e riprova.")
    return p.returncode, "\n".join(uscita)

def da_aggiornare():
    """i pacchetti che apt installerebbe"""
    codice, uscita = lancia([APT, "-s", "upgrade", "--with-new-pkgs"])
    if codice: raise Errore(motivo(uscita))
    return [r.split()[1] for r in uscita.splitlines() if r.startswith("Inst ")]

def scarica_elenchi():
    codice, uscita = lancia([APT] + OPZIONI + ["-o", "APT::Update::Error-Mode=any", "update"])
    if codice: raise Errore(motivo(uscita))

def salva_elenco(dati):
    os.makedirs(os.path.dirname(ELENCO), exist_ok=True)
    with open(ELENCO + ".tmp", "w", encoding="utf-8") as f: json.dump(dati, f)
    os.chmod(ELENCO + ".tmp", 0o644); os.replace(ELENCO + ".tmp", ELENCO)

def controlla():
    """cosa c'e' di nuovo, senza installare niente"""
    dati = {"sofios": 0, "novita": [], "pacchetti": 0, "errori": [], "quando": time.time()}
    with tempfile.TemporaryDirectory() as t:
        codice, uscita = lancia([SOFIOS, "controlla", t])
        if codice: dati["errori"].append("SofiOS: " + (uscita.strip().splitlines() or ["controllo non riuscito"])[-1])
        elif os.path.exists(os.path.join(t, "numero")):
            dati["sofios"] = int(open(os.path.join(t, "numero")).read())
            try:
                with open(os.path.join(t, "novita.json"), encoding="utf-8") as f: voci = json.load(f).get("voci", [])
                dati["novita"] = [{"titolo": str(v.get("titolo", "")), "testo": str(v.get("testo", ""))} for v in voci]
            except (OSError, ValueError, AttributeError):
                pass
    try:
        scarica_elenchi(); dati["pacchetti"] = len(da_aggiornare())
    except Errore as e:
        dati["errori"].append("Sistema e programmi: " + str(e))
    salva_elenco(dati)
    return dati

def installa(passo=lambda d: None):
    """tutto insieme. Se una parte fallisce le altre vanno avanti e il motivo resta scritto."""
    errori, fatto, riavvio = [], [], False
    passo({"testo": "Aggiorno SofiOS…"})
    try:
        codice, uscita = lancia([SOFIOS], si_puo_fermare=False)      # dentro puo' esserci uno script che cambia il sistema
        ultima = (uscita.strip().splitlines() or ["errore"])[-1]
        if codice: errori.append("SofiOS: " + ultima)
        elif "aggiornato alla versione" in ultima: fatto.append("SofiOS")
    except Errore as e:
        errori.append("SofiOS: " + str(e))
    try:
        passo({"testo": "Controllo il sistema e i programmi…"})
        lancia(["dpkg", "--configure", "-a"], si_puo_fermare=False)   # finisce un'installazione lasciata a meta'
        scarica_elenchi()
        nomi = da_aggiornare()
        if nomi:
            def avanzamento(prima, ampiezza):
                def riga(r):
                    c = r.split(":", 3)
                    if len(c) >= 3 and c[0] in ("dlstatus", "pmstatus"):
                        try: passo({"percento": int(prima + float(c[2]) * ampiezza / 100)})
                        except ValueError: pass
                return riga
            passo({"testo": "Scarico %d aggiornamenti…" % len(nomi)})
            codice, uscita = lancia([APT, "-y"] + OPZIONI + ["--download-only", "upgrade", "--with-new-pkgs"], avanzamento(0, 50), stato=True)
            if codice: raise Errore(motivo(uscita))
            passo({"testo": "Installo: non spegnere il computer…"})
            codice, uscita = lancia([APT, "-y"] + OPZIONI + ["upgrade", "--with-new-pkgs"], avanzamento(50, 50), si_puo_fermare=False,
                                    lento=lambda: passo({"testo": "Ci sta mettendo più del solito. Non spegnere il computer."}), stato=True)
            if codice: raise Errore(motivo(uscita))
            fatto.append("sistema e programmi"); riavvio = any(RIAVVIO.match(n) for n in nomi)
    except Errore as e:
        errori.append("Sistema e programmi: " + str(e))
    if fatto:
        try:
            os.makedirs(os.path.dirname(ULTIMO), exist_ok=True)
            with open(ULTIMO, "w") as f: f.write(str(time.time()))
            os.chmod(ULTIMO, 0o644)
        except OSError: pass
    if not errori:
        salva_elenco({"sofios": 0, "novita": [], "pacchetti": 0, "errori": [], "quando": time.time()})
    return {"fatto": fatto, "errori": errori, "riavvio": riavvio or os.path.exists("/run/reboot-required")}
