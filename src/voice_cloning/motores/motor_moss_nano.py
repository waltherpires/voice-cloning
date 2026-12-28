# /// script
# requires-python = "==3.11.*"
# dependencies = ["moss-tts-nano", "torch==2.7.0", "torchaudio==2.7.0", "soundfile"]
#
# [[tool.uv.index]]
# name = "cuda"
# url = "https://download.pytorch.org/whl/cu126"
# explicit = true
#
# [tool.uv.sources]
# moss-tts-nano = { url = "https://github.com/OpenMOSS/MOSS-TTS-Nano/archive/dc75ef90620157bc73cd2950614c79b4eba3ee01.zip" }
# torch = [{ index = "cuda", marker = "sys_platform == 'win32'" }]
# torchaudio = [{ index = "cuda", marker = "sys_platform == 'win32'" }]
# ///
"""MOSS-TTS-Nano 100M (Apache-2.0). Pequeno, roda até sem GPU."""
import tempfile
from pathlib import Path

from _serve import serve


def load(device):
    import soundfile
    import torch
    from infer import (DEFAULT_AUDIO_TOKENIZER_PRETRAINED_NAME_OR_PATH, DEFAULT_CHECKPOINT_PATH,
                       MOSS_AUDIO_TOKENIZER_TYPE, load_model, parse_args, resolve_dtype,
                       resolve_sampling_kwargs)

    device = torch.device(device)
    model = load_model(str(DEFAULT_CHECKPOINT_PATH), device=device, dtype=resolve_dtype("auto", device))

    options = parse_args(["--text", "-"])  # os mesmos padrões do script oficial

    def synth(text, language, reference):
        with tempfile.TemporaryDirectory() as folder:
            result = model.inference(
                text=text, output_audio_path=str(Path(folder) / "fala.wav"), mode="voice_clone",
                reference_audio_path=reference, device=device,
                audio_tokenizer_type=MOSS_AUDIO_TOKENIZER_TYPE,
                audio_tokenizer_pretrained_name_or_path=DEFAULT_AUDIO_TOKENIZER_PRETRAINED_NAME_OR_PATH,
                max_new_frames=options.max_new_frames, do_sample=bool(options.do_sample), use_kv_cache=True,
                voice_clone_max_text_tokens=options.voice_clone_max_text_tokens, **resolve_sampling_kwargs(options))
            return soundfile.read(result["audio_path"])

    return synth


serve(load)
