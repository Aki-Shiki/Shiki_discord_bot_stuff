@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (echo Run setup.bat first.& pause& exit /b 1)
start "Chappie Bot" cmd /k ""%~dp0start_chappie.bat""
start "Gemini Bot" cmd /k ""%~dp0start_gemini.bat""
