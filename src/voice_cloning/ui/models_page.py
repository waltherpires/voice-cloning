"""Um cartão por modelo: onde roda nesta máquina, a licença e o botão de usar."""
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QComboBox, QGridLayout, QHBoxLayout, QVBoxLayout, QWidget

from ..hardware import Machine
from ..models import MODELS, QUALITY_SOURCE, assess
from ..prepare import free_gb
from .widgets import button, card, label, page

# (texto, valor, chave de ordenação); empates e modelos sem medição ficam na ordem do catálogo
ORDERS = (
    ("Padrão", "catalog", lambda m: 0),
    ("Mais leve primeiro", "weight", lambda m: (m.vram_gb, m.ram_gb)),
    ("Melhor qualidade primeiro", "quality", lambda m: -(m.similarity_pt or 0)),
)


class ModelsPage(QWidget):
    use = Signal(str)
    download = Signal(list)
    kits = Signal()

    def __init__(self, machine: Machine):
        super().__init__()
        area, layout = page()
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(area)
        layout.addWidget(label("Modelos", "title"))
        layout.addWidget(label(f"Este computador: {machine.describe()}", "muted", wrap=True))
        self.space = label(name="muted", wrap=True)
        layout.addWidget(self.space)
        self.order = QComboBox()
        for text, value, _ in ORDERS:
            self.order.addItem(text, value)
        self.order.setAccessibleName("Ordenar modelos")
        row = QHBoxLayout()
        row.addWidget(label("Ordenar por", "muted"))
        row.addWidget(self.order)
        row.addStretch()
        self.kits_button = button("Ver kits", self.kits.emit)
        row.addWidget(self.kits_button)
        layout.addLayout(row)
        self.source = label(
            "Qualidade = quanto a voz gerada se parece com a original, em português (de 0 a 1). "
            f'Vem de <a href="{QUALITY_SOURCE}">um teste independente</a> com 3 frases por modelo, '
            "sem informar a versão de cada um: diferenças pequenas não são conclusivas.", "muted", wrap=True)
        self.source.setOpenExternalLinks(True)
        self.source.setTextInteractionFlags(Qt.TextInteractionFlag.TextBrowserInteraction)
        layout.addWidget(self.source)
        self.grid = QGridLayout()
        self.grid.setSpacing(12)
        layout.addLayout(self.grid)
        layout.addStretch()

        self.use_buttons, self.cards, self.download_buttons, self.states = {}, {}, {}, {}
        self.usable = set()
        for model in MODELS:
            ok, why = assess(model, machine)
            frame, inner = card()
            inner.addWidget(label(model.name, "cardtitle"))
            inner.addWidget(label(f"{why[0].upper()}{why[1:]}", "muted", wrap=True))
            if ok or not model.script:  # quando não cabe, a linha acima já diz o mínimo
                inner.addWidget(label(f"Pede {model.vram_gb:g} GB de vídeo ou {model.ram_gb:g} GB de RAM",
                                      "muted", wrap=True))
            similarity = (f"{model.similarity_pt:.3f}".replace(".", ",") if model.similarity_pt
                          else "sem medição")
            inner.addWidget(label(f"Qualidade em português: {similarity}", "muted", wrap=True))
            commercial = "uso comercial permitido" if model.commercial else "somente uso NÃO comercial"
            inner.addWidget(label(f"{model.license}: {commercial}", "badge" if model.commercial else "warning",
                                  wrap=True))
            self.states[model.id] = label(name="muted", wrap=True)
            inner.addWidget(self.states[model.id])
            self.download_buttons[model.id] = fetch = button("Baixar", lambda m=model.id: self.download.emit([m]))
            fetch.setAccessibleName(f"Baixar {model.name}")
            if ok:
                self.usable.add(model.id)
            row = QHBoxLayout()
            row.addWidget(label("" if model.tested else "Ainda não testado", "muted"), 1)
            row.addWidget(fetch)
            self.use_buttons[model.id] = choose = button("Usar", lambda m=model.id: self.use.emit(m))
            choose.setEnabled(ok)
            row.addWidget(choose)
            inner.addLayout(row)
            self.cards[model.id] = frame
        self.order.currentIndexChanged.connect(lambda _: self._arrange())
        self._arrange()

    def _arrange(self):
        value = self.order.currentData()
        key = next(k for _, v, k in ORDERS if v == value)
        self.source.setVisible(value == "quality")
        previous = self.order
        for index, model in enumerate(sorted(MODELS, key=key)):
            self.grid.removeWidget(self.cards[model.id])
            self.grid.addWidget(self.cards[model.id], index // 2, index % 2)
            QWidget.setTabOrder(previous, self.download_buttons[model.id])  # o teclado segue a ordem da tela
            QWidget.setTabOrder(self.download_buttons[model.id], self.use_buttons[model.id])
            previous = self.use_buttons[model.id]

    def refresh(self, ready: set[str], available: bool):
        self.space.setText(f"Disco dos modelos: {free_gb():.0f} GB livres.")
        for model in MODELS:
            offer = model.id in self.usable and model.id not in ready
            self.download_buttons[model.id].setVisible(offer)
            self.download_buttons[model.id].setEnabled(available)
            self.states[model.id].setVisible(model.id in self.usable)
            self.states[model.id].setText(f"Download de até {model.download_gb:g} GB" if offer
                                          else "Pronto para usar")

    def mark(self, model_id: str | None):
        for name, choose in self.use_buttons.items():
            choose.setText("Em uso" if name == model_id else "Usar")
