#!/bin/sh
# Linux e macOS: garante o uv e chama o instalador.
set -eu
cd "$(dirname "$0")"
PATH="$PATH:$HOME/.local/bin"
if ! command -v uv >/dev/null 2>&1; then
    printf 'O instalador precisa do uv (https://docs.astral.sh/uv/). Instalar agora? [s/N] '
    read -r answer
    [ "$answer" = s ] || [ "$answer" = S ] || { echo "Instalação cancelada."; exit 1; }
    curl -LsSf https://astral.sh/uv/install.sh | sh
fi
exec uv run --no-project --python 3.11 instalar.py "$@"
