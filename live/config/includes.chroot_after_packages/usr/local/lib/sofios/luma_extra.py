"""Aggiunte di Luma: Wi-Fi e Bluetooth, «dove si cambia», errori di battitura, «annulla»."""
import difflib, os, re, shutil, subprocess

# parole -> (nome della pagina, modulo delle Impostazioni)
PAGINE = (
    (r"wi ?fi|rete|internet|vpn", "Rete", "kcm_networkmanagement"),
    (r"bluetooth", "Bluetooth", "kcm_bluetooth"),
    (r"sfondo", "Sfondo", "kcm_wallpaper"),
    (r"risoluzione|schermo|monitor", "Schermo", "kcm_kscreen"),
    (r"audio|volume|suono|altoparlant|microfono", "Audio", "kcm_pulseaudio"),
    (r"stampant", "Stampanti", "kcm_printer_manager"),
    (r"lingua", "Lingua", "kcm_regionandlang"),
    (r"data|ora|orario|fuso", "Data e ora", "kcm_clock"),
    (r"tastiera", "Tastiera", "kcm_keyboard"),
    (r"mouse", "Mouse", "kcm_mouse"),
    (r"touchpad", "Touchpad", "kcm_touchpad"),
    (r"password|utente|foto|accesso automatico", "Utenti", "kcm_users"),
    (r"notific", "Notifiche", "kcm_notifications"),
    (r"batteria|sospensione|risparmio|spegne lo schermo", "Energia", "kcm_powerdevilprofilesconfig"),
    (r"scorciatoi", "Scorciatoie", "kcm_keys"),
    (r"carattere|scritte|font", "Caratteri", "kcm_fonts"),
    (r"predefinit|apre con", "Applicazioni predefinite", "kcm_componentchooser"),
)

def dove(t):
    """frase gia' normalizzata: «dove si cambia lo sfondo» -> ("Sfondo", "kcm_wallpaper"); None se non e' una domanda del genere"""
    if not re.search(r"\b(dove si (cambia|regola|imposta|mette)|come (si )?(cambio|cambia|regolo|imposto)|impostazioni (di |del |della |dello )?)\b", t):
        return None
    for regola, nome, modulo in PAGINE:
        if re.search(r"\b(%s)" % regola, t):
            return nome, modulo
    return None

def apri_pagina(modulo):
    for comando in (["systemsettings", modulo], ["kcmshell6", modulo]):
        if shutil.which(comando[0]):
            subprocess.Popen(comando, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
            return True
    return False

def radio(t):
    """«spegni il bluetooth» -> ("bluetooth", False); None se non riguarda Wi-Fi o Bluetooth"""
    cosa = "wifi" if re.search(r"\bwi ?fi\b", t) else "bluetooth" if "bluetooth" in t else None
    if not cosa:
        return None
    if re.search(r"\b(spegni|spegnere|disattiva|disattivare|chiudi|togli|stacca)\b", t):
        return cosa, False
    if re.search(r"\b(accendi|accendere|attiva|attivare|riaccendi)\b", t):
        return cosa, True
    return None

def metti_radio(cosa, acceso):
    stato = "on" if acceso else "off"
    comando = ["nmcli", "radio", "wifi", stato] if cosa == "wifi" else ["bluetoothctl", "power", stato]
    try:
        return subprocess.run(comando, capture_output=True, timeout=15).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False

# parole che Luma conosce, per capire gli errori di battitura
NOTE = ("apri chiudi installa disinstalla cerca volume luminosita tema chiaro scuro alza abbassa muto aiuto schermata accendi spegni "
        "bluetooth wifi annulla novita impostazioni stampante sfondo").split()

def forse(t, altre=()):
    """la frase con le parole corrette, se ce n'e' qualcuna quasi uguale a una conosciuta; altrimenti None"""
    conosciute = NOTE + list(altre)
    fuori, cambiata = [], False
    for p in t.split():
        if p in conosciute or len(p) < 4:
            fuori.append(p); continue
        vicine = difflib.get_close_matches(p, conosciute, 1, 0.74)
        fuori.append(vicine[0] if vicine else p)
        cambiata = cambiata or bool(vicine)
    return " ".join(fuori) if cambiata else None

def volume_adesso():
    """(percentuale, muto) oppure None"""
    try:
        r = subprocess.run(["wpctl", "get-volume", "@DEFAULT_AUDIO_SINK@"], capture_output=True, text=True, timeout=10)
        m = re.search(r"Volume:\s*([\d.]+)", r.stdout)
        if r.returncode == 0 and m:
            return round(float(m.group(1)) * 100), "MUTED" in r.stdout
        r = subprocess.run(["pactl", "get-sink-volume", "@DEFAULT_SINK@"], capture_output=True, text=True, timeout=10, env=dict(os.environ, LC_ALL="C"))
        m = re.search(r"(\d+)%", r.stdout)
        z = subprocess.run(["pactl", "get-sink-mute", "@DEFAULT_SINK@"], capture_output=True, text=True, timeout=10, env=dict(os.environ, LC_ALL="C"))
        return (int(m.group(1)), "yes" in z.stdout) if r.returncode == 0 and m else None
    except (OSError, subprocess.TimeoutExpired):
        return None

def luminosita_adesso(comando):
    """percentuale oppure None; comando = il busctl che usa gia' Luma"""
    try:
        m = subprocess.run(comando + ["brightnessMax"], capture_output=True, text=True, timeout=10)
        a = subprocess.run(comando + ["brightness"], capture_output=True, text=True, timeout=10)
        return round(int(a.stdout.split()[-1]) * 100 / int(m.stdout.split()[-1]))
    except (OSError, ValueError, IndexError, ZeroDivisionError, subprocess.TimeoutExpired):
        return None

def tema_adesso():
    try:
        r = subprocess.run(["kreadconfig6", "--file", "kdeglobals", "--group", "KDE", "--key", "LookAndFeelPackage"], capture_output=True, text=True, timeout=10)
        return "chiaro" if r.stdout.strip() == "org.sofios.light" else "scuro"
    except (OSError, subprocess.TimeoutExpired):
        return None
