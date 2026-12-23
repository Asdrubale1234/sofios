"""Parti di SoStore senza finestra: errori col motivo vero, spazio occupato, aggiornamento dei programmi installati."""
import subprocess

def motivo(uscita):
    e = uscita.lower()
    if "no space left" in e or "not enough free space" in e or "enough free space" in e or "insufficient space" in e:
        return "Sul disco non c'è abbastanza spazio."
    if any(x in e for x in ("temporary failure resolving", "could not resolve", "failed to fetch", "network is unreachable",
                            "connection timed out", "could not connect", "cannot download", "no network")):
        return "Manca il collegamento a Internet."
    if "could not get lock" in e or "unable to acquire" in e or "waiting for authentication" in e:
        return "Un altro programma sta già installando qualcosa. Riprova tra poco."
    if "unmet dependencies" in e or "dependency resolution failed" in e:
        return "Mancano dei pezzi che il programma richiede. Aggiorna SofiOS e riprova."
    righe = [x.strip() for x in uscita.splitlines() if x.strip() and "Percentage:" not in x]
    errori = [x for x in righe if x.lower().startswith(("e:", "fatal error", "error", "dpkg:"))]
    return "Motivo: " + (errori or righe or ["sconosciuto"])[-1][:160]

def peso(pacchetto):
    """spazio occupato dal programma (senza le parti in comune), in byte; 0 se non si sa"""
    try:
        r = subprocess.run(["dpkg-query", "-W", "-f=${Installed-Size}", pacchetto], capture_output=True, text=True, timeout=10)
        return int(r.stdout.strip()) * 1024 if r.returncode == 0 else 0
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return 0

def scritta_peso(byte):
    if byte <= 0:
        return ""
    if byte >= 10**9:
        return ("%.1f GB" % (byte / 10**9)).replace(".", ",")
    return "%d MB" % max(1, round(byte / 10**6))

def da_aggiornare(miei):
    """quali dei miei programmi hanno una versione nuova (dagli elenchi gia' scaricati, senza password)"""
    r = subprocess.run(["apt-get", "-s", "upgrade", "--with-new-pkgs"], capture_output=True, text=True, timeout=120,
                       env={"LC_ALL": "C.UTF-8", "PATH": "/usr/bin:/bin"})
    if r.returncode:
        raise RuntimeError(motivo(r.stdout + r.stderr))
    nuovi = {l.split()[1].split(":")[0] for l in r.stdout.splitlines() if l.startswith("Inst ")}
    return sorted(nuovi & set(miei))
