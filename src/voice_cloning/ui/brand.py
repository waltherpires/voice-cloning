"""Ícone e identidade do app na barra de tarefas, no dock e nos menus."""
import sys
from pathlib import Path

from PySide6.QtCore import QSize
from PySide6.QtGui import QIcon

APP_ID = "voice-cloning"  # o mesmo nome do atalho voice-cloning.desktop
ASSETS = Path(__file__).parent / "marca"
SIZES = (16, 24, 32, 48, 64, 128, 256)  # até 32 px o desenho é simplificado


def app_icon() -> QIcon:
    icon = QIcon()
    for size in SIZES:
        icon.addFile(str(ASSETS / f"icon-{size}.png"), QSize(size, size))
    return icon


def apply_brand(app) -> None:
    if sys.platform == "win32":
        import ctypes

        # sem um ID próprio, o Windows mostra o ícone do Python na barra de tarefas
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_ID)
    app.setDesktopFileName(APP_ID)  # o Linux acha o atalho, e o ícone dele, por este nome
    app.setWindowIcon(app_icon())
