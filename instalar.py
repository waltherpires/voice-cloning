"""Instalador: pergunta as pastas, instala os pacotes e cria o atalho. Chamado por instalar.sh/.bat."""
import argparse
import ctypes.util
import os
import shutil
import subprocess
import sys
from pathlib import Path

SOURCE = Path(__file__).resolve().parent
FILES = ("pyproject.toml", "uv.lock", ".python-version", "README.md")
MARK = ".voice-cloning-instalacao"  # diz que a pasta é nossa e pode ser reinstalada


def default_program_dir(system: str, env: dict, home: Path) -> Path:
    if system == "win32":
        return Path(env.get("LOCALAPPDATA") or home / "AppData" / "Local") / "voice-cloning"
    if system == "darwin":
        return home / "Library" / "Application Support" / "voice-cloning"
    return Path(env.get("XDG_DATA_HOME") or home / ".local" / "share") / "voice-cloning"


def check_folders(source: Path, program: Path, data: Path) -> None:
    source, program, data = source.resolve(), program.resolve(), data.resolve()
    if program.is_relative_to(source) or source.is_relative_to(program):
        raise ValueError("a pasta do programa não pode ser a pasta baixada, nem ficar dentro dela")
    if data.is_relative_to(program):
        raise ValueError("vozes e áudios precisam ficar fora da pasta do programa, para sobreviver à desinstalação")
    if program.exists() and (not program.is_dir() or any(program.iterdir())) and not (program / MARK).is_file():
        raise ValueError(f"{program} já tem outros arquivos; escolha uma pasta vazia ou nova")


def copy_program(source: Path, program: Path) -> None:
    program.mkdir(parents=True, exist_ok=True)
    (program / MARK).touch()
    shutil.rmtree(program / "src", ignore_errors=True)  # arquivos de uma versão antiga não ficam para trás
    shutil.copytree(source / "src", program / "src", ignore=shutil.ignore_patterns("__pycache__"))
    for name in FILES:
        shutil.copyfile(source / name, program / name)


def launcher_env(data: Path, models: Path | None, uv: str) -> dict[str, str]:
    env = {"VOICE_CLONING_DIR": str(data), "UV": uv}  # o atalho do menu não herda o PATH do terminal
    if models:
        env |= {"HF_HOME": str(models / "huggingface"), "UV_CACHE_DIR": str(models / "uv")}
    return env


def launcher_code(data: Path, models: Path | None, uv: str) -> str:
    return (f'"""Abre o app com as pastas escolhidas na instalação."""\n'
            f"import os\nimport sys\n\n"
            f"os.environ.update({launcher_env(data, models, uv)!r})\n"
            f"if sys.stdout is None:  # pythonw no Windows não tem console\n"
            f"    sys.stdout = sys.stderr = open(os.devnull, \"w\")\n\n"
            f"from voice_cloning.ui.window import main\n\nmain()\n")


def venv_python(system: str, program: Path) -> Path:
    if system == "win32":
        return program / ".venv" / "Scripts" / "pythonw.exe"
    return program / ".venv" / "bin" / "python"


def desktop_quote(path: Path) -> str:
    """Aspas do campo Exec de um arquivo .desktop."""
    text = str(path)
    for char in ('\\', '"', '`', '$'):
        text = text.replace(char, "\\" + char)
    # a barra é escapada de novo por ser um valor do .desktop; % é código de campo
    return '"' + text.replace("\\", "\\\\").replace("%", "%%") + '"'


