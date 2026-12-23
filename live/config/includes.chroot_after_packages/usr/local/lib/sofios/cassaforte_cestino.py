"""Cestino delle password: le voci eliminate restano 30 giorni in un secondo file cifrato (stessa password della cassaforte).
La cassaforte resta nel formato di sempre, quindi il tablet non cambia."""
import copy, datetime, os
from pykeepass import PyKeePass, create_database
import cassaforte_unione as CU

GIORNI = 30

def _file(cassaforte):
    return os.path.join(os.path.dirname(cassaforte), ".cestino.kdbx")

def _apri(cassaforte, password):
    p = _file(cassaforte)
    if os.path.exists(p):
        return PyKeePass(p, password=password)
    kp = create_database(p, password=password)
    CU.parametri_nuova(kp)
    kp.save()
    os.chmod(p, 0o600)
    return kp

def _ora():
    return datetime.datetime.now(datetime.timezone.utc)

def metti(cassaforte, password, voce):
    """copia la voce nel cestino (prima di toglierla dalla cassaforte)"""
    kp = _apri(cassaforte, password)
    for v in kp.entries:
        if v.uuid == voce.uuid:
            v.delete()
    el = copy.deepcopy(voce._element)
    kp.root_group._element.append(el)
    next(v for v in kp.entries if v.uuid == voce.uuid).mtime = _ora()     # qui la data e' quella di eliminazione
    kp.save()

def elenco(cassaforte, password, ora=None):
    """le voci nel cestino, dalla piu' recente; quelle vecchie di 30 giorni spariscono"""
    if not os.path.exists(_file(cassaforte)):
        return []
    kp = _apri(cassaforte, password)
    limite = (ora or _ora()) - datetime.timedelta(days=GIORNI)
    vecchie = [v for v in kp.entries if v.mtime < limite]
    for v in vecchie:
        v.delete()
    if vecchie:
        kp.save()
    return sorted(kp.entries, key=lambda v: v.mtime, reverse=True)

def ripristina(cassaforte, password, kp_principale, uuid):
    """rimette la voce nella cassaforte (chi chiama salva); restituisce True se c'era"""
    kp = _apri(cassaforte, password)
    voce = next((v for v in kp.entries if v.uuid == uuid), None)
    if voce is None:
        return False
    kp_principale.root_group._element.append(copy.deepcopy(voce._element))
    nuova = next(v for v in kp_principale.entries if v.uuid == uuid)
    CU.modificata(nuova)                          # piu' recente dell'eliminazione: l'unione la tiene in vita
    u = CU._b64(uuid)
    nodo = CU._nodo_eliminati(kp_principale)
    for x in nodo.findall("DeletedObject"):
        if x.findtext("UUID") == u:
            nodo.remove(x)
    voce.delete()
    kp.save()
    return True

def cambia_password(cassaforte, vecchia, nuova):
    p = _file(cassaforte)
    if not os.path.exists(p):
        return
    try:
        kp = PyKeePass(p, password=vecchia)
    except Exception:
        os.remove(p)                              # non deve restare apribile con un'altra password
        return
    kp.password = nuova
    kp.save()

def prima(voce):
    """[(quando, password)] delle password di prima, dalla piu' recente, senza ripetizioni"""
    viste, fuori = {voce.password}, []
    for v in sorted(voce.history, key=lambda v: v.mtime, reverse=True):
        if v.password and v.password not in viste:
            viste.add(v.password)
            fuori.append((v.mtime, v.password))
    return fuori
