# Neuen Zugangscode für die Pferderennen-Seite festlegen. Start: Doppelklick auf code_aendern.cmd
#
# Was passiert: alle verschlüsselten Dateien werden mit dem neuen Code verschlüsselt und hochgeladen, der neue Code wird
# als GitHub-Secret SEITEN_CODE hinterlegt und in zugangscode.txt auf diesem PC gespeichert. Er erscheint nirgends im Klartext.
# Danach müssen alle Freunde (und du) auf der Seite einmal den neuen Code eingeben.
$env:PYTHONUTF8 = "1"
$repo = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $repo
$repoName = "21071961mb-hub/pferderennen-tuerkei"
$datei = Join-Path $repo "zugangscode.txt"
function Ende($text) { Write-Host ""; Write-Host $text; Read-Host "Enter zum Schließen"; exit }
function Lesen($frage) {
    $s = Read-Host $frage -AsSecureString
    $p = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($s)
    try { return [Runtime.InteropServices.Marshal]::PtrToStringBSTR($p).Trim() } finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($p) }
}
if (-not (Test-Path $datei)) { Ende "zugangscode.txt fehlt. Nichts geändert." }
$OutputEncoding = New-Object System.Text.UTF8Encoding $false
gh auth status *> $null
if ($LASTEXITCODE -ne 0) {  # Anmeldung liegt evtl. im Speicherbereich der Claude-App (wie in pruefen_pc.ps1)
    $cfg = Get-ChildItem (Join-Path $env:LOCALAPPDATA "Packages") -Directory -Filter "*Claude*" -ErrorAction SilentlyContinue |
        ForEach-Object { Join-Path $_.FullName "LocalCache\Roaming\GitHub CLI" } | Where-Object { Test-Path (Join-Path $_ "hosts.yml") } | Select-Object -First 1
    if ($cfg) { $env:GH_CONFIG_DIR = $cfg }
    gh auth status *> $null
}
if ($LASTEXITCODE -ne 0) { Ende "GitHub ist auf diesem PC nicht angemeldet (gh auth login). Nichts geändert." }

Write-Host "Neuer Zugangscode: mindestens 12 Zeichen. Gut sind z. B. vier zufällige Wörter mit Bindestrich."
$neu = Lesen "Neuer Code"
if ($neu.Length -lt 12) { Ende "Zu kurz. Nichts geändert." }
if ($neu -notmatch "^[\x21-\x7E]+$") { Ende "Bitte nur Buchstaben ohne Umlaute, Ziffern und Zeichen wie - verwenden, keine Leerzeichen. Nichts geändert." }
if ($neu -cne (Lesen "Noch einmal zur Kontrolle")) { Ende "Die beiden Eingaben sind verschieden. Nichts geändert." }

git pull --rebase --autostash -q
if ($LASTEXITCODE -ne 0) { Ende "Der neueste Stand konnte nicht geholt werden. Nichts geändert." }
$env:SEITEN_CODE_ALT = (Get-Content $datei -Raw).Trim()
$env:SEITEN_CODE = $neu
python scripts\seite_bauen.py umschluesseln
$ok = $LASTEXITCODE
Remove-Item Env:SEITEN_CODE_ALT, Env:SEITEN_CODE
if ($ok -ne 0) { Ende "Nichts geändert." }

git add online/inhalt
git commit -q -m "Neuer Zugangscode (alle Dateien neu verschlüsselt)"
git push -q
if ($LASTEXITCODE -ne 0) { git reset -q --soft "HEAD~1"; git reset -q -- online/inhalt; git checkout -q -- online/inhalt; Ende "Hochladen hat nicht geklappt (gerade lief ein anderer Lauf). Nichts geändert, bitte noch einmal starten." }
$neu | gh secret set SEITEN_CODE --repo $repoName
if ($LASTEXITCODE -ne 0) {
    git revert --no-edit HEAD | Out-Null; git push -q
    Ende "Das GitHub-Secret konnte nicht geändert werden. Der alte Code gilt weiter."
}
Set-Content -Path $datei -Value $neu -NoNewline -Encoding UTF8
Ende "Fertig. In 1-2 Minuten gilt der neue Code. Gib ihn deinen Freunden und nur ihnen."
