"""Trabalho demorado fora da linha da interface, para a janela não travar."""
from PySide6.QtCore import QThread, Signal


class Job(QThread):
    done = Signal(str)
    failed = Signal(str)

    def __init__(self, job):
        super().__init__()
        self.job = job

    def run(self):
        try:
            self.done.emit(self.job())
        except Exception as error:  # falta de memória, download interrompido etc. também vão para a tela
            message = str(error) or type(error).__name__
            self.failed.emit(message[0].upper() + message[1:])
