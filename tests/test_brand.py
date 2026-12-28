import os
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from voice_cloning.ui.brand import APP_ID, ASSETS, SIZES, apply_brand


@pytest.fixture(scope="module")
def qt():
    return QApplication.instance() or QApplication([])


def test_app_gets_the_icon_in_every_size(qt):
    apply_brand(qt)
    available = {s.width() for s in qt.windowIcon().availableSizes(QIcon.Mode.Normal, QIcon.State.Off)}
    assert available == set(SIZES)


def test_app_is_identified_by_the_shortcut_name(qt):
    apply_brand(qt)
    assert qt.desktopFileName() == APP_ID == "voice-cloning"


def test_files_used_by_shortcuts_exist():
    assert (ASSETS / "voice-cloning.svg").is_file()
    assert (ASSETS / "voice-cloning.ico").is_file()


@pytest.mark.skipif(sys.platform != "win32", reason="só no Windows")
def test_windows_taskbar_uses_our_id(qt):
    import ctypes

    apply_brand(qt)
    current = ctypes.c_wchar_p()
    ctypes.windll.shell32.GetCurrentProcessExplicitAppUserModelID(ctypes.byref(current))
    assert current.value == APP_ID
