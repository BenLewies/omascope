#!/usr/bin/env bash
# Run as root inside a disposable Arch container only.
set -euo pipefail
[[ -e /.dockerenv ]] || { echo 'Requires a disposable Docker container' >&2; exit 1; }
# Keep package documentation so pacman -Qkk can validate the complete artifact.
sed -i '/^NoExtract.*usr\/share\/doc/d' /etc/pacman.conf
cp /test-keyring/omarchy* /usr/share/pacman/keyrings/
pacman-key --init
pacman-key --populate archlinux omarchy
# Trust has been imported; let the package own these paths during installation.
rm /usr/share/pacman/keyrings/omarchy{.gpg,-trusted,-revoked}
cat >> /etc/pacman.conf <<'CONF'

[omarchy]
Server = https://pkgs.omarchy.org/stable/$arch
CONF
pacman -Syu --noconfirm
pacman -S --needed --noconfirm base-devel git
useradd -m tester
cp -a /source /home/tester/omascope
chown -R tester:tester /home/tester/omascope
# Resolve the actual package dependency list without bypassing pacman checks.
source /source/packaging/PKGBUILD
pacman -S --needed --noconfirm "${depends[@]}"
# Seed the same configuration templates a fresh Omarchy user receives.
runuser -u tester -- mkdir -p /home/tester/.config
cp -a /usr/share/omarchy/config/hypr /home/tester/.config/
cp -a /usr/share/omarchy/config/omarchy /home/tester/.config/
chown -R tester:tester /home/tester/.config
