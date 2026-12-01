"""
Appearance & Theme Customizer dialog for AreYouLowBattery.
"""

from dataclasses import asdict
from typing import Callable, Dict, Optional

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPen, QPixmap, QPolygonF
from PySide6.QtWidgets import (
    QColorDialog,
    QDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
)

from areyoulowbattery.i18n import tr
from areyoulowbattery.themes import (
    DEFAULT_THEME_ID,
    EDITABLE_COLOR_TOKENS,
    THEME_LABELS,
    THEME_PRESETS,
    ThemePalette,
    get_active_theme,
    get_active_theme_id,
    get_custom_colors,
    save_theme_settings,
)
from areyoulowbattery.vector_icons import get_app_icon


def _render_mini_tray_preview(theme: ThemePalette) -> QPixmap:
    """Renders 3 crisp mini tray icons (charging bolt, high %, low %) for live preview."""
    w, h = 160, 40
    pm = QPixmap(w, h)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setRenderHint(QPainter.RenderHint.TextAntialiasing)

    items = [
        (theme.bar_charging, "", True),
        (theme.bar_high, "86", False),
        (theme.bar_low, "15", False),
    ]
    for idx, (ring_hex, txt, bolt) in enumerate(items):
        x = 8 + idx * 52
        y = 2
        rect = QRectF(x, y, 36, 36)
        p.setPen(QPen(QColor(theme.bg_track), 3))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawEllipse(rect)

        arc_pen = QPen(QColor(ring_hex), 3)
        arc_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        p.setPen(arc_pen)
        p.drawArc(rect, 90 * 16, -280 * 16)

        if bolt:
            cx, cy = x + 18.0, y + 18.0
            poly = QPolygonF([
                QPointF(cx + 2.0, cy - 9.0),
                QPointF(cx - 5.0, cy + 1.0),
                QPointF(cx - 0.5, cy + 1.0),
                QPointF(cx - 2.0, cy + 9.0),
                QPointF(cx + 5.0, cy - 1.0),
                QPointF(cx + 0.5, cy - 1.0),
            ])
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(theme.text_primary))
            p.drawPolygon(poly)
        else:
            p.setFont(QFont("Sans Serif", 9, QFont.Weight.Bold))
            p.setPen(QColor(theme.text_primary))
            p.drawText(rect, Qt.AlignmentFlag.AlignCenter, txt)

    p.end()
    return pm


