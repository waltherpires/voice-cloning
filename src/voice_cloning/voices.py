"""Vozes salvas (quem fala): uma pasta por voz, com nome, amostra e foto opcional."""
import json
import shutil
import uuid
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Voice:
    id: str
    name: str
    sample: Path
    photo: Path | None = None


class VoiceStore:
    def __init__(self, folder: Path):
        self.folder = Path(folder) / "vozes"

    def all(self) -> list[Voice]:
        voices = [self._read(note.parent) for note in self.folder.glob("*/voz.json")]
        return sorted((v for v in voices if v), key=lambda v: v.name.lower())

    def _read(self, home: Path) -> Voice | None:
        try:
            data = json.loads((home / "voz.json").read_text(encoding="utf-8"))
            sample = home / data["sample"]
            photo = home / data["photo"] if data.get("photo") else None
            return Voice(home.name, data["name"], sample, photo) if sample.is_file() else None
        except (OSError, ValueError, KeyError):
            return None

    def save(self, name: str, sample: Path, photo: Path | None = None, voice_id: str | None = None) -> Voice:
        """Cria a voz, ou atualiza a de `voice_id`. Os arquivos são copiados para dentro dela."""
        name, sample = name.strip(), Path(sample)
        if not name:
            raise ValueError("dê um nome para a voz")
        if not sample.is_file():
            raise ValueError("a amostra da voz não foi encontrada")
        voice_id = voice_id or uuid.uuid4().hex[:12]
        home = self.folder / voice_id
        home.mkdir(parents=True, exist_ok=True)
        old = self._read(home) if (home / "voz.json").exists() else None
        sample = self._copy(sample, home / f"amostra{sample.suffix.lower()}")
        photo = self._copy(Path(photo), home / f"foto{Path(photo).suffix.lower()}") if photo else old and old.photo
        note = {"name": name, "sample": sample.name, "photo": photo.name if photo else None}
        (home / "voz.json").write_text(json.dumps(note, ensure_ascii=False), encoding="utf-8")
        return Voice(voice_id, name, sample, photo)

    @staticmethod
    def _copy(source: Path, target: Path) -> Path:
        if source.resolve() != target.resolve():
            shutil.copyfile(source, target)
        return target

    def delete(self, voice_id: str) -> None:
        """Apaga a voz e as cópias da amostra dela. Os áudios já gerados continuam."""
        home = self.folder / voice_id
        voice = self._read(home)
        if voice:
            from .history import keep_sample

            keep_sample(voice.sample, self.folder.parent).unlink(missing_ok=True)
        shutil.rmtree(home, ignore_errors=True)
