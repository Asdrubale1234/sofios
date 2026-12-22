"""Ripristino completo del computer da un backup «Tutto il computer». Si usa SOLO dalla chiavetta SofiOS.
Cancella il disco scelto, lo prepara come fa l'installatore (btrfs con i sottovolumi), rimette i file e l'avvio."""
import os, re, stat, subprocess, time
import backup_motore as M

BERSAGLIO = "/mnt/sofios-ripristino"
SOTTOVOLUMI = [("@", "/"), ("@home", "/home"), ("@log", "/var/log"), ("@cache", "/var/cache")]

def cmd(*a, **kw):
    r = subprocess.run(list(a), capture_output=True, text=True, **kw)
    if r.returncode != 0:
        raise M.Errore("Ripristino fermo su «%s»: %s" % (a[0], (r.stderr.strip().splitlines() or ["errore"])[-1][:200]))
    return r.stdout.strip()

def nodo(disco, numero):
    """il dispositivo della partizione: /dev/sda1, /dev/nvme0n1p1"""
    p = disco + ("p" if disco[-1].isdigit() else "") + str(numero)
    for _ in range(50):
        if os.path.exists(p): return p
        time.sleep(0.2)
        sys_dev = "/sys/block/%s/%s/dev" % (os.path.basename(disco), os.path.basename(p))
        if os.path.exists(sys_dev):                     # ambienti senza udev
            ma, mi = open(sys_dev).read().strip().split(":")
            try: os.mknod(p, stat.S_IFBLK | 0o600, os.makedev(int(ma), int(mi)))
            except FileExistsError: pass
    raise M.Errore("Non vedo la partizione appena creata.")

def dischi_possibili(da_escludere=()):
    """dischi interi che si possono cancellare: niente di montato o in uso (cosi' restano fuori chiavetta e disco del backup)"""
    import json
    r = subprocess.run(["lsblk", "-J", "-b", "-o", "NAME,TYPE,SIZE,MODEL,MOUNTPOINTS,RO"], capture_output=True, text=True, check=True)
    def in_uso(n):
        return any(n.get("mountpoints") or []) or any(in_uso(f) for f in n.get("children") or [])
    return [{"dev": "/dev/" + d["name"], "nome": (d.get("model") or d["name"]).strip(), "byte": int(d["size"])}
            for d in json.loads(r.stdout)["blockdevices"]
            if d["type"] == "disk" and not d.get("ro") and not d["name"].startswith(("zram", "ram", "fd"))
            and not in_uso(d) and "/dev/" + d["name"] not in da_escludere]

def nuovo_fstab(vecchio, uuid_radice, uuid_efi):
    """righe nostre per le partizioni rifatte; le altre (dischi in piu') restano. Lo swap su partizione sparisce."""
    nostri = {m for _, m in SOTTOVOLUMI} | {"/boot/efi", "/boot", "/.snapshots"}
    righe = ["UUID=%s %s btrfs subvol=/%s,defaults,noatime 0 0" % (uuid_radice, m, s) for s, m in SOTTOVOLUMI]
    if uuid_efi: righe.append("UUID=%s /boot/efi vfat umask=0077 0 2" % uuid_efi)
    for r in vecchio.splitlines():
        c = r.split()
        if len(c) >= 3 and not c[0].startswith("#") and c[1] not in nostri and c[2] != "swap":
            c += ["defaults", "0", "0"][len(c) - 3:]
            if "nofail" not in c[3]: c[3] += ",nofail"       # un disco mancante non deve fermare l'avvio
            righe.append(" ".join(c))
    return "\n".join(righe) + "\n"

def partiziona(disco, efi):
    cmd("wipefs", "-a", disco)
    cmd("sgdisk", "--zap-all", disco)
    primo = ["-n1:0:+512M", "-t1:ef00"] if efi else ["-n1:0:+2M", "-t1:ef02"]
    cmd("sgdisk", *primo, "-n2:0:0", "-t2:8300", disco)
    subprocess.run(["partprobe", disco], capture_output=True); subprocess.run(["udevadm", "settle"], capture_output=True)
    p1, p2 = nodo(disco, 1), nodo(disco, 2)
    if efi: cmd("mkfs.vfat", "-F32", p1)
    cmd("mkfs.btrfs", "-f", p2)
    return (p1 if efi else None), p2

