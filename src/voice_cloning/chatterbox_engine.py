"""Chatterbox Multilingual V3 (MIT). Um modelo na GPU; os pesos mudam com o idioma."""
from pathlib import Path

import numpy as np
import torch
from chatterbox.mtl_tts import ChatterboxMultilingualTTS
from huggingface_hub import hf_hub_download
from safetensors.torch import load_file

from .engine import check_request

# idioma -> (repositório, pesos do T3, pesos do S3Gen)
WEIGHTS = {
    "en": ("ResembleAI/chatterbox", "t3_mtl23ls_v3.safetensors", "s3gen.safetensors"),
    "pt": ("ResembleAI/Chatterbox-Multilingual-pt-br", "t3_pt_br.safetensors", "s3gen_v3.safetensors"),
}

# buffers que o próprio código calcula; não vêm nos .safetensors do S3Gen
NOT_IN_CHECKPOINT = {"tokenizer.window", "tokenizer._mel_filters"}


class ChatterboxEngine:
    def __init__(self, device: str = "cuda"):
        self._model = ChatterboxMultilingualTTS.from_pretrained(device=device, t3_model="v3")
        self._loaded = None

    def _load_language(self, language: str) -> None:
        if language == self._loaded:
            return
        repo, t3_file, s3gen_file = WEIGHTS[language]
        for module, filename in ((self._model.t3, t3_file), (self._model.s3gen, s3gen_file)):
            state = load_file(hf_hub_download(repo, filename))
            missing, unexpected = module.load_state_dict(state, strict=False)
            # patched_model.* aponta para os mesmos módulos; o T3 o recria a cada geração
            missing = [k for k in missing if k not in NOT_IN_CHECKPOINT and not k.startswith("patched_model.")]
            if missing or unexpected:
                raise RuntimeError(f"pesos incompatíveis em {filename}: faltam {missing}, sobram {unexpected}")
        self._loaded = language

    def synthesize(self, text: str, language: str, reference: Path) -> tuple[np.ndarray, int]:
        check_request(text, language, reference)
        self._load_language(language)
        with torch.inference_mode():
            wav = self._model.generate(text, language_id=language, audio_prompt_path=str(reference))
        return wav.squeeze(0).numpy(), self._model.sr
