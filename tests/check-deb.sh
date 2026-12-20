#!/bin/bash
# Run inside a fresh Ubuntu container with the DEB mounted under /packages.
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y --no-install-recommends /packages/*.deb > /tmp/apt-install.log
apt-get check
dpkg-query -W titan-army-control ddcutil
titan-army-control --version
command -v notify-send
gsettings list-keys org.gnome.settings-daemon.plugins.media-keys | grep -x custom-keybindings
rule=/usr/lib/udev/rules.d/69-titan-army-control.rules
module=/usr/lib/modules-load.d/titan-army-control.conf
test -s "$rule"
grep -x i2c-dev "$module"
if udevadm --help | grep -q verify; then udevadm verify "$rule"; fi
python3 - <<'PY'
import tkinter, gi
gi.require_version("Gtk", "3.0")
gi.require_version("AyatanaAppIndicator3", "0.1")
from gi.repository import Gtk, Gio, GLib, AyatanaAppIndicator3
print("Tk, GTK, Gio and tray imports OK")
PY
apt-get purge -y titan-army-control > /tmp/apt-remove.log
test ! -e "$rule"
test ! -e "$module"
test ! -e /usr/bin/titan-army-control
echo "Removal OK"
