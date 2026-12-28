"""Download de modelos fora da linha da interface, e a faixa que mostra o andamento."""
from PySide6.QtCore import QThread, Signal
from PySide6.QtWidgets import QHBoxLayout, QProgressBar, QVBoxLayout, QWidget

from ..prepare import Preparation
from .widgets import button, label


class Download(QThread):
    progress = Signal(int, int, str)

    def __init__(self, preparation: Preparation, model_ids: list[str]):
        super().__init__()
        self.preparation, self.model_ids, self.errors = preparation, model_ids, {}

    def run(self):
        try:
            self.errors = self.preparation.run(self.model_ids, self.progress.emit)
        except Exception as error:  # pasta sem permissão, disco cheio antes do primeiro modelo
            self.errors = {"": str(error) or type(error).__name__}


class DownloadBar(QWidget):
    """Fica no rodapé de todas as telas enquanto há o que mostrar."""
    cancel = Signal()

    def __init__(self):
        super().__init__(visible=False)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 8, 28, 14)
        self.progress = QProgressBar(minimum=0, maximum=0, textVisible=False)
        self.progress.setAccessibleName("Download em andamento")
        layout.addWidget(self.progress)
        row = QHBoxLayout()
        self.status = label(name="status", wrap=True)
        row.addWidget(self.status, 1)
        self.cancel_button = button("Cancelar download", self.cancel.emit)
        row.addWidget(self.cancel_button)
        self.close_button = button("Fechar", self.hide)
        row.addWidget(self.close_button)
        layout.addLayout(row)

    def say(self, message: str, running: bool, error: bool = False):
        self.status.setText(message)
        self.status.setProperty("error", error)
        self.status.style().polish(self.status)
        self.progress.setVisible(running)
        self.cancel_button.setVisible(running)
        self.close_button.setVisible(not running)
        self.setVisible(True)
