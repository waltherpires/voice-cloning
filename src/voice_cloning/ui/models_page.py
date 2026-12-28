"""Um cartão por modelo: onde roda nesta máquina, a licença e o botão de usar."""
from PySide6.QtCore import Signal
from PySide6.QtWidgets import QGridLayout, QHBoxLayout, QVBoxLayout, QWidget

from ..hardware import Machine
from ..models import MODELS, assess
from .widgets import button, card, label, page


class ModelsPage(QWidget):
    use = Signal(str)

    def __init__(self, machine: Machine):
        super().__init__()
        area, layout = page()
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(area)
        layout.addWidget(label("Modelos", "title"))
        layout.addWidget(label(f"Este computador: {machine.describe()}", "muted", wrap=True))
        grid = QGridLayout()
        grid.setSpacing(12)
        layout.addLayout(grid)
        layout.addStretch()

        self.use_buttons = {}
        for index, model in enumerate(MODELS):
            ok, why = assess(model, machine)
            frame, inner = card()
            inner.addWidget(label(model.name, "cardtitle"))
            inner.addWidget(label(f"{why[0].upper()}{why[1:]}", "muted", wrap=True))
            commercial = "uso comercial permitido" if model.commercial else "somente uso NÃO comercial"
            inner.addWidget(label(f"{model.license}: {commercial}", "badge" if model.commercial else "warning",
                                  wrap=True))
            row = QHBoxLayout()
            row.addWidget(label("" if model.tested else "Ainda não testado", "muted"), 1)
            self.use_buttons[model.id] = choose = button("Usar", lambda m=model.id: self.use.emit(m))
            choose.setEnabled(ok)
            row.addWidget(choose)
            inner.addLayout(row)
            grid.addWidget(frame, index // 2, index % 2)

    def mark(self, model_id: str | None):
        for name, choose in self.use_buttons.items():
            choose.setText("Em uso" if name == model_id else "Usar")
