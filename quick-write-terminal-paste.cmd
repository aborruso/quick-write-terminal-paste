@echo off
rem Starts quick-write-terminal-paste.ps1 without a window
start "" conhost.exe --headless powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0quick-write-terminal-paste.ps1"
