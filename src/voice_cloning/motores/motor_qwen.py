# /// script
# requires-python = "==3.11.*"
# dependencies = ["qwen-tts==0.1.1", "torch==2.6.0", "torchaudio==2.6.0", "soundfile"]
#
# [[tool.uv.index]]
# name = "cuda"
# url = "https://download.pytorch.org/whl/cu124"
# explicit = true
#
# [tool.uv.sources]
# torch = [{ index = "cuda", marker = "sys_platform == 'win32'" }]
# torchaudio = [{ index = "cuda", marker = "sys_platform == 'win32'" }]
# ///
"""Qwen3-TTS 0.6B Base (Apache-2.0)."""
from _serve import serve

LANGUAGES = {"pt": "Portuguese", "en": "English"}


def load(device):
    import torch
    from qwen_tts import Qwen3TTSModel

    bf16 = device == "cuda" and torch.cuda.is_bf16_supported()
    model = Qwen3TTSModel.from_pretrained("Qwen/Qwen3-TTS-12Hz-0.6B-Base", device_map=device,
                                          dtype=torch.bfloat16 if bf16 else torch.float32)

    def synth(text, language, reference):
        # só o timbre da amostra: assim não é preciso digitar o que foi dito nela
        wavs, rate = model.generate_voice_clone(text=text, language=LANGUAGES[language],
                                                ref_audio=reference, x_vector_only_mode=True)
        return wavs[0], rate

    return synth


serve(load)
