"""uv run falar --amostra voz.wav --idioma pt --texto "Olá" """
import argparse
from pathlib import Path

from .core import load_engine, speak
from .engine import LANGUAGES
from .hardware import detect
from .models import MODELS, assess


def main() -> None:
    parser = argparse.ArgumentParser(description="Fala um texto com a voz de uma amostra.")
    parser.add_argument("--amostra", type=Path, help="gravação da voz (wav, mp3 ou flac), ~10 s")
    parser.add_argument("--idioma", choices=LANGUAGES, default="pt")
    parser.add_argument("--texto")
    parser.add_argument("--modelo", choices=[m.id for m in MODELS], default="chatterbox")
    parser.add_argument("--saida", type=Path, default=Path("saidas"), help="pasta do áudio gerado")
    parser.add_argument("--listar", action="store_true", help="mostra os modelos que esta máquina roda")
    args = parser.parse_args()

    machine = detect()
    if args.listar:
        print(machine.describe())
        for model in MODELS:
            ok, why = assess(model, machine)
            print(f"  {'sim' if ok else 'não'}  {model.id:11} {model.license:11} {why}")
        return
    if not args.amostra or not args.texto:
        parser.error("informe --amostra e --texto (ou use --listar)")
    ok, why = assess(next(m for m in MODELS if m.id == args.modelo), machine)
    if not ok:
        parser.error(f"{args.modelo}: {why}")
    try:
        out = speak(lambda: load_engine(args.modelo), str(args.amostra), args.idioma, args.texto, args.saida)
    except (ValueError, RuntimeError) as error:
        parser.exit(1, f"erro: {error}\n")
    print(f"gravado em {out}")


if __name__ == "__main__":
    main()
