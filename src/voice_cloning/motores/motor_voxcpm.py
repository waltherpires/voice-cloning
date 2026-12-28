# /// script
# requires-python = "==3.11.*"
# dependencies = ["voxcpm==2.0.3", "torch==2.8.0", "torchaudio==2.8.0", "soundfile"]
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
"""VoxCPM2 (Apache-2.0). Pede cerca de 8 GB de memória de vídeo."""
from _serve import serve


def load(device):
    from voxcpm import VoxCPM

    model = VoxCPM.from_pretrained("openbmb/VoxCPM2", load_denoiser=False, device=device, optimize=False)

    def synth(text, language, reference):
        return model.generate(text=text, reference_wav_path=reference), model.tts_model.sample_rate

    return synth


serve(load)
