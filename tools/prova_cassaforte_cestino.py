#!/usr/bin/env python3
"""Cestino della Cassaforte e password di prima."""
import datetime, os, sys, tempfile
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "live/config/includes.chroot_after_packages/usr/local/lib/sofios"))
from pykeepass import create_database, PyKeePass
import cassaforte_cestino as CC, cassaforte_unione as CU
errori = 0
def ok(cosa, vero):
    global errori
    print(("ok  " if vero else "NO  ") + cosa); errori += 0 if vero else 1
f = os.path.join(tempfile.mkdtemp(), "cassaforte.kdbx")
kp = create_database(f, password="prova-password")
e = kp.add_entry(kp.root_group, "Posta", "luca", "vecchia")
e.save_history(); e.password = "nuova"; CU.modificata(e); kp.save()
ok("password di prima", [p for _, p in CC.prima(e)] == ["vecchia"])
u = e.uuid
CC.metti(f, "prova-password", e); CU.elimina_voce(kp, e); kp.save()
ok("nel cestino", [v.title for v in CC.elenco(f, "prova-password")] == ["Posta"] and not kp.entries)
ok("ripristinata", CC.ripristina(f, "prova-password", kp, u)); kp.save()
kp = PyKeePass(f, password="prova-password")
ok("di nuovo in cassaforte, non piu' tra le eliminate", [v.title for v in kp.entries] == ["Posta"] and CU._b64(u) not in CU._eliminati(kp))
CC.metti(f, "prova-password", kp.entries[0])
CC.cambia_password(f, "prova-password", "altra-password")
ok("cestino con la password nuova", len(CC.elenco(f, "altra-password")) == 1)
ok("dopo 31 giorni sparisce", CC.elenco(f, "altra-password", ora=datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(days=31)) == [])
print("errori:", errori); sys.exit(1 if errori else 0)