def create_shortcut(system: str, env: dict, home: Path, program: Path) -> Path:
    python, launcher = venv_python(system, program), program / "abrir.py"
    icons = program / "src" / "voice_cloning" / "ui" / "marca"
    if system == "win32":
        shortcut = (Path(env.get("APPDATA") or home / "AppData" / "Roaming")
                    / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Vokri.lnk")
        shortcut.parent.mkdir(parents=True, exist_ok=True)
        # os caminhos vão por variável de ambiente para não precisar escapar nada no PowerShell
        script = ("$s = (New-Object -ComObject WScript.Shell).CreateShortcut($env:VC_LINK); "
                  "$s.TargetPath = $env:VC_PYTHON; $s.Arguments = '\"' + $env:VC_SCRIPT + '\"'; "
                  "$s.WorkingDirectory = $env:VC_FOLDER; "
                  "if ($env:VC_ICON) { $s.IconLocation = $env:VC_ICON }; $s.Save()")
        icon = icons / "voice-cloning.ico"
        subprocess.run(["powershell", "-NoProfile", "-Command", script], check=True, env={
            **os.environ, "VC_LINK": str(shortcut), "VC_PYTHON": str(python),
            "VC_SCRIPT": str(launcher), "VC_FOLDER": str(program),
            "VC_ICON": str(icon) if icon.is_file() else ""})
        return shortcut
    if system == "darwin":
        shortcut = home / "Applications" / "Vokri.command"
        quoted = " ".join("'" + str(p).replace("'", "'\\''") + "'" for p in (python, launcher))
        text = f"#!/bin/sh\nexec {quoted}\n"
    else:
        icon = icons / "voice-cloning.svg"
        shortcut = Path(env.get("XDG_DATA_HOME") or home / ".local" / "share") / "applications" / "voice-cloning.desktop"
        text = ("[Desktop Entry]\nType=Application\nName=Vokri\n"
                "Comment=Clona uma voz e fala um texto em português ou inglês\n"
                f"Exec={desktop_quote(python)} {desktop_quote(launcher)}\n"
                "Terminal=false\nCategories=AudioVideo;Audio;\n")
        if icon.is_file():
            text += "Icon=" + str(icon).replace("\\", "\\\\") + "\n"
    shortcut.parent.mkdir(parents=True, exist_ok=True)
    shortcut.write_text(text, encoding="utf-8")
    shortcut.chmod(0o755)
    return shortcut


def missing_libraries(system: str) -> list[tuple[str, str]]:
    """(pacote, para que serve) do que falta no Linux."""
    if system != "linux":
        return []
    return [(package, use) for library, package, use in (("xcb-cursor", "libxcb-cursor0", "abrir a janela"),
                                                         ("pulse", "libpulse0", "capturar o som do computador"))
            if not ctypes.util.find_library(library)]


def offer_libraries(system: str, assume_yes: bool) -> None:
    """Instala com o apt o que falta, só com um "s" explícito: --sim nunca chama o sudo."""
    packages = [package for package, _ in missing_libraries(system)]
    if not packages or assume_yes or not shutil.which("apt-get"):
        return
    command = ["sudo", "apt-get", "install", "-y", *packages]
    answer = input(f"\nFaltam bibliotecas do sistema. Rodar agora \"{' '.join(command)}\"? Pede sua senha. [s/N]: ")
    if answer.strip().lower() in ("s", "sim"):
        subprocess.run(command)  # se falhar, o aviso do final continua valendo


def missing_requirements(system: str) -> list[str]:
    """Avisos do que ainda falta no sistema."""
    warnings = []
    if system != "darwin" and not shutil.which("nvidia-smi"):
        warnings.append("GPU NVIDIA não encontrada: a geração será no processador (lenta) e alguns modelos ficam desligados")
    for package, use in missing_libraries(system):
        warnings.append(f"falta {package}, para {use}: sudo apt install {package}")
    return warnings


def ask(question: str, default: str, assume_yes: bool) -> str:
    if assume_yes:
        return default
    return input(f"\n{question}\n  [Enter = {default or 'padrão'}]: ").strip() or default


def folder(text: str) -> Path:
    return Path(text).expanduser().resolve()


def main() -> None:
    parser = argparse.ArgumentParser(description="Instala o Vokri.")
    parser.add_argument("--sim", action="store_true", help="aceita todos os padrões sem perguntar")
    parser.add_argument("--programa", help="pasta do programa")
    parser.add_argument("--dados", help="pasta das vozes e dos áudios")
    parser.add_argument("--modelos", help="pasta dos modelos baixados (dezenas de GB)")
    args = parser.parse_args()
    system, env, home = sys.platform, dict(os.environ), Path.home()

    print("Instalação do Vokri. Aperte Enter para aceitar o que está entre colchetes.")
    program = folder(args.programa or ask("1/3 Onde instalar o programa?",
                                          str(default_program_dir(system, env, home)), args.sim))
    data = folder(args.dados or ask("2/3 Onde salvar as vozes e os áudios gerados?",
                                    str(home / "voice-cloning"), args.sim))
    chosen = args.modelos if args.modelos is not None else ask(
        "3/3 Onde guardar os modelos? São dezenas de GB. Enter usa as pastas padrão do uv e do Hugging Face.",
        "", args.sim)
    models = folder(chosen) if chosen else None
    try:
        check_folders(SOURCE, program, data)
        uv = os.environ.get("UV") or shutil.which("uv")
        if not uv:
            raise ValueError("não encontrei o uv; rode pelo instalar.sh ou instalar.bat")
        print(f"\nCopiando o programa para {program}")
        copy_program(SOURCE, program)
        data.mkdir(parents=True, exist_ok=True)
        print("Instalando os pacotes (alguns minutos)…")
        build_env = {k: v for k, v in env.items() if k != "VIRTUAL_ENV"} | launcher_env(data, models, uv)
        subprocess.run([uv, "sync", "--no-dev", "--frozen"], cwd=program, env=build_env, check=True)
        (program / "abrir.py").write_text(launcher_code(data, models, uv), encoding="utf-8")
        shortcut = create_shortcut(system, env, home, program)
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        sys.exit(f"\nA instalação não terminou: {error}")

    offer_libraries(system, args.sim)
    print(f"\nPronto. Abra por \"Vokri\": {shortcut}")
    print("Cada modelo é baixado na primeira vez que for usado (alguns GB).")
    for warning in missing_requirements(system):
        print(f"AVISO: {warning}")
    print(f"Para desinstalar, apague {program} e o atalho. Suas vozes e áudios ficam em {data}.")


if __name__ == "__main__":
    main()
