import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np
import pytest
import soundfile
from PySide6.QtWidgets import QApplication

from voice_cloning.ui.window import Window
from voice_cloning.hardware import Machine
from voice_cloning.prepare import mark_ready

GPU = Machine(ram_gb=64, accelerator="cuda", vram_gb=6, gpu="teste")


class FakeEngine:
    def synthesize(self, text, language, reference):
        return np.zeros(2400, dtype=np.float32), 24000


@pytest.fixture(scope="module")
def qt():
    return QApplication.instance() or QApplication([])


@pytest.fixture
def window(qt, tmp_path):
    return Window(get_engine=lambda model_id: FakeEngine(), machine=GPU, output_dir=tmp_path)


def finish(qt, window):
    window.worker.wait()
    qt.processEvents()


def test_tells_the_user_what_is_missing(qt, window):
    window.generate_button.click()
    finish(qt, window)
    assert "amostra" in window.status.text()
    assert not window.player.play_button.isEnabled()


def test_generates_and_enables_play_and_save(qt, window, tmp_path):
    sample = tmp_path / "voz.wav"
    soundfile.write(sample, np.zeros(16000), 16000)
    window.set_sample(str(sample))
    window.text.setPlainText("Olá")
    window.generate_button.click()
    finish(qt, window)
    assert window.result and window.player.play_button.isEnabled() and window.player.save_button.isEnabled()
    assert window.generate_button.isEnabled()


class FakeRecorder:
    def start(self):
        pass

    def stop(self, path):
        return path


def test_only_one_capture_at_a_time(qt, tmp_path):
    window = Window(get_engine=lambda model_id: FakeEngine(), machine=GPU, output_dir=tmp_path,
                    recorders={"mic": FakeRecorder(), "system": FakeRecorder()})
    window.system_button.click()
    assert window.system_button.text() == "Parar"
    assert not window.mic_button.isEnabled() and not window.generate_button.isEnabled()
    window.system_button.click()
    assert window.system_button.text() == "Som do computador"
    assert window.sample.endswith("som-do-computador.wav")
    assert window.mic_button.isEnabled() and window.generate_button.isEnabled()


def test_only_offers_models_the_machine_can_run(qt, tmp_path):
    weak = Machine(ram_gb=8, accelerator="cuda", vram_gb=2, gpu="teste")
    window = Window(get_engine=None, output_dir=tmp_path, machine=weak)
    enabled = [window.model.itemData(i) for i in range(window.model.count())
               if window.model.model().item(i).isEnabled()]
    assert enabled == ["moss-nano"]
    assert window.model.currentData() == "moss-nano"


def test_new_voice_opens_the_sample_panel_and_a_sample_closes_it(qt, window, tmp_path):
    window.show()
    window.go("create")
    window.set_sample(str(tmp_path / "voz.wav"))
    assert not window.compose.sample_panel.isVisible()
    window.new_voice()
    assert window.compose.sample_panel.isVisible() and window.sample is None


def test_starts_on_the_home_screen_and_a_start_card_opens_create(qt, tmp_path):
    mark_ready(tmp_path, "chatterbox")  # quem já usa o app não passa pelas boas-vindas
    window = Window(get_engine=None, output_dir=tmp_path, machine=GPU,
                    recorders={"mic": FakeRecorder(), "system": FakeRecorder()})
    assert window.pages.currentWidget() is window.home
    window.home.system_card.click()
    assert window.pages.currentWidget() is window.create_page
    assert window.system_button.text() == "Parar"
    window.system_button.click()


def test_a_generation_shows_up_in_recent_and_can_be_reopened(qt, window, tmp_path):
    sample = tmp_path / "voz.wav"
    soundfile.write(sample, np.zeros(16000), 16000)
    window.set_sample(str(sample))
    window.text.setPlainText("Frase para lembrar")
    window.generate_button.click()
    finish(qt, window)
    window.go("home")
    assert [r.text for r in window.home.recent] == ["Frase para lembrar"]
    window.text.clear()
    window.home.continue_button.click()
    assert window.text.toPlainText() == "Frase para lembrar"
    assert window.pages.currentWidget() is window.create_page


def test_choosing_a_model_on_the_models_page(qt, window):
    window.models_page.use_buttons["qwen"].click()
    assert window.model.currentData() == "qwen"
    assert not window.models_page.use_buttons["moss-v15"].isEnabled()


def test_saves_in_the_chosen_format(qt, window, tmp_path, monkeypatch):
    sample = tmp_path / "voz.wav"
    soundfile.write(sample, np.zeros(16000), 16000)
    window.player.show_result(str(sample))
    window.player.format.setCurrentIndex(window.player.format.findData("mp3"))
    chosen = tmp_path / "minha fala"  # sem extensão: o app completa
    monkeypatch.setattr("voice_cloning.ui.player.QFileDialog.getSaveFileName", lambda *a: (str(chosen), ""))
    window.player.save_button.click()
    assert (tmp_path / "minha fala.mp3").stat().st_size > 0
    assert "Salvo" in window.status.text()


def generated(qt, window, tmp_path, text="Olá"):
    sample = tmp_path / "voz.wav"
    soundfile.write(sample, np.zeros(16000), 16000)
    window.set_sample(str(sample))
    window.text.setPlainText(text)
    window.generate_button.click()
    finish(qt, window)
    window.go("home")
    return window.home.recent[0]


