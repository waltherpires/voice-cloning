# /// script
# requires-python = "==3.11.*"
# dependencies = ["omnivoice==0.2.1", "torch==2.8.0", "torchaudio==2.8.0", "soundfile"]
#
# [[tool.uv.index]]
# name = "cuda"
# url = "https://download.pytorch.org/whl/cu128"
# explicit = true
#
# [tool.uv.sources]
# torch = [{ index = "cuda", marker = "sys_platform == 'win32'" }]
# torchaudio = [{ index = "cuda", marker = "sys_platform == 'win32'" }]
# ///
"""OmniVoice (código Apache-2.0, pesos CC-BY-NC: uso não comercial)."""
from _serve import serve


def load(device):
    import torch
    from omnivoice import OmniVoice

    model = OmniVoice.from_pretrained("k2-fsa/OmniVoice", device_map=device,
                                      dtype=torch.float32 if device == "cpu" else torch.float16)

    def synth(text, language, reference):
        return model.generate(text=text, language=language, ref_audio=reference)[0], 24000

    return synth


serve(load)
