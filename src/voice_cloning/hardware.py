"""O que esta máquina tem: sistema, memória e GPU. Sem depender do PyTorch."""
import platform
import subprocess
from dataclasses import dataclass

import psutil


@dataclass(frozen=True)
class Machine:
    ram_gb: float
    accelerator: str | None = None  # "cuda", "mps" ou None
    vram_gb: float = 0
    gpu: str = ""

    def describe(self) -> str:
        memory = f"{self.ram_gb:.0f} GB de RAM"
        if self.accelerator == "cuda":
            return f"{self.gpu} ({self.vram_gb:.0f} GB de vídeo), {memory}"
        if self.accelerator == "mps":
            return f"Apple Silicon, {memory} compartilhada com a GPU"
        return f"sem GPU compatível, {memory}"


def parse_nvidia(output: str) -> tuple[str, float] | None:
    """Saída do nvidia-smi ("nome, MiB" por placa); devolve a de mais memória."""
    cards = []
    for line in output.splitlines():
        name, _, mib = line.rpartition(",")
        if name and mib.strip().isdigit():
            cards.append((name.strip(), int(mib) / 1024))
    return max(cards, key=lambda card: card[1], default=None)


def detect() -> Machine:
    ram = psutil.virtual_memory().total / 2**30
    if platform.system() == "Darwin":
        if platform.machine() == "arm64":
            return Machine(ram, "mps", ram, "Apple Silicon")
        return Machine(ram)
    try:
        output = subprocess.run(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader,nounits"],
                                capture_output=True, text=True, timeout=15, check=True,
                                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout
    except (OSError, subprocess.SubprocessError):
        return Machine(ram)
    card = parse_nvidia(output)
    return Machine(ram, "cuda", card[1], card[0]) if card else Machine(ram)
