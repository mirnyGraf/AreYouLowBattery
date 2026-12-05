import St from 'gi://St';
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import Clutter from 'gi://Clutter';

import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import * as PanelMenu from 'resource:///org/gnome/shell/ui/panelMenu.js';
import * as PopupMenu from 'resource:///org/gnome/shell/ui/popupMenu.js';
import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';

export default class BatteryExtension extends Extension {

    enable() {
        this._alerts = new Map();
        this._lastUpdate = null;

        this._indicator = new PanelMenu.Button(
            0.0, 'Peripheral Battery', false
        );

        this._panel = new St.BoxLayout({
            style: 'spacing: 8px;',
        });

        this._indicator.add_child(this._panel);

        Main.panel.addToStatusArea(
            this.uuid, this._indicator, 0, 'right'
        );

        this._refresh();

        this._timer = GLib.timeout_add_seconds(
            GLib.PRIORITY_DEFAULT, 10, () => {
                this._refresh();
                return GLib.SOURCE_CONTINUE;
            }
        );
    }

    _color(value) {
        if (value === null) return '#888888';
        if (value <= 15) return '#ff6868';
        if (value <= 30) return '#ef9d4e';
        if (value <= 60) return '#e8c15d';
        return '#69d79b';
    }

    _icon(category) {
        return category === 'mouse'
            ? 'input-mouse-symbolic'
            : 'input-keyboard-symbolic';
    }

    _notify(device, value) {
        // Комментарии: уведомляем только при переходе
        // на новый критический уровень заряда.

        if (value === null)
            return;

        const level = value <= 5 ? 2 : value <= 15 ? 1 : 0;
        const previous = this._alerts.get(device.name) ?? 0;

        if (level > previous) {
            Main.notify(
                `${device.name}: низкий заряд`,
                `Осталось ${value}%. Подключите зарядку.`
            );
        }

        this._alerts.set(device.name, level);
    }

    _refresh() {
        try {
            const path = GLib.build_filenamev([
                GLib.get_home_dir(),
                '.cache',
                'areyoulowbattery',
                'battery-status.json',
            ]);

            const file = Gio.File.new_for_path(path);
            const [ok, contents] = file.load_contents(null);

            if (!ok)
                throw new Error('Data unavailable');

            const data = JSON.parse(
                new TextDecoder().decode(contents)
            );

            if (Date.now() / 1000 - data.updated_at > 600)
                throw new Error('Data expired');

            if (this._lastUpdate === data.updated_at)
                return;

            const devices = data.devices.filter(
                d => d.category === 'mouse'
                  || d.category === 'keyboard'
            );

            // Комментарии: мышь всегда отображается первой.
            devices.sort((a, b) =>
                Number(a.category !== 'mouse') -
                Number(b.category !== 'mouse')
            );

            this._panel.destroy_all_children();
            this._indicator.menu.removeAll();

            const heading = new PopupMenu.PopupMenuItem(
                'Беспроводные устройства',
                {reactive: false}
            );

            this._indicator.menu.addMenuItem(heading);
            this._indicator.menu.addMenuItem(
                new PopupMenu.PopupSeparatorMenuItem()
            );

            for (const device of devices) {
                this._addDevice(device);
            }

            this._indicator.menu.addMenuItem(
                new PopupMenu.PopupSeparatorMenuItem()
            );

            const date = new Date(data.updated_at * 1000);

            const footer = new PopupMenu.PopupMenuItem(
                `Обновлено: ${date.toLocaleTimeString()}`,
                {reactive: false}
            );

            this._indicator.menu.addMenuItem(footer);

            if (!devices.length)
                this._panel.add_child(
                    new St.Label({text: '🔋 —'})
                );

            this._lastUpdate = data.updated_at;
        } catch (error) {
            if (this._lastUpdate === 'unavailable')
                return;
            this._lastUpdate = 'unavailable';
            this._panel.destroy_all_children();
            this._indicator.menu.removeAll();

            this._panel.add_child(
                new St.Label({text: '🔋 —'})
            );

            this._indicator.menu.addMenuItem(
                new PopupMenu.PopupMenuItem(
                    'Данные недоступны',
                    {reactive: false}
                )
            );
        }
    }

    _addDevice(device) {
        const value = device.connected &&
            Number.isFinite(device.battery)
                ? device.battery : null;

        const color = this._color(value);
        const text = value === null
            ? '—'
            : `${value}%${device.charging ? ' ⚡' : ''}`;

        // Комментарии: отдельный цвет каждого устройства.
        const panelItem = new St.BoxLayout({
            style: 'spacing: 3px;',
        });

        panelItem.add_child(new St.Icon({
            icon_name: this._icon(device.category),
            icon_size: 15,
            style: `color: ${color};`,
        }));

        panelItem.add_child(new St.Label({
            text,
            y_align: Clutter.ActorAlign.CENTER,
            style: `color: ${color}; font-weight: bold;`,
        }));

        this._panel.add_child(panelItem);

        // Комментарии: подробная карточка устройства.
        const item = new PopupMenu.PopupBaseMenuItem({
            reactive: false,
        });

        const details = new St.BoxLayout({
            vertical: true,
            style: 'spacing: 6px; min-width: 220px;',
        });

        details.add_child(new St.Label({
            text: `${device.name} — ${text}`,
            style: 'font-weight: bold;',
        }));

        details.add_child(new St.Label({
            text: !device.connected
                ? 'Устройство недоступно'
                : device.charging
                    ? 'Заряжается'
                    : 'Подключено · 2,4 ГГц',
            style: 'color: #999999; font-size: 11px;',
        }));

        const bar = new St.Widget({
            width: 220,
            height: 6,
            style: `
                background-color: #555555;
                border-radius: 3px;
            `,
        });

        if (value !== null) {
            bar.add_child(new St.Widget({
                width: Math.round(
                    220 * Math.max(0, Math.min(100, value)) / 100
                ),
                height: 6,
                style: `
                    background-color: ${color};
                    border-radius: 3px;
                `,
            }));
        }

        details.add_child(bar);
        item.add_child(details);

        this._indicator.menu.addMenuItem(item);

        this._notify(device, device.charging ? null : value);
    }

    disable() {
        if (this._timer) {
            GLib.Source.remove(this._timer);
            this._timer = null;
        }

        this._indicator?.destroy();
        this._indicator = null;
        this._panel = null;
        this._alerts = null;
    }
}
