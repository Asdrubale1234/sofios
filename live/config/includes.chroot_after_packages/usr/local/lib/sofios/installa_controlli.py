"""Prima e dopo l'installazione: c'e' Windows? cosa c'e' sui dischi? se fallisce, perche'?"""
import json, os, re, subprocess, time

def dischi_json():
    try:
        r = subprocess.run(["lsblk", "-J", "-b", "-o", "NAME,TYPE,SIZE,FSTYPE,LABEL,MODEL,RM"], capture_output=True, text=True, timeout=20)
        return json.loads(r.stdout)["blockdevices"]
    except (OSError, ValueError, KeyError, subprocess.TimeoutExpired):
        return []

def gb(b):
    return "%d GB" % round(int(b or 0) / 1e9)

def analizza(dischi):
    """(c'e' Windows, c'e' BitLocker, frasi su cosa c'e' sui dischi interni)"""
    windows = bitlocker = False
    frasi = []
    for d in dischi:
        if d.get("type") != "disk" or d.get("rm") in (True, "1", 1) or int(d.get("size") or 0) < 8e9:
            continue
        parti = d.get("children") or []
        dentro = []
        for p in parti:
            fs = (p.get("fstype") or "").lower()
            if fs == "bitlocker":
                windows = bitlocker = True; dentro.append("Windows protetto (BitLocker)")
            elif fs == "ntfs" and int(p.get("size") or 0) > 20e9:
                windows = True; dentro.append("Windows o i suoi file (%s)" % gb(p.get("size")))
            elif fs in ("ext4", "btrfs", "xfs"):
                dentro.append("Linux (%s)" % gb(p.get("size")))
            elif fs in ("apfs", "hfsplus"):
                dentro.append("macOS (%s)" % gb(p.get("size")))
        nome = " ".join((d.get("model") or "Disco").split())
        frasi.append("%s, %s: %s" % (nome, gb(d.get("size")), ", ".join(dentro) if dentro else "vuoto o non riconosciuto" if not parti else "altri dati"))
    return windows, bitlocker, frasi

MOTIVI = (
    (r"no space left|not enough (free )?space", "Sul disco non c'è abbastanza spazio."),
    (r"input/output error|i/o error|medium error", "Il disco o la chiavetta hanno un guasto di lettura."),
    (r"bootloader|grub-install|efibootmgr", "Non è riuscito a installare la parte che avvia il computer."),
    (r"sfdisk|parted|partition.*(fail|error)|mkfs", "Non è riuscito a preparare il disco."),
    (r"unsquashfs|rsync|squashfs", "La copia dei file si è interrotta: la chiavetta potrebbe essere rovinata."),
)

def fallita(registro):
    return bool(re.search(r"Installation failed|Installazione (non riuscita|fallita)|JobQueue.*fail", registro, re.I))

def motivo(registro):
    errori = "\n".join(l for l in registro.splitlines() if re.search(r"error|fail|warning", l, re.I))
    for regola, testo in MOTIVI:
        if re.search(regola, errori, re.I):
            return testo
    return "L'installazione si è fermata per un errore."

def pulisci(registro):
    """toglie nomi utente e password dal rapporto"""
    registro = re.sub(r"/home/[^/\s\"']+", "/home/utente", registro)
    return "\n".join(l for l in registro.splitlines() if not re.search(r"passw|fullname|autologin|username|hostname", l, re.I))[-60000:]

def salva_rapporto(registro, supporti, casa):
    """su una chiavetta se ce n'e' una scrivibile, altrimenti in Documenti. Restituisce (file, su_chiavetta)"""
    nome = "SofiOS-errore-installazione-%s.txt" % time.strftime("%Y%m%d-%H%M")
    testo = motivo(registro) + "\n\n" + pulisci(registro)
    for cartella, chiavetta in [(s, True) for s in supporti] + [(os.path.join(casa, "Documenti"), False)]:
        try:
            os.makedirs(cartella, exist_ok=True) if not chiavetta else None
            p = os.path.join(cartella, nome)
            with open(p, "w", encoding="utf-8") as f:
                f.write(testo)
            return p, chiavetta
        except OSError:
            continue
    return None, False
