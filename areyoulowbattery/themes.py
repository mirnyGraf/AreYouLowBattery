"""
Theme system & color customizer for AreYouLowBattery.

Supports built-in presets (Midnight Dark, Clean Light, Vice Neon) as well as
per-token manual color overrides persisted in ``settings.json``.
"""

from dataclasses import asdict, dataclass
import json
import os
import re
from typing import Dict, Optional

from areyoulowbattery.i18n import get_settings_path

_HEX_RE = re.compile(r"^#[0-9a-fA-F]{6}$")

DEFAULT_THEME_ID = "midnight_dark"


@dataclass(frozen=True)
class ThemePalette:
    """Design tokens driving the dashboard popup, dialogs, and tray icon."""

    bg_window: str
    bg_card: str
    bg_track: str
    border: str
    text_primary: str
    text_secondary: str
    accent: str
    bar_high: str
    bar_mid: str
    bar_low: str
    bar_charging: str
    muted: str = "#64748b"


THEME_PRESETS: Dict[str, ThemePalette] = {
    "midnight_dark": ThemePalette(
        bg_window="#0f172a",
        bg_card="#1e293b",
        bg_track="#0f172a",
        border="#334155",
        text_primary="#f8fafc",
        text_secondary="#94a3b8",
        accent="#38bdf8",
        bar_high="#4ade80",
        bar_mid="#facc15",
        bar_low="#f87171",
        bar_charging="#38bdf8",
        muted="#64748b",
    ),
    "clean_light": ThemePalette(
        bg_window="#f1f5f9",
        bg_card="#ffffff",
        bg_track="#e2e8f0",
        border="#cbd5e1",
        text_primary="#0f172a",
        text_secondary="#475569",
        accent="#0284c7",
        bar_high="#16a34a",
        bar_mid="#d97706",
        bar_low="#dc2626",
        bar_charging="#0284c7",
        muted="#94a3b8",
    ),
    "vice_neon": ThemePalette(
        bg_window="#140c29",
        bg_card="#1e123b",
        bg_track="#2e1a59",
        border="#6d28d9",
        text_primary="#fdf2f8",
        text_secondary="#c4b5fd",
        accent="#ec4899",
        bar_high="#34d399",
        bar_mid="#fbbf24",
        bar_low="#fb7185",
        bar_charging="#22d3ee",
        muted="#7c3aed",
    ),
}

THEME_LABELS = [
    ("midnight_dark", "Midnight Dark"),
    ("clean_light", "Clean Light"),
    ("vice_neon", "Vice Neon"),
    ("custom", "Custom"),
]

EDITABLE_COLOR_TOKENS = [
    ("bg_window", "theme.token.bg_window"),
    ("bg_card", "theme.token.bg_card"),
    ("accent", "theme.token.accent"),
    ("border", "theme.token.border"),
    ("bar_charging", "theme.token.bar_charging"),
    ("bar_high", "theme.token.bar_high"),
    ("bar_mid", "theme.token.bar_mid"),
    ("bar_low", "theme.token.bar_low"),
]


def _is_valid_hex(value: object) -> bool:
    return isinstance(value, str) and bool(_HEX_RE.match(value.strip()))


