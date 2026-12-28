import os
import threading

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np
import pytest
from PySide6.QtWidgets import QApplication

from voice_cloning.hardware import Machine
from voice_cloning.prepare import mark_ready, ready_models
from voice_cloning.ui.window import Window

GPU = Machine(ram_gb=64, accelerator="cuda", vram_gb=8, gpu="teste")


class Engine:
    def __init__(self, error=None, gate=None):
        self.error, self.gate = error, gate

    def synthesize(self, text, language, reference):
        if self.gate:
            self.gate.wait(10)
        if self.error or (self.gate and self.gate.killed):
            raise RuntimeError(self.error or "parou")
        return np.zeros(10, dtype="float32"), 24000

    def close(self):
        pass

    def kill(self):
        self.gate.killed = True
        self.gate.set()


@pytest.fixture(scope="module")
def qt():
    return QApplication.instance() or QApplication([])


def make(tmp_path, machine=GPU, **engine):
    return Window(get_engine=None, machine=machine, output_dir=tmp_path,
                  prepare_engine=lambda model: Engine(**engine))


def finish(qt, window):
    window.download.wait()
    qt.processEvents()


def page(window):
    return window.pages.currentWidget()


def test_a_new_install_opens_on_the_welcome_page(qt, tmp_path):
    window = make(tmp_path)
    assert page(window) is window.welcome_page
    assert list(window.welcome_page.kit_buttons) == ["recomendado", "leve", "completo"]


def test_skipping_is_remembered(qt, tmp_path):
    window = make(tmp_path)
    window.welcome_page.skip_button.click()
    assert page(window) is window.home
    again = make(tmp_path)
    assert page(again) is again.home


def test_who_already_has_a_model_does_not_see_the_welcome_page(qt, tmp_path):
    mark_ready(tmp_path, "qwen")
    window = make(tmp_path)
    assert page(window) is window.home


def test_kits_with_the_same_models_appear_once(qt, tmp_path):
    window = make(tmp_path, machine=Machine(ram_gb=8))
    assert list(window.welcome_page.kit_buttons) == ["recomendado"]


def test_a_kit_downloads_its_models_and_marks_them_ready(qt, tmp_path):
    window = make(tmp_path)
    window.welcome_page.kit_buttons["completo"].click()
    finish(qt, window)
    assert ready_models(tmp_path) == {"chatterbox", "qwen", "moss-nano"}
    assert "Pronto" in window.download_bar.status.text()
    assert window.download_bar.cancel_button.isHidden()
    assert window.models_page.download_buttons["qwen"].isHidden()
    assert window.generate_button.isEnabled()


def test_shows_progress_and_blocks_generating_until_cancelled(qt, tmp_path):
    gate = threading.Event()
    gate.killed = False
    window = make(tmp_path, gate=gate)
    window.models_page.download_buttons["qwen"].click()
    while "Baixando" not in window.download_bar.status.text():
        qt.processEvents()
    assert "Qwen3-TTS 0.6B (1 de 1)" in window.download_bar.status.text()
    assert not window.generate_button.isEnabled()
    assert not window.models_page.download_buttons["moss-nano"].isEnabled()
    window.generate()
    assert "download" in window.status.text()
    window.download_bar.cancel_button.click()
    finish(qt, window)
    assert "cancelado" in window.download_bar.status.text()
    assert ready_models(tmp_path) == set()
    assert window.generate_button.isEnabled()


def test_a_failure_shows_which_model_and_why(qt, tmp_path):
    window = make(tmp_path, error="sem internet (detalhes em x.log)")
    window.models_page.download_buttons["qwen"].click()
    finish(qt, window)
    assert "Qwen3-TTS 0.6B: sem internet (detalhes em x.log)" in window.download_bar.status.text()
    assert window.download_bar.status.property("error")
    assert not window.models_page.download_buttons["qwen"].isHidden()


def test_shows_the_size_and_the_free_space_before_downloading(qt, tmp_path):
    window = make(tmp_path)
    texts = window.welcome_page.summary()
    assert "GB livres" in texts and "até" in texts
    assert "GB livres" in window.models_page.space.text()


def test_models_the_machine_cannot_run_offer_no_download(qt, tmp_path):
    window = make(tmp_path, machine=Machine(ram_gb=8))
    assert window.models_page.download_buttons["voxcpm2"].isHidden()
    assert window.models_page.download_buttons["moss-v15"].isHidden()
    window.welcome_page.pick_button.click()
    assert page(window) is window.models_page
    window.models_page.kits_button.click()
    assert page(window) is window.welcome_page
