import re
import sys
import tomllib
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[1]))
import instalar  # noqa: E402

from voice_cloning.paths import data_dir  # noqa: E402


def test_data_dir_defaults_to_the_home_folder(monkeypatch):
    monkeypatch.delenv("VOICE_CLONING_DIR", raising=False)
    assert data_dir() == Path.home() / "voice-cloning"


def test_data_dir_can_be_chosen(monkeypatch, tmp_path):
    monkeypatch.setenv("VOICE_CLONING_DIR", str(tmp_path))
    assert data_dir() == tmp_path


@pytest.mark.parametrize("system, expected", [
    ("linux", "/h/.local/share/voice-cloning"),
    ("darwin", "/h/Library/Application Support/voice-cloning"),
    ("win32", "/h/AppData/Local/voice-cloning"),
])
def test_default_program_folder_per_system(system, expected):
    assert instalar.default_program_dir(system, {}, Path("/h")) == Path(expected)


def make_source(root: Path) -> Path:
    for name in ("src/voice_cloning/__init__.py", "src/voice_cloning/__pycache__/x.pyc",
                 "pyproject.toml", "uv.lock", ".python-version", "README.md", "amostras/voz.wav"):
        file = root / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text("x")
    return root


def test_copies_only_the_program_and_replaces_old_code(tmp_path):
    source, target = make_source(tmp_path / "baixado"), tmp_path / "programa"
    instalar.copy_program(source, target)
    (target / "src/voice_cloning/antigo.py").write_text("x")
    instalar.copy_program(source, target)
    assert (target / "src/voice_cloning/__init__.py").is_file()
    assert not (target / "src/voice_cloning/antigo.py").exists()
    assert not (target / "src/voice_cloning/__pycache__").exists()
    assert not (target / "amostras").exists()


def test_refuses_a_folder_with_other_files(tmp_path):
    (tmp_path / "documentos").mkdir()
    (tmp_path / "documentos/carta.txt").write_text("x")
    with pytest.raises(ValueError, match="outros arquivos"):
        instalar.check_folders(tmp_path / "baixado", tmp_path / "documentos", tmp_path / "dados")


@pytest.mark.parametrize("program, data", [
    ("baixado", "dados"), ("baixado/programa", "dados"), ("programa", "programa"), ("programa", "programa/dados"),
])
def test_refuses_folders_that_overlap(tmp_path, program, data):
    with pytest.raises(ValueError):
        instalar.check_folders(tmp_path / "baixado", tmp_path / program, tmp_path / data)


def test_launcher_sets_the_chosen_folders(tmp_path):
    code = instalar.launcher_code(tmp_path / 'meus "dados"', tmp_path / "modelos", "/bin/uv")
    compile(code, "abrir.py", "exec")
    assert repr(str(tmp_path / 'meus "dados"')) in code


def test_environment_points_to_the_chosen_folders(tmp_path):
    env = instalar.launcher_env(tmp_path / "dados", tmp_path / "modelos", "/bin/uv")
    assert env["VOICE_CLONING_DIR"] == str(tmp_path / "dados")
    assert env["HF_HOME"] == str(tmp_path / "modelos" / "huggingface")
    assert env["UV_CACHE_DIR"] == str(tmp_path / "modelos" / "uv")
    assert env["UV"] == "/bin/uv"


def test_without_a_models_folder_the_shared_caches_are_kept(tmp_path):
    env = instalar.launcher_env(tmp_path, None, "/bin/uv")
    assert "HF_HOME" not in env and "UV_CACHE_DIR" not in env


def test_linux_shortcut_quotes_the_paths(tmp_path):
    env = {"XDG_DATA_HOME": str(tmp_path / "xdg")}
    program = tmp_path / "meu programa 100%"
    shortcut = instalar.create_shortcut("linux", env, tmp_path, program)
    assert shortcut == tmp_path / "xdg/applications/voice-cloning.desktop"
    assert f'/meu programa 100%%/abrir.py"' in shortcut.read_text(encoding="utf-8")
    assert "Name=Vokri\n" in shortcut.read_text(encoding="utf-8")