class ThemeDialog(QDialog):
    """Interactive theme preset selector and per-token color customizer."""

    def __init__(
        self,
        on_theme_changed: Optional[Callable[[], None]] = None,
        parent=None,
    ):
        super().__init__(parent)
        self._on_theme_changed = on_theme_changed
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, True)
        self.setWindowTitle(tr("theme.dialog.title"))
        self.setWindowIcon(get_app_icon())
        self.setFixedWidth(560)

        self._theme_id = get_active_theme_id()
        self._base_preset = (
            self._theme_id if self._theme_id in THEME_PRESETS else DEFAULT_THEME_ID
        )
        self._custom_colors: Dict[str, str] = get_custom_colors()
        self._preset_btns: Dict[str, QPushButton] = {}
        self._color_btns: Dict[str, QPushButton] = {}
        self._color_hex_lbls: Dict[str, QLabel] = {}

        root = QVBoxLayout(self)
        root.setContentsMargins(20, 18, 20, 18)
        root.setSpacing(14)

        self.lbl_title = QLabel(tr("theme.dialog.title"))
        self.lbl_subtitle = QLabel(tr("theme.dialog.subtitle"))
        self.lbl_subtitle.setWordWrap(True)
        root.addWidget(self.lbl_title)
        root.addWidget(self.lbl_subtitle)

        self.lbl_presets = QLabel(tr("theme.section.presets"))
        root.addWidget(self.lbl_presets)

        preset_row = QHBoxLayout()
        preset_row.setSpacing(8)
        for pid, plabel in THEME_LABELS:
            btn = QPushButton(plabel)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setFixedHeight(40)
            btn.clicked.connect(lambda _checked=False, tid=pid: self._select_preset(tid))
            self._preset_btns[pid] = btn
            preset_row.addWidget(btn)
        root.addLayout(preset_row)

        self.lbl_custom = QLabel(tr("theme.section.custom"))
        root.addWidget(self.lbl_custom)

        grid = QGridLayout()
        grid.setHorizontalSpacing(10)
        grid.setVerticalSpacing(8)
        for idx, (token_key, tr_key) in enumerate(EDITABLE_COLOR_TOKENS):
            row_frame = QFrame()
            row_frame.setObjectName("colorPickerRow")
            rl = QHBoxLayout(row_frame)
            rl.setContentsMargins(8, 6, 10, 6)
            rl.setSpacing(8)

            swatch_btn = QPushButton()
            swatch_btn.setFixedSize(24, 24)
            swatch_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            swatch_btn.clicked.connect(lambda _checked=False, k=token_key: self._pick_token_color(k))
            self._color_btns[token_key] = swatch_btn

            name_lbl = QLabel(tr(tr_key))
            hex_lbl = QLabel("")
            hex_lbl.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            self._color_hex_lbls[token_key] = hex_lbl

            rl.addWidget(swatch_btn)
            rl.addWidget(name_lbl, 1)
            rl.addWidget(hex_lbl)
            grid.addWidget(row_frame, idx // 2, idx % 2)
        root.addLayout(grid)

        # Live tray preview bar
        self.preview_box = QFrame()
        self.preview_box.setObjectName("previewBox")
        pl = QHBoxLayout(self.preview_box)
        pl.setContentsMargins(12, 8, 12, 8)
        self.lbl_preview = QLabel(tr("theme.preview.label"))
        self.tray_preview_img = QLabel()
        pl.addWidget(self.lbl_preview, 1)
        pl.addWidget(self.tray_preview_img)
        root.addWidget(self.preview_box)

        # Footer buttons
        footer = QHBoxLayout()
        self.btn_reset = QPushButton(tr("theme.btn.reset"))
        self.btn_reset.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_reset.clicked.connect(self._reset_to_preset)

        self.btn_apply = QPushButton(tr("theme.btn.apply"))
        self.btn_apply.setObjectName("primaryBtn")
        self.btn_apply.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_apply.clicked.connect(self.accept)

        footer.addWidget(self.btn_reset)
        footer.addStretch(1)
        footer.addWidget(self.btn_apply)
        root.addLayout(footer)

        self._refresh_styles()

    def _current_palette(self) -> ThemePalette:
        if self._theme_id in THEME_PRESETS:
            return THEME_PRESETS[self._theme_id]
        base = THEME_PRESETS.get(self._base_preset, THEME_PRESETS[DEFAULT_THEME_ID])
        merged = asdict(base)
        merged.update(self._custom_colors)
        return ThemePalette(**merged)

    def _persist_and_notify(self) -> None:
        save_theme_settings(
            self._theme_id,
            custom_colors=self._custom_colors if self._theme_id == "custom" else None,
            base_preset=self._base_preset,
        )
        self._refresh_styles()
        if self._on_theme_changed:
            self._on_theme_changed()

    def _select_preset(self, theme_id: str) -> None:
        self._theme_id = theme_id
        if theme_id in THEME_PRESETS:
            self._base_preset = theme_id
        self._persist_and_notify()

    def _reset_to_preset(self) -> None:
        self._custom_colors.clear()
        self._theme_id = self._base_preset
        self._persist_and_notify()

    def _pick_token_color(self, token_key: str) -> None:
        palette = self._current_palette()
        initial = QColor(getattr(palette, token_key))
        chosen = QColorDialog.getColor(initial, self, tr("theme.dialog.title"))
        if not chosen.isValid():
            return
        if self._theme_id != "custom":
            self._custom_colors = asdict(palette)
            self._theme_id = "custom"
        self._custom_colors[token_key] = chosen.name().lower()
        self._persist_and_notify()

    def _refresh_styles(self) -> None:
        t = self._current_palette()
        self.setStyleSheet(f"""
            QDialog {{
                background-color: {t.bg_window};
                color: {t.text_primary};
            }}
            QLabel {{
                color: {t.text_primary};
                background: transparent;
            }}
            QFrame#colorPickerRow, QFrame#previewBox {{
                background-color: {t.bg_card};
                border: 1px solid {t.border};
                border-radius: 8px;
            }}
            QPushButton {{
                background-color: {t.bg_card};
                color: {t.text_primary};
                border: 1px solid {t.border};
                border-radius: 7px;
                padding: 6px 12px;
                font-weight: 600;
            }}
            QPushButton:hover {{
                border-color: {t.accent};
            }}
            QPushButton#primaryBtn {{
                background-color: {t.accent};
                color: #ffffff;
                border: none;
                padding: 7px 18px;
            }}
        """)
        self.lbl_title.setStyleSheet(f"font-size: 15px; font-weight: 700; color: {t.text_primary};")
        self.lbl_subtitle.setStyleSheet(f"font-size: 11px; color: {t.text_secondary};")
        self.lbl_presets.setStyleSheet(f"font-size: 10px; font-weight: 700; color: {t.accent};")
        self.lbl_custom.setStyleSheet(f"font-size: 10px; font-weight: 700; color: {t.accent};")

        for pid, btn in self._preset_btns.items():
            is_sel = pid == self._theme_id
            btn.setStyleSheet(
                f"background-color: {t.bg_card}; color: {t.text_primary}; "
                f"border: {'2px solid ' + t.accent if is_sel else '1px solid ' + t.border}; "
                "border-radius: 8px; font-weight: 700;"
            )

        for token_key, btn in self._color_btns.items():
            hex_val = getattr(t, token_key)
            btn.setStyleSheet(
                f"background-color: {hex_val}; border: 1px solid {t.text_secondary}; border-radius: 5px;"
            )
            self._color_hex_lbls[token_key].setText(hex_val.upper())
            self._color_hex_lbls[token_key].setStyleSheet(
                f"font-family: monospace; font-size: 11px; color: {t.text_secondary};"
            )

        self.tray_preview_img.setPixmap(_render_mini_tray_preview(t))
