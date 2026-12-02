@echo off
cd /d "%~dp0"
where ffmpeg >nul 2>nul
if errorlevel 1 (
 echo Please install FFmpeg and reopen the terminal.
 pause
 exit /b 1
)
py -3.12 production_studio.py
if errorlevel 1 pause
