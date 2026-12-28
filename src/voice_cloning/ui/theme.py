"""Cores dos temas claro e escuro e a folha de estilo."""
from pathlib import Path
from string import Template

THEMES = {
    "light": {"background": "#f6f7f9", "surface": "#ffffff", "raised": "#eef1f4", "sidebar": "#ebeef2",
              "text": "#181c21", "muted": "#4c5661", "border": "#d3d9e0", "accent": "#0f6b5c",
              "accent_hover": "#0b5449", "on_accent": "#ffffff", "hero": "#dcefe9", "error": "#a4231b"},
    "dark": {"background": "#17181d", "surface": "#1f2128", "raised": "#282b33", "sidebar": "#131418",
             "text": "#eceef2", "muted": "#a9b0bc", "border": "#333742", "accent": "#5ecdb6",
             "accent_hover": "#7edbc8", "on_accent": "#05201a", "hero": "#1d2f2e", "error": "#ff9d94"},
}

for _name, _theme in THEMES.items():
    _theme["arrow"] = (Path(__file__).parent / f"arrow-{_name}.svg").as_posix()

STYLE = Template("""
QWidget { background: $background; color: $text; font-size: 14px; }
QLabel { background: transparent; }
#rail { background: $sidebar; border-right: 1px solid $border; }
QToolButton { background: transparent; border: 2px solid transparent; border-radius: 12px; color: $muted;
    font-size: 11px; }
QToolButton:hover { background: $raised; color: $text; }
QToolButton:checked { background: $raised; color: $text; font-weight: 600; }
QToolButton:focus { border-color: $accent; }
#title { font-size: 24px; font-weight: 700; }
#heading { font-size: 15px; font-weight: 600; }
#cardtitle { font-weight: 600; }
#hero_text { font-size: 22px; font-weight: 700; }
#muted { color: $muted; font-size: 13px; }
#badge { color: $muted; font-size: 13px; }
#warning { color: $error; font-size: 13px; font-weight: 600; }
#status[error="true"] { color: $error; }
#card { background: $surface; border: 1px solid $border; border-radius: 14px; }
#hero { background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 $surface, stop:1 $hero);
    border: 1px solid $border; border-radius: 14px; }
#card QWidget, #hero QWidget { background: transparent; }
QPushButton, #card QPushButton, QComboBox, #card QComboBox { background: $raised; border: 1px solid $border;
    border-radius: 8px; padding: 8px 16px; }
QPushButton#action, #card QPushButton#action { text-align: left; padding: 0; border-radius: 12px; }
QPushButton:hover, #card QPushButton:hover, QComboBox:hover { border-color: $accent; }
QPushButton:focus, #card QPushButton:focus, QComboBox:focus, #card QComboBox:focus { border: 2px solid $accent; }
QPushButton:disabled, #card QPushButton:disabled, QComboBox:disabled { color: $muted; }
QPushButton#primary, #card QPushButton#primary, #hero QPushButton#primary { background: $accent;
    color: $on_accent; border: 2px solid $accent; font-weight: 600; padding: 8px 22px; border-radius: 18px; }
QPushButton#primary:hover, #card QPushButton#primary:hover, #hero QPushButton#primary:hover {
    background: $accent_hover; }
QPushButton#primary:focus, #card QPushButton#primary:focus, #hero QPushButton#primary:focus {
    border-color: $text; }
QPushButton#primary:disabled, #card QPushButton#primary:disabled { background: $border; color: $text;
    border-color: $border; }
QPlainTextEdit, #card QPlainTextEdit { background: $background; border: 1px solid $border; border-radius: 10px;
    padding: 8px; }
QPlainTextEdit:focus, #card QPlainTextEdit:focus { border: 2px solid $accent; }
QLineEdit { background: $surface; border: 1px solid $border; border-radius: 8px; padding: 8px; }
QLineEdit:focus { border: 2px solid $accent; }
QMenu { background: $surface; border: 1px solid $border; padding: 4px; }
QMenu::item { padding: 7px 18px; border-radius: 6px; }
QMenu::item:selected { background: $accent; color: $on_accent; }
QPushButton::menu-indicator { width: 0; }
QComboBox::drop-down { border: none; width: 26px; }
QComboBox::down-arrow { image: url("$arrow"); }
QComboBox QAbstractItemView { background: $surface; selection-background-color: $accent;
    selection-color: $on_accent; }
QSlider { border: 2px solid transparent; }
QSlider:focus { border-color: $accent; }
QSlider::groove:horizontal { height: 4px; background: $border; border-radius: 2px; }
QSlider::sub-page:horizontal { background: $accent; border-radius: 2px; }
QSlider::handle:horizontal { width: 14px; margin: -5px 0; border-radius: 7px; background: $accent; }
QProgressBar { border: none; background: $border; max-height: 4px; }
QProgressBar::chunk { background: $accent; }
QScrollBar:vertical { background: transparent; width: 10px; margin: 0; }
QScrollBar::handle:vertical { background: $border; border-radius: 5px; min-height: 32px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
""")


def stylesheet(theme: dict) -> str:
    return STYLE.substitute(theme)


def apply_theme(app, name: str) -> None:
    app.setStyleSheet(stylesheet(THEMES.get(name, THEMES["dark"])))
