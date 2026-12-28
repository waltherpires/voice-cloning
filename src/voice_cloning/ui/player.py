"""O resultado: ouvir, avançar e salvar no formato escolhido."""
from pathlib import Path

from PySide6.QtCore import Qt, QUrl, Signal
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
from PySide6.QtWidgets import QComboBox, QFileDialog, QFrame, QHBoxLayout, QSlider, QVBoxLayout

from ..export import FORMATS, convert
from .widgets import button, label

EMPTY = "O áudio gerado aparece aqui."


def clock(milliseconds: int) -> str:
    seconds = round(milliseconds / 1000)
    return f"{seconds // 60}:{seconds % 60:02}"


class ResultPlayer(QFrame):
    said = Signal(str, bool)  # mensagem para a janela mostrar; True se for erro

    def __init__(self):
        super().__init__()
        self.setObjectName("card")
        self.path = None
        self.player, self.audio = QMediaPlayer(self), QAudioOutput(self)
        self.player.setAudioOutput(self.audio)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 12)
        self.caption = label(EMPTY, "muted")
        layout.addWidget(self.caption)
        row = QHBoxLayout()
        self.play_button = button("Ouvir", self.toggle)
        self.position = QSlider(Qt.Orientation.Horizontal)
        self.position.setAccessibleName("Posição no áudio")
        self.time = label("0:00 / 0:00", "muted")
        self.format = QComboBox()
        self.format.setAccessibleName("Formato do arquivo salvo")
        for extension, (name, _) in FORMATS.items():
            self.format.addItem(name, extension)
        self.save_button = button("Salvar como…", self.save)
        for widget in (self.play_button, self.position, self.time, self.format, self.save_button):
            row.addWidget(widget)
        layout.addLayout(row)

        self.position.sliderMoved.connect(self.player.setPosition)
        self.position.actionTriggered.connect(lambda _: self.player.setPosition(self.position.sliderPosition()))
        self.player.positionChanged.connect(self._on_position)
        self.player.durationChanged.connect(lambda total: self.position.setRange(0, total))
        self.player.playbackStateChanged.connect(self._on_state)
        self.set_available(False)

    def set_available(self, available: bool):
        """Sem resultado, ou enquanto grava e gera, os controles ficam desligados."""
        for widget in (self.play_button, self.position, self.format, self.save_button):
            widget.setEnabled(available and self.path is not None)

    def show_result(self, path: str):
        self.path = path
        self.caption.setText("Resultado")
        self.player.setSource(QUrl())  # solta o arquivo anterior
        self.player.setSource(QUrl.fromLocalFile(path))
        self.set_available(True)
        self.player.play()

    def forget(self, path: str):
        """Solta o arquivo antes de ele ser apagado (no Windows, aberto não se apaga)."""
        if self.path == path:
            self.path = None
            self.player.setSource(QUrl())
            self.caption.setText(EMPTY)
            self.set_available(False)

    def stop(self):
        self.player.stop()

    def toggle(self):
        playing = self.player.playbackState() == QMediaPlayer.PlaybackState.PlayingState
        self.player.pause() if playing else self.player.play()

    def save(self):
        extension = self.format.currentData()
        name = self.format.currentText()
        path, _ = QFileDialog.getSaveFileName(self, "Salvar a fala", f"fala.{extension}", f"{name} (*.{extension})")
        if not path:
            return
        if Path(path).suffix.lower() != f".{extension}":
            path += f".{extension}"
        try:
            convert(self.path, path)
        except ValueError as error:
            self.said.emit(str(error).capitalize(), True)
        else:
            self.said.emit(f"Salvo em {path}", False)

    def _on_position(self, position: int):
        if not self.position.isSliderDown():
            self.position.setValue(position)
        self.time.setText(f"{clock(position)} / {clock(self.player.duration())}")

    def _on_state(self, state):
        self.play_button.setText("Pausar" if state == QMediaPlayer.PlaybackState.PlayingState else "Ouvir")
