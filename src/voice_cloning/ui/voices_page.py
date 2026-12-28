"""Vozes salvas: usar, renomear, trocar a foto e excluir."""
from PySide6.QtCore import Signal
from PySide6.QtWidgets import QGridLayout, QHBoxLayout, QVBoxLayout, QWidget

from ..voices import Voice
from .widgets import avatar, button, card, clear, label, page, trash_button


class VoicesPage(QWidget):
    use = Signal(object)
    edit = Signal(object)
    remove = Signal(object)

    def __init__(self):
        super().__init__()
        area, layout = page()
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(area)
        layout.addWidget(label("Vozes", "title"))
        layout.addWidget(label("Quem fala: nome, foto e amostra guardados neste computador. "
                               "Os áudios gerados ficam na tela Início.", "muted", wrap=True))
        self.grid = QGridLayout()
        self.grid.setSpacing(12)
        layout.addLayout(self.grid)
        layout.addStretch()
        self.use_buttons = {}

    def show_voices(self, voices: list[Voice]):
        clear(self.grid)
        self.use_buttons = {}
        for index, voice in enumerate(voices):
            frame, inner = card()
            row = QHBoxLayout()
            row.addWidget(avatar(voice.name, voice.photo, 56))
            row.addWidget(label(voice.name, "cardtitle"), 1)
            inner.addLayout(row)
            row = QHBoxLayout()
            self.use_buttons[voice.name] = button("Usar voz", lambda v=voice: self.use.emit(v))
            row.addWidget(self.use_buttons[voice.name])
            row.addWidget(button("Editar", lambda v=voice: self.edit.emit(v)))
            row.addStretch()
            row.addWidget(trash_button(f"a voz {voice.name}", lambda v=voice: self.remove.emit(v)))
            inner.addLayout(row)
            self.grid.addWidget(frame, index // 2, index % 2)
        if not voices:
            self.grid.addWidget(label("Nenhuma voz salva. Em Criar, escolha uma amostra e clique em Salvar voz.",
                                      "muted", wrap=True), 0, 0)
