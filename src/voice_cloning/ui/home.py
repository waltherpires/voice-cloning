"""Tela inicial: continuar de onde parou, começar uma voz e rever as últimas falas."""
from datetime import datetime

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QHBoxLayout, QMenu, QVBoxLayout, QWidget

from ..history import Speech
from ..voices import Voice
from .widgets import ActionCard, avatar, button, card, clear, label, page, trash_button


def ago(when: datetime, now: datetime | None = None) -> str:
    seconds = ((now or datetime.now()) - when).total_seconds()
    if seconds < 60:
        return "agora há pouco"
    for size, one, many in ((86400, "dia", "dias"), (3600, "hora", "horas"), (60, "minuto", "minutos")):
        if seconds >= size:
            count = int(seconds // size)
            return f"há {count} {one if count == 1 else many}"


def shorten(text: str, size: int = 70) -> str:
    text = " ".join(text.split())
    return text if len(text) <= size else text[:size - 1].rstrip() + "…"


class HomePage(QWidget):
    start = Signal(str)  # "file", "mic" ou "system"
    edit = Signal(object)
    listen = Signal(object)
    regenerate = Signal(object, str)
    remove = Signal(object)
    use_voice = Signal(object)

    def __init__(self, models: list[tuple[str, str]]):
        """`models`: (id, nome) dos que esta máquina roda, para o menu de gerar de novo."""
        super().__init__()
        self.models = models
        self.recent: list[Speech] = []
        area, layout = page()
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(area)

        layout.addWidget(label("Início", "title"))
        top = QHBoxLayout()
        top.setSpacing(16)

        left = QVBoxLayout()
        left.addWidget(label("Continuar a trabalhar", "heading"))
        hero, inner = card()
        hero.setObjectName("hero")
        self.continue_meta = label(name="muted")
        self.continue_text = label(name="hero_text", wrap=True)
        self.continue_button = button("Retomar", lambda: self.edit.emit(self.recent[0]), "primary")
        inner.addWidget(self.continue_meta)
        inner.addWidget(self.continue_text)
        inner.addStretch()
        row = QHBoxLayout()
        row.addWidget(self.continue_button)
        row.addStretch()
        inner.addLayout(row)
        left.addWidget(hero, 1)
        top.addLayout(left, 6)

        right = QVBoxLayout()
        right.addWidget(label("Começar a criar", "heading"))
        self.file_card = ActionCard("file", "Usar um arquivo", "Um wav, mp3 ou flac com a voz.",
                                    lambda: self.start.emit("file"))
        self.mic_card = ActionCard("mic", "Gravar minha voz", "Cerca de 10 segundos no microfone.",
                                   lambda: self.start.emit("mic"))
        self.system_card = ActionCard("system", "Capturar do computador", "Grave a voz que estiver tocando.",
                                      lambda: self.start.emit("system"))
        for item in (self.file_card, self.mic_card, self.system_card):
            right.addWidget(item)
        right.addStretch()
        top.addLayout(right, 5)
        layout.addLayout(top)

        layout.addWidget(label("Vozes salvas", "heading"))
        layout.addWidget(label("Quem fala. Use uma voz para gerar novos áudios.", "muted"))
        self.voice_row = QHBoxLayout()
        self.voice_row.setSpacing(12)
        layout.addLayout(self.voice_row)
        layout.addWidget(label("Áudios gerados", "heading"))
        layout.addWidget(label("O que já foi falado. Ouça, edite, gere com outro modelo ou exclua.", "muted"))
        self.list = QVBoxLayout()
        self.list.setSpacing(8)
        layout.addLayout(self.list)
        layout.addStretch()

    def show_voices(self, voices: list[Voice]):
        clear(self.voice_row)
        for voice in voices[:4]:
            frame, inner = card()
            row = QHBoxLayout()
            row.addWidget(avatar(voice.name, voice.photo))
            row.addWidget(label(voice.name, "cardtitle"), 1)
            row.addWidget(button("Usar voz", lambda v=voice: self.use_voice.emit(v)))
            inner.addLayout(row)
            self.voice_row.addWidget(frame, 1)
        if not voices:
            self.voice_row.addWidget(label("Nenhuma ainda. Em Criar, escolha uma amostra e clique em Salvar voz.",
                                           "muted", wrap=True), 1)

    def show_recent(self, speeches: list[Speech]):
        self.recent = speeches
        self.continue_button.setVisible(bool(speeches))
        if speeches:
            last = speeches[0]
            self.continue_meta.setText(f"Último áudio, {ago(last.when)}")
            self.continue_text.setText(shorten(last.text, 90))
        else:
            self.continue_meta.setText("Nada gerado ainda")
            self.continue_text.setText("Escolha ao lado de onde vem a voz e gere o primeiro áudio.")
        clear(self.list)
        for speech in speeches:
            self.list.addWidget(self._row(speech))
        if not speeches:
            self.list.addWidget(label("Os áudios que você gerar aparecem aqui.", "muted"))

    def _row(self, speech: Speech):
        frame, inner = card()
        row = QHBoxLayout()
        words = QVBoxLayout()
        words.addWidget(label(shorten(speech.text, 60), "cardtitle"))
        words.addWidget(label(f"{speech.model}, {ago(speech.when)}", "muted"))
        row.addLayout(words, 1)
        row.addWidget(button("Ouvir", lambda s=speech: self.listen.emit(s)))
        row.addWidget(button("Editar", lambda s=speech: self.edit.emit(s)))
        again = button("Outro modelo")
        menu = QMenu(again)
        for model_id, name in self.models:
            menu.addAction(name, lambda s=speech, m=model_id: self.regenerate.emit(s, m))
        again.setMenu(menu)
        again.setEnabled(speech.sample is not None)
        if speech.sample is None:
            again.setToolTip("Este áudio é antigo e não guardou a amostra da voz.")
        row.addWidget(again)
        row.addWidget(trash_button("este áudio", lambda s=speech: self.remove.emit(s)))
        inner.addLayout(row)
        return frame
