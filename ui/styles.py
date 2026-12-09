"""QSS-темы SortLab (светлая и тёмная)."""

from __future__ import annotations

import tempfile
from pathlib import Path

_ICON_DIR = Path(tempfile.gettempdir()) / "sortlab_ui_icons"


def _write_icon(name: str, svg: str) -> str:
    _ICON_DIR.mkdir(parents=True, exist_ok=True)
    path = _ICON_DIR / f"{name}.svg"
    if not path.exists() or path.read_text(encoding="utf-8") != svg:
        path.write_text(svg, encoding="utf-8")
    return path.as_posix()


def _build_icons(mode: str, stroke: str, muted: str) -> dict[str, str]:
    plus_svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" width="12" height="12" viewBox="0 0 12 12">'
        '<path d="M6 2.2v7.6M2.2 6h7.6" stroke="{c}" stroke-width="1.8" stroke-linecap="round"/>'
        "</svg>"
    )
    minus_svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" width="12" height="12" viewBox="0 0 12 12">'
        '<path d="M2.2 6h7.6" stroke="{c}" stroke-width="1.8" stroke-linecap="round"/>'
        "</svg>"
    )
    chevron_svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" width="12" height="12" viewBox="0 0 12 12">'
        '<path d="M2.5 4.5L6 8l3.5-3.5" fill="none" stroke="{c}" stroke-width="1.8" '
        'stroke-linecap="round" stroke-linejoin="round"/>'
        "</svg>"
    )
    return {
        "plus_icon": _write_icon(f"plus_{mode}", plus_svg.format(c=stroke)),
        "plus_disabled_icon": _write_icon(f"plus_dis_{mode}", plus_svg.format(c=muted)),
        "minus_icon": _write_icon(f"minus_{mode}", minus_svg.format(c=stroke)),
        "minus_disabled_icon": _write_icon(f"minus_dis_{mode}", minus_svg.format(c=muted)),
        "chevron_icon": _write_icon(f"chevron_{mode}", chevron_svg.format(c=stroke)),
        "chevron_disabled_icon": _write_icon(f"chevron_dis_{mode}", chevron_svg.format(c=muted)),
    }


