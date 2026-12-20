# build.ps1 - Komplettes Build-Skript für DistanceMarker-Plus WOT Mod

$SchrittCount = 10

# 1. Unpack latest WOTMOD
Write-Host "`nSchritt [1/$SchrittCount]: Unpack latest WOTMOD"
# Find latest DistanceMarker-Plus*.wotmod in src folder
$srcDir = Join-Path $PSScriptRoot "..\src"
# nach Versionsnummer sortieren, nicht nach Aenderungsdatum (Drive-Sync/Git koennen das Datum verfaelschen)
$latestSrcWotmod = Get-ChildItem -Path $srcDir -Filter "DistanceMarker-Plus_*.wotmod" |
    Where-Object { $_.BaseName -match '^DistanceMarker-Plus_(\d+(\.\d+)*)$' } |
    Sort-Object { [version]($_.BaseName -replace '^DistanceMarker-Plus_', '') } -Descending |
    Select-Object -First 1
if ($null -eq $latestSrcWotmod) {
    Write-Host "[Fehler] Keine DistanceMarker-Plus*.wotmod Datei im src-Ordner gefunden!" -ForegroundColor Red
    exit 1
}
Write-Host "Gefundene DistanceMarker WOTMOD: $($latestSrcWotmod.Name)"
# interim leeren, damit keine Reste aelterer Builds mit ins Paket wandern
$interimDir = Join-Path $PSScriptRoot "..\interim"
if (Test-Path $interimDir) { Remove-Item (Join-Path $interimDir "*") -Recurse -Force }
# "| Out-Null" sorgt dafuer, dass PowerShell auf das GUI-Programm WinRAR wartet
& "C:\Program Files\WinRAR\WinRAR.exe" x -y -ibck $latestSrcWotmod.FullName "${PSScriptRoot}\..\interim\" | Out-Null


# 2. Import AS in SWF
Write-Host "`nSchritt [2/$SchrittCount]: Import AS in SWF"
$origSwf = "${PSScriptRoot}\..\interim\res\gui\flash\DistanceMarkerFlash.swf"
$modSwf = "${PSScriptRoot}\..\interim\res\gui\flash\DistanceMarkerFlash_modified.swf"
if (Test-Path $modSwf) { Remove-Item $modSwf -Force }
& "C:\Program Files (x86)\FFDec\ffdec.bat" -importScript $origSwf $modSwf "${PSScriptRoot}\..\modified\scripts"
# Ohne diese Pruefung wurde frueher still die Original-SWF (ohne Zonenfarben) eingepackt
if (-not (Test-Path $modSwf)) {
    Write-Host "[Fehler] FFDec hat keine modifizierte SWF erzeugt (Compile-Fehler im AS-Code?)" -ForegroundColor Red
    exit 1
}
if ((Get-FileHash $modSwf).Hash -eq (Get-FileHash $origSwf).Hash) {
    Write-Host "[Fehler] Modifizierte SWF ist identisch mit der Original-SWF - Import hat nichts geaendert!" -ForegroundColor Red
    exit 1
}

# 3. Replace SWF in interim
Write-Host "`nSchritt [3/$SchrittCount]: Replace SWF in interim"
# verschieben statt kopieren, sonst wird DistanceMarkerFlash_modified.swf mit eingepackt
Move-Item $modSwf $origSwf -Force

# 4. Compile all Python files in modified/zip/res
Write-Host "`nSchritt [4/$SchrittCount]: Compile all Python files in modified/zip/res"
$compileResult = py -2.7 -m compileall "${PSScriptRoot}\..\modified\zip\res" 2>&1
if ($LASTEXITCODE -ne 0) {
    Write-Host $compileResult
}

# 5. Copy all files from modified/zip/res to interim/res
Write-Host "`nSchritt [5/$SchrittCount]: Copy all compiled files from modified/zip/res to interim/res"
Copy-Item "${PSScriptRoot}\..\modified\zip\res\*" "${PSScriptRoot}\..\interim\res\" -Recurse -Force

