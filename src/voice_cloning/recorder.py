"""Gravação da amostra: microfone (Qt) ou o som que o computador está tocando."""
import sys
import threading
from pathlib import Path

import numpy as np
import soundfile
from PySide6.QtMultimedia import QAudioFormat, QAudioSource, QMediaDevices

# formato -> (tipo numpy, zero, escala para -1..1)
FORMATS = {
    QAudioFormat.SampleFormat.UInt8: (np.uint8, 128, 128),
    QAudioFormat.SampleFormat.Int16: (np.int16, 0, 2**15),
    QAudioFormat.SampleFormat.Int32: (np.int32, 0, 2**31),
    QAudioFormat.SampleFormat.Float: (np.float32, 0, 1),
}


def to_mono(data: bytes, sample_format: QAudioFormat.SampleFormat, channels: int) -> np.ndarray:
    """Converte o que o microfone entrega em áudio mono entre -1 e 1."""
    dtype, zero, scale = FORMATS[sample_format]
    frame = np.dtype(dtype).itemsize * channels
    samples = np.frombuffer(data[: len(data) - len(data) % frame], dtype=dtype)
    return ((samples.astype(np.float32) - zero) / scale).reshape(-1, channels).mean(axis=1)


SYSTEM_RATE = 48000
MIN_SECONDS = 2


def save_sample(path: Path, mono: np.ndarray, rate: int, hint: str) -> Path:
    """Tira o silêncio das pontas (o modelo só ouve os primeiros segundos) e grava."""
    if not mono.size or np.abs(mono).max() < 0.005:
        raise ValueError(f"não captei som nenhum; {hint}")
    loud = np.flatnonzero(np.abs(mono) > np.abs(mono).max() * 0.01)  # 40 dB abaixo do pico
    trimmed = mono[loud[0]: loud[-1] + 1]
    if trimmed.size < MIN_SECONDS * rate:
        raise ValueError(f"a amostra ficou com menos de {MIN_SECONDS} segundos de som; grave de novo")
    path.parent.mkdir(parents=True, exist_ok=True)
    soundfile.write(path, trimmed, rate)
    return path


class MicRecorder:
    def __init__(self):
        self._source = None

    def start(self) -> None:
        device = QMediaDevices.defaultAudioInput()
        if device.isNull():
            raise ValueError("nenhum microfone encontrado")
        self._format = device.preferredFormat()
        self._source = QAudioSource(device, self._format)
        self._data = bytearray()
        stream = self._source.start()
        if stream is None:
            raise ValueError("não consegui abrir o microfone; confira a permissão do sistema")
        stream.readyRead.connect(lambda: self._data.extend(stream.readAll().data()))

    def stop(self, path: Path) -> Path:
        self._source.stop()
        self._source = None
        mono = to_mono(bytes(self._data), self._format.sampleFormat(), self._format.channelCount())
        return save_sample(path, mono, self._format.sampleRate(), "confira o microfone e a permissão do sistema")


class LoopbackRecorder:
    """Linux (monitor do PipeWire/PulseAudio) e Windows (loopback do WASAPI)."""

    def start(self) -> None:
        self._chunks, self._error = [], None
        self._running, ready = threading.Event(), threading.Event()
        self._running.set()
        self._thread = threading.Thread(target=self._capture, args=(ready,), daemon=True)
        self._thread.start()
        ready.wait(timeout=10)
        if self._error:
            raise ValueError(f"não consegui capturar o som do computador: {self._error}")

    def _capture(self, ready: threading.Event) -> None:
        try:
            if sys.platform == "win32":
                import ctypes
                ctypes.windll.ole32.CoInitializeEx(None, 0)  # cada linha precisa iniciar o COM
            import soundcard

            output = str(soundcard.default_speaker().id)
            device = next(d for d in soundcard.all_microphones(include_loopback=True)
                          if d.isloopback and str(d.id).startswith(output))
            with device.recorder(samplerate=SYSTEM_RATE) as stream:
                ready.set()
                while self._running.is_set():
                    self._chunks.append(stream.record(numframes=SYSTEM_RATE // 10))
        except StopIteration:
            self._error = "a saída de áudio padrão não permite captura"
        except Exception as error:
            self._error = str(error) or type(error).__name__
        finally:
            ready.set()

    def stop(self, path: Path) -> Path:
        self._running.clear()
        self._thread.join(timeout=5)
        if self._error:
            raise ValueError(f"não consegui capturar o som do computador: {self._error}")
        audio = np.concatenate(self._chunks) if self._chunks else np.zeros((0, 1))
        mono = audio.mean(axis=1).astype(np.float32)
        return save_sample(path, mono, SYSTEM_RATE, "dê play no áudio enquanto captura")


class MacTapRecorder:
    """macOS 14.2 ou mais novo: captura pelo Core Audio, sem driver virtual."""

    def start(self) -> None:
        import tempfile

        from catap import record_system_audio

        self._raw = Path(tempfile.mkdtemp()) / "sistema.wav"
        try:
            self._session = record_system_audio(self._raw, mono=True)
            self._session.start()
        except Exception as error:
            raise ValueError(f"não consegui capturar o som do computador: {error}") from None

    def stop(self, path: Path) -> Path:
        try:
            self._session.stop()
            audio, rate = soundfile.read(self._raw, dtype="float32", always_2d=True)
        except Exception as error:
            raise ValueError(f"a captura falhou: {error}") from None
        finally:
            self._raw.unlink(missing_ok=True)
        hint = "dê play no áudio e libere a gravação de áudio do sistema em Ajustes > Privacidade e Segurança"
        return save_sample(path, audio.mean(axis=1), rate, hint)


def system_recorder():
    return MacTapRecorder() if sys.platform == "darwin" else LoopbackRecorder()
