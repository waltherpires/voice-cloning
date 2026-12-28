import sys
from pathlib import Path

import numpy as np
import pytest

from voice_cloning.hardware import Machine, parse_nvidia
from voice_cloning.models import MODELS, assess, forced_device
from voice_cloning.worker import MOTORES, WorkerEngine

BY_ID = {m.id: m for m in MODELS}


def test_reads_the_biggest_nvidia_card():
    output = "NVIDIA GeForce GTX 1050, 2048\nNVIDIA GeForce RTX 2060, 6144\n"
    assert parse_nvidia(output) == ("NVIDIA GeForce RTX 2060", 6.0)
    assert parse_nvidia("No devices were found\n") is None


@pytest.mark.parametrize("machine, model, expected", [
    (Machine(62, "cuda", 6), "chatterbox", (True, "na GPU")),
    (Machine(62, "cuda", 6), "voxcpm2", (True, "no processador, lento")),
    (Machine(16, "cuda", 6), "voxcpm2", (False, "precisa de 8 GB de vídeo ou 24 GB de RAM")),
    (Machine(16, "mps", 16), "chatterbox", (True, "na GPU da Apple")),
    (Machine(8), "moss-nano", (True, "no processador")),
    (Machine(62, "cuda", 24), "moss-v15", (False, "ainda não integrado ao app")),
])
def test_says_what_the_machine_can_run(machine, model, expected):
    assert assess(BY_ID[model], machine) == expected


def test_every_integrated_model_has_its_script():
    for model in MODELS:
        assert model.script is None or (MOTORES / model.script).is_file()


FAKE = '''
import json, sys, numpy, soundfile
for line in sys.stdin:
    request = json.loads(line)
    if request["text"] == "quebra":
        print(json.dumps({"error": "sem memória"}), flush=True)
    elif request["text"] == "morre":
        sys.exit(1)
    else:
        soundfile.write(request["output"], numpy.zeros(2400), 24000)
        print(json.dumps({"ok": True}), flush=True)
'''


def test_talks_to_the_model_process_and_survives_its_failures(tmp_path):
    script = tmp_path / "falso.py"
    script.write_text(FAKE, encoding="utf-8")
    engine = WorkerEngine([sys.executable, str(script)], tmp_path / "log.txt")
    audio, rate = engine.synthesize("Olá", "pt", script)
    assert rate == 24000 and len(audio) == 2400
    with pytest.raises(RuntimeError, match="sem memória"):
        engine.synthesize("quebra", "pt", script)
    with pytest.raises(RuntimeError, match="parou"):
        engine.synthesize("morre", "pt", script)
    assert np.any(engine.synthesize("de novo", "pt", script)[0] == 0)  # sobe outro processo
    engine.close()


@pytest.mark.parametrize("machine, model, expected", [
    (Machine(62, "cuda", 6), "voxcpm2", "cpu"),
    (Machine(62, "cuda", 6), "chatterbox", None),
    (Machine(62, "cuda", 12), "voxcpm2", None),
])
def test_forces_the_processor_when_the_gpu_is_too_small(machine, model, expected):
    assert forced_device(BY_ID[model], machine) == expected


def test_the_model_process_receives_the_forced_device(tmp_path):
    script = tmp_path / "eco.py"
    script.write_text(
        "import json, os, sys, numpy, soundfile\n"
        "for line in sys.stdin:\n"
        "    soundfile.write(json.loads(line)['output'], numpy.zeros(10), 8000)\n"
        "    ok = os.environ.get('VC_DEVICE') == 'cpu' and os.environ.get('CUDA_VISIBLE_DEVICES') == ''\n"
        "    print(json.dumps({'ok': True} if ok else {'error': 'ambiente errado'}), flush=True)\n",
        encoding="utf-8")
    engine = WorkerEngine([sys.executable, str(script)], tmp_path / "log.txt", device="cpu")
    engine.synthesize("Olá", "pt", script)
    engine.close()
