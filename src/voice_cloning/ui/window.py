"""uv run app  ->  janela principal: junta as partes e cuida do que está acontecendo."""
import sys
from pathlib import Path

from PySide6.QtCore import QSettings, Qt
from PySide6.QtWidgets import (QApplication, QFileDialog, QHBoxLayout, QMessageBox, QProgressBar, QStackedWidget,
                               QVBoxLayout, QWidget)

from ..core import load_engine, speak
from ..hardware import detect
from ..history import delete, keep_sample, recent, remember
from ..models import MODELS, assess
from ..paths import data_dir
from ..recorder import MicRecorder, system_recorder
from ..voices import VoiceStore
from .brand import apply_brand
from .compose import MAX_CHARS, NO_MODEL, Compose
from .home import HomePage
from .jobs import Job
from .player import ResultPlayer
from .models_page import ModelsPage
from .rail import Rail
from .theme import apply_theme
from .voice_dialog import ask_voice
from .voices_page import VoicesPage
from .widgets import ActionCard, avatar, clear, label, page

OUTPUT_DIR = data_dir()


class Window(QWidget):
    def __init__(self, get_engine=load_engine, output_dir: Path = OUTPUT_DIR, recorders=None, machine=None):
        super().__init__()
        self.get_engine, self.output_dir = get_engine, output_dir
        self.sample = self.result = self.worker = self.voice = None
        self.store = VoiceStore(output_dir)
        self.busy = False
        self.recording = None  # o botão que está gravando
        recorders = recorders or {"mic": MicRecorder(), "system": system_recorder()}

        self.setWindowTitle("Clonar voz")
        self.setMinimumSize(900, 600)
        self.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        machine = machine or detect()
        self.rail = Rail()
        usable = [(m.id, m.name) for m in MODELS if assess(m, machine)[0]]
        self.home, self.models_page, self.voices_page = HomePage(usable), ModelsPage(machine), VoicesPage()
        self.compose = Compose(machine)
        self.player = ResultPlayer()
        self.progress = QProgressBar(minimum=0, maximum=0, textVisible=False, visible=False)
        self.status = label(name="status", wrap=True)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self.rail)
        # o formulário rola; o andamento e o resultado ficam sempre à vista no rodapé
        self.create_page = QWidget()
        create = QVBoxLayout(self.create_page)
        create.setContentsMargins(0, 0, 0, 0)
        create.setSpacing(0)
        area, form = page()
        form.addWidget(label("Criar", "title"))
        form.addWidget(self.compose, 1)
        create.addWidget(area, 1)
        footer = QVBoxLayout()
        footer.setContentsMargins(28, 0, 28, 18)
        for widget in (self.progress, self.status, self.player):
            footer.addWidget(widget)
        create.addLayout(footer)
        self.pages = QStackedWidget()
        for widget in (self.home, self.create_page, self.voices_page, self.models_page):
            self.pages.addWidget(widget)
        main = QVBoxLayout()
        main.addWidget(self.pages)
        main.setContentsMargins(0, 0, 0, 0)
        layout.addLayout(main, 1)

        # atalhos para as partes que o estado da janela liga e desliga
        panel = self.compose.sample_panel
        self.model, self.text, self.language = self.compose.model, self.compose.text, self.compose.language
        self.generate_button, self.choose_button = self.compose.generate_button, self.compose.choose_button
        self.mic_button = self._record_button(
            "mic", "Microfone", "Grave sua voz", recorders["mic"], "minha-amostra.wav",
            "Gravando o microfone… fale por uns 10 segundos e clique em Parar.")
        self.system_button = self._record_button(
            "system", "Som do computador", "O que estiver tocando", recorders["system"], "som-do-computador.wav",
            "Capturando o som do computador… dê play no áudio, espere uns 10 segundos e clique em Parar.")
        self.compose.sources.addWidget(self.mic_button, 1)
        self.compose.sources.addWidget(self.system_button, 1)

        self.player.said.connect(self._say)
        self.generate_button.clicked.connect(lambda: self.generate())
        self.choose_button.clicked.connect(lambda: self.choose())
        self.compose.change_button.clicked.connect(lambda: panel.setVisible(True))
        self.rail.chosen.connect(self.go)
        self.rail.theme_clicked.connect(self.toggle_theme)
        self.home.start.connect(self.start_from)
        self.home.edit.connect(self.edit)
        self.home.listen.connect(self.listen)
        self.home.regenerate.connect(self.regenerate)
        self.home.remove.connect(self.delete_speech)
        self.home.use_voice.connect(self.use_voice)
        self.voices_page.use.connect(self.use_voice)
        self.voices_page.edit.connect(self.edit_voice)
        self.voices_page.remove.connect(self.delete_voice)
        self.compose.save_voice_button.clicked.connect(lambda: self.ask_and_save_voice())
        self.models_page.use.connect(self.use_model)
        self.model.currentIndexChanged.connect(lambda _: self.models_page.mark(self.model.currentData()))
        self.models_page.mark(self.model.currentData())
        self.compose.change_button.setVisible(False)
        self.compose.save_voice_button.setVisible(False)
        self.go("home")

    def go(self, name: str):
        if name == "home":
            self.home.show_recent(recent(self.output_dir))
            self.home.show_voices(self.store.all())
        if name == "voices":
            self.voices_page.show_voices(self.store.all())
        pages = {"home": self.home, "create": self.create_page, "voices": self.voices_page, "models": self.models_page}
        self.pages.setCurrentWidget(pages[name])
        self.rail.select(name)

    def start_from(self, source: str):
        self.go("create")
        if self.busy or self.recording:
            return
        self.new_voice()
        {"file": self.choose_button, "mic": self.mic_button, "system": self.system_button}[source].click()

    def _occupied(self) -> bool:
        if self.busy or self.recording:
            self._say("Espere terminar o que está em andamento.", error=True)
            self.go("create")
        return bool(self.busy or self.recording)

    def edit(self, speech):
        """Volta para a tela Criar com o texto, a voz, o idioma e o modelo daquele áudio."""
        if self._occupied():
            return
        self.go("create")
        self.text.setPlainText(speech.text)
        self.language.setCurrentIndex(self.language.findData(speech.language))
        index = self.model.findText(speech.model)
        if index >= 0:
            self.model.setCurrentIndex(index)
        if speech.sample:
            self.set_sample(str(speech.sample))
            self.compose.sample_label.setText("Mesma amostra deste áudio")
        else:
            self.new_voice()
            self._say("Este áudio é antigo e não guardou a amostra. Escolha a voz de novo.", error=True)
        self.result = str(speech.path)
        self.player.show_result(self.result)
        self.player.stop()

    def listen(self, speech):
        if not self.busy and not self.recording:
            self.result = str(speech.path)
            self.player.show_result(self.result)

    def regenerate(self, speech, model_id: str):
        if self._occupied() or not speech.sample:
            return
        self.edit(speech)
        self.model.setCurrentIndex(self.model.findData(model_id))
        self.generate()

    def confirm(self, question: str) -> bool:
        answer = QMessageBox.question(self, "Excluir", question)
        return answer == QMessageBox.StandardButton.Yes

    def delete_speech(self, speech):
        if self.busy or not self.confirm("Excluir este áudio? Não dá para desfazer."):
            return
        self.player.forget(str(speech.path))
        delete(speech, self.output_dir)
        self.go("home")

    def use_voice(self, voice):
        if self._occupied():
            return
        self.go("create")
        self.set_sample(str(voice.sample))
        self._show_voice(voice)

    def _show_voice(self, voice):
        self.voice = voice
        clear(self.compose.avatar_slot)
        if voice:
            self.compose.avatar_slot.addWidget(avatar(voice.name, voice.photo))
            self.compose.sample_label.setText("Voz salva")
        self.compose.voice_title.setText(voice.name if voice else "Voz")
        self.compose.save_voice_button.setVisible(bool(self.sample) and not voice)

    def save_voice(self, name: str, photo: str | None = None):
        try:
            voice = self.store.save(name, self.sample, photo)
        except (ValueError, OSError) as error:
            self._say(str(error).capitalize(), error=True)
            return
        self.sample = str(voice.sample)
        self._show_voice(voice)
        self._say(f"Voz {voice.name} salva.")

    def ask_and_save_voice(self):
        answer = ask_voice(self)
        if answer:
            self.save_voice(*answer)

    def edit_voice(self, voice):
        answer = ask_voice(self, voice.name)
        if answer:
            name, photo = answer
            changed = self.store.save(name, voice.sample, photo, voice.id)
            if self.voice and self.voice.id == voice.id:
                self._show_voice(changed)
            self.go("voices")

    def delete_voice(self, voice):
        if self.busy or not self.confirm(f"Excluir a voz {voice.name} e a amostra dela? Os áudios já gerados continuam."):
            return
        self.store.delete(voice.id)
        if self.voice and self.voice.id == voice.id:
            self.new_voice()
        self.go("voices")

    def use_model(self, model_id: str):
        if not self.busy:
            self.model.setCurrentIndex(self.model.findData(model_id))
            self.go("create")

    def toggle_theme(self):
        settings = QSettings("voice-cloning", "app")
        name = "light" if settings.value("theme", "dark") == "dark" else "dark"
        settings.setValue("theme", name)
        apply_theme(QApplication.instance(), name)

    def _record_button(self, icon_name, text, hint, recorder, filename, instruction):
        widget = ActionCard(icon_name, text, hint)
        widget.clicked.connect(lambda: self.toggle_recording(widget, text, recorder, filename, instruction))
        return widget

    def _say(self, message: str, error: bool = False):
        self.status.setText(message)
        self.status.setProperty("error", error)
        self.status.style().polish(self.status)

    def new_voice(self):
        self.sample = None
        self.compose.sample_label.setText("Nenhuma amostra ainda")
        self.compose.sample_panel.setVisible(True)
        self.compose.change_button.setVisible(False)
        self._show_voice(None)
        self._say("")

    def set_sample(self, path: str):
        self.sample = path
        self.compose.sample_label.setText(f"Amostra: {Path(path).name}")
        self.compose.sample_panel.setVisible(False)
        self.compose.change_button.setVisible(True)
        self._show_voice(None)

    def choose(self):
        path, _ = QFileDialog.getOpenFileName(self, "Amostra da voz", "", "Áudio (*.wav *.mp3 *.flac)")
        if path:
            self.set_sample(path)

    def toggle_recording(self, widget, text, recorder, filename, instruction):
        try:
            if not self.recording:
                self.player.stop()  # senão a captura pegaria a fala anterior
                recorder.start()
                self.recording = widget
                widget.setText("Parar")
                self._say(instruction)
            else:
                self.recording = None
                widget.setText(text)
                self.set_sample(str(recorder.stop(self.output_dir / filename)))
                self._say("")
        except ValueError as error:
            message = str(error)
            self._say(message[0].upper() + message[1:], error=True)
        self._refresh()

    def generate(self):
        text = self.text.toPlainText()
        if len(text) > MAX_CHARS:
            self._say(f"O texto passou de {MAX_CHARS} caracteres.", error=True)
            return
        sample, language, model_id = self.sample, self.language.currentData(), self.model.currentData()
        if not model_id:
            self._say(NO_MODEL, error=True)
            return
        self._busy(True)
        self._say("Gerando… na primeira vez de cada modelo há download de alguns GB, que demora.")
        model_name = self.model.currentText()

        def job():
            path = speak(lambda: self.get_engine(model_id), sample, language, text, self.output_dir)
            remember(path, text, model_name, language, keep_sample(sample, self.output_dir))
            return path

        self.worker = Job(job)
        self.worker.done.connect(self.on_done)
        self.worker.failed.connect(self.on_failed)
        self.worker.start()

    def on_done(self, path: str):
        self.result = path
        self._busy(False)
        self._say("Pronto.")
        self.player.show_result(path)

    def on_failed(self, message: str):
        self._busy(False)
        self._say(message, error=True)

    def _busy(self, busy: bool):
        self.busy = busy
        self.progress.setVisible(busy)
        self._refresh()

    def _refresh(self):
        idle = not self.busy and not self.recording
        for widget in (self.model, self.choose_button, self.generate_button, self.compose.change_button,
                       self.compose.save_voice_button):
            widget.setEnabled(idle)
        for widget in (self.mic_button, self.system_button):
            widget.setEnabled(idle or widget is self.recording)
        self.player.set_available(idle)

    def showEvent(self, event):
        super().showEvent(event)
        self.setFocus()  # sem isso o primeiro botão da barra abre com o contorno de foco

    def closeEvent(self, event):
        if self.worker:
            self.worker.wait()  # fechar no meio da geração derrubaria o programa
        super().closeEvent(event)


def main() -> None:
    app = QApplication(sys.argv)
    apply_brand(app)
    app.setStyle("Fusion")  # mesma base nos três sistemas
    apply_theme(app, QSettings("voice-cloning", "app").value("theme", "dark"))
    window = Window()
    window.resize(1180, 760)
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
