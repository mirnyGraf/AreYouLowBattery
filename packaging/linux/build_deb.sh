#!/usr/bin/env bash
set -euo pipefail

BUNDLE_DIR="${1:-dist/areyoulowbattery}"
VERSION="${2:-$(python3 -c 'import areyoulowbattery; print(areyoulowbattery.__version__)')}"
OUT_DIR="${3:-dist}"

if [ ! -d "$BUNDLE_DIR" ] || [ ! -f "$BUNDLE_DIR/areyoulowbattery" ]; then
  echo "Error: PyInstaller --onedir bundle not found at '$BUNDLE_DIR'" >&2
  exit 1
fi

PKG_ROOT="build/deb/areyoulowbattery_${VERSION}_amd64"
rm -rf "$PKG_ROOT"

mkdir -p \
  "$PKG_ROOT/DEBIAN" \
  "$PKG_ROOT/opt/areyoulowbattery" \
  "$PKG_ROOT/usr/bin" \
  "$PKG_ROOT/usr/lib/udev/rules.d" \
  "$PKG_ROOT/usr/lib/systemd/user" \
  "$PKG_ROOT/usr/share/applications" \
  "$PKG_ROOT/usr/share/icons/hicolor/256x256/apps"

cp -a "$BUNDLE_DIR"/. "$PKG_ROOT/opt/areyoulowbattery/"
chmod 0755 "$PKG_ROOT/opt/areyoulowbattery/areyoulowbattery"
ln -s /opt/areyoulowbattery/areyoulowbattery "$PKG_ROOT/usr/bin/areyoulowbattery"

install -m 0644 rules/99-areyoulowbattery.rules "$PKG_ROOT/usr/lib/udev/rules.d/99-areyoulowbattery.rules"
install -m 0644 packaging/linux/areyoulowbattery.service "$PKG_ROOT/usr/lib/systemd/user/areyoulowbattery.service"
install -m 0644 packaging/linux/areyoulowbattery.desktop "$PKG_ROOT/usr/share/applications/areyoulowbattery.desktop"
install -m 0644 assets/icon.png "$PKG_ROOT/usr/share/icons/hicolor/256x256/apps/areyoulowbattery.png"

INSTALLED_SIZE_KB=$(du -sk "$PKG_ROOT/opt" "$PKG_ROOT/usr" | awk '{s+=$1} END {print s}')

cat > "$PKG_ROOT/DEBIAN/control" <<EOF
Package: areyoulowbattery
Version: ${VERSION}
Section: utils
Priority: optional
Architecture: amd64
Installed-Size: ${INSTALLED_SIZE_KB}
Maintainer: Ryan <https://github.com/ryan-mant/AreYouLowBattery>
Homepage: https://github.com/ryan-mant/AreYouLowBattery
Depends: libegl1, libgl1, libdbus-1-3, libglib2.0-0
Description: Lightweight battery monitor for wireless gaming peripherals
 System tray monitor and CLI (with Waybar support) for wireless mice,
 keyboards, headsets, and gamepads over 2.4GHz HID and Bluetooth.
 Includes hardened udev rules for non-root HID telemetry access.
EOF

cat > "$PKG_ROOT/DEBIAN/postinst" <<'EOF'
#!/bin/sh
set -e
if [ "$1" = "configure" ] && command -v udevadm >/dev/null 2>&1; then
    udevadm control --reload-rules || true
    udevadm trigger --subsystem-match=hidraw || true
fi
exit 0
EOF
chmod 0755 "$PKG_ROOT/DEBIAN/postinst"

cat > "$PKG_ROOT/DEBIAN/postrm" <<'EOF'
#!/bin/sh
set -e
if [ "$1" = "remove" ] && command -v udevadm >/dev/null 2>&1; then
    udevadm control --reload-rules || true
fi
exit 0
EOF
chmod 0755 "$PKG_ROOT/DEBIAN/postrm"

mkdir -p "$OUT_DIR"
DEB_PATH="$OUT_DIR/areyoulowbattery_${VERSION}_amd64.deb"
dpkg-deb --build --root-owner-group "$PKG_ROOT" "$DEB_PATH"
echo "Built Debian package: $DEB_PATH"
