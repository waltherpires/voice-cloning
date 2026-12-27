# voice-cloning

Clona uma voz a partir de uma gravação curta e fala um texto em português ou inglês.
Roda local, com o [Chatterbox Multilingual V3](https://github.com/resemble-ai/chatterbox) (MIT).

## Usar

Precisa de [uv](https://docs.astral.sh/uv/) e de uma GPU NVIDIA (usa cerca de 3 GB).

    uv run falar --amostra amostras/minha-voz.wav --idioma pt --texto "Olá, tudo bem?"

O áudio sai em `saidas/fala.wav` (mude com `--saida`). Na primeira vez os modelos são baixados (alguns GB).

Amostra: cerca de 10 segundos, uma pessoa só, sem ruído, em wav, mp3 ou flac.
Use só a sua voz ou a de quem autorizou. O áudio gerado leva uma marca d'água inaudível (Perth).

## Testes

    uv run pytest
