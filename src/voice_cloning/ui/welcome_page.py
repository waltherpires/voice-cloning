"""Boas-vindas: os kits de modelos, com o tamanho do download antes de começar."""
from PySide6.QtCore import Signal
from PySide6.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout, QWidget

from ..hardware import Machine
from ..prepare import download_gb, free_gb, kits
from .widgets import button, card, label, page

KITS = {"recomendado": ("Recomendado", "O ponto de partida para este computador."),
        "leve": ("Leve", "O menor download."),
        "completo": ("Completo", "Os modelos testados, de uso comercial, que este computador roda.")}


def offers(machine: Machine) -> dict[str, list]:
    """Os kits com algum modelo; dois kits com a mesma lista aparecem uma vez só."""
    shown = {}
    for name, models in kits(machine).items():
        if models and models not in shown.values():
            shown[name] = models
    return shown


class WelcomePage(QWidget):
    download = Signal(list)
    pick = Signal()
    skip = Signal()

    def __init__(self, machine: Machine):
        super().__init__()
        area, layout = page()
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(area)
        layout.addWidget(label("Prepare o Vokri", "title"))
        layout.addWidget(label("Baixe agora o que é preciso para gerar fala, ou deixe para a primeira vez que usar.",
                               wrap=True))
        layout.addWidget(label(f"Este computador: {machine.describe()}", "muted", wrap=True))
        self.kits, self.kit_buttons, self.sizes = offers(machine), {}, {}
        for name, models in self.kits.items():
            title, about = KITS[name]
            frame, inner = card()
            row = QHBoxLayout()
            words = QVBoxLayout()
            words.addWidget(label(title, "cardtitle"))
            words.addWidget(label(about, "muted", wrap=True))
            words.addWidget(label(", ".join(m.name for m in models), wrap=True))
            self.sizes[name] = label(name="muted", wrap=True)
            words.addWidget(self.sizes[name])
            row.addLayout(words, 1)
            ids = [m.id for m in models]
            self.kit_buttons[name] = choose = button("Baixar kit", lambda i=ids: self.download.emit(i),
                                                     "primary" if name == "recomendado" else "")
            choose.setAccessibleName(f"Baixar kit {title}")
            row.addWidget(choose)
            inner.addLayout(row)
            layout.addWidget(frame)
        layout.addStretch()
        # o espaço livre e a saída ficam sempre à vista, mesmo na menor janela
        footer = QVBoxLayout()
        footer.setContentsMargins(28, 10, 28, 14)
        self.space = label(name="muted", wrap=True)
        footer.addWidget(self.space)
        row = QHBoxLayout()
        self.pick_button = button("Escolher um a um", self.pick.emit)
        self.skip_button = button("Pular por agora", self.skip.emit)
        row.addWidget(self.pick_button)
        row.addWidget(self.skip_button)
        row.addStretch()
        footer.addLayout(row)
        outer.addLayout(footer)

    def refresh(self, ready: set[str], available: bool):
        free = free_gb()
        for name, models in self.kits.items():
            missing = [m.id for m in models if m.id not in ready]
            size = download_gb(missing)
            text = f"Download de até {size:.0f} GB" if missing else "Já está pronto"
            if size > free:
                text += " (não cabe no espaço livre)"
            self.sizes[name].setText(text)
            self.kit_buttons[name].setEnabled(available and bool(missing))
        self.space.setText(f"Disco dos modelos: {free:.0f} GB livres. Tamanhos aproximados, medidos no Linux.")

    def summary(self) -> str:
        return " ".join(item.text() for item in self.findChildren(QLabel))
