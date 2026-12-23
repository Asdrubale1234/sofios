#!/bin/sh
# Prova di «Ho dimenticato la password» su due dischi finti (btrfs con «@» ed ext4) con un Debian vero dentro. Da root.
A="$(dirname "$0")/../live/config/includes.chroot_after_packages/usr/local/lib/sofios/password-aiutante"
errori=0
controlla() { if [ "$2" = 0 ]; then echo "ok  $1"; else echo "NO  $1"; errori=$((errori+1)); fi; }
chiedi() { printf '%s' "$1" | python3 "$A"; }
verifica() { # disco cartella password -> 0 se la password e' quella (letta dal file del disco)
  mount "$1" /mnt/v || return 1
  h=$(awk -F: '$1=="mario"{print $2}' /mnt/v$2/etc/shadow); umount /mnt/v
  perl -e 'exit(crypt($ARGV[0], $ARGV[1]) eq $ARGV[1] ? 0 : 1)' "$3" "$h"; }
C=$(docker create debian:trixie); docker export "$C" -o /tmp/debian.tar; docker rm "$C" >/dev/null
mkdir -p /mnt/v
for fs in btrfs ext4; do
  rm -f /tmp/$fs.img; truncate -s 1G /tmp/$fs.img; D=$(losetup -f --show /tmp/$fs.img); mkfs.$fs -q "$D"; udevadm settle
  mount "$D" /mnt/v; R=/mnt/v; S=""
  if [ $fs = btrfs ]; then btrfs -q subvolume create /mnt/v/@; R=/mnt/v/@; S=/@; fi
  tar -xf /tmp/debian.tar -C $R
  printf 'NAME="SofiOS"\nID=sofios\n' > $R/usr/lib/os-release
  chroot $R useradd -m -c "Mario Rossi" mario; echo "mario:vecchia" | chroot $R chpasswd; umount /mnt/v; udevadm trigger --settle "$D"; udevadm settle
  lsblk -p -l -o PATH,FSTYPE "$D"
  verifica $D "$S" vecchia; controlla "$fs: password di partenza" $?
  chiedi '{"azione":"elenco"}' | grep -q '"utente": "mario"'; [ $? != 0 ]; controlla "$fs: senza chiavetta rifiuta" $?
  mkdir -p /run/live
  chiedi '{"azione":"elenco"}' | tee /tmp/elenco; grep -q "$D" /tmp/elenco; controlla "$fs: trova l'utente" $?
  chiedi "{\"azione\":\"cambia\",\"dev\":\"$D\",\"utente\":\"root\",\"password\":\"x\"}" | grep -q errore; controlla "$fs: root non si tocca" $?
  chiedi "{\"azione\":\"cambia\",\"dev\":\"$D\",\"utente\":\"mario\",\"password\":\"Nuova: con spazi è 9\"}" | grep -q fatto; controlla "$fs: cambia" $?
  rmdir /run/live
  verifica $D "$S" "Nuova: con spazi è 9"; controlla "$fs: la nuova password vale" $?
  verifica $D "$S" vecchia; [ $? != 0 ]; controlla "$fs: la vecchia non vale più" $?
  losetup -d "$D"
done
echo "errori: $errori"; exit $errori
