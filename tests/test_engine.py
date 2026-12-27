import pytest

from voice_cloning.engine import check_request


@pytest.fixture
def reference(tmp_path):
    path = tmp_path / "voz.wav"
    path.write_bytes(b"x")
    return path


def test_accepts_portuguese_and_english(reference):
    check_request("Olá", "pt", reference)
    check_request("Hello", "en", reference)


@pytest.mark.parametrize("text, language, message", [
    ("Hola", "es", "idioma"),
    ("   ", "pt", "texto"),
])
def test_rejects_bad_input(reference, text, language, message):
    with pytest.raises(ValueError, match=message):
        check_request(text, language, reference)


def test_rejects_missing_reference(tmp_path):
    with pytest.raises(ValueError, match="amostra"):
        check_request("Olá", "pt", tmp_path / "nada.wav")