# 6. Repack latest DistanceMarker.wotmod
Write-Host "`nSchritt [6/$SchrittCount]: Repack latest DistanceMarker.wotmod"
$oldDir = Get-Location
Set-Location "${PSScriptRoot}\..\interim"
$buildDir = Join-Path $PSScriptRoot "..\build"
$newWotmodName = $latestSrcWotmod.Name
$newWotmodPath = Join-Path $buildDir $newWotmodName
if (-not (Test-Path "meta.xml")) {
    Write-Host "[Fehler] meta.xml fehlt im interim-Ordner - Entpacken in Schritt 1 fehlgeschlagen?" -ForegroundColor Red
    Set-Location $oldDir
    exit 1
}
# altes Archiv loeschen, sonst aktualisiert WinRAR nur und alte Dateien koennen drin bleiben
if (Test-Path $newWotmodPath) { Remove-Item $newWotmodPath -Force }
& "C:\Program Files\WinRAR\WinRAR.exe" a -afzip -m0 -ibck -r $newWotmodPath "meta.xml" "res\" | Out-Null
Set-Location $oldDir
if (-not (Test-Path $newWotmodPath)) {
    Write-Host "[Fehler] WOTMOD wurde nicht erstellt!" -ForegroundColor Red
    exit 1
}

# Copies the new wotmod into $targetDir and removes older DistanceMarker-Plus versions there,
# so the game never loads two versions side by side.
function Install-Wotmod([string]$targetDir) {
    if (-not (Test-Path $targetDir)) {
        New-Item -ItemType Directory -Force $targetDir | Out-Null
    }
    Get-ChildItem -Path $targetDir -Filter "DistanceMarker-Plus_*.wotmod" |
        Where-Object { $_.Name -ne $newWotmodName } |
        ForEach-Object {
            Write-Host "Entferne alte Version $($_.FullName)"
            Remove-Item $_.FullName -Force
        }
    Copy-Item $newWotmodPath $targetDir -Force
}

# 7. Copy latest DistanceMarker.wotmod to Aslain custom mods
# Since the Aslain installer update of 2026-12-18 it reads J:\...\Aslain_custom_mods;
# the old Aslain_Modpack\Custom_mods folder is no longer used by the installer.
Write-Host "`nSchritt [7/$SchrittCount]: Copy latest DistanceMarker.wotmod to Aslain_custom_mods"
Install-Wotmod "J:\Wargaming\World_of_Tanks_EU\Aslain_custom_mods\mods\version"

# 8. Copy latest DistanceMarker.wotmod to latest mods version folder
Write-Host "`nSchritt [8/$SchrittCount]: Copy latest DistanceMarker.wotmod to latest mods version folder"
# Find latest version folder in mods directory
$modsRoot = "J:\Wargaming\World_of_Tanks_EU\mods\"
$latestVersionFolder = Get-ChildItem -Path $modsRoot -Directory | Where-Object { $_.Name -match '^[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+$' } | Sort-Object { [version]$_.Name } -Descending | Select-Object -First 1
if ($null -eq $latestVersionFolder) {
    Write-Host "[Fehler] Kein Versionsordner im mods-Verzeichnis gefunden!" -ForegroundColor Red
    exit 1
}
$modsVersionDir = $latestVersionFolder.FullName
Write-Host "Kopiere $newWotmodName nach $modsVersionDir"
Install-Wotmod $modsVersionDir

# 9. Delete modified SWF
Write-Host "`nSchritt [9/$SchrittCount]: Delete modified SWF"
# wird schon in Schritt 3 verschoben; hier nur noch zur Sicherheit
if (Test-Path $modSwf) { Remove-Item $modSwf -Force }

# 10. Clear python.log
Write-Host "`nSchritt [10/$SchrittCount]: Clear python.log"
$pythonLog = "J:\Wargaming\World_of_Tanks_EU\python.log"
if (Test-Path $pythonLog) {
    Clear-Content $pythonLog
} else {
    Write-Host "python.log nicht gefunden, überspringe Clear-Content."
}

Write-Host ""
Write-Host "=============================="
Write-Host "Build abgeschlossen!"
Write-Host "=============================="
Write-Host ""