_TEMPLATE = """
* {{ font-family: "Segoe UI", "Inter", "Roboto", sans-serif; font-size: 10pt; }}
QMainWindow, QWidget#root, QScrollArea, QScrollArea > QWidget > QWidget {{ background: {bg}; color: {text}; }}
QWidget {{ color: {text}; }}
QLabel {{ background: transparent; }}
QLabel#hint {{ color: {muted}; font-size: 9pt; }}
QLabel#title {{ font-size: 20pt; font-weight: 700; color: {accent}; }}
QLabel#statValue {{ font-size: 13pt; font-weight: 700; color: {accent}; }}
QLabel#statName {{ color: {muted}; }}
QTabWidget::pane {{ border: 1px solid {border}; border-radius: 8px; background: {bg}; top: -1px; }}
QTabBar::tab {{ background: {panel}; color: {muted}; padding: 9px 18px; margin-right: 3px;
    border: 1px solid {border}; border-bottom: none; border-top-left-radius: 8px; border-top-right-radius: 8px; }}
QTabBar::tab:selected {{ background: {accent}; color: #FFFFFF; font-weight: 600; }}
QTabBar::tab:hover:!selected {{ color: {text}; }}
QGroupBox {{ background: {panel}; border: 1px solid {border}; border-radius: 8px;
    margin-top: 14px; padding: 12px 10px 10px 10px; font-weight: 600; }}
QGroupBox::title {{ subcontrol-origin: margin; left: 12px; padding: 0 6px; color: {accent}; }}
QPushButton {{ background: {panel}; border: 1px solid {border}; border-radius: 8px; padding: 7px 12px; min-height: 20px; }}
QPushButton:hover {{ border-color: {accent}; }}
QPushButton:pressed {{ background: {border}; }}
QPushButton:disabled {{ color: {muted}; background: {bg}; }}
QPushButton#primary {{ background: {accent}; color: #FFFFFF; border: 1px solid {accent}; font-weight: 600; }}
QPushButton#primary:hover {{ background: {accent_hover}; }}
QPushButton#primary:disabled {{ background: {border}; border-color: {border}; color: {muted}; }}
QLineEdit {{ background: {input_bg}; border: 1px solid {border}; border-radius: 6px;
    padding: 5px 8px; min-height: 20px; selection-background-color: {accent}; }}
QComboBox {{ background: {input_bg}; border: 1px solid {border}; border-radius: 6px;
    padding: 5px 30px 5px 8px; min-height: 20px; selection-background-color: {accent}; }}
QComboBox::drop-down {{ subcontrol-origin: padding; subcontrol-position: top right; width: 26px;
    border: none; border-left: 1px solid {border}; border-top-right-radius: 5px;
    border-bottom-right-radius: 5px; background: {btn_sub}; }}
QComboBox::drop-down:hover {{ background: {btn_sub_hover}; }}
QComboBox::down-arrow {{ image: url("{chevron_icon}"); width: 12px; height: 12px; }}
QComboBox::down-arrow:disabled {{ image: url("{chevron_disabled_icon}"); }}
QSpinBox, QDoubleSpinBox {{ background: {input_bg}; border: 1px solid {border}; border-radius: 6px;
    padding: 5px 32px; min-height: 22px; max-height: 22px;
    selection-background-color: {accent}; }}
QSpinBox::down-button, QDoubleSpinBox::down-button {{ subcontrol-origin: padding; subcontrol-position: top left;
    width: 26px; height: 32px; background: {btn_sub};
    border: none; border-right: 1px solid {border};
    border-top-left-radius: 5px; border-bottom-left-radius: 5px; }}
QSpinBox::up-button, QDoubleSpinBox::up-button {{ subcontrol-origin: padding; subcontrol-position: top right;
    width: 26px; height: 32px; background: {btn_sub};
    border: none; border-left: 1px solid {border};
    border-top-right-radius: 5px; border-bottom-right-radius: 5px; }}
QSpinBox::up-button:hover, QSpinBox::down-button:hover,
QDoubleSpinBox::up-button:hover, QDoubleSpinBox::down-button:hover {{ background: {btn_sub_hover}; }}
QSpinBox::up-button:pressed, QSpinBox::down-button:pressed,
QDoubleSpinBox::up-button:pressed, QDoubleSpinBox::down-button:pressed {{ background: {border}; }}
QSpinBox::up-arrow, QDoubleSpinBox::up-arrow {{ image: url("{plus_icon}"); width: 12px; height: 12px; }}
QSpinBox::up-arrow:disabled, QSpinBox::up-arrow:off,
QDoubleSpinBox::up-arrow:disabled, QDoubleSpinBox::up-arrow:off {{ image: url("{plus_disabled_icon}"); }}
QSpinBox::down-arrow, QDoubleSpinBox::down-arrow {{ image: url("{minus_icon}"); width: 12px; height: 12px; }}
QSpinBox::down-arrow:disabled, QSpinBox::down-arrow:off,
QDoubleSpinBox::down-arrow:disabled, QDoubleSpinBox::down-arrow:off {{ image: url("{minus_disabled_icon}"); }}
QComboBox:focus, QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus {{ border-color: {accent}; }}
QComboBox QAbstractItemView {{ background: {input_bg}; color: {text}; border: 1px solid {border};
    selection-background-color: {accent}; selection-color: #FFFFFF; outline: 0; }}
QSlider::groove:horizontal {{ height: 6px; background: {border}; border-radius: 3px; }}
QSlider::sub-page:horizontal {{ background: {accent}; border-radius: 3px; }}
QSlider::handle:horizontal {{ background: {accent}; width: 16px; margin: -6px 0; border-radius: 8px; }}
QTextBrowser, QTextEdit {{ background: {input_bg}; border: 1px solid {border}; border-radius: 8px; padding: 8px; }}
QScrollBar:vertical {{ background: transparent; width: 10px; }}
QScrollBar::handle:vertical {{ background: {border}; border-radius: 5px; min-height: 24px; }}
QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; width: 0; }}
QFrame#card {{ background: {panel}; border: 1px solid {border}; border-radius: 10px; }}
"""

