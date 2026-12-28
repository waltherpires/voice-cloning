"""Barra lateral de navegação."""
from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtWidgets import QButtonGroup, QFrame, QToolButton, QVBoxLayout

from .icons import icon

PAGES = [("home", "Início"), ("create", "Criar"), ("voices", "Vozes"), ("models", "Modelos")]


class Rail(QFrame):
    chosen = Signal(str)
    theme_clicked = Signal()

    def __init__(self):
        super().__init__()
        self.setObjectName("rail")
        self.setFixedWidth(84)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 14, 8, 14)
        layout.setSpacing(6)
        self.group, self.buttons = QButtonGroup(self), {}
        for name, text in PAGES:
            self.buttons[name] = item = self._item(name, text)
            item.setCheckable(True)
            item.clicked.connect(lambda _=False, n=name: self.chosen.emit(n))
            self.group.addButton(item)
            layout.addWidget(item)
        layout.addStretch()
        self.theme_button = self._item("theme", "Tema")
        self.theme_button.clicked.connect(lambda: self.theme_clicked.emit())
        layout.addWidget(self.theme_button)

    def _item(self, name, text):
        item = QToolButton()
        item.setText(text)
        item.setIcon(icon(name))
        item.setIconSize(QSize(24, 24))
        item.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
        item.setFixedSize(68, 60)
        item.setCursor(Qt.CursorShape.PointingHandCursor)
        item.setFocusPolicy(Qt.FocusPolicy.TabFocus)  # contorno só ao navegar pelo teclado
        return item

    def select(self, name: str):
        self.buttons[name].setChecked(True)
