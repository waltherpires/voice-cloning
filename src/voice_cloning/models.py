"""Catálogo dos modelos e a regra de quais a máquina consegue rodar."""
from dataclasses import dataclass

from .hardware import Machine

# de onde vem a semelhança de voz em português usada para ordenar por qualidade (lida em 27/12/2026)
QUALITY_SOURCE = "https://terryl.in/pt/blog/open-source-tts-voice-cloning"
# memória que o sistema e os outros programas usam num Mac, onde a GPU divide a RAM
MAC_RESERVED_GB = 8


@dataclass(frozen=True)
class Model:
    id: str
    name: str
    script: str | None  # arquivo em motores/; None = ainda não integrado
    license: str
    vram_gb: float  # mínimo estimado
    ram_gb: float  # mínimo para rodar no processador
    cpu_note: str = "no processador, lento"
    commercial: bool = True
    tested: bool = False  # já gerou fala de verdade neste projeto
    download_gb: float = 0  # pacotes e pesos, medidos no Linux
    similarity_pt: float | None = None  # 0 a 1, ver QUALITY_SOURCE; None = sem medição


MODELS = [
    Model("chatterbox", "Chatterbox V3", "motor_chatterbox.py", "MIT", 4, 12, tested=True, similarity_pt=0.730, download_gb=14),
    Model("qwen", "Qwen3-TTS 0.6B", "motor_qwen.py", "Apache-2.0", 4, 12, tested=True, similarity_pt=0.774, download_gb=9),
    Model("omnivoice", "OmniVoice", "motor_omnivoice.py", "CC-BY-NC", 5, 12, commercial=False, tested=True,
          similarity_pt=0.713, download_gb=11),
    Model("moss-nano", "MOSS-TTS-Nano", "motor_moss_nano.py", "Apache-2.0", 2, 6, cpu_note="no processador", tested=True, download_gb=6),
    Model("voxcpm2", "VoxCPM2", "motor_voxcpm.py", "Apache-2.0", 8, 24, similarity_pt=0.705, download_gb=14),
    Model("moss-v15", "MOSS-TTS v1.5", None, "Apache-2.0", 8, 32),
]


def assess(model: Model, machine: Machine) -> tuple[bool, str]:
    """(dá para usar?, explicação curta)."""
    if not model.script:
        return False, "ainda não integrado ao app"
    if machine.accelerator == "cuda" and machine.vram_gb >= model.vram_gb:
        return True, "na GPU"
    if machine.accelerator == "mps" and machine.ram_gb >= model.vram_gb + MAC_RESERVED_GB:
        return True, "na GPU da Apple"
    if machine.ram_gb >= model.ram_gb:
        return True, model.cpu_note
    return False, f"precisa de {model.vram_gb:g} GB de vídeo ou {model.ram_gb:g} GB de RAM"


def forced_device(model: Model, machine: Machine) -> str | None:
    """"cpu" quando há GPU mas o modelo não cabe nela; sem isso o motor tentaria usá-la."""
    _, where = assess(model, machine)
    return "cpu" if machine.accelerator and where == model.cpu_note else None
