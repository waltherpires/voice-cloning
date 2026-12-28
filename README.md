# Vokri

Clona uma voz a partir de uma gravação curta e fala um texto em português ou inglês.
Roda no seu computador, com modelos abertos que você escolhe no app.
Use só a sua voz ou a de quem autorizou.

- [O que precisa](#o-que-precisa)
- [Instalar](#instalar)
- [Usar](#usar)
- [Onde ficam os arquivos](#onde-ficam-os-arquivos)
- [Atualizar e desinstalar](#atualizar-e-desinstalar)
- [Modelos](#modelos)
- [Documentação](#documentação)
- [Problemas comuns](#problemas-comuns)

> Testado só no **Linux**. Windows e macOS têm instalador, mas ainda não foram testados.

## O que precisa

| Item | Para quê | O instalador instala? |
|---|---|---|
| [uv](https://docs.astral.sh/uv/) | instala o Python e os pacotes | sim, depois de perguntar |
| GPU NVIDIA com o driver | gerar rápido | não (opcional; sem ela roda no processador, se houver RAM) |
| `libxcb-cursor0`, `libpulse0` (só Linux) | abrir a janela e capturar o som do computador | com apt, depois de perguntar |
| Espaço em disco | cada modelo ocupa alguns GB; todos, dezenas | |
| Internet | instalar e baixar cada modelo na primeira vez | |

No Linux (Ubuntu/Debian), se quiser instalar antes (o `curl` baixa o uv):

    sudo apt install curl libxcb-cursor0 libpulse0

No macOS só há suporte a chip M (14.2 ou mais novo).

## Instalar

1. Baixe o projeto: no GitHub, **Code > Download ZIP**, e descompacte (ou `git clone`).
2. Rode o instalador que está na pasta:

   | Sistema | Como |
   |---|---|
   | Linux | no terminal, dentro da pasta: `sh instalar.sh` |
   | macOS | dois cliques em `instalar.command` (se o sistema bloquear: botão direito > Abrir) |
   | Windows | dois cliques em `instalar.bat` (se o SmartScreen avisar: Mais informações > Executar assim mesmo) |

3. Se o uv não estiver instalado, responda `s` para instalar.
4. Responda às três perguntas (Enter aceita o padrão):
   1. **Pasta do programa.** Precisa ser uma pasta nova ou vazia.
   2. **Pasta das vozes e dos áudios.** Fica fora da pasta do programa.
   3. **Pasta dos modelos.** São dezenas de GB: escolha outro disco se o principal estiver cheio.
5. No Linux, se faltar alguma biblioteca, o instalador pergunta se pode rodar o `sudo apt-get` (pede senha; Enter diz não).
6. Leia os avisos do final: eles dizem o que ainda falta no seu sistema.
7. Abra **Vokri** pelo menu de aplicativos (Linux), menu Iniciar (Windows) ou pasta `Applications` do seu usuário (macOS).

Sem perguntas (nunca usa `sudo`), ou já com as pastas escolhidas:

    sh instalar.sh --sim
    sh instalar.sh --programa ~/apps/vokri --dados ~/Documentos/vozes --modelos /mnt/disco/modelos

## Usar

Na primeira abertura, o app mostra kits de modelos para baixar de uma vez, já com o tamanho de cada download:

| Kit | O que baixa (só o que o seu computador roda) |
|---|---|
| Recomendado | Chatterbox com GPU; MOSS-TTS-Nano sem GPU |
| Leve | MOSS-TTS-Nano |
| Completo | Chatterbox, Qwen3-TTS e MOSS-TTS-Nano |

Dá para escolher um a um na tela **Modelos** (botão **Baixar**) ou **Pular por agora**: cada modelo também é baixado
sozinho no primeiro uso. **Ver kits**, na tela **Modelos**, mostra essa tela de novo. Durante o download a geração
de fala fica parada, e dá para cancelar. Kits com os mesmos modelos aparecem uma vez só.

1. **Escolha a voz.** Na tela **Início**, escolha de onde vem a amostra:
   - **Usar um arquivo** (wav, mp3 ou flac);
   - **Gravar minha voz** pelo microfone e clicar em **Parar**;
   - **Capturar do computador**: dê play no áudio e clique em **Parar**.

   Use cerca de 10 segundos, uma pessoa só, sem ruído. Mais gravações não melhoram o resultado: cada fala usa
   uma única amostra ([por quê](docs/modelos.md#mais-vozes-e-mais-gravações-melhoram-o-resultado)).
2. Na tela **Criar**, escreva o **Texto** (até 500 caracteres).
3. Escolha o idioma (**Português** ou **Inglês**) e o modelo.
4. Clique em **Gerar fala**. Na primeira vez de cada modelo há um download de alguns GB, que demora.
5. **Ouça** o resultado. Para guardar uma cópia, escolha o formato (WAV, MP3, M4A, FLAC, OGG ou Opus) e clique em **Salvar como…**.

Para reaproveitar uma voz, clique em **Salvar voz…** e dê um nome (foto opcional). Ela aparece em **Início** e em
**Vozes**, onde dá para usar, editar ou excluir. Em **Vozes** há busca por nome e 6 vozes por página.

Em **Áudios gerados** (tela Início) você ouve, edita, gera de novo com outro modelo ou exclui cada fala.
**Modelos** mostra o que o seu computador roda, e **Tema** troca entre claro e escuro.

No macOS, o sistema pede permissão para o microfone e para gravar o áudio.

### Linha de comando

Dentro da pasta do programa (ou do projeto):

    uv run falar --listar
    uv run falar --amostra minha-voz.wav --idioma pt --texto "Olá, tudo bem?" --modelo chatterbox

O áudio sai na pasta `saidas/`. Nesse modo, as pastas escolhidas na instalação não são usadas.

## Onde ficam os arquivos

| O quê | Padrão |
|---|---|
| Programa | Linux `~/.local/share/voice-cloning` · macOS `~/Library/Application Support/voice-cloning` · Windows `%LOCALAPPDATA%\voice-cloning` |
| Vozes salvas | pasta `voice-cloning` do seu usuário, em `vozes/` |
| Áudios gerados | a mesma pasta `voice-cloning` (`fala-*.wav`) |
| Logs dos modelos | a mesma pasta, em `logs/` |
| Modelos | pastas padrão do uv e do Hugging Face (`~/.cache` no Linux), ou a que você escolheu |

A variável de ambiente `VOICE_CLONING_DIR` troca a pasta das vozes e áudios.

## Atualizar e desinstalar

**Atualizar:** baixe a versão nova e rode o instalador de novo, informando as **mesmas pastas**.
Vozes, áudios e modelos continuam.

**Desinstalar:** apague a pasta do programa e o atalho (o instalador mostra os dois caminhos no final).
Vozes, áudios e modelos só somem se você apagar as pastas deles.

## Modelos

| Modelo | Licença dos pesos | Uso comercial | Mínimo estimado |
|---|---|---|---|
| Chatterbox V3 | MIT | sim | 4 GB de vídeo ou 12 GB de RAM |
| Qwen3-TTS 0.6B | Apache-2.0 | sim | 4 GB de vídeo ou 12 GB de RAM |
| OmniVoice | CC-BY-NC | **não** | 5 GB de vídeo ou 12 GB de RAM |
| MOSS-TTS-Nano | Apache-2.0 | sim | 2 GB de vídeo ou 6 GB de RAM |
| VoxCPM2 | Apache-2.0 | sim | 8 GB de vídeo ou 24 GB de RAM |
| MOSS-TTS v1.5 | Apache-2.0 | sim | ainda não integrado |

Na tela **Modelos**, **Ordenar por** muda a ordem dos cartões:

- **Mais leve primeiro:** pela memória mínima que cada um pede.
- **Melhor qualidade primeiro:** por quanto a voz gerada se parece com a original em português, segundo
  [um teste independente](https://terryl.in/pt/blog/open-source-tts-voice-cloning) de dezembro de 2026:
  Qwen3-TTS 0,774 · Chatterbox 0,730 · OmniVoice 0,713 · VoxCPM2 0,705. São só 3 frases por modelo e o teste não
  informa a versão usada, então trate diferenças pequenas como empate e ouça com a sua voz. Os MOSS não têm
  medição em português e ficam no fim.

O app desativa os que a máquina não roda. O ffmpeg, usado para salvar em outros formatos, vem junto
(pacote `imageio-ffmpeg`); o executável dele é licenciado sob GPL.

## Documentação

- [Os modelos e como a clonagem funciona](docs/modelos.md): o que cada modelo faz com a amostra, origem, versão,
  licença e tamanho.
- [Como o projeto funciona](docs/arquitetura.md): o caminho de uma geração e onde está cada coisa no código.

## Problemas comuns

- **A geração falha:** a mensagem indica o log do modelo, em `logs/` na pasta das vozes.
- **A janela não abre no Linux:** instale `libxcb-cursor0`.
- **"não encontrei o uv":** rode o instalador de novo.
- **Não captura o som do computador:** no Linux precisa de PipeWire ou PulseAudio (`libpulse0`); no macOS, libere em
  Ajustes > Privacidade e Segurança.

## Para quem desenvolve

    uv run app
    uv run pytest

Para incluir um modelo, veja [Como o projeto funciona](docs/arquitetura.md#incluir-um-modelo).
