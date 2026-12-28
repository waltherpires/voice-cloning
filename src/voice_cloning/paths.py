"""Onde o app guarda vozes, áudios e logs. O instalador pode trocar pela variável de ambiente."""
import os
from pathlib import Path


def data_dir() -> Path:
    return Path(os.environ.get("VOICE_CLONING_DIR") or Path.home() / "voice-cloning")
