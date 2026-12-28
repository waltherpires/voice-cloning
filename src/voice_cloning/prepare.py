"""Baixa pacotes e pesos antes do primeiro uso, e sugere kits de modelos para esta máquina."""
import json
import os
import shutil
import tempfile
import threading
from pathlib import Path

import numpy as np
import soundfile

from .core import close_engine, create_engine
from .hardware import Machine
from .models import MODELS, Model, assess

# gerar uma frase em cada idioma baixa também o que só é buscado na hora de falar
SENTENCES = (("pt", "Este é um teste."), ("en", "This is a test."))


def kits(machine: Machine) -> dict[str, list[Model]]:
    """Cada kit só traz o que a máquina roda; nenhum inclui modelo não comercial ou não testado."""
    usable = {m.id: m for m in MODELS if m.tested and m.commercial and assess(m, machine)[0]}
    on_gpu = "chatterbox" in usable and assess(usable["chatterbox"], machine)[1].startswith("na GPU")

    def pick(*model_ids):
        return [usable[i] for i in model_ids if i in usable]

    return {"recomendado": pick("chatterbox" if on_gpu else "moss-nano"),
            "leve": pick("moss-nano"),
            "completo": list(usable.values())}


def download_gb(model_ids: list[str]) -> float:
    """Teto: modelos com as mesmas bibliotecas dividem parte delas."""
    return sum(m.download_gb for m in MODELS if m.id in model_ids)


def free_gb() -> float:
    """Espaço livre no disco onde os modelos são guardados."""
    folder = Path(os.environ.get("HF_HOME") or Path.home())
    while not folder.exists() and folder != folder.parent:
        folder = folder.parent
    return shutil.disk_usage(folder).free / 1e9


def ready_models(data: Path) -> set[str]:
    try:
        return set(json.loads((data / "modelos-prontos.json").read_text(encoding="utf-8")))
    except (OSError, ValueError, TypeError):
        return set()


def mark_ready(data: Path, model_id: str) -> None:
    data.mkdir(parents=True, exist_ok=True)
    ready = sorted(ready_models(data) | {model_id})
    (data / "modelos-prontos.json").write_text(json.dumps(ready), encoding="utf-8")


def write_reference(path: Path) -> None:
    """Uma "voz" sintética de 6 s, só para o teste: ninguém ouve o resultado."""
    rate = 24000
    time = np.arange(6 * rate) / rate
    tone = sum(np.sin(2 * np.pi * 140 * n * time) / n for n in range(1, 12))
    syllables = 0.5 + 0.5 * np.sin(2 * np.pi * 4 * time)
    soundfile.write(path, (0.15 * tone * syllables).astype("float32"), rate)


class Preparation:
    """Um modelo por vez. `cancel` pode ser chamado de outra linha enquanto `run` trabalha."""

    def __init__(self, data: Path, engine_for=None):
        self.data, self.engine_for = data, engine_for or create_engine
        self._cancelled = threading.Event()
        self._engine = None

    def run(self, model_ids: list[str], progress=lambda number, total, model_id: None) -> dict[str, str]:
        """Devolve {modelo: erro} dos que falharam; os que deram certo ficam anotados como prontos."""
        close_engine()  # o modelo em uso libera a memória antes
        errors = {}
        with tempfile.TemporaryDirectory() as folder:
            reference = Path(folder) / "teste.wav"
            write_reference(reference)
            for number, model_id in enumerate(model_ids, 1):
                if self._cancelled.is_set():
                    break
                progress(number, len(model_ids), model_id)
                try:
                    self._prepare(model_id, reference)
                except Exception as error:  # rede, disco cheio, falta de memória: os outros continuam
                    if not self._cancelled.is_set():
                        errors[model_id] = str(error) or type(error).__name__
        return errors

    def _prepare(self, model_id: str, reference: Path) -> None:
        self._engine = engine = self.engine_for(next(m for m in MODELS if m.id == model_id))
        try:
            for language, sentence in SENTENCES:
                if self._cancelled.is_set():
                    return
                engine.synthesize(sentence, language, reference)
            mark_ready(self.data, model_id)
        finally:
            self._engine = None
            engine.close()

    @property
    def cancelled(self) -> bool:
        return self._cancelled.is_set()

    def cancel(self) -> None:
        self._cancelled.set()
        engine = self._engine
        if engine:
            engine.kill()
