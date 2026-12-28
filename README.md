# voice-cloning

Clona uma voz a partir de uma gravação curta e fala um texto em português ou inglês.
Roda local, com modelos abertos que você escolhe no app.

Precisa de [uv](https://docs.astral.sh/uv/). Cada modelo tem o seu próprio ambiente (`src/voice_cloning/motores/`),
baixado no primeiro uso (alguns GB cada).

## Modelos

| Modelo | Licença dos pesos | Uso comercial | Mínimo estimado |
|---|---|---|---|
| Chatterbox V3 | MIT | sim | 4 GB de vídeo ou 12 GB de RAM |
| Qwen3-TTS 0.6B | Apache-2.0 | sim | 4 GB de vídeo ou 12 GB de RAM |
| OmniVoice | CC-BY-NC | **não** | 5 GB de vídeo ou 12 GB de RAM |
| MOSS-TTS-Nano | Apache-2.0 | sim | 2 GB de vídeo ou 6 GB de RAM |
| VoxCPM2 | Apache-2.0 | sim | 8 GB de vídeo ou 24 GB de RAM |
| MOSS-TTS v1.5 | Apache-2.0 | sim | ainda não integrado |

O app desativa os que a máquina não roda. No terminal: `uv run falar --listar`.
Para incluir um modelo: um script em `motores/` com uma função `load` e uma linha em `models.py`.

## App

    uv run app

A amostra pode vir de um arquivo, do microfone ou do **som do computador**: clique em "Capturar som do computador",
dê play no áudio e clique em "Parar". No macOS (14.2 ou mais novo) o sistema pede permissão de gravação de áudio.

A tela **Início** mostra as falas recentes, **Criar** gera a fala e **Modelos** lista o que este computador roda.
Depois de escolher a amostra, escreva o texto e gere a fala. Ao salvar, escolha o formato: WAV, MP3, M4A, FLAC,
OGG ou Opus. O ffmpeg é instalado junto (pacote `imageio-ffmpeg`); o executável dele é licenciado sob GPL. Os arquivos ficam na pasta `voice-cloning` do seu usuário.

## Vozes e áudios

- **Voz salva** é quem fala: nome, foto opcional e amostra, em `~/voice-cloning/vozes/`.
- **Áudio gerado** é o que foi falado: `~/voice-cloning/fala-*.wav`, com o texto e uma cópia da amostra usada.

## Linha de comando

    uv run falar --amostra amostras/minha-voz.wav --idioma pt --texto "Olá, tudo bem?" --modelo chatterbox

O áudio sai na pasta `saidas/`. Amostra: cerca de 10 segundos, uma pessoa só, sem ruído, em wav, mp3 ou flac.
Use só a sua voz ou a de quem autorizou.

No macOS só há suporte a chip M (14.2 ou mais novo). Windows e macOS ainda não foram testados.

## Testes

    uv run pytest
