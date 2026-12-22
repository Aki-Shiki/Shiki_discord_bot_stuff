@echo off
chcp 65001 >nul
cd /d "%~dp0"
title Chappie + Gemini Setup
where py >nul 2>nul
if errorlevel 1 (echo Python Launcher not found. Install Python 3.11+ with PATH enabled.& pause& exit /b 1)
if not exist ".venv\Scripts\python.exe" py -3 -m venv .venv
".venv\Scripts\python.exe" -m pip install --upgrade pip
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if not exist ".env" copy ".env.example" ".env" >nul
echo Setup complete. Edit .env before starting the bots.
pause
