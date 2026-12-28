"""Vozes salvas: buscar, usar, renomear, trocar a foto e excluir."""
import unicodedata

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QGridLayout, QHBoxLayout, QLineEdit, QVBoxLayout, QWidget

from ..voices import Voice
from .widgets import avatar, button, card, clear, label, page, trash_button

PER_PAGE = 6


def _plain(text: str) -> str:
    """Sem acentos nem diferença entre maiúsculas e minúsculas, para comparar nomes."""
    return "".join(c for c in unicodedata.normalize("NFKD", text.casefold()) if not unicodedata.combining(c))


class VoicesPage(QWidget):
    use = Signal(object)
    edit = Signal(object)
    remove = Signal(object)

    def __init__(self):
        super().__init__()
        self.area, layout = page()
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(self.area)
        layout.addWidget(label("Vozes", "title"))
        layout.addWidget(label("Quem fala: nome, foto e amostra guardados neste computador. "
                               "Os áudios gerados ficam na tela Início.", "muted", wrap=True))
        self.search = QLineEdit(placeholderText="Buscar por nome", clearButtonEnabled=True)
        self.search.setAccessibleName("Buscar voz por nome")
        self.search.textChanged.connect(lambda _: self._show_page(0))
        layout.addWidget(self.search)
        self.grid = QGridLayout()
        self.grid.setSpacing(12)
        layout.addLayout(self.grid)
        layout.addStretch()
        self.pager = QWidget()  # fora da rolagem: fica sempre à vista
        row = QHBoxLayout(self.pager)
        row.setContentsMargins(28, 10, 28, 14)
        row.setSpacing(12)
        self.previous_button = button("Anterior", lambda: self._turn(-1))
        self.page_label = label(name="muted")
        self.next_button = button("Próxima", lambda: self._turn(1))
        row.addStretch()
        for widget in (self.previous_button, self.page_label, self.next_button):
            row.addWidget(widget)
        row.addStretch()
        outer.addWidget(self.pager)
        self.voices, self.current, self.use_buttons = [], 0, {}

    def show_voices(self, voices: list[Voice]):
        """Mantém a busca e a página, para editar ou excluir não tirar a pessoa de onde está."""
        self.voices = voices
        self.search.setVisible(bool(voices))
        if not voices:
            self.search.clear()
        self._show_page(self.current)

    def _turn(self, step: int):
        self._show_page(self.current + step)
        self.area.verticalScrollBar().setValue(0)  # a página nova começa do topo

    def _show_page(self, number: int):
        query = self.search.text().strip()
        found = [v for v in self.voices if _plain(query) in _plain(v.name)]
        pages = max(1, -(-len(found) // PER_PAGE))
        self.current = max(0, min(number, pages - 1))
        self.pager.setVisible(pages > 1)
        self.page_label.setText(f"Página {self.current + 1} de {pages}")
        self.previous_button.setEnabled(self.current > 0)
        self.next_button.setEnabled(self.current < pages - 1)
        clear(self.grid)
        self.use_buttons = {}
        for index, voice in enumerate(found[self.current * PER_PAGE:][:PER_PAGE]):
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
        if not found:
            message = (f"Nenhuma voz com “{query}” no nome." if self.voices
                       else "Nenhuma voz salva. Em Criar, escolha uma amostra e clique em Salvar voz.")
            self.grid.addWidget(label(message, "muted", wrap=True), 0, 0)
