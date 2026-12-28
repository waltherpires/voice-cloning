# Como o projeto funciona

O Vokri é um app de mesa (Python e Qt) que roda modelos abertos de clonagem de voz no próprio computador.
O app não envia a amostra nem o texto a nenhum serviço: a internet é usada para instalar e para baixar os modelos.

## Caminho de uma geração

1. A tela recebe a amostra (arquivo, microfone ou som do computador), o texto, o idioma e o modelo.
2. `core.py` valida o pedido.
3. O modelo escolhido roda em um processo separado, com o próprio ambiente Python, que o `uv` cria a partir do
   cabeçalho do script em `motores/`. Assim, as dependências de um modelo não conflitam com as de outro.
4. O app e o processo trocam um pedido e uma resposta JSON por linha.
5. O áudio é gravado como `fala-<data>.wav`, com um `.json` ao lado (texto, modelo, idioma e amostra).

Só um modelo fica carregado por vez: trocar de modelo encerra o anterior e libera a memória.

## Download antecipado

Na primeira abertura, ou pela tela **Modelos**, o app pode baixar os modelos antes do uso. Para cada um, gera uma
frase em português e outra em inglês a partir de um som sintético, o que força o download de tudo o que ele precisa.
Os que terminam ficam anotados em `modelos-prontos.json`, na pasta das vozes.

## Onde está cada coisa (`src/voice_cloning/`)

| Arquivo | Responsabilidade |
|---|---|
| `models.py` | catálogo dos modelos e o que cada máquina consegue rodar |
| `hardware.py` | detecta GPU e memória |
| `core.py`, `engine.py` | regras do app e o contrato dos motores |
| `worker.py`, `motores/` | o processo de cada modelo |
| `prepare.py` | kits e download dos modelos antes do primeiro uso |
| `recorder.py` | grava a amostra e tira o silêncio das pontas |
| `voices.py` | vozes salvas |
| `history.py` | áudios gerados e a amostra usada em cada um |
| `export.py` | salvar em outros formatos |
| `ui/` | as telas |
| `cli.py` | o comando `falar` |

Os testes ficam em `tests/` e usam um motor falso: não baixam modelos nem avaliam a qualidade da voz.

## Incluir um modelo

1. Crie um script em `motores/` com as dependências no cabeçalho e uma função `load(device)` que devolve
   `synth(texto, idioma, amostra) -> (áudio, taxa)`.
2. Acrescente uma linha em `models.py`.
3. Documente o modelo em [modelos.md](modelos.md) e no README.
