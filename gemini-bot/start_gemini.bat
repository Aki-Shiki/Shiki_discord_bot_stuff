@echo off
chcp 65001 >nul
cd /d "%~dp0"
title Gemini Bot
".venv\Scripts\python.exe" run_bot.py gemini
echo Gemini stopped.
pause
