@echo off
rem Windows: dois cliques. Garante o uv e chama o instalador.
chcp 65001 >nul
set PYTHONUTF8=1
cd /d "%~dp0"
set "PATH=%PATH%;%USERPROFILE%\.local\bin"
where uv >nul 2>nul
if not errorlevel 1 goto install
set /p answer="O instalador precisa do uv (https://docs.astral.sh/uv/). Instalar agora? [s/N] "
if /i not "%answer%"=="s" goto end
powershell -NoProfile -ExecutionPolicy ByPass -Command "irm https://astral.sh/uv/install.ps1 | iex"
:install
uv run --no-project --python 3.11 instalar.py %*
:end
pause
