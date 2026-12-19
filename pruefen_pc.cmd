@echo off
rem Doppelklick: Türkei-Rennen mit der 2. Quelle (bayganyan.com) gegenprüfen und hochladen
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0pruefen_pc.ps1" %*
