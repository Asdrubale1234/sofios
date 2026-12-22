#!/usr/bin/env python3
"""Prova il convertitore PDF fuori dal sistema. Servono LibreOffice e pdfunite."""
import os, sys, subprocess, tempfile
os.environ["QT_QPA_PLATFORM"] = "offscreen"; sys.dont_write_bytecode = True
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../live/config/includes.chroot_after_packages")
sys.path.insert(0, R + "/usr/local/lib/sofios")
from PyQt6.QtGui import QImage, QColor
from PyQt6.QtWidgets import QApplication
app = QApplication([])
import converti_motore as M
esiti = []
def prova(nome, ok): esiti.append(ok); print("OK    " if ok else "ERRORE", nome)
def pagine(p): return int([r for r in subprocess.run(["pdfinfo", p], capture_output=True, text=True).stdout.splitlines() if r.startswith("Pages")][0].split()[1])
with tempfile.TemporaryDirectory() as d:
    open(d + "/nota.txt", "w").write("Prova è à\n"); open(d + "/conti.csv", "w").write("voce,euro\nspesa,10\n")
    for tipo, da in (("docx", "nota.txt"), ("xlsx", "conti.csv")):
        subprocess.run(["soffice", "--headless", "--convert-to", tipo, "--outdir", d, d + "/" + da], capture_output=True)
    os.rename(d + "/nota.docx", d + "/Lettera di prova.docx")
    img = QImage(800, 500, QImage.Format.Format_RGB32); img.fill(QColor("orange")); img.save(d + "/foto.png")
    f = [d + "/Lettera di prova.docx", d + "/conti.xlsx", d + "/foto.png"]
    fatti, err = M.converti(f); prova("Word, Excel e foto diventano PDF", len(fatti) == 3 and not err)
    subprocess.run(["soffice", "--headless", "--convert-to", "odp", "--outdir", d, d + "/nota.txt"], capture_output=True)
    open(d + "/d.fodp", "w").write('<?xml version="1.0"?><office:document xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" xmlns:draw="urn:oasis:names:tc:opendocument:xmlns:drawing:1.0" office:version="1.3" office:mimetype="application/vnd.oasis.opendocument.presentation"><office:body><office:presentation><draw:page draw:name="1"/></office:presentation></office:body></office:document>')
    subprocess.run(["soffice", "--headless", "--convert-to", "pptx", "--outdir", d, d + "/d.fodp"], capture_output=True)
    pp, err = M.converti([d + "/d.pptx"]); prova("PowerPoint diventa PDF", len(pp) == 1 and not err)
    due, err = M.converti(f[2:]); prova("non sovrascrive un PDF che c'è già", due == [d + "/foto (2).pdf"])
    uno, err = M.converti(f + fatti[:1], unisci=True)
    prova("unisce file e PDF in uno solo, 4 pagine", len(uno) == 1 and not err and pagine(uno[0]) == 4)
    x, err = M.converti(fatti[:1]); prova("un PDF senza unire viene segnalato", not x and len(err) == 1)
    open(d + "/rotto.pdf", "w").write("non sono un pdf")
    x, err = M.converti([fatti[0], d + "/rotto.pdf"], unisci=True)
    prova("PDF rovinato: avvisa e non lascia file a metà", not x and err and not os.path.exists(d + "/PDF unito (2).pdf"))
    g = {"__name__": "finestra"}; os.environ["SOFIOS_LIB"] = R + "/usr/local/lib/sofios"
    exec(compile(open(R + "/usr/local/bin/sofios-converti").read(), "sofios-converti", "exec"), g)
    w = g["Finestra"](); w.aggiungi(f); w.elenco.setCurrentRow(2); w.sposta(-1)
    prova("finestra: aggiunge e riordina", [os.path.basename(x) for x in w.files()] == ["Lettera di prova.docx", "foto.png", "conti.xlsx"])
    w.unisci.setChecked(True); w.converti(); w.lavoro.wait(); app.processEvents()
    prova("finestra: converte e unisce", "Fatto:" in w.messaggio.text() and w.elenco.count() == 0)
print("RIEPILOGO: %d su %d" % (sum(esiti), len(esiti)))
sys.exit(0 if all(esiti) else 1)
