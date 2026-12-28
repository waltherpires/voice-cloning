"""Converte a fala gerada para o formato escolhido, com o ffmpeg que vem junto na instalação."""
import subprocess
import tempfile
from pathlib import Path

import imageio_ffmpeg

# extensão -> (nome na tela, opções do ffmpeg)
FORMATS = {
    "wav": ("WAV", ["-c:a", "pcm_s16le"]),
    "mp3": ("MP3", ["-c:a", "libmp3lame", "-q:a", "2"]),
    "m4a": ("M4A (AAC)", ["-c:a", "aac", "-b:a", "160k"]),
    "flac": ("FLAC", ["-c:a", "flac"]),
    "ogg": ("OGG Vorbis", ["-c:a", "libvorbis", "-q:a", "5"]),
    "opus": ("Opus", ["-c:a", "libopus", "-b:a", "96k"]),
}


def ffmpeg() -> str:
    return imageio_ffmpeg.get_ffmpeg_exe()


def convert(source: Path, destination: Path) -> Path:
    """O formato vem da extensão do destino. Se falhar, o que já existia lá fica como estava."""
    destination = Path(destination)
    extension = destination.suffix.lower().lstrip(".")
    if extension not in FORMATS:
        raise ValueError(f"formato '{extension}' não suportado")
    try:
        with tempfile.TemporaryDirectory(dir=destination.parent) as folder:
            partial = Path(folder) / destination.name
            subprocess.run(
                [ffmpeg(), "-hide_banner", "-loglevel", "error", "-nostdin", "-i", str(source),
                 *FORMATS[extension][1], str(partial)],
                check=True, capture_output=True, timeout=300,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))  # sem janela preta no Windows
            partial.replace(destination)
    except (OSError, RuntimeError, subprocess.SubprocessError) as error:
        detail = getattr(error, "stderr", b"") or str(error).encode()
        lines = detail.decode(errors="replace").strip().splitlines()
        raise ValueError(f"não consegui converter o áudio: {lines[-1][:200] if lines else error}") from None
    return destination
