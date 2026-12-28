"""Tela de criar: de onde vem a voz, o texto e as opções."""
from PySide6.QtWidgets import (QComboBox, QHBoxLayout, QPlainTextEdit, QSizePolicy,
                               QVBoxLayout, QWidget)

from ..hardware import Machine
from ..models import MODELS, assess
from .widgets import ActionCard, button, card, label

MAX_CHARS = 500  # o modelo corta falas com mais de ~40 s
NO_MODEL = "Nenhum modelo roda neste computador."


class Compose(QWidget):
    def __init__(self, machine: Machine):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        voice, inner = card()
        header = QHBoxLayout()
        self.avatar_slot = QHBoxLayout()
        header.addLayout(self.avatar_slot)
        titles = QVBoxLayout()
        self.voice_title = label("Voz", "heading")
        titles.addWidget(self.voice_title)
        self.sample_label = label("Nenhuma amostra ainda", "muted")
        titles.addWidget(self.sample_label)
        header.addLayout(titles, 1)
        self.save_voice_button = button("Salvar voz…")
        header.addWidget(self.save_voice_button)
        self.change_button = button("Trocar amostra")
        header.addWidget(self.change_button)
        inner.addLayout(header)
        self.sample_panel = QWidget()
        sources = QVBoxLayout(self.sample_panel)
        sources.setContentsMargins(0, 0, 0, 0)
        row = QHBoxLayout()
        self.choose_button = ActionCard("file", "Arquivo", "wav, mp3 ou flac")
        row.addWidget(self.choose_button, 1)
        self.sources = row
        sources.addLayout(row)
        sources.addWidget(label("Cerca de 10 s, uma pessoa, sem ruído. Só a sua voz ou a de quem autorizou.",
                                "muted", wrap=True))
        inner.addWidget(self.sample_panel)
        layout.addWidget(voice)

        script, inner = card()
        inner.addWidget(label("Texto", "heading"))
        self.text = QPlainTextEdit(placeholderText=f"O que a voz vai dizer (até {MAX_CHARS} caracteres)",
                                   tabChangesFocus=True)
        self.text.setAccessibleName("Texto")
        self.text.setMinimumHeight(90)
        # sem pedir altura própria: cresce com a janela e não empurra os botões para fora dela
        self.text.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Ignored)
        inner.addWidget(self.text, 1)

        row = QHBoxLayout()
        self.language = QComboBox()
        self.language.setAccessibleName("Idioma do texto")
        self.language.addItem("Português", "pt")
        self.language.addItem("Inglês", "en")
        row.addWidget(self.language)
        self.model = QComboBox()
        self.model.setAccessibleName("Modelo")
        self.notes = {}
        for index, model in enumerate(MODELS):
            ok, _ = assess(model, machine)
            self.model.addItem(model.name if ok else f"{model.name} (indisponível)", model.id)
            self.model.model().item(index).setEnabled(ok)
            use = "uso comercial permitido" if model.commercial else "somente uso NÃO comercial"
            self.notes[model.id] = f"Licença {model.license}: {use}."
        self.model.setCurrentIndex(next((i for i in range(self.model.count())
                                         if self.model.model().item(i).isEnabled()), -1))
        row.addWidget(self.model)
        row.addStretch()
        self.generate_button = button("Gerar fala", name="primary")
        row.addWidget(self.generate_button)
        inner.addLayout(row)
        self.note = label(name="muted", wrap=True)
        inner.addWidget(self.note)
        layout.addWidget(script, 1)

        self.model.currentIndexChanged.connect(self._show_note)
        self._show_note()

    def _show_note(self):
        self.note.setText(self.notes.get(self.model.currentData(), NO_MODEL))
