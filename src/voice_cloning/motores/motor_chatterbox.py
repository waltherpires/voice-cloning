# /// script
# requires-python = "==3.11.*"
# dependencies = ["chatterbox-tts", "torch==2.6.0", "torchaudio==2.6.0", "soundfile"]
#
# [tool.uv]
# # o Chatterbox pede o Perth por git; o zip dispensa ter o git instalado
# override-dependencies = ["resemble-perth @ https://github.com/resemble-ai/Perth/archive/ff1c8ac55a976971245cdd53c18d6131ca00d993.zip"]
#
# [[tool.uv.index]]
# name = "cuda"
# url = "https://download.pytorch.org/whl/cu124"
# explicit = true
#
# [tool.uv.sources]
# chatterbox-tts = { url = "https://github.com/resemble-ai/chatterbox/archive/cc812d31d4a9b05452a1b906b086f5417a4cbd4a.zip" }
# torch = [{ index = "cuda", marker = "sys_platform == 'win32'" }]
# torchaudio = [{ index = "cuda", marker = "sys_platform == 'win32'" }]
# ///
"""Chatterbox Multilingual V3 (MIT). Os pesos mudam com o idioma."""
from _serve import serve

# idioma -> (repositório, pesos do T3, pesos do S3Gen)
WEIGHTS = {
    "en": ("ResembleAI/chatterbox", "t3_mtl23ls_v3.safetensors", "s3gen.safetensors"),
    "pt": ("ResembleAI/Chatterbox-Multilingual-pt-br", "t3_pt_br.safetensors", "s3gen_v3.safetensors"),
}
# buffers que o próprio código calcula; não vêm nos .safetensors do S3Gen
NOT_IN_CHECKPOINT = {"tokenizer.window", "tokenizer._mel_filters"}


def load(device):
    from chatterbox.mtl_tts import ChatterboxMultilingualTTS
    from huggingface_hub import hf_hub_download
    from safetensors.torch import load_file

    model = ChatterboxMultilingualTTS.from_pretrained(device=device, t3_model="v3")
    loaded = None

    def synth(text, language, reference):
        nonlocal loaded
        if language != loaded:
            repo, t3_file, s3gen_file = WEIGHTS[language]
            for module, filename in ((model.t3, t3_file), (model.s3gen, s3gen_file)):
                state = load_file(hf_hub_download(repo, filename))
                missing, unexpected = module.load_state_dict(state, strict=False)
                # patched_model.* aponta para os mesmos módulos; o T3 o recria a cada geração
                missing = [k for k in missing if k not in NOT_IN_CHECKPOINT and not k.startswith("patched_model.")]
                if missing or unexpected:
                    raise RuntimeError(f"pesos incompatíveis em {filename}: faltam {missing}, sobram {unexpected}")
            loaded = language
        wav = model.generate(text, language_id=language, audio_prompt_path=reference)
        return wav.squeeze(0).cpu().numpy(), model.sr

    return synth


serve(load)
