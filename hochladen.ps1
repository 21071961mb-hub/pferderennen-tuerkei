# Türkei-Seite aktualisieren: TJK-Dateien einlesen, Seite verschlüsselt bauen, zu GitHub hochladen.
# Start: Rechtsklick auf diese Datei -> "Mit PowerShell ausführen".
#
# Was passiert:
#  1. Neue TJK-Dateien (Programm-CSV, Ergebnis-PDF) aus deinem Download-Ordner nach eingang\tuerkei holen
#  2. Einlesen und prüfen (bleibt alles auf deinem PC)
#  3. Seite mit deinem Zugangscode verschlüsseln (Ordner online)
#  4. Nur die verschlüsselte Seite zu GitHub hochladen -> nach 1-2 Minuten online
$ErrorActionPreference = "Stop"
$env:PYTHONUTF8 = "1"
$repo = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $repo

# Werkzeug einmalig installieren
python -c "import pdfplumber, cryptography" 2>$null
if ($LASTEXITCODE -ne 0) { Write-Host "Installiere pdfplumber und cryptography ..."; python -m pip install --user pdfplumber cryptography }

# 1. Dateien aus dem Download-Ordner holen
$ziel = Join-Path $repo "eingang\tuerkei"
$downloads = Join-Path $env:USERPROFILE "Downloads"
Get-ChildItem $downloads -File | Where-Object { $_.Name -match "GunlukYaris(Programi|Sonuclari).*\.(csv|pdf)$" } | ForEach-Object {
    Move-Item $_.FullName (Join-Path $ziel $_.Name) -Force
    Write-Host "Übernommen:" $_.Name
}

# 2. Einlesen und prüfen
python scripts\import_tjk.py
python scripts\pruefen.py
if ($LASTEXITCODE -ne 0) { Write-Host "Prüfung mit Fehlern, nichts hochgeladen."; Read-Host "Enter zum Schließen"; exit 1 }

# Neuesten Stand von GitHub holen (dort kommt alle 3 Stunden Deutschland dazu)
git pull --rebase

# 3. Zugangscode (wird nur auf diesem PC in zugangscode.txt gespeichert, nie hochgeladen)
$codeDatei = Join-Path $repo "zugangscode.txt"
if (-not (Test-Path $codeDatei)) {
    $c = Read-Host "Zugangscode für die Seite festlegen (den gibst du deinen Freunden)"
    Set-Content -Path $codeDatei -Value $c -NoNewline -Encoding UTF8
}
$env:SEITEN_CODE = (Get-Content $codeDatei -Raw).Trim()
python scripts\seite_bauen.py online
$ok = $LASTEXITCODE
Remove-Item Env:SEITEN_CODE
if ($ok -ne 0) { Write-Host "Seite konnte nicht gebaut werden."; Read-Host "Enter zum Schließen"; exit 1 }

# Lokale Ansicht ohne Code (nur für dich): _site\index.html
python scripts\seite_bauen.py | Out-Null

# 4. Hochladen (nur der Ordner online)
git add online
git commit -m "Türkei-Seite aktualisiert"
git pull --rebase
git push
Write-Host ""
Write-Host "Fertig. Die Seite ist in 1-2 Minuten online."
Write-Host "Ohne Code auf dem PC ansehen: _site\index.html"
Read-Host "Enter zum Schließen"
