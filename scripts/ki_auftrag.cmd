@echo off
rem ------------------------------------------------------------------
rem  ki_auftrag.cmd  -  Gibt einen Text-/Recherche-Auftrag an Gemini oder Codex
rem  und schreibt die Antwort in eine Datei. Claude prueft die Antwort danach.
rem
rem  Aufruf:   scripts\ki_auftrag.cmd gemini auftrag.txt
rem            scripts\ki_auftrag.cmd codex  auftrag.txt
rem  Ergebnis: %USERPROFILE%\KI-Auftraege\<ki>_<datum-zeit>.md
rem
rem  Regeln (fest eingebaut):
rem   - Die KIs laufen in einem leeren Arbeitsordner AUSSERHALB des Repos.
rem   - Codex: Sandbox "read-only" (darf nichts schreiben, nichts ausfuehren).
rem   - Gemini: Modus "plan" (nur lesen, keine Dateiaenderungen).
rem   - Kein git, kein push. Nur Text-Antwort.
rem ------------------------------------------------------------------
setlocal
set "KI=%~1"
set "AUFTRAG=%~f2"
if "%KI%"=="" goto hilfe
if "%~2"=="" goto hilfe
if not exist "%AUFTRAG%" (echo Auftragsdatei fehlt: %AUFTRAG% & exit /b 2)

set "ZIEL=%USERPROFILE%\KI-Auftraege"
set "ARBEIT=%ZIEL%\arbeitsordner"
if not exist "%ARBEIT%" mkdir "%ARBEIT%"
for /f %%t in ('powershell -NoProfile -Command "Get-Date -Format yyyy-MM-dd_HHmmss"') do set "ZEIT=%%t"
set "AUS=%ZIEL%\%KI%_%ZEIT%.md"
set "REGELN=%ZIEL%\regeln.txt"
> "%REGELN%" echo Du bist Recherche-Helfer. Antworte nur mit Text (Markdown). Aendere keine Dateien, fuehre keine Befehle aus, die etwas veraendern. Nenne zu jeder Aussage die Quelle (URL). Wenn du etwas nicht sicher weisst, schreib "unsicher". Erfinde nichts.

pushd "%ARBEIT%"
if /i "%KI%"=="codex" (
  type "%REGELN%" "%AUFTRAG%" | codex exec --skip-git-repo-check --ephemeral -s read-only -c web_search="live" -C "%ARBEIT%" -o "%AUS%" - > "%ZIEL%\letztes_protokoll.txt" 2>&1
) else if /i "%KI%"=="gemini" (
  type "%REGELN%" "%AUFTRAG%" | gemini --approval-mode plan -o text -p "Bearbeite den Auftrag oben." > "%AUS%" 2> "%ZIEL%\letztes_protokoll.txt"
) else (
  popd & goto hilfe
)
set "RC=%ERRORLEVEL%"
popd
echo Fertig (Code %RC%). Antwort: %AUS%
exit /b %RC%

:hilfe
echo Aufruf: ki_auftrag.cmd gemini^|codex auftrag.txt
exit /b 1
