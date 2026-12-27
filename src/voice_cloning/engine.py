"""Contrato comum dos motores de voz. O resto do app só conhece isto."""
from pathlib import Path
from typing import Protocol

import numpy as np

LANGUAGES = ("pt", "en")


class Engine(Protocol):
    def synthesize(self, text: str, language: str, reference: Path) -> tuple[np.ndarray, int]:
        """Devolve o áudio mono e a taxa de amostragem."""


def check_request(text: str, language: str, reference: Path) -> None:
    if language not in LANGUAGES:
        raise ValueError(f"idioma '{language}' não suportado; use {' ou '.join(LANGUAGES)}")
    if not text.strip():
        raise ValueError("o texto está vazio")
    if not Path(reference).is_file():
        raise ValueError(f"amostra de voz não encontrada: {reference}")
