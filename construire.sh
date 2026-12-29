#!/usr/bin/env bash
# Construit l'ISO d'iMuS.
#
# À lancer en root dans un Debian 13 (GitHub le fait tout seul, voir
# .github/workflows/iso.yml). Le résultat est placé dans le dossier sortie/.
#
#   IMUS_TRAVAIL : dossier de travail, environ 25 Go libres (défaut : /var/tmp/imus)
#   IMUS_SORTIE  : dossier du résultat (défaut : sortie/)
set -Eeuo pipefail

ICI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TRAVAIL="${IMUS_TRAVAIL:-/var/tmp/imus}"
SORTIE="${IMUS_SORTIE:-$ICI/sortie}"

etape()  { printf '\n==> %s\n' "$*"; }
erreur() { printf '\nERREUR : %s\n' "$*" >&2; exit 1; }

[ "$(id -u)" -eq 0 ] || erreur "lance ce script en root."
# shellcheck source=/dev/null
. <(sed 's/\r$//' "$ICI/imus.conf")
[ -n "${IMUS_VERSION:-}" ] && [ -n "${DEBIAN_NOM:-}" ] || erreur "imus.conf est incomplet."

etape "Outils de construction"
export DEBIAN_FRONTEND=noninteractive
apt-get update -q
apt-get install -y -q --no-install-recommends \
    live-build debootstrap debian-archive-keyring apt-utils ca-certificates \
    cpio wget file rsync xz-utils zstd squashfs-tools xorriso mtools dosfstools \
    librsvg2-bin grub-common

etape "Préparation de la recette dans $TRAVAIL"
rm -rf "$TRAVAIL"
mkdir -p "$TRAVAIL" "$SORTIE"
cp -r "$ICI/config" "$TRAVAIL/config"
cd "$TRAVAIL"
INC=config/includes.chroot_after_packages

# Un envoi depuis Windows peut perdre les droits et changer les fins de ligne
find config -type f -exec sed -i 's/\r$//' {} +
chown -R root:root config
find config -type d -exec chmod 755 {} +
find config -type f -exec chmod 644 {} +
chmod 755 "$INC/usr/bin/imus-outil" "$INC/usr/lib/imus/apres-installation"

printf 'IMUS_VERSION="%s"\nDEBIAN_NOM="%s"\n' "$IMUS_VERSION" "$DEBIAN_NOM" > "$INC/usr/share/imus/version"
sed -i "s/@IMUS_VERSION@/$IMUS_VERSION/g" "$INC/etc/calamares/branding/imus/branding.desc"

etape "Images"
dessiner() {   # dessiner SOURCE LARGEUR DESTINATION
    mkdir -p "$(dirname "$3")"
    rsvg-convert --width "$2" --keep-aspect-ratio --output "$3" "$ICI/artwork/$1"
}
dessiner fond.svg      2560 "$INC/usr/share/backgrounds/imus/imus.png"
dessiner demarrage.svg 1920 "$INC/usr/share/backgrounds/imus/imus-grub.png"
dessiner demarrage.svg 1920 config/bootloaders/grub-pc/splash.png
dessiner logo.svg       256 "$INC/usr/share/pixmaps/imus.png"
dessiner logo.svg       200 "$INC/usr/share/imus/logo-demarrage.png"
dessiner logo.svg       256 "$INC/etc/calamares/branding/imus/logo.png"
dessiner banniere.svg   900 "$INC/etc/calamares/branding/imus/banniere.png"
install -D -m 644 "$ICI/artwork/logo.svg" "$INC/usr/share/icons/hicolor/scalable/apps/imus.svg"

# Police du menu de démarrage, avec les accents
install -D -m 644 /usr/share/grub/unicode.pf2 config/bootloaders/grub-pc/fonts/unicode.pf2

etape "Configuration"
lb config \
    --mode debian \
    --distribution "$DEBIAN_NOM" \
    --archive-areas "main contrib non-free non-free-firmware" \
    --security true \
    --updates true \
    --apt-recommends true \
    --firmware-chroot false \
    --firmware-binary false \
    --debian-installer none \
    --memtest none \
    --binary-images iso-hybrid \
    --bootloaders "grub-pc,grub-efi" \
    --uefi-secure-boot enable \
    --chroot-squashfs-compression-type zstd \
    --image-name imus \
    --iso-application "iMuS" \
    --iso-publisher "iMuS" \
    --iso-volume "IMUS" \
    --bootappend-live "boot=live components quiet splash username=imus user-fullname=iMuS hostname=imus locales=fr_FR.UTF-8 keyboard-layouts=fr timezone=Europe/Paris"

etape "Construction (30 à 60 minutes)"
lb build 2>&1 | tee "$SORTIE/construction.log"

ISO="$TRAVAIL/imus-amd64.hybrid.iso"
[ -f "$ISO" ] || erreur "pas d'ISO produite. La cause est dans construction.log."

NOM="iMuS-$IMUS_VERSION-amd64.iso"
mv "$ISO" "$SORTIE/$NOM"
(cd "$SORTIE" && sha256sum "$NOM" > "$NOM.sha256")
etape "Terminé : $SORTIE/$NOM ($(du -h "$SORTIE/$NOM" | cut -f1))"
