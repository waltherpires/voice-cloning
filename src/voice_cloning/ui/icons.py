"""Ícones de linha desenhados para o app (grade de 24)."""
from PySide6.QtCore import QByteArray, Qt
from PySide6.QtGui import QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer

PATHS = {
    "home": "M4 11 12 4l8 7M6 10v10h12V10",
    "create": "M4 10v4M8 6v12M12 3v18M16 7v10M20 10v4",
    "models": "M7 7h10v10H7zM10 3v4M14 3v4M10 17v4M14 17v4M3 10h4M3 14h4M17 10h4M17 14h4",
    "file": "M6 3h8l4 4v14H6zM14 3v4h4M12 17v-6M9.5 13.5 12 11l2.5 2.5",
    "mic": "M9 6a3 3 0 0 1 6 0v5a3 3 0 0 1-6 0zM6 11a6 6 0 0 0 12 0M12 17v4M9 21h6",
    "system": "M3 5h18v11H3zM9 20h6M12 16v4M8 10v1M11 8v5M14 9.5v2M17 10v1",
    "voices": "M9 11a3.5 3.5 0 1 0 0-7 3.5 3.5 0 0 0 0 7zM3 20a6 6 0 0 1 12 0M16 4.5a3.5 3.5 0 0 1 0 6.5M18 15a6 6 0 0 1 3 5",
    "trash": "M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13M10 11v5M14 11v5",
    "theme": "M12 3a9 9 0 1 0 9 9 7 7 0 0 1-9-9z",
}


def pixmap(name: str, color: str, size: int = 24) -> QPixmap:
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="{color}" '
           f'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="{PATHS[name]}"/></svg>')
    image = QPixmap(size * 2, size * 2)  # o dobro, para telas densas
    image.fill(Qt.GlobalColor.transparent)
    painter = QPainter(image)
    QSvgRenderer(QByteArray(svg.encode())).render(painter)
    painter.end()
    image.setDevicePixelRatio(2)
    return image


def icon(name: str, color: str = "#848f9b") -> QIcon:
    return QIcon(pixmap(name, color))