def _read_settings() -> dict:
    try:
        with open(get_settings_path(), "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict):
            return data
    except Exception:
        pass
    return {}


def _write_settings(data: dict) -> None:
    path = get_settings_path()
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
    except Exception:
        pass


def get_active_theme_id() -> str:
    data = _read_settings()
    tid = data.get("theme", DEFAULT_THEME_ID)
    if tid in THEME_PRESETS or tid == "custom":
        return tid
    return DEFAULT_THEME_ID


def get_custom_colors() -> Dict[str, str]:
    data = _read_settings()
    raw = data.get("custom_colors")
    if not isinstance(raw, dict):
        return {}
    return {
        k: v.strip()
        for k, v in raw.items()
        if k in ThemePalette.__dataclass_fields__ and _is_valid_hex(v)
    }


def get_active_theme() -> ThemePalette:
    data = _read_settings()
    tid = data.get("theme", DEFAULT_THEME_ID)
    base_id = data.get("theme_base", DEFAULT_THEME_ID)
    if tid in THEME_PRESETS:
        return THEME_PRESETS[tid]

    base = THEME_PRESETS.get(base_id, THEME_PRESETS[DEFAULT_THEME_ID])
    merged = asdict(base)
    raw = data.get("custom_colors")
    if isinstance(raw, dict):
        for k, v in raw.items():
            if k in merged and _is_valid_hex(v):
                merged[k] = v.strip()
    return ThemePalette(**merged)


def save_theme_settings(
    theme_id: str,
    custom_colors: Optional[Dict[str, str]] = None,
    base_preset: Optional[str] = None,
) -> ThemePalette:
    data = _read_settings()
    if theme_id not in THEME_PRESETS and theme_id != "custom":
        theme_id = DEFAULT_THEME_ID
    data["theme"] = theme_id
    if base_preset in THEME_PRESETS:
        data["theme_base"] = base_preset
    elif theme_id in THEME_PRESETS:
        data["theme_base"] = theme_id
    if custom_colors is not None:
        data["custom_colors"] = {
            k: v.strip()
            for k, v in custom_colors.items()
            if k in ThemePalette.__dataclass_fields__ and _is_valid_hex(v)
        }
    _write_settings(data)
    return get_active_theme()


def pick_battery_color(
    pct: Optional[int],
    is_charging: bool,
    is_connected: bool,
    is_wired: bool = False,
    requires_bluetooth: bool = False,
    theme: Optional[ThemePalette] = None,
) -> str:
    t = theme or get_active_theme()
    if requires_bluetooth or is_wired:
        return t.accent
    if not is_connected:
        return t.muted
    if is_charging or pct is None:
        return t.bar_charging
    if pct <= 15:
        return t.bar_low
    if pct <= 40:
        return t.bar_mid
    return t.bar_high


def menu_stylesheet(theme: Optional[ThemePalette] = None) -> str:
    """Shared QMenu stylesheet matching the active theme."""
    t = theme or get_active_theme()
    return f"""
        QMenu {{
            background-color: {t.bg_window};
            border: 1px solid {t.border};
            border-radius: 8px;
            padding: 4px;
            color: {t.text_primary};
        }}
        QMenu::item {{
            padding: 6px 14px;
            border-radius: 4px;
            font-size: 12px;
        }}
        QMenu::item:selected {{
            background-color: {t.accent};
            color: #ffffff;
        }}
        QMenu::item:disabled {{
            color: {t.muted};
        }}
        QMenu::separator {{
            height: 1px;
            background: {t.border};
            margin: 4px 8px;
        }}
    """


def dialog_stylesheet(theme: Optional[ThemePalette] = None) -> str:
    """Shared QDialog / QInputDialog / QMessageBox stylesheet matching the active theme."""
    t = theme or get_active_theme()
    return f"""
        QDialog, QMessageBox, QInputDialog {{
            background-color: {t.bg_window};
            color: {t.text_primary};
        }}
        QLabel {{
            color: {t.text_primary};
            background: transparent;
        }}
        QLineEdit, QComboBox, QTextBrowser {{
            background-color: {t.bg_card};
            color: {t.text_primary};
            border: 1px solid {t.border};
            border-radius: 6px;
            padding: 5px 8px;
        }}
        QComboBox QAbstractItemView {{
            background-color: {t.bg_card};
            color: {t.text_primary};
            selection-background-color: {t.accent};
            selection-color: #ffffff;
        }}
        QPushButton {{
            background-color: {t.bg_card};
            color: {t.text_primary};
            border: 1px solid {t.border};
            border-radius: 6px;
            padding: 6px 14px;
            font-weight: 600;
        }}
        QPushButton:hover {{
            border-color: {t.accent};
        }}
        QPushButton#primaryBtn {{
            background-color: {t.accent};
            color: #ffffff;
            border: none;
        }}
    """
