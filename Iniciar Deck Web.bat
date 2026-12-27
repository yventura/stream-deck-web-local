@echo off
chcp 65001 >nul
title Deck Web - Agente
cd /d "%~dp0agent"

echo ============================================================
echo   DECK WEB - subindo o agente...
echo   (Python 3.14 ja instalado neste PC)
echo ============================================================
echo.

start "" /min cmd /c "timeout /t 2 /nobreak >nul && start http://localhost:8765/parear"

python agent.py
if errorlevel 1 (
  echo.
  echo O agente fechou com erro. Veja a mensagem acima.
  pause
)
