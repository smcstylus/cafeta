#!/bin/sh
# Cafeta – Ubuntu release container test entrypoint.
#
# @author    Mihai Calin Simion <simion.mihai.calin@gmail.com> | https://smcstylus.com
# @copyright Copyright (c) 2026 Mihai Calin Simion
# @license   GPL-3.0-or-later, see the LICENSE file
# @link      https://github.com/smcstylus/cafeta
# Test-container entrypoint only; do not run on the host.
set -eu
test -f /.dockerenv || { echo 'Run inside a disposable Docker container.' >&2; exit 1; }
release=$1
case "$release" in
    20.04|22.04|24.04) qt=qtbase5-dev ;;
    26.04|26.10) qt=qt6-base-dev ;;
    *) exit 2 ;;
esac
apt-get update -qq
DEBIAN_FRONTEND=noninteractive apt-get install --no-install-recommends -y -qq \
    python3 python3-dbus python3-gi cmake g++ dpkg-dev binutils dbus \
    "$qt" fonts-noto-color-emoji >/tmp/cafeta-build-deps.log 2>&1 || {
    tail -50 /tmp/cafeta-build-deps.log; exit 1;
}
getent passwd 1000 >/dev/null || useradd --uid 1000 --no-create-home cafeta-builder
cd /src
setpriv --reuid=1000 --regid=1000 --clear-groups python3 packaging/build.py --lxqt "$release"
setpriv --reuid=1000 --regid=1000 --clear-groups python3 tests/run_dbus.py \
    "build/lxqt-ubuntu$release/test-plugin" "build/lxqt-ubuntu$release/libcafeta.so" --integration
DEBIAN_FRONTEND=noninteractive apt-get install --no-install-recommends -y -qq \
    "/src/dist/cafeta-lxqt_0.1.0-1+ubuntu${release}_amd64.deb" >/tmp/cafeta-install.log 2>&1 || {
    tail -50 /tmp/cafeta-install.log; exit 1;
}
plugin_dir=$(dirname "$(dpkg -L lxqt-panel | sed -n '\|/lxqt-panel/[^/]*\.so$|p' | head -1)")
echo "Panel plugin directory: $plugin_dir"
test -f "$plugin_dir/libcafeta.so"
apt-get remove -y -qq cafeta-lxqt >/tmp/cafeta-remove.log 2>&1
test ! -e "$plugin_dir/libcafeta.so"
echo "PASS Ubuntu $release: native build, tests, real panel plugin path, install and remove"
