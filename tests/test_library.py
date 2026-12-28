import numpy as np
import pytest
import soundfile

from voice_cloning.history import delete, keep_sample, recent, remember
from voice_cloning.voices import VoiceStore


def wav(path, value=0.1):
    soundfile.write(path, np.full(800, value), 8000)
    return path


def test_a_saved_voice_survives_the_original_file(tmp_path):
    original = wav(tmp_path / "gravacao.wav")
    voice = VoiceStore(tmp_path / "dados").save("  Maria ", original)
    original.unlink()
    again = VoiceStore(tmp_path / "dados").all()
    assert [(v.id, v.name) for v in again] == [(voice.id, "Maria")]
    assert again[0].sample.is_file() and again[0].photo is None


def test_renaming_keeps_the_same_voice_and_adds_a_photo(tmp_path):
    store = VoiceStore(tmp_path)
    voice = store.save("Maria", wav(tmp_path / "a.wav"))
    photo = tmp_path / "rosto.png"
    photo.write_bytes(b"png")
    changed = store.save("Maria Clara", voice.sample, photo, voice.id)
    assert [v.name for v in store.all()] == ["Maria Clara"]
    assert changed.photo.read_bytes() == b"png" and changed.sample.is_file()


@pytest.mark.parametrize("name, sample, message", [("  ", "a.wav", "nome"), ("Ana", "nada.wav", "amostra")])
def test_refuses_an_incomplete_voice(tmp_path, name, sample, message):
    wav(tmp_path / "a.wav")
    with pytest.raises(ValueError, match=message):
        VoiceStore(tmp_path).save(name, tmp_path / sample)


def test_deleting_a_voice_removes_its_recording(tmp_path):
    store = VoiceStore(tmp_path)
    voice = store.save("Maria", wav(tmp_path / "a.wav"))
    store.delete(voice.id)
    assert store.all() == [] and not voice.sample.exists()


def test_each_audio_keeps_its_own_copy_of_the_sample(tmp_path):
    shared = wav(tmp_path / "minha-amostra.wav", 0.1)
    first = keep_sample(shared, tmp_path)
    wav(shared, 0.5)  # a próxima gravação sobrescreve o mesmo arquivo
    second = keep_sample(shared, tmp_path)
    assert first != second and first.is_file() and second.is_file()


def test_deleting_an_audio_removes_only_what_nobody_else_uses(tmp_path):
    sample = keep_sample(wav(tmp_path / "a.wav"), tmp_path)
    for name in ("fala-1", "fala-2"):
        remember(wav(tmp_path / f"{name}.wav"), "Olá", "Chatterbox", "pt", sample)
    newest, oldest = recent(tmp_path)
    delete(newest, tmp_path)
    assert not newest.path.exists() and sample.is_file()
    delete(oldest, tmp_path)
    assert recent(tmp_path) == [] and not sample.exists()