def monta(radice_dev, efi_dev):
    os.makedirs(BERSAGLIO, exist_ok=True)
    cmd("mount", radice_dev, BERSAGLIO)
    for s, _ in SOTTOVOLUMI: cmd("btrfs", "subvolume", "create", os.path.join(BERSAGLIO, s))
    cmd("umount", BERSAGLIO)
    for s, m in SOTTOVOLUMI:
        punto = BERSAGLIO + m.rstrip("/")
        os.makedirs(punto, exist_ok=True)
        cmd("mount", "-o", "subvol=" + s, radice_dev, punto)
    if efi_dev:
        os.makedirs(BERSAGLIO + "/boot/efi", exist_ok=True)
        cmd("mount", efi_dev, BERSAGLIO + "/boot/efi")

def uuid(dev): return cmd("blkid", "-s", "UUID", "-o", "value", dev)

def nome_stabile(dev):
    """il menu di avvio indica il disco col suo identificativo solo se qui esiste il collegamento: se manca si crea"""
    link = "/dev/disk/by-uuid/" + uuid(dev)
    if not os.path.exists(link):
        os.makedirs(os.path.dirname(link), exist_ok=True)
        os.symlink(dev, link)

def avvio(disco, efi):
    """rimette il programma di avvio e l'immagine iniziale dentro il sistema ripristinato"""
    montati = []
    try:
        for d, extra in (("/dev", ["--rbind"]), ("/proc", ["--bind"]), ("/sys", ["--rbind"]), ("/run", ["--bind"])):
            cmd("mount", *extra, d, BERSAGLIO + d); montati.append(BERSAGLIO + d)
            if extra == ["--rbind"]: cmd("mount", "--make-rslave", BERSAGLIO + d)
        dentro = lambda *a: cmd("chroot", BERSAGLIO, "/usr/bin/env", "PATH=/usr/sbin:/usr/bin:/sbin:/bin", *a)
        dentro("update-initramfs", "-u", "-k", "all")
        if efi:
            comuni = ["grub-install", "--target=x86_64-efi", "--efi-directory=/boot/efi", "--recheck"]
            dentro(*comuni, "--removable")                    # parte anche su un computer che non lo conosce ancora
            subprocess.run(["chroot", BERSAGLIO, *comuni], capture_output=True)     # voce nel menu del computer
        else:
            dentro("grub-install", "--target=i386-pc", "--recheck", disco)
        dentro("update-grub")
    finally:
        for p in reversed(montati): subprocess.run(["umount", "-R", p], capture_output=True)

def ripristina(repo, chiave, copia, disco, efi=None, passo=lambda t: None):
    if efi is None: efi = os.path.isdir("/sys/firmware/efi")
    info = [c for c in M.copie(repo, chiave) if c["id"] == copia]        # controlla anche la password, PRIMA di cancellare
    if not info or not info[0]["tutto"]: raise M.Errore("Quella copia non contiene tutto il computer.")
    passo("Controllo che la copia si legga…")
    M.restic(repo, ["check"], chiave)
    try:
        passo("Preparo il disco…")
        efi_dev, radice_dev = partiziona(disco, efi)
        monta(radice_dev, efi_dev)
        passo("Rimetto i file (può volerci molto)…")
        M.restic(repo, ["restore", copia, "--target", BERSAGLIO], chiave)
        for d, modo in (("proc", 0o555), ("sys", 0o555), ("dev", 0o755), ("run", 0o755), ("tmp", 0o1777), ("var/tmp", 0o1777), ("mnt", 0o755), ("media", 0o755)):
            p = os.path.join(BERSAGLIO, d); os.makedirs(p, exist_ok=True); os.chmod(p, modo)
        fstab = os.path.join(BERSAGLIO, "etc/fstab")
        vecchio = open(fstab, encoding="utf-8").read() if os.path.exists(fstab) else ""
        with open(fstab, "w", encoding="utf-8") as f: f.write(nuovo_fstab(vecchio, uuid(radice_dev), uuid(efi_dev) if efi_dev else None))
        for r in ("etc/initramfs-tools/conf.d/resume", "etc/crypttab"):
            p = os.path.join(BERSAGLIO, r)
            if os.path.exists(p): os.remove(p)
        passo("Rimetto l'avvio…")
        nome_stabile(radice_dev)
        avvio(disco, efi)
    finally:
        subprocess.run(["sync"])
        subprocess.run(["umount", "-R", BERSAGLIO], capture_output=True)
    passo("Fatto. Spegni, togli la chiavetta e riaccendi.")