_LIGHT = dict(
    bg="#F1F5F9", panel="#FFFFFF", input_bg="#FFFFFF", border="#CBD5E1",
    btn_sub="#F8FAFC", btn_sub_hover="#E2E8F0",
    text="#1E293B", muted="#94A3B8", accent="#4F46E5", accent_hover="#4338CA",
)
_DARK = dict(
    bg="#0B1120", panel="#1E293B", input_bg="#0F172A", border="#334155",
    btn_sub="#1E293B", btn_sub_hover="#334155",
    text="#E2E8F0", muted="#64748B", accent="#6366F1", accent_hover="#818CF8",
)


_LIGHT_OVERRIDES = """
QTableWidget, QTableView {
    background-color: #FFFFFF;
    alternate-background-color: #F8FAFC;
    color: #0F172A;
    gridline-color: #E2E8F0;
    border: 1px solid #CBD5E1;
    border-radius: 8px;
    selection-background-color: #E0E7FF;
    selection-color: #0F172A;
}
QTableWidget::item:selected, QTableView::item:selected {
    background-color: #E0E7FF;
    color: #0F172A;
}
QHeaderView::section {
    background-color: #F1F5F9;
    color: #1E293B;
    border: none;
    border-right: 1px solid #E2E8F0;
    border-bottom: 1px solid #E2E8F0;
    padding: 6px 8px;
    font-weight: 600;
}
QTableCornerButton::section {
    background-color: #F1F5F9;
    border: none;
    border-right: 1px solid #E2E8F0;
    border-bottom: 1px solid #E2E8F0;
}
QTextBrowser, QTextEdit, QPlainTextEdit {
    background-color: #FFFFFF;
    color: #0F172A;
    border: 1px solid #CBD5E1;
    border-radius: 8px;
    padding: 8px;
    selection-background-color: #4F46E5;
    selection-color: #FFFFFF;
}
"""


def get_light_palette():
    """Возвращает светлую QPalette, перекрывающую системную тёмную тему Windows."""
    from PySide6.QtGui import QColor, QPalette

    pal = QPalette()
    pal.setColor(QPalette.ColorRole.Window, QColor("#F8FAFC"))
    pal.setColor(QPalette.ColorRole.WindowText, QColor("#0F172A"))
    pal.setColor(QPalette.ColorRole.Base, QColor("#FFFFFF"))
    pal.setColor(QPalette.ColorRole.AlternateBase, QColor("#F8FAFC"))
    pal.setColor(QPalette.ColorRole.ToolTipBase, QColor("#FFFFFF"))
    pal.setColor(QPalette.ColorRole.ToolTipText, QColor("#0F172A"))
    pal.setColor(QPalette.ColorRole.Text, QColor("#0F172A"))
    pal.setColor(QPalette.ColorRole.Button, QColor("#FFFFFF"))
    pal.setColor(QPalette.ColorRole.ButtonText, QColor("#0F172A"))
    pal.setColor(QPalette.ColorRole.Highlight, QColor("#4F46E5"))
    pal.setColor(QPalette.ColorRole.HighlightedText, QColor("#FFFFFF"))
    return pal


def get_stylesheet(dark: bool = False) -> str:
    """Возвращает QSS для выбранной темы."""
    palette = dict(_DARK if dark else _LIGHT)
    palette["muted"] = "#94A3B8" if dark else "#64748B"
    icon_muted = "#475569" if dark else "#CBD5E1"
    icons = _build_icons("dark" if dark else "light", palette["text"], icon_muted)
    qss = _TEMPLATE.format(**palette, **icons)
    return qss if dark else qss + _LIGHT_OVERRIDES
