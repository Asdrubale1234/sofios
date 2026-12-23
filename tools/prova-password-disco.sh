#!/bin/sh
# Prova di «Ho dimenticato la password» su due dischi finti (btrfs con «@» ed ext4) con un Debian vero dentro. Da root.
A="$(dirname "$0")/../live/config/includes.chroot_after_packages/usr/local/lib/sofios/password-aiutante"
errori=0
controlla() { if [ "$2" = 0 ]; then echo "ok  $1"; else echo "NO  $1"; errori=$((errori+1)); fi; }
chiedi() { printf '%s' "$1" | python3 "$A"; }
verifica() { # disco cartella password -> 0 se la password e' quella
  mount "$1" /mnt/v || return 1
  chroot /mnt/v$2 perl -e 'my @r=getpwnam("mario"); exit(crypt($ARGV[0], $r[1]) eq $r[1] ? 0 : 1)' "$3"; e=$?
  umount /mnt/v; return $e; }
C=$(docker create debian:trixie); docker export "$C" -o /tmp/debian.tar; docker rm "$C" >/dev/null
mkdir -p /mnt/v
for fs in btrfs ext4; do
  rm -f /tmp/$fs.img; truncate -s 1G /tmp/$fs.img; D=$(losetup -f --show /tmp/$fs.img); mkfs.$fs -q "$D"; udevadm settle
  mount "$D" /mnt/v; R=/mnt/v; S=""
  if [ $fs = btrfs ]; then btrfs -q subvolume create /mnt/v/@; R=/mnt/v/@; S=/@; fi
  tar -xf /tmp/debian.tar -C $R
  printf 'NAME="SofiOS"\nID=sofios\n' > $R/usr/lib/os-release
  chroot $R useradd -m -c "Mario Rossi" mario; echo "mario:vecchia" | chroot $R chpasswd; umount /mnt/v; udevadm settle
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
