"""PDF gia' fatti: rimpicciolirli, sistemare le pagine, firmarli. Usa programmi noti (Ghostscript, qpdf, poppler); non sovrascrive mai."""
import os, re, shutil, subprocess, tempfile
from PyQt6.QtCore import Qt, QMarginsF, QRect, QSizeF
from PyQt6.QtGui import QImage, QImageReader, QPageLayout, QPageSize, QPainter, QPdfWriter, qAlpha, qBlue, qGray, qGreen, qRed, qRgba
import converti_motore as M

def _fa(comando, motivo):
    try:
        r = subprocess.run(comando, capture_output=True, text=True, timeout=300)
    except OSError:
        raise RuntimeError("manca un componente (%s)" % comando[0])
    if r.returncode not in ((0, 3) if comando[0] == "qpdf" else (0,)):      # qpdf: 3 = fatto con avvisi
        raise RuntimeError(motivo)
    return r.stdout

def peso(f):
    b = os.path.getsize(f)
    return ("%.1f MB" % (b / 1e6)).replace(".", ",") if b >= 10**6 else "%d KB" % max(1, b // 1000)

def _nuovo(f, coda):
    return M.libero(os.path.dirname(os.path.abspath(f)), "%s %s" % (os.path.splitext(os.path.basename(f))[0], coda))

def rimpicciolisci(f):
    """(nuovo file, peso prima, peso dopo); errore se non diventa piu' piccolo"""
    out = _nuovo(f, "leggero")
    _fa(["gs", "-sDEVICE=pdfwrite", "-dPDFSETTINGS=/ebook", "-dSAFER", "-dBATCH", "-dNOPAUSE", "-dQUIET", "-sOutputFile=" + out, os.path.abspath(f)],
        "non riesco a rimpicciolirlo: forse è protetto o rovinato")
    if os.path.getsize(out) >= os.path.getsize(f):
        os.remove(out)
        raise RuntimeError("è già leggero: non si può rimpicciolire di più")
    return out, peso(f), peso(out)

def misure(f):
    """[(larghezza, altezza)] in punti, come si vede la pagina"""
    t = _fa(["pdfinfo", "-f", "1", "-l", "100000", os.path.abspath(f)], "non riesco a leggerlo: forse è protetto")
    lati = re.findall(r"Page\s+\d+\s+size:\s+([\d.]+) x ([\d.]+)", t)
    giri = re.findall(r"Page\s+\d+\s+rot:\s+(\d+)", t)
    return [(float(h), float(w)) if i < len(giri) and giri[i] in ("90", "270") else (float(w), float(h)) for i, (w, h) in enumerate(lati)]

def miniature(f, cartella, lato=150):
    _fa(["pdftoppm", "-png", "-scale-to", str(lato), os.path.abspath(f), os.path.join(cartella, "p")], "non riesco a mostrare le pagine")
    nomi = [n for n in os.listdir(cartella) if n.startswith("p-") and n.endswith(".png")]
    return [os.path.join(cartella, n) for n in sorted(nomi, key=lambda n: int(n[2:-4]))]

def componi(f, pagine, coda="modificato"):
    """pagine = [(numero da 1, gradi da aggiungere)] nell'ordine voluto"""
    if not pagine:
        raise RuntimeError("non è rimasta nessuna pagina")
    out = _nuovo(f, coda)
    comando = ["qpdf", "--empty", "--pages", os.path.abspath(f), ",".join(str(n) for n, _ in pagine), "--"]
    for gradi in (90, 180, 270):
        quali = [str(i) for i, (_, g) in enumerate(pagine, 1) if g % 360 == gradi]
        if quali:
            comando.append("--rotate=+%d:%s" % (gradi, ",".join(quali)))
    _fa(comando + [out], "non riesco a salvare le pagine")
    return out

FIRMA = os.path.join(os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share"), "sofios", "firma.png")

def salva_firma(foto, destinazione=None):
    """dalla foto di una firma su foglio bianco: toglie il bianco, ritaglia e la conserva"""
    destinazione = destinazione or FIRMA
    r = QImageReader(foto); r.setAutoTransform(True)
    im = r.read()
    if im.isNull():
        raise RuntimeError("non riesco a leggere la foto")
    if im.width() > 1000:
        im = im.scaledToWidth(1000, Qt.TransformationMode.SmoothTransformation)
    im = im.convertToFormat(QImage.Format.Format_ARGB32)
    w, h = im.width(), im.height()
    chiari = sorted(qGray(im.pixel(x, y)) for y in range(0, h, 4) for x in range(0, w, 4))
    soglia = chiari[len(chiari) // 2] * 0.75          # il foglio e' il colore di mezzo
    x0, y0, x1, y1 = w, h, -1, -1
    for y in range(h):
        for x in range(w):
            p = im.pixel(x, y)
            if qGray(p) < soglia:
                im.setPixel(x, y, qRgba(qRed(p), qGreen(p), qBlue(p), 255))
                x0, y0, x1, y1 = min(x0, x), min(y0, y), max(x1, x), max(y1, y)
            else:
                im.setPixel(x, y, qRgba(255, 255, 255, 0))
    if x1 < 0:
        raise RuntimeError("nella foto non vedo la firma: usa un foglio bianco e una penna scura")
    os.makedirs(os.path.dirname(destinazione), exist_ok=True)
    im.copy(x0, y0, x1 - x0 + 1, y1 - y0 + 1).save(destinazione, "PNG")
    os.chmod(destinazione, 0o600)

def firma(f, pagina, posto="destra", immagine=None):
    """mette la firma in basso (sinistra, centro, destra) sulla pagina indicata"""
    im = QImage(immagine or FIRMA)
    if im.isNull():
        raise RuntimeError("manca la firma: fotografala prima")
    tutte = misure(f)
    if not 1 <= pagina <= len(tutte):
        raise RuntimeError("quella pagina non c'è")
    larga, alta = tutte[pagina - 1]
    out = _nuovo(f, "firmato")
    with tempfile.TemporaryDirectory() as t:
        foglio = os.path.join(t, "firma.pdf")
        w = QPdfWriter(foglio); w.setResolution(72)
        w.setPageSize(QPageSize(QSizeF(larga, alta), QPageSize.Unit.Point, "", QPageSize.SizeMatchPolicy.ExactMatch))
        w.setPageMargins(QMarginsF(0, 0, 0, 0), QPageLayout.Unit.Point)
        lw = round(larga * 0.28); lh = round(lw * im.height() / im.width())
        if lh > alta * 0.12:
            lh = round(alta * 0.12); lw = round(lh * im.width() / im.height())
        x = {"sinistra": round(larga * 0.08), "centro": round((larga - lw) / 2)}.get(posto, round(larga * 0.92 - lw))
        p = QPainter(w); p.drawImage(QRect(x, round(alta * 0.92 - lh), lw, lh), im); p.end()
        _fa(["qpdf", os.path.abspath(f), "--overlay", foglio, "--to=%d" % pagina, "--", out], "non riesco a mettere la firma")
    return out
