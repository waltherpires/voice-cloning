"""Pequenos construtores usados por várias partes da tela."""
from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QPainter, QPainterPath, QPixmap
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QScrollArea, QVBoxLayout, QWidget

from .icons import icon, pixmap

# fundo dos ícones dos cartões; todos com contraste suficiente para o desenho branco
TONES = {"file": "#2a6796", "mic": "#7350b0", "system": "#0f6b5c", "create": "#8c5a14"}


def label(text: str = "", name: str = "", wrap: bool = False) -> QLabel:
    widget = QLabel(text, wordWrap=wrap)
    widget.setObjectName(name)
    return widget


def button(text: str, action=None, name: str = "") -> QPushButton:
    widget = QPushButton(text)
    widget.setObjectName(name)
    widget.setCursor(Qt.CursorShape.PointingHandCursor)
    if action:
        widget.clicked.connect(lambda: action())
    return widget


def card() -> tuple[QFrame, QVBoxLayout]:
    frame = QFrame()
    frame.setObjectName("card")
    layout = QVBoxLayout(frame)
    layout.setContentsMargins(18, 16, 18, 16)
    layout.setSpacing(10)
    return frame, layout


def page() -> tuple[QScrollArea, QVBoxLayout]:
    """Uma tela que rola quando não cabe na janela."""
    area, content = QScrollArea(), QWidget()
    area.setWidgetResizable(True)
    area.setFrameShape(QFrame.Shape.NoFrame)
    area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    layout = QVBoxLayout(content)
    layout.setContentsMargins(28, 22, 28, 22)
    layout.setSpacing(14)
    area.setWidget(content)
    return area, layout


class ActionCard(QPushButton):
    """Botão grande: ícone colorido, título e uma frase. `text()` e `setText()` valem para o título."""

    def __init__(self, icon_name: str, title: str, hint: str, action=None):
        super().__init__()
        self.setObjectName("action")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMinimumHeight(72)
        self.setAccessibleDescription(hint)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(12)
        tile = QLabel(alignment=Qt.AlignmentFlag.AlignCenter)
        tile.setPixmap(pixmap(icon_name, "#ffffff", 22))
        tile.setFixedSize(QSize(42, 42))
        tile.setStyleSheet(f"background: {TONES[icon_name]}; border-radius: 10px;")
        layout.addWidget(tile)
        words = QVBoxLayout()
        words.setSpacing(2)
        self.title, self.hint = label(title, "cardtitle"), label(hint, "muted", wrap=True)
        words.addWidget(self.title)
        words.addWidget(self.hint)
        layout.addLayout(words, 1)
        for child in (tile, self.title, self.hint):
            child.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setAccessibleName(title)
        if action:
            self.clicked.connect(lambda: action())

    def text(self) -> str:
        return self.title.text()

    def setText(self, text: str) -> None:
        self.title.setText(text)
        self.setAccessibleName(text)

    def sizeHint(self) -> QSize:
        return self.layout().sizeHint().expandedTo(QSize(0, 72))


def trash_button(what: str, action) -> QPushButton:
    widget = button("", action)
    widget.setIcon(icon("trash"))
    widget.setToolTip(f"Excluir {what}")
    widget.setAccessibleName(f"Excluir {what}")
    return widget


def avatar(name: str, photo=None, size: int = 44) -> QLabel:
    """A foto recortada em círculo ou, sem foto, a inicial do nome."""
    widget = QLabel(alignment=Qt.AlignmentFlag.AlignCenter)
    widget.setFixedSize(size, size)
    source = QPixmap(str(photo)) if photo else QPixmap()
    if source.isNull():
        widget.setText(name[:1].upper() or "?")
        widget.setStyleSheet(f"background: #2a6796; color: #ffffff; border-radius: {size // 2}px; font-weight: 700;")
        return widget
    side = min(source.width(), source.height())
    square = source.copy((source.width() - side) // 2, (source.height() - side) // 2, side, side)
    square = square.scaled(size * 2, size * 2, mode=Qt.TransformationMode.SmoothTransformation)
    circle = QPixmap(square.size())
    circle.fill(Qt.GlobalColor.transparent)
    painter = QPainter(circle)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    path = QPainterPath()
    path.addEllipse(0, 0, circle.width(), circle.height())
    painter.setClipPath(path)
    painter.drawPixmap(0, 0, square)
    painter.end()
    circle.setDevicePixelRatio(2)
    widget.setPixmap(circle)
    return widget


def clear(layout) -> None:
    while layout.count():
        widget = layout.takeAt(0).widget()
        widget.setParent(None)  # sai da tela já; só deleteLater deixaria sobreposto
        widget.deleteLater()
