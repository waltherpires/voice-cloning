"""Nome e foto (opcional) de uma voz."""
from PySide6.QtWidgets import QDialog, QDialogButtonBox, QFileDialog, QHBoxLayout, QLineEdit, QVBoxLayout

from .widgets import button, label


def ask_voice(parent, name: str = "") -> tuple[str, str | None] | None:
    """(nome, foto escolhida ou None), ou None se a pessoa cancelar."""
    dialog = QDialog(parent)
    dialog.setWindowTitle("Voz")
    dialog.setMinimumWidth(360)
    layout = QVBoxLayout(dialog)
    layout.addWidget(label("Nome"))
    field = QLineEdit(name)
    field.setAccessibleName("Nome da voz")
    layout.addWidget(field)
    photo = []
    row = QHBoxLayout()
    chosen = label("Sem foto nova", "muted")

    def choose():
        path, _ = QFileDialog.getOpenFileName(dialog, "Foto", "", "Imagens (*.png *.jpg *.jpeg *.webp)")
        if path:
            photo[:] = [path]
            chosen.setText(path.replace("\\", "/").rsplit("/", 1)[-1])

    row.addWidget(button("Escolher foto (opcional)", choose))
    row.addWidget(chosen, 1)
    layout.addLayout(row)
    buttons = QDialogButtonBox()
    save = buttons.addButton("Salvar", QDialogButtonBox.ButtonRole.AcceptRole)
    buttons.addButton("Cancelar", QDialogButtonBox.ButtonRole.RejectRole)
    save.setEnabled(bool(name.strip()))
    field.textChanged.connect(lambda text: save.setEnabled(bool(text.strip())))
    buttons.accepted.connect(dialog.accept)
    buttons.rejected.connect(dialog.reject)
    layout.addWidget(buttons)
    if dialog.exec() != QDialog.DialogCode.Accepted:
        return None
    return field.text(), photo[0] if photo else None
