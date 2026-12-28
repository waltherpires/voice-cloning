"""Regras do app, sem interface: validar o pedido, gerar a fala e gravar o arquivo."""
import atexit
from datetime import datetime
from pathlib import Path

import soundfile

from .engine import Engine, check_request
from .hardware import detect
from .models import MODELS, Model, forced_device
from .paths import data_dir
from .worker import WorkerEngine, command_for

_current: tuple[str, WorkerEngine] | None = None


def load_engine(model_id: str) -> Engine:
    """Um modelo por vez: trocar encerra o anterior para liberar a memória."""
    global _current
    if _current and _current[0] == model_id:
        return _current[1]
    close_engine()
    _current = (model_id, create_engine(next(m for m in MODELS if m.id == model_id)))
    return _current[1]


def create_engine(model: Model) -> WorkerEngine:
    log = data_dir() / "logs" / f"{model.id}.log"
    return WorkerEngine(command_for(model.script), log, forced_device(model, detect()))


@atexit.register
def close_engine() -> None:
    global _current
    if _current:
        _current[1].close()
    _current = None


def speak(get_engine, sample: str | None, language: str, text: str, output_dir: Path) -> str:
    """Valida o pedido, gera a fala e devolve o caminho do wav."""
    if not sample:
        raise ValueError("escolha ou grave uma amostra da voz")
    check_request(text, language, Path(sample))
    try:
        soundfile.info(sample)
    except soundfile.LibsndfileError:
        raise ValueError("não consegui ler o áudio; use wav, mp3 ou flac") from None
    audio, sample_rate = get_engine().synthesize(text, language, Path(sample))
    output_dir.mkdir(parents=True, exist_ok=True)
    out = output_dir / f"fala-{datetime.now():%Y%m%d-%H%M%S-%f}.wav"
    soundfile.write(out, audio, sample_rate)
    return str(out)
