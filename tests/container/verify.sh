#!/usr/bin/env bash
set -euo pipefail
[[ -e /.dockerenv ]] || exit 1
# Build without --nodeps, as an unprivileged user with real dependencies installed.
cp -a /source/. /home/tester/omascope/
chown -R tester:tester /home/tester/omascope
runuser -u tester -- bash -c 'cd ~/omascope && ./scripts/build-package'
# A clean package installation, not an upgrade of the broken artifact.
if pacman -Q omascope >/dev/null 2>&1; then pacman -R --noconfirm omascope; fi
find /home/tester/.config -type f -exec sha256sum {} + | sort > /tmp/config-before
pacman -U --noconfirm /home/tester/omascope/dist/omascope-0.1.1-1-x86_64.pkg.tar.zst
find /home/tester/.config -type f -exec sha256sum {} + | sort > /tmp/config-after
diff -u /tmp/config-before /tmp/config-after
pacman -Qkk omascope
runuser -u tester -- python /source/tests/container/smoke.py
runuser -u tester -- bash -c 'clang++ -std=c++23 -shared -fPIC -O2 -Wno-return-type-c-linkage $(pkg-config --cflags hyprland) /usr/lib/omascope/pointer/bridge.cpp -o /tmp/omascope-test-bridge.so'
pacman -Q omascope omarchy hyprland quickshell uv python
pacman -R --noconfirm omascope
[[ ! -e /usr/bin/omascope && ! -e /usr/lib/omascope ]]
[[ -d /home/tester/Recordings\ with\ spaces ]]
echo 'PASS: clean build, install, integrity, runtime, integration, pointer compilation, uninstall'
