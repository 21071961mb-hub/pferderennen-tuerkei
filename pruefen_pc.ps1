# Türkei-Rennen mit der 2. Quelle (bayganyan.com) gegenprüfen: ✓/⚠ je Koşu, AGF.
# Warum auf dem PC? bayganyan.com sperrt GitHub (Rechenzentrum, HTTP 403); vom PC aus geht es.
# Schreibt NUR online/inhalt/pruef.bin (GitHub fasst diese Datei nie an -> keine Konflikte) und lädt sie hoch.
# Start: Doppelklick auf pruefen_pc.cmd. Mit "-still" ohne Warten am Ende (für die Aufgabenplanung).
param([switch]$still)
$env:PYTHONUTF8 = "1"
$repo = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $repo
if ($still) {
    # Aufgabenplanung: nie auf eine (unsichtbare) Eingabe warten, alles ins Protokoll schreiben
    $env:GIT_TERMINAL_PROMPT = "0"
    $env:GCM_INTERACTIVE = "never"
    $log = Join-Path $env:LOCALAPPDATA "Pferderennen\abgleich.log"
    New-Item -ItemType Directory -Force (Split-Path $log) | Out-Null
    if ((Test-Path $log) -and (Get-Item $log).Length -gt 1MB) { Remove-Item $log }
    Start-Transcript -Path $log -Append | Out-Null
    # gh-Anmeldung liegt evtl. nur im Speicherbereich der Claude-App (Store-App) -> diesen Ordner mitbenutzen
    gh auth status *> $null
    if ($LASTEXITCODE -ne 0) {
        $cfg = Get-ChildItem (Join-Path $env:LOCALAPPDATA "Packages") -Directory -Filter "*Claude*" -ErrorAction SilentlyContinue |
            ForEach-Object { Join-Path $_.FullName "LocalCache\Roaming\GitHub CLI" } | Where-Object { Test-Path (Join-Path $_ "hosts.yml") } | Select-Object -First 1
        if ($cfg) { $env:GH_CONFIG_DIR = $cfg }
    }
    gh auth status 2>&1 | Select-Object -First 2
}
$codeDatei = Join-Path $repo "zugangscode.txt"
if (-not (Test-Path $codeDatei)) { Write-Host "zugangscode.txt fehlt (erst hochladen.cmd einmal starten)."; if (-not $still) { Read-Host "Enter zum Schließen" }; exit 1 }
git pull --rebase --autostash -q
$env:SEITEN_CODE = (Get-Content $codeDatei -Raw).Trim()
python scripts\tr_check.py --pc online\inhalt\pruef.bin
$ok = $LASTEXITCODE
Remove-Item Env:SEITEN_CODE
if ($ok -eq 0) {
    git add online/inhalt/pruef.bin
    git diff --cached --quiet
    if ($LASTEXITCODE -ne 0) {
        git commit -q -m "Gegenprüfung Türkei (2. Quelle, vom PC)"
        for ($i = 1; $i -le 4; $i++) { git pull --rebase --autostash -q; git push -q; if ($LASTEXITCODE -eq 0) { break }; Start-Sleep -Seconds (5 * $i) }
        Write-Host "Hochgeladen. In 1-2 Minuten online."
    } else { Write-Host "Keine Änderung." }
}
if (-not $still) { Read-Host "Enter zum Schließen" }
if ($still) { Stop-Transcript | Out-Null }