def test_mac_shortcut_is_executable(tmp_path):
    shortcut = instalar.create_shortcut("darwin", {}, tmp_path, tmp_path / "programa")
    assert shortcut == tmp_path / "Applications/Vokri.command"
    assert shortcut.stat().st_mode & 0o100


def test_shortcut_uses_the_icon_when_the_program_has_one(tmp_path):
    env = {"XDG_DATA_HOME": str(tmp_path / "xdg")}
    program = tmp_path / "programa"
    assert "Icon=" not in instalar.create_shortcut("linux", env, tmp_path, program).read_text(encoding="utf-8")
    icon = program / "src/voice_cloning/ui/marca/voice-cloning.svg"
    icon.parent.mkdir(parents=True)
    icon.write_text("<svg/>")
    assert f"Icon={icon}\n" in instalar.create_shortcut("linux", env, tmp_path, program).read_text(encoding="utf-8")


@pytest.mark.parametrize("script", sorted(Path(__file__).parents[1].glob("src/voice_cloning/motores/motor_*.py")),
                         ids=lambda p: p.stem)
def test_model_packages_do_not_need_git(script):
    block = re.search(r"^# /// script\n(.*?)^# ///$", script.read_text(encoding="utf-8"), re.M | re.S).group(1)
    header = tomllib.loads(re.sub(r"^# ?", "", block, flags=re.M))
    sources = header.get("tool", {}).get("uv", {}).get("sources", {}).values()
    assert not any("git" in source for source in sources if isinstance(source, dict))
    assert not any("git+" in dependency for dependency in header["dependencies"])


def test_chatterbox_replaces_its_own_git_dependency():
    script = Path(__file__).parents[1] / "src/voice_cloning/motores/motor_chatterbox.py"
    assert '"resemble-perth @ https://github.com/' in script.read_text(encoding="utf-8")


@pytest.fixture
def apt(monkeypatch):
    """Linux com apt e sem as duas bibliotecas; devolve os comandos que o instalador rodou."""
    commands = []
    monkeypatch.setattr(instalar.ctypes.util, "find_library", lambda name: None)
    monkeypatch.setattr(instalar.shutil, "which", lambda name: f"/usr/bin/{name}")
    monkeypatch.setattr(instalar.subprocess, "run", lambda command, **_: commands.append(command))
    return commands


def test_installs_the_missing_libraries_only_after_a_yes(apt, monkeypatch):
    monkeypatch.setattr("builtins.input", lambda _: "s")
    instalar.offer_libraries("linux", assume_yes=False)
    assert apt == [["sudo", "apt-get", "install", "-y", "libxcb-cursor0", "libpulse0"]]


@pytest.mark.parametrize("answer", ["", "n"])
def test_does_not_call_sudo_without_a_yes(apt, monkeypatch, answer):
    monkeypatch.setattr("builtins.input", lambda _: answer)
    instalar.offer_libraries("linux", assume_yes=False)
    assert apt == []


def test_does_not_call_sudo_when_not_asking(apt, monkeypatch):
    monkeypatch.setattr("builtins.input", lambda _: pytest.fail("não devia perguntar"))
    instalar.offer_libraries("linux", assume_yes=True)
    instalar.offer_libraries("darwin", assume_yes=False)
    assert apt == []


def test_without_apt_it_only_warns(apt, monkeypatch):
    monkeypatch.setattr(instalar.shutil, "which", lambda name: None)
    monkeypatch.setattr("builtins.input", lambda _: pytest.fail("não devia perguntar"))
    instalar.offer_libraries("linux", assume_yes=False)
    warnings = instalar.missing_requirements("linux")
    assert any("libxcb-cursor0" in w for w in warnings) and not any("git" in w for w in warnings)
