#!/usr/bin/env bash
set -euo pipefail

# Run as the desktop user, not as root.
if [[ $EUID -eq 0 ]]; then
    echo "Run without sudo: bash install.sh" >&2
    exit 1
fi
root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
if [[ "$root" != "$HOME/projects/AreYouLowBattery" ]]; then
    echo "Clone this project to ~/projects/AreYouLowBattery first." >&2
    exit 1
fi
for cmd in git python3 gnome-extensions systemctl sudo; do
    command -v "$cmd" >/dev/null || { echo "Missing command: $cmd" >&2; exit 1; }
done
if systemctl --user is-active --quiet areyoulowbattery.service ||
   systemctl --user is-enabled --quiet areyoulowbattery.service; then
    echo "Disable the original tray service first: systemctl --user disable --now areyoulowbattery.service" >&2
    exit 1
fi
cd "$root"
if [[ ! -x .venv/bin/python ]]; then
    python3 -m venv .venv
fi
if .venv/bin/python -m pip --version >/dev/null 2>&1; then
    .venv/bin/python -m pip install 'PyYAML>=6.0'
elif command -v uv >/dev/null 2>&1; then
    uv pip install --python .venv/bin/python 'PyYAML>=6.0'
else
    .venv/bin/python -m ensurepip --upgrade
    .venv/bin/python -m pip install 'PyYAML>=6.0'
fi
.venv/bin/python -c 'from areyoulowbattery.engine import BatteryEngine; BatteryEngine()'

echo "The following udev rules grant the active desktop user access to the matching mouse and keyboard HID interfaces, including keyboard input reports."
echo "Native battery polling uses only the validated vendor interfaces. No global input-group changes are made."
sudo -v
systemctl --user stop peripheral-battery.service
gnome-extensions disable peripheral-battery@local 2>/dev/null || true
sudo install -m 0644 rules/69-ajazz-battery.rules rules/69-aula-battery.rules /etc/udev/rules.d/
sudo udevadm control --reload-rules
sudo udevadm trigger --subsystem-match=hidraw
sudo udevadm settle

ext="$HOME/.local/share/gnome-shell/extensions/peripheral-battery@local"
install -d "$ext" "$HOME/.config/systemd/user" "$HOME/.local/share/applications"
install -m 0644 gnome-extension/peripheral-battery@local/{metadata.json,extension.js} "$ext/"
install -m 0644 systemd/peripheral-battery.service "$HOME/.config/systemd/user/"
install -m 0644 desktop/peripheral-battery.desktop "$HOME/.local/share/applications/"
rm -f -- "$HOME/.config/systemd/user/peripheral-battery.service.d/driver.conf"
systemctl --user daemon-reload
# Installation does not start polling or enable autostart.
echo "Installed. Reconnect USB receivers if necessary."
echo "Log out and back in if GNOME cannot load the extension."
echo "Launch Peripheral Battery from the applications menu."
