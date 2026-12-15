@echo off
rem Start Campus Agent API on port 8001
cd /d "%~dp0"
start "campus-agent" powershell -NoExit -Command "cd '%~dp0'; .\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8001"
echo campus-agent starting on http://127.0.0.1:8001
timeout /t 2 >nul
