"""Lado do app: conversa com o processo do modelo escolhido."""
import json
import os
import shutil
import signal
import subprocess
import tempfile
from pathlib import Path

import soundfile

MOTORES = Path(__file__).parent / "motores"


class WorkerEngine:
    def __init__(self, command: list[str], log: Path, device: str | None = None):
        self.command, self.log, self.peak_gb = command, log, 0.0
        self.env = {"PYTHONUTF8": "1"}
        if device == "cpu":
            self.env |= {"VC_DEVICE": "cpu", "CUDA_VISIBLE_DEVICES": ""}
        self._process = None
        self._killed = False

    def synthesize(self, text: str, language: str, reference: Path):
        if self._process is None or self._process.poll() is not None:
            self.log.parent.mkdir(parents=True, exist_ok=True)
            with open(self.log, "w", encoding="utf-8") as log:
                self._process = subprocess.Popen(
                    self.command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=log,
                    text=True, encoding="utf-8", env={**os.environ, **self.env},
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                    start_new_session=True)  # grupo próprio, para o kill alcançar o que o uv abrir
        if self._killed:  # o cancelamento chegou antes de o processo existir
            self.kill()
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / "fala.wav"
            request = {"text": text, "language": language, "reference": str(Path(reference).resolve()),
                       "output": str(output)}
            try:
                self._process.stdin.write(json.dumps(request) + "\n")
                self._process.stdin.flush()
                line = self._process.stdout.readline()
            except OSError:
                line = ""
            if not line:
                self.close()
                raise RuntimeError(f"o modelo parou antes de responder; detalhes em {self.log}")
            reply = json.loads(line)
            if "error" in reply:
                raise RuntimeError(f"{reply['error'][:300]} (detalhes em {self.log})")
            self.peak_gb = reply.get("peak_gb", 0.0)
            return soundfile.read(output, dtype="float32")

    def close(self) -> None:
        """Encerra o processo e libera a memória de vídeo."""
        process, self._process = self._process, None
        if process is None:
            return
        try:
            process.stdin.close()  # o motor sai do laço sozinho
            process.wait(timeout=15)
        except (OSError, subprocess.TimeoutExpired):
            kill_tree(process)

    def kill(self) -> None:
        """Para na hora, inclusive no meio de um download. Pode vir de outra linha; o motor não volta a ser usado."""
        self._killed = True
        process = self._process
        if process is not None:
            kill_tree(process)


def kill_tree(process: subprocess.Popen) -> None:
    """O `uv run` é só o pai: quem baixa e gera é o filho dele."""
    if process.poll() is not None:
        return
    if os.name == "posix":
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    else:
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(process.pid)], capture_output=True,
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))


def command_for(script: str) -> list[str]:
    uv = os.environ.get("UV") or shutil.which("uv")
    if not uv:
        raise RuntimeError("não encontrei o uv, que instala e roda os modelos")
    return [uv, "run", "--quiet", "--script", str(MOTORES / script)]
