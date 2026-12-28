import os
import sys
import threading
import time

import numpy as np
import pytest

from voice_cloning.hardware import Machine
from voice_cloning.prepare import Preparation, kits, ready_models
from voice_cloning.worker import WorkerEngine


def ids(machine):
    return {name: [m.id for m in models] for name, models in kits(machine).items()}


def test_kits_with_a_gpu():
    assert ids(Machine(62, "cuda", 8)) == {"recomendado": ["chatterbox"], "leve": ["moss-nano"],
                                           "completo": ["chatterbox", "qwen", "moss-nano"]}


def test_without_a_gpu_the_recommended_kit_is_the_small_model():
    assert ids(Machine(16))["recomendado"] == ["moss-nano"]


def test_a_gpu_too_small_for_chatterbox_also_gets_the_small_model():
    assert ids(Machine(16, "cuda", 2))["recomendado"] == ["moss-nano"]


def test_kits_only_offer_what_the_machine_runs():
    assert ids(Machine(8)) == {"recomendado": ["moss-nano"], "leve": ["moss-nano"], "completo": ["moss-nano"]}
    assert ids(Machine(4)) == {"recomendado": [], "leve": [], "completo": []}


class FakeEngine:
    def __init__(self, calls, error=None):
        self.calls, self.error = calls, error

    def synthesize(self, text, language, reference):
        assert reference.is_file()
        if self.error:
            raise RuntimeError(self.error)
        self.calls.append(language)
        return np.zeros(10, dtype="float32"), 24000

    def close(self):
        self.calls.append("close")

    def kill(self):
        self.calls.append("kill")


def test_prepares_each_model_in_both_languages_and_remembers_it(tmp_path):
    calls, steps = [], []
    preparation = Preparation(tmp_path, engine_for=lambda model: FakeEngine(calls))
    errors = preparation.run(["moss-nano", "qwen"], lambda *step: steps.append(step))
    assert errors == {}
    assert calls == ["pt", "en", "close"] * 2
    assert steps == [(1, 2, "moss-nano"), (2, 2, "qwen")]
    assert ready_models(tmp_path) == {"moss-nano", "qwen"}


def test_one_failure_does_not_stop_the_others(tmp_path):
    preparation = Preparation(tmp_path, engine_for=lambda model: FakeEngine(
        [], "sem internet (detalhes em x.log)" if model.id == "qwen" else None))
    assert preparation.run(["qwen", "moss-nano"]) == {"qwen": "sem internet (detalhes em x.log)"}
    assert ready_models(tmp_path) == {"moss-nano"}


def test_cancel_stops_the_current_download_and_skips_the_rest(tmp_path):
    calls, built = [], []

    class Cancelled(FakeEngine):
        def synthesize(self, *request):
            preparation.cancel()
            raise RuntimeError("o modelo parou antes de responder")

    preparation = Preparation(tmp_path, engine_for=lambda m: built.append(m.id) or Cancelled(calls))
    assert preparation.run(["moss-nano", "qwen"]) == {}
    assert built == ["moss-nano"]
    assert "kill" in calls
    assert ready_models(tmp_path) == set()


def test_an_unreadable_record_means_nothing_is_ready(tmp_path):
    (tmp_path / "modelos-prontos.json").write_text("{quebrado")
    assert ready_models(tmp_path) == set()


@pytest.mark.skipif(os.name != "posix", reason="usa grupos de processos")
def test_kill_also_stops_the_grandchildren(tmp_path):
    """O `uv run` é o filho; quem baixa o modelo é o neto."""
    pid_file = tmp_path / "neto.pid"
    child = ("import subprocess, sys; p = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)']);"
             f"open({str(pid_file)!r}, 'w').write(str(p.pid)); p.wait()")
    engine = WorkerEngine([sys.executable, "-c", child], tmp_path / "x.log")
    reference = tmp_path / "voz.wav"
    reference.write_bytes(b"x")
    failures = []

    def run():
        try:
            engine.synthesize("Olá", "pt", reference)
        except RuntimeError as error:
            failures.append(error)

    thread = threading.Thread(target=run)
    thread.start()
    while not pid_file.exists() or not pid_file.read_text():
        time.sleep(0.05)
    engine.kill()
    thread.join(10)
    assert not thread.is_alive() and failures
