#!/usr/bin/env bash
set -euo pipefail
if [[ $EUID -eq 0 ]]; then
    echo "Run without sudo: bash uninstall.sh" >&2
    exit 1
fi
systemctl --user disable --now peripheral-battery.service 2>/dev/null || true
gnome-extensions disable peripheral-battery@local 2>/dev/null || true
ext="$HOME/.local/share/gnome-shell/extensions/peripheral-battery@local"
rm -f -- "$ext/extension.js" "$ext/metadata.json"
rmdir "$ext" 2>/dev/null || true
rm -f -- "$HOME/.config/systemd/user/peripheral-battery.service" \
    "$HOME/.config/systemd/user/peripheral-battery.service.d/driver.conf" \
    "$HOME/.local/share/applications/peripheral-battery.desktop"
systemctl --user daemon-reload
sudo rm -f -- /etc/udev/rules.d/69-ajazz-battery.rules /etc/udev/rules.d/69-aula-battery.rules
sudo udevadm control --reload-rules
echo "Removed installed integration. Reconnect USB receivers to refresh permissions."
echo "Source repositories, virtual environment and cache were preserved."
