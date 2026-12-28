import numpy as np
import pytest
import soundfile
from PySide6.QtMultimedia import QAudioFormat

from voice_cloning.recorder import save_sample, to_mono


def test_mixes_stereo_int16_to_mono_and_drops_a_partial_frame():
    data = np.array([16384, 0, -32768, -32768], dtype=np.int16).tobytes() + b"\x01"
    mono = to_mono(data, QAudioFormat.SampleFormat.Int16, 2)
    np.testing.assert_allclose(mono, [0.25, -1.0])


def test_centers_unsigned_8_bit():
    mono = to_mono(bytes([128, 255, 0]), QAudioFormat.SampleFormat.UInt8, 1)
    np.testing.assert_allclose(mono, [0.0, 127 / 128, -1.0])


def test_trims_the_silence_before_and_after_the_voice(tmp_path):
    rate = 16000
    tone = 0.5 * np.sin(2 * np.pi * 220 * np.arange(3 * rate) / rate)
    audio = np.concatenate([np.zeros(5 * rate), tone, np.zeros(2 * rate)]).astype(np.float32)
    out = save_sample(tmp_path / "a.wav", audio, rate, "dica")
    assert abs(soundfile.info(out).duration - 3) < 0.2


@pytest.mark.parametrize("audio, message", [
    (np.zeros(48000, dtype=np.float32), "não captei som"),
    (np.full(1600, 0.5, dtype=np.float32), "menos de 2 segundos"),
])
def test_rejects_useless_captures(tmp_path, audio, message):
    with pytest.raises(ValueError, match=message):
        save_sample(tmp_path / "a.wav", audio, 16000, "dica")
