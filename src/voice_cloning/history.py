"""Áudios gerados (o que foi falado): o arquivo e, ao lado, um .json com o que foi pedido."""
import hashlib
import json
import shutil
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path


@dataclass(frozen=True)
class Speech:
    path: Path
    text: str
    model: str  # nome mostrado na tela
    when: datetime
    language: str = "pt"
    sample: Path | None = None  # None nos áudios antigos, que não guardavam a amostra


def keep_sample(source: Path, folder: Path) -> Path:
    """Copia a amostra usada, com nome pelo conteúdo: a próxima gravação não apaga a anterior."""
    data = Path(source).read_bytes()
    kept = Path(folder) / "amostras" / f"{hashlib.sha1(data).hexdigest()[:16]}{Path(source).suffix.lower()}"
    if not kept.exists():
        kept.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, kept)
    return kept


def remember(audio: Path, text: str, model: str, language: str = "pt", sample: Path | None = None) -> None:
    note = {"text": text, "model": model, "language": language, "sample": Path(sample).name if sample else None}
    Path(audio).with_suffix(".json").write_text(json.dumps(note, ensure_ascii=False), encoding="utf-8")


def recent(folder: Path, limit: int = 12) -> list[Speech]:
    """As mais novas primeiro. Áudio sem anotação ou anotação estragada ficam de fora."""
    found = []
    for note in sorted(Path(folder).glob("fala-*.json"), reverse=True):  # o nome começa pela data
        audio = note.with_suffix(".wav")
        try:
            data = json.loads(note.read_text(encoding="utf-8"))
            sample = Path(folder) / "amostras" / data["sample"] if data.get("sample") else None
            found.append(Speech(audio, data["text"], data["model"], datetime.fromtimestamp(audio.stat().st_mtime),
                                data.get("language", "pt"), sample if sample and sample.is_file() else None))
        except (OSError, ValueError, KeyError):
            continue
        if len(found) == limit:
            break
    return found


def delete(speech: Speech, folder: Path) -> None:
    speech.path.unlink(missing_ok=True)
    speech.path.with_suffix(".json").unlink(missing_ok=True)
    if speech.sample and all(other.sample != speech.sample for other in recent(folder, limit=10**6)):
        speech.sample.unlink(missing_ok=True)
