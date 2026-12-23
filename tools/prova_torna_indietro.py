#!/usr/bin/python3
"""Prove di «Torna com'era prima» con un disco finto. Dalla radice: python3 tools/prova_torna_indietro.py"""
import glob, json, os, subprocess, tempfile
P = os.path.abspath("live/config/includes.chroot_after_packages/usr/local/lib/sofios/torna-indietro")
errori = 0
def ok(nome, x):
    global errori
    print(("ok  " if x else "NO  ") + nome); errori += not x
def scrivi(p, t):
    os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "w").write(t)
def lancia(d):
    r = subprocess.run([P], env=dict(os.environ, SOFIOS_PROVA_BTRFS=d), capture_output=True, text=True)
    return json.loads(r.stdout.strip().splitlines()[-1])

d = tempfile.mkdtemp(prefix="prova-torna-")
scrivi(d + "/@/versione", "nuova")
ok("senza copie lo dice e non cambia niente", not lancia(d)["ok"] and open(d + "/@/versione").read() == "nuova")
for n, v, descr in ((1, "vecchissima", "Prima di un aggiornamento"), (2, "di prima", "Prima di un aggiornamento"), (3, "altra", "a mano")):
    scrivi("%s/@/.snapshots/%d/info.xml" % (d, n), "<snapshot><date>2026-12-2%d 10:00:00</date><description>%s</description></snapshot>" % (n, descr))
    scrivi("%s/@/.snapshots/%d/snapshot/versione" % (d, n), v)
r = lancia(d)
ok("torna all'ultima copia di prima di un aggiornamento", r["ok"] and r["data"].startswith("2026-12-22") and open(d + "/@/versione").read() == "di prima")
ok("le copie restano", os.path.isfile(d + "/@/.snapshots/3/info.xml"))
vecchi = glob.glob(d + "/@prima-del-ritorno-*")
ok("il sistema di adesso resta da parte", len(vecchi) == 1 and open(vecchi[0] + "/versione").read() == "nuova")
print("errori", errori); raise SystemExit(errori)
