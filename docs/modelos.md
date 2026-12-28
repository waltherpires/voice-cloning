# Os modelos e como a clonagem funciona

## Mais vozes e mais gravações melhoram o resultado?

**Não.** O app não treina nada. A cada geração, o modelo recebe **o texto e um único arquivo de amostra**, imita
aquela voz e esquece.

- Salvar muitas vozes só ajuda a organizar: uma não interfere na outra.
- Várias gravações da mesma pessoa não se somam. Cada voz salva guarda uma amostra.
- Os áudios já gerados não voltam para o modelo.
- Uma amostra mais longa não é necessariamente melhor: alguns modelos cortam ou ignoram o excesso (tabela abaixo).

O que muda o resultado é **a qualidade da amostra** e **o modelo escolhido**.

### Como gravar uma boa amostra

- Cerca de 10 segundos de fala contínua.
- Uma pessoa só, sem música, ruído ou eco.
- No idioma e no jeito em que você quer o resultado (tom, ritmo, energia).
- Sem distorção: se o áudio estourou, grave de novo.

Se o resultado não agradar, grave outra amostra ou troque de modelo, e compare com o mesmo texto.

Treinar um modelo com horas de gravação da mesma voz (ajuste fino) é outra técnica, que este app não faz.

### Quanto da amostra cada modelo usa

Conferido no código das versões que o app instala:

| Modelo | O que faz com a amostra |
|---|---|
| Chatterbox | identifica o timbre pelo arquivo inteiro, mas o jeito de falar vem só dos primeiros 6 a 10 segundos |
| Qwen3-TTS | usa só o timbre, calculado do arquivo inteiro; não usa o jeito de falar |
| OmniVoice | tira silêncios, corta amostras com mais de 20 s e transcreve o que foi dito (com o Whisper) |
| VoxCPM2 | codifica o arquivo inteiro |
| MOSS-TTS-Nano | carrega o arquivo inteiro |

A biblioteca do OmniVoice recomenda de 3 a 10 segundos.

## Cada modelo

O idioma escolhido na tela (português ou inglês) é passado ao Chatterbox, ao Qwen3-TTS e ao OmniVoice.
O VoxCPM2 e o MOSS-TTS-Nano não o recebem: descobrem o idioma pelo texto.

| Modelo | Pesos baixados | Versão do código | Licença dos pesos | Download aproximado |
|---|---|---|---|---|
| Chatterbox V3 | [ResembleAI/chatterbox](https://huggingface.co/ResembleAI/chatterbox) e, para português, [Chatterbox-Multilingual-pt-br](https://huggingface.co/ResembleAI/Chatterbox-Multilingual-pt-br) | [resemble-ai/chatterbox](https://github.com/resemble-ai/chatterbox), commit `cc812d3` | MIT | 7 GB |
| Qwen3-TTS 0.6B | [Qwen3-TTS-12Hz-0.6B-Base](https://huggingface.co/Qwen/Qwen3-TTS-12Hz-0.6B-Base) | `qwen-tts` 0.1.1 | Apache-2.0 | 2,5 GB |
| OmniVoice | [k2-fsa/OmniVoice](https://huggingface.co/k2-fsa/OmniVoice) e [Whisper large-v3-turbo](https://huggingface.co/openai/whisper-large-v3-turbo) | `omnivoice` 0.2.1 | CC-BY-NC: **não comercial** | 5 GB |
| MOSS-TTS-Nano | [MOSS-TTS-Nano](https://huggingface.co/OpenMOSS-Team/MOSS-TTS-Nano) e o tokenizador de áudio | [OpenMOSS/MOSS-TTS-Nano](https://github.com/OpenMOSS/MOSS-TTS-Nano), commit `dc75ef9` | Apache-2.0 | 0,3 GB |
| VoxCPM2 | [openbmb/VoxCPM2](https://huggingface.co/openbmb/VoxCPM2) | `voxcpm` 2.0.3 | Apache-2.0 | 5 GB |
| MOSS-TTS v1.5 | [OpenMOSS-Team/MOSS-TTS-v1.5](https://huggingface.co/OpenMOSS-Team/MOSS-TTS-v1.5) | ainda não integrado | Apache-2.0 | |

Os tamanhos da tabela são só dos pesos, medidos no Linux. A tela **Modelos** mostra um total maior, que inclui o Python
e as bibliotecas de cada modelo.

- **Chatterbox:** em português usa pesos feitos para o português do Brasil. Todo áudio sai com uma marca d'água
  inaudível (PerTh), que permite identificar que foi gerado por ele.
- **Qwen3-TTS:** o app usa o modo que dispensa digitar o que foi dito na amostra, em troca de copiar só o timbre.
- **OmniVoice:** os pesos proíbem uso comercial.
- **MOSS-TTS-Nano:** o mais leve; roda no processador com 6 GB de RAM.
- **VoxCPM2:** pede 8 GB de vídeo ou 24 GB de RAM. Ainda não foi testado neste projeto.

Memória mínima e ordem por qualidade: ver [Modelos no README](../README.md#modelos).

## Responsabilidade

Clone só a sua voz ou a de quem autorizou, e avise quem ouvir que o áudio é sintético. A licença permitir uso
comercial não dá direito de usar a voz de outra pessoa.