def test_saves_a_voice_and_uses_it_later(qt, window, tmp_path):
    sample = tmp_path / "voz.wav"
    soundfile.write(sample, np.zeros(16000), 16000)
    window.set_sample(str(sample))
    window.save_voice("Maria")
    window.new_voice()
    window.go("voices")
    window.voices_page.use_buttons["Maria"].click()
    assert window.voice.name == "Maria" and window.sample == str(window.voice.sample)
    assert window.pages.currentWidget() is window.create_page


def test_edit_brings_back_text_voice_and_model(qt, window, tmp_path):
    speech = generated(qt, window, tmp_path, "Para editar")
    window.new_voice()
    window.text.clear()
    window.edit(speech)
    assert window.text.toPlainText() == "Para editar" and window.sample == str(speech.sample)


def test_regenerates_with_another_model(qt, window, tmp_path):
    speech = generated(qt, window, tmp_path)
    window.regenerate(speech, "qwen")
    finish(qt, window)
    window.go("home")
    assert [s.model for s in window.home.recent][0].startswith("Qwen")
    assert len(window.home.recent) == 2


def test_delete_asks_first(qt, window, tmp_path, monkeypatch):
    speech = generated(qt, window, tmp_path)
    monkeypatch.setattr(window, "confirm", lambda *a: False)
    window.delete_speech(speech)
    assert speech.path.exists()
    monkeypatch.setattr(window, "confirm", lambda *a: True)
    window.delete_speech(speech)
    assert not speech.path.exists() and window.home.recent == []


def open_voices(window, tmp_path, *names):
    sample = tmp_path / "voz.wav"
    soundfile.write(sample, np.zeros(16000), 16000)
    for name in names:
        window.store.save(name, sample)
    window.show()
    window.go("voices")
    return window.voices_page


NAMES = [f"Voz {i:02}" for i in range(1, 14)]  # 13 vozes: três páginas


def test_voices_are_shown_six_per_page(qt, window, tmp_path):
    page = open_voices(window, tmp_path, *NAMES)
    assert list(page.use_buttons) == NAMES[:6]
    assert page.page_label.text() == "Página 1 de 3"
    assert not page.previous_button.isEnabled()
    page.next_button.click()
    page.next_button.click()
    assert list(page.use_buttons) == NAMES[12:]
    assert not page.next_button.isEnabled()
    page.previous_button.click()
    assert list(page.use_buttons) == NAMES[6:12]


def test_one_page_of_voices_has_no_pager(qt, window, tmp_path):
    page = open_voices(window, tmp_path, *NAMES[:6])
    assert page.search.isVisible() and not page.pager.isVisible()


def test_no_voices_has_no_search_or_pager(qt, window, tmp_path):
    page = open_voices(window, tmp_path)
    assert not page.search.isVisible() and not page.pager.isVisible()


def test_search_by_name_ignores_case_and_accents_and_goes_back_to_page_one(qt, window, tmp_path):
    page = open_voices(window, tmp_path, *NAMES, "João")
    page.next_button.click()
    page.search.setText("  JOAO ")
    assert list(page.use_buttons) == ["João"] and not page.pager.isVisible()
    page.search.setText("voz")
    assert page.page_label.text() == "Página 1 de 3"


def test_search_without_results_says_so(qt, window, tmp_path):
    page = open_voices(window, tmp_path, "Maria")
    page.search.setText("zeca")
    assert page.use_buttons == {} and not page.pager.isVisible()
    assert page.grid.itemAt(0).widget().text() == "Nenhuma voz com “zeca” no nome."


def test_deleting_the_last_voice_of_a_page_goes_back_one_page(qt, window, tmp_path, monkeypatch):
    page = open_voices(window, tmp_path, *NAMES[:7])
    page.next_button.click()
    monkeypatch.setattr(window, "confirm", lambda *a: True)
    window.delete_voice(window.store.all()[-1])
    assert list(page.use_buttons) == NAMES[:6] and not page.pager.isVisible()


def test_window_shows_the_app_name(window):
    assert window.windowTitle() == "Vokri"


def shown_order(window):
    grid = window.models_page.grid
    cards = {button.parentWidget(): name for name, button in window.models_page.use_buttons.items()}
    return [cards[grid.itemAtPosition(i // 2, i % 2).widget()] for i in range(grid.count())]


def test_sorts_the_models_by_weight_and_by_quality(qt, window):
    order = window.models_page.order
    catalog = ["chatterbox", "qwen", "omnivoice", "moss-nano", "voxcpm2", "moss-v15"]
    assert shown_order(window) == catalog
    order.setCurrentIndex(order.findData("weight"))
    assert shown_order(window) == ["moss-nano", "chatterbox", "qwen", "omnivoice", "voxcpm2", "moss-v15"]
    assert window.models_page.source.isHidden()
    order.setCurrentIndex(order.findData("quality"))
    # sem medição vai para o fim, na ordem do catálogo
    assert shown_order(window) == ["qwen", "chatterbox", "omnivoice", "voxcpm2", "moss-nano", "moss-v15"]
    assert not window.models_page.source.isHidden()
    window.models_page.use_buttons["voxcpm2"].click()
    assert window.model.currentData() == "voxcpm2"
    order.setCurrentIndex(order.findData("catalog"))
    assert shown_order(window) == catalog
