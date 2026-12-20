#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

version=$(sed -n 's/^VERSION = "\([^"]*\)"$/\1/p' TitanArmyControl/version.py)
if [[ -z "$version" ]]; then
    echo "Application version is missing" >&2
    exit 1
fi
version="$version-1"
mkdir -p dist
package_dir=$(mktemp -d)
trap 'rm -rf "$package_dir"' EXIT
app_dir="$package_dir/usr/lib/titan-army-control"
install -d "$app_dir/TitanArmyControl" "$package_dir/usr/bin" \
    "$package_dir/usr/share/applications" "$package_dir/DEBIAN"
install -m644 run_app.py "$app_dir/run_app.py"
install -m644 TitanArmyControl/{__init__,app,hotkeys,linux_backend,hdr_helper,tray_helper,version}.py \
    "$app_dir/TitanArmyControl/"
install -m644 TitanArmyControl/{ta-logo-white,ta-icon-black}.png \
    "$app_dir/TitanArmyControl/"
cat > "$package_dir/usr/bin/titan-army-control" <<'EOF'
#!/bin/sh
exec /usr/bin/python3 /usr/lib/titan-army-control/run_app.py "$@"
EOF
chmod 755 "$package_dir/usr/bin/titan-army-control"
install -Dm644 TitanArmyControl/ta-icon-black.png "$package_dir/usr/share/icons/hicolor/256x256/apps/titan-army-control.png"
cat > "$package_dir/usr/share/applications/titan-army-control.desktop" <<'EOF'
[Desktop Entry]
Type=Application
Name=Titan Army Control
Exec=titan-army-control
Icon=titan-army-control
Categories=Settings;Utility;
Terminal=false
EOF
cat > "$package_dir/DEBIAN/control" <<EOF
Package: titan-army-control
Version: $version
Architecture: all
Maintainer: Titan Army Control
Depends: python3 (>= 3.10), python3-tk, python3-gi, gir1.2-gtk-3.0, gir1.2-ayatanaappindicator3-0.1,
 fonts-dejavu-core, ddcutil, libglib2.0-bin, gnome-settings-daemon-common, libnotify-bin, udev, kmod
Suggests: gnome-shell-extension-appindicator
Description: Titan Army monitor profile controller
EOF
install -d "$package_dir/usr/lib/udev/rules.d" "$package_dir/usr/lib/modules-load.d"
echo i2c-dev > "$package_dir/usr/lib/modules-load.d/titan-army-control.conf"
# Match display controllers only. logind grants access to the active seat.
cat > "$package_dir/usr/lib/udev/rules.d/69-titan-army-control.rules" <<'EOF'
SUBSYSTEM=="i2c-dev", KERNEL=="i2c-[0-9]*", SUBSYSTEMS=="pci", ATTRS{class}=="0x03*", TAG+="uaccess"
EOF
cat > "$package_dir/DEBIAN/postinst" <<'EOF'
#!/bin/sh
set -e
[ "$1" = configure ] || exit 0
# Offline installs and containers have no running udev. Boot handles those.
[ -S /run/udev/control ] || exit 0
udevadm control --reload-rules || echo "Titan Army: could not reload udev rules; reboot to apply." >&2
modprobe i2c-dev || echo "Titan Army: check that your kernel supports i2c-dev." >&2
udevadm trigger --action=change --subsystem-match=i2c-dev --settle ||
    echo "Titan Army: could not refresh monitor access; reboot to apply." >&2
EOF
cat > "$package_dir/DEBIAN/postrm" <<'EOF'
#!/bin/sh
set -e
[ "$1" = remove ] || exit 0
[ -S /run/udev/control ] || exit 0
udevadm control --reload-rules || true
udevadm trigger --action=change --subsystem-match=i2c-dev --settle || true
EOF
chmod 755 "$package_dir/DEBIAN/postinst" "$package_dir/DEBIAN/postrm"
dpkg-deb --build --root-owner-group "$package_dir" "dist/titan-army-control_${version}_all.deb"
