@echo off
rem Doppelklick: startet hochladen.ps1 (Windows blockiert den Rechtsklick-Start von Skripten)
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0hochladen.ps1"
