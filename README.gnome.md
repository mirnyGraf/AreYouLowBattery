# Peripheral Battery — GNOME integration

A lightweight GNOME panel integration for the [AreYouLowBattery](https://github.com/ryan-mant/AreYouLowBattery) fork, supporting an AJAZZ mouse (a8a5:2255) and AULA F75 keyboard (3554:fa09) over 2.4 GHz USB receivers.

Tested environment: Ubuntu 26.04, GNOME 50.1, Wayland. Previous backend measurement: 17.2 MiB PSS and 0% CPU at an idle sample, excluding GNOME Shell memory. Hardware polling every 300 seconds; panel refresh every 10 seconds. No PySide6 required for the daemon.

## Experimental installation

Requires Git, Python 3.10+ with venv, GNOME Shell, systemd and sudo. On Ubuntu install python3-venv if missing.

```bash
mkdir -p ~/projects
git clone -b feature/gnome-release-prep https://github.com/mirnyGraf/AreYouLowBattery.git ~/projects/AreYouLowBattery
cd ~/projects/AreYouLowBattery
bash install.sh
```

Disable the original AreYouLowBattery tray service first if enabled. Launch Peripheral Battery from the applications menu. Reconnect receivers or log out and back in if necessary. Autostart is not enabled. Stop with `systemctl --user stop peripheral-battery.service`; uninstall integration with `bash uninstall.sh`.

## Limitations

AULA readings are experimental; charging status is not established. Mouse readings can fluctuate. The filter does not increase physical accuracy. Status changes can take up to the next hardware poll and panel refresh. KeyGuard reduces but does not eliminate the risk of stuck keys during AULA queries. Stop the service if this occurs. Device-specific udev rules grant the active user access to HID interfaces including keyboard reports. Do not run competing hardware monitors or configurators. Clean-system installation has not yet been verified.

## Credits

Original [AreYouLowBattery](https://github.com/ryan-mant/AreYouLowBattery) by ryan-mant and [AULA F75 Hub](https://github.com/bakiakyol/aula-f75-hub) by bakiakyol. Original MIT licenses retained. AULA driver revision is pinned in aula-driver-version.txt.
