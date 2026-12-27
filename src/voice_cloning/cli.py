"""uv run falar --amostra voz.wav --idioma pt --texto "Olá" """
import argparse
from pathlib import Path

import soundfile

from .engine import LANGUAGES, check_request


def main() -> None:
    parser = argparse.ArgumentParser(description="Fala um texto com a voz de uma amostra.")
    parser.add_argument("--amostra", type=Path, required=True, help="gravação da voz (wav, mp3 ou flac), ~10 s")
    parser.add_argument("--idioma", choices=LANGUAGES, default="pt")
    parser.add_argument("--texto", required=True)
    parser.add_argument("--saida", type=Path, default=Path("saidas/fala.wav"))
    args = parser.parse_args()
    try:
        check_request(args.texto, args.idioma, args.amostra)
    except ValueError as error:
        parser.error(str(error))

    from .chatterbox_engine import ChatterboxEngine  # importa o torch só depois de validar

    audio, sample_rate = ChatterboxEngine().synthesize(args.texto, args.idioma, args.amostra)
    args.saida.parent.mkdir(parents=True, exist_ok=True)
    soundfile.write(args.saida, audio, sample_rate)
    print(f"gravado em {args.saida}")


if __name__ == "__main__":
    main()
