import subprocess

import numpy as np
import pytest
import soundfile

from voice_cloning.export import FORMATS, convert, ffmpeg


@pytest.fixture
def speech(tmp_path):
    path = tmp_path / "fala.wav"
    soundfile.write(path, 0.3 * np.sin(np.linspace(0, 2000, 24000)), 24000)
    return path


@pytest.mark.parametrize("extension, codec", [
    ("wav", "pcm_s16le"), ("mp3", "mp3"), ("m4a", "aac"), ("flac", "flac"), ("ogg", "vorbis"), ("opus", "opus"),
])
def test_converts_to_each_format(tmp_path, speech, extension, codec):
    out = convert(speech, tmp_path / f"saida.{extension}")
    info = subprocess.run([ffmpeg(), "-hide_banner", "-i", str(out)], capture_output=True, text=True).stderr
    assert f"Audio: {codec}" in info
    assert set(FORMATS) == {"wav", "mp3", "m4a", "flac", "ogg", "opus"}


def test_refuses_an_unknown_format(tmp_path, speech):
    with pytest.raises(ValueError, match="formato"):
        convert(speech, tmp_path / "saida.xyz")


def test_a_failed_conversion_keeps_the_file_that_was_there(tmp_path):
    bad, existing = tmp_path / "ruim.wav", tmp_path / "saida.mp3"
    bad.write_bytes(b"nao e audio")
    existing.write_bytes(b"antigo")
    with pytest.raises(ValueError, match="não consegui converter"):
        convert(bad, existing)
    assert existing.read_bytes() == b"antigo"
    assert list(tmp_path.glob("*.mp3")) == [existing]
