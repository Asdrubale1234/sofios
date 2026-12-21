"""Cassaforte Password: importazione da CSV, codici a 6 cifre (TOTP, RFC 6238) e controllo delle password deboli o ripetute.
Tutto sul dispositivo: nessuna password esce da qui."""
import base64, csv, hashlib, hmac, io, struct, time
from urllib.parse import urlparse, parse_qs, quote
from cassaforte_ponte import sito

# ---------- importazione ----------
COLONNE = {"titolo": ("title", "name"), "url": ("url", "login_uri", "website"), "utente": ("username", "login_username"),
           "password": ("password", "login_password"), "note": ("notes", "note"), "otp": ("otpauth", "login_totp")}

def leggi_csv(percorso):
    """righe di un file esportato da iPhone/Mac (Password di Apple), Chrome, Firefox o Bitwarden. ValueError se non e' un file di password."""
    with open(percorso, "rb") as f: dati = f.read(20 * 1024 * 1024)
    testo = dati.decode("utf-8-sig", errors="replace")
    righe = csv.DictReader(io.StringIO(testo, newline=""))
    nomi = {(n or "").strip().lower(): n for n in (righe.fieldnames or [])}
    col = {k: next((nomi[a] for a in alt if a in nomi), None) for k, alt in COLONNE.items()}
    if not col["password"] or not (col["url"] or col["titolo"]): raise ValueError("non e' un file di password")
    return [{k: (r.get(n) or "") if n else "" for k, n in col.items()} for r in righe]

def importa(kp, righe):
    """aggiunge le righe alla cassaforte, senza doppioni. Ritorna (aggiunte, gia_presenti, senza_password)."""
    chiave = lambda url, titolo, utente, pw: (sito(url) or titolo.strip().lower(), utente, pw)
    presenti = {chiave(e.url or "", e.title or "", e.username or "", e.password or "") for e in kp.entries}
    agg = doppie = vuote = 0
    for r in righe:
        if not r["password"]: vuote += 1; continue
        titolo = (r["titolo"].strip() or sito(r["url"]) or "Senza nome")[:80]
        k = chiave(r["url"], titolo, r["utente"], r["password"])
        if k in presenti: doppie += 1; continue
        e = kp.add_entry(kp.root_group, titolo, r["utente"], r["password"], url=r["url"] or None, notes=r["note"] or None, force_creation=True)
        u = otp_uri(r["otp"], titolo)
        if u: e.otp = u
        presenti.add(k); agg += 1
    return agg, doppie, vuote

# ---------- codici a 6 cifre ----------
def _parametri(testo):
    testo = (testo or "").strip()
    if testo.lower().startswith("otpauth://"):
        u = urlparse(testo); q = {k.lower(): v[0] for k, v in parse_qs(u.query).items()}
        if u.netloc.lower() != "totp": return None
        chiave = q.get("secret", ""); cifre = q.get("digits", "6"); periodo = q.get("period", "30"); alg = q.get("algorithm", "SHA1")
    else:
        chiave, cifre, periodo, alg = testo, "6", "30", "SHA1"
    chiave = chiave.replace(" ", "").replace("-", "").upper().rstrip("=")
    try:
        k = base64.b32decode(chiave + "=" * (-len(chiave) % 8)); cifre = int(cifre); periodo = int(periodo)
    except (ValueError, TypeError):
        return None
    h = {"SHA1": hashlib.sha1, "SHA256": hashlib.sha256, "SHA512": hashlib.sha512}.get(alg.upper())
    if not k or h is None or not 6 <= cifre <= 8 or periodo < 5: return None
    return k, cifre, periodo, h

def otp_uri(testo, titolo):
    """il testo da salvare (formato otpauth, lo leggono anche le altre app KeePass); None se non e' una chiave valida"""
    if _parametri(testo) is None: return None
    testo = testo.strip()
    if testo.lower().startswith("otpauth://"): return testo
    return "otpauth://totp/%s?secret=%s" % (quote(titolo or "SofiOS"), testo.replace(" ", "").replace("-", "").upper().rstrip("="))

def codice(testo, adesso=None):
    """(codice, secondi che restano) oppure None"""
    p = _parametri(testo)
    if p is None: return None
    k, cifre, periodo, h = p
    t = int(time.time() if adesso is None else adesso)
    m = hmac.new(k, struct.pack(">Q", t // periodo), h).digest()
    i = m[-1] & 15
    n = (struct.unpack(">I", m[i:i + 4])[0] & 0x7fffffff) % 10 ** cifre
    return str(n).zfill(cifre), periodo - t % periodo

# ---------- password deboli o ripetute ----------
COMUNI = {"password", "password1", "123456", "1234567", "12345678", "123456789", "1234567890", "qwerty", "qwertyuiop",
          "11111111", "00000000", "abc12345", "iloveyou", "admin123", "ciaociao", "juventus", "forzamilan", "amoremio"}

def debole(pw, utente=""):
    if not pw: return False
    classi = sum((any(c.islower() for c in pw), any(c.isupper() for c in pw), any(c.isdigit() for c in pw), any(not c.isalnum() for c in pw)))
    nome = (utente or "").split("@")[0].lower()
    return len(pw) < 10 or pw.lower() in COMUNI or len(set(pw)) < 5 or (len(pw) < 14 and classi < 2) or (len(nome) >= 4 and nome in pw.lower())

def avvisi(voci):
    """{uuid: [frasi]} solo per le voci con un problema"""
    per_pw = {}
    for e in voci:
        if e.password: per_pw.setdefault(e.password, []).append(e)
    out = {}
    for e in voci:
        frasi = []
        if debole(e.password, e.username): frasi.append("Password debole: conviene cambiarla.")
        altre = [x.title or "(senza nome)" for x in per_pw.get(e.password, []) if x.uuid != e.uuid]
        if altre: frasi.append("Password usata anche in: " + ", ".join(altre[:3]) + ("…" if len(altre) > 3 else ""))
        if frasi: out[e.uuid] = frasi
    return out
