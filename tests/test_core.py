import numpy as np
import pytest
import soundfile

from voice_cloning.core import speak
from voice_cloning.motores._serve import pick_device


class FakeEngine:
    def synthesize(self, text, language, reference):
        return np.zeros(2400, dtype=np.float32), 24000


@pytest.fixture
def reference(tmp_path):
    path = tmp_path / "voz.wav"
    soundfile.write(path, np.zeros(16000), 16000)
    return path


def test_writes_the_generated_audio(tmp_path, reference):
    out = speak(FakeEngine, str(reference), "pt", "Olá", tmp_path / "saidas")
    assert soundfile.info(out).samplerate == 24000


@pytest.mark.parametrize("sample, text, message", [
    (None, "Olá", "amostra"),
    ("reference", "  ", "texto"),
])
def test_explains_what_is_missing(tmp_path, reference, sample, text, message):
    with pytest.raises(ValueError, match=message):
        speak(FakeEngine, sample and str(reference), "pt", text, tmp_path)


def test_explains_unreadable_audio(tmp_path):
    bad = tmp_path / "audio.m4a"
    bad.write_bytes(b"isto nao e audio")
    with pytest.raises(ValueError, match="wav, mp3 ou flac"):
        speak(FakeEngine, str(bad), "pt", "Olá", tmp_path)


@pytest.mark.parametrize("cuda, mps, expected", [
    (True, False, "cuda"),
    (False, True, "mps"),
    (False, False, "cpu"),
])
def test_picks_the_best_device(cuda, mps, expected):
    assert pick_device(cuda, mps) == expected
