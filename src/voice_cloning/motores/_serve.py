"""Lado do motor: um processo por modelo, um pedido JSON por linha na entrada, uma resposta por linha na saída."""
import json
import os
import sys
import traceback


def pick_device(cuda: bool, mps: bool) -> str:
    """NVIDIA primeiro, depois a GPU da Apple, por último o processador."""
    return "cuda" if cuda else "mps" if mps else "cpu"


def serve(load) -> None:
    """`load(device)` carrega o modelo e devolve `synth(texto, idioma, amostra) -> (áudio, taxa)`."""
    reply_to = os.fdopen(os.dup(1), "w", encoding="utf-8")
    os.dup2(2, 1)  # o que as bibliotecas imprimirem vai para o log, sem sujar as respostas
    synth = None
    for line in sys.stdin:
        request = json.loads(line)
        try:
            import soundfile
            import torch

            synth = synth or load(os.environ.get("VC_DEVICE") or pick_device(torch.cuda.is_available(),
                                                                             torch.backends.mps.is_available()))
            audio, rate = synth(request["text"], request["language"], request["reference"])
            soundfile.write(request["output"], audio, rate)
            peak = torch.cuda.max_memory_reserved() / 2**30 if torch.cuda.is_available() else 0
            reply = {"ok": True, "peak_gb": round(peak, 2)}
        except Exception as error:
            traceback.print_exc()
            reply = {"error": f"{type(error).__name__}: {error}"}
        reply_to.write(json.dumps(reply) + "\n")
        reply_to.flush()
