#!/bin/bash
# Prova «Torna com'era prima» su un SofiOS INSTALLATO in macchina virtuale (/tmp/disco.qcow2).
# Primo avvio: istantanea, modifica il sistema, torna indietro. Secondo avvio: controlla che parta e che sia tornato.
# Uso: sudo tools/prova-torna-vm.sh <cartella-uscita>
set -eu
OUT="$1"; mkdir -p "$OUT"; L=live/config/includes.chroot_after_packages/usr/local/lib/sofios
modprobe nbd max_part=8; qemu-nbd -c /dev/nbd0 /tmp/disco.qcow2; sleep 2
M=$(mktemp -d); mount -o subvol=@ /dev/nbd0p2 "$M"
install -D -m755 $L/istantanea "$M/usr/local/lib/sofios/istantanea"
install -D -m755 $L/torna-indietro "$M/usr/local/lib/sofios/torna-indietro"
cat > "$M/usr/local/sbin/prova-torna" <<'VM'
#!/bin/sh
exec >/dev/ttyS0 2>&1
S=/boot/efi/sofios-prova-torna     # sta sulla partizione EFI: non torna indietro col sistema
F=1; [ -f $S ] && F=2
echo "TORNA fase$F: radice=$(findmnt -no SOURCE /)"
if [ $F = 1 ]; then
  echo prima > /etc/sofios-segno
  /usr/local/lib/sofios/istantanea; snapper -c root list
  echo dopo > /etc/sofios-segno; touch /etc/sofios-aggiunto-dopo
  R=$(/usr/local/lib/sofios/torna-indietro); echo "TORNA risultato: $R"
  echo "$R" | grep -q '"ok": true' && touch $S
else
  echo "TORNA segno=$(cat /etc/sofios-segno) aggiunto-dopo=$(test -e /etc/sofios-aggiunto-dopo && echo c-e-ancora || echo sparito)"
  rm -f /run/sofios-istantanea; /usr/local/lib/sofios/istantanea; snapper -c root list
  echo "TORNA servizi falliti: $(systemctl --failed --no-legend --plain | awk '{print $1}' | tr '\n' ' ')"
  btrfs subvolume list / | awk '{print "TORNA sottovolume " $NF}'
fi
echo "TORNA fine fase$F"; sync; systemctl poweroff
VM
chmod 755 "$M/usr/local/sbin/prova-torna"
printf '[Unit]\nAfter=multi-user.target\n[Service]\nType=simple\nExecStart=/usr/local/sbin/prova-torna\n[Install]\nWantedBy=multi-user.target\n' > "$M/etc/systemd/system/prova-torna.service"
ln -sf ../prova-torna.service "$M/etc/systemd/system/multi-user.target.wants/prova-torna.service"
umount "$M"; qemu-nbd -d /dev/nbd0; sleep 2
CODE=/usr/share/OVMF/OVMF_CODE_4M.fd; [ -f $CODE ] || CODE=/usr/share/OVMF/OVMF_CODE.fd
for f in 1 2; do
  timeout 600 qemu-system-x86_64 -machine q35,accel=kvm:tcg -cpu max -smp 2 -m 4096 -vga std -display none -no-reboot \
    -drive file=/tmp/disco.qcow2,if=virtio,format=qcow2 -nic user,model=virtio-net-pci \
    -drive if=pflash,format=raw,readonly=on,file=$CODE -drive if=pflash,format=raw,file=/tmp/OVMF_VARS.fd \
    -serial file:"$OUT/seriale$f.txt" || echo "avvio $f: tempo scaduto o errore"
  echo "== avvio $f"; grep -a -A8 'TORNA\|# .*Type' "$OUT/seriale$f.txt" | grep -a 'TORNA\|│\||' || tail -c 1500 "$OUT/seriale$f.txt"
done
grep -aq 'segno=prima aggiunto-dopo=sparito' "$OUT/seriale2.txt" && echo "ESITO: riuscito" || { echo "ESITO: NON riuscito"; exit 1; }
