@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo No se encontro el entorno virtual .venv.
    pause
    exit /b 1
)
if not exist ".env" (
    echo Falta el archivo .env con TELEGRAM_BOT_TOKEN.
    echo Copie .env.example como .env y pegue el token de BotFather.
    pause
    exit /b 1
)
.venv\Scripts\python.exe telegram_bot.py
pause
