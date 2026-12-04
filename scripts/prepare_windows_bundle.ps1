$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"
$RepoRoot = Split-Path -Parent $PSScriptRoot
$VendorRoot = Join-Path $RepoRoot "vendor"
$ModelsRoot = Join-Path $VendorRoot "models"
$TessOut = Join-Path $VendorRoot "tesseract"
$LicenseRoot = Join-Path $VendorRoot "THIRD_PARTY_LICENSES"
$TempRoot = Join-Path $env:TEMP "jarvis-pro-bundle"
New-Item -ItemType Directory -Force -Path $ModelsRoot, $TessOut, $LicenseRoot, $TempRoot | Out-Null

function Download-File([string]$Url, [string]$Destination) {
    Write-Host "Downloading $Url"
    Invoke-WebRequest -Uri $Url -OutFile $Destination -UseBasicParsing
    if (!(Test-Path $Destination) -or (Get-Item $Destination).Length -lt 1024) {
        throw "Download is missing or unexpectedly small: $Destination"
    }
}
function Install-VoskModel([string]$ModelName, [string]$Url) {
    $Archive = Join-Path $TempRoot ($ModelName + ".zip")
    $Extract = Join-Path $TempRoot ($ModelName + "-extract")
    if (Test-Path $Extract) { Remove-Item $Extract -Recurse -Force }
    Download-File $Url $Archive
    if ((Get-Item $Archive).Length -lt 10MB) { throw "Vosk archive is too small: $ModelName" }
    Expand-Archive -Path $Archive -DestinationPath $Extract -Force
    $Source = Join-Path $Extract $ModelName
    if (!(Test-Path (Join-Path $Source "am\final.mdl"))) { throw "Vosk model structure check failed: $ModelName" }
    $Destination = Join-Path $ModelsRoot $ModelName
    if (Test-Path $Destination) { Remove-Item $Destination -Recurse -Force }
    Move-Item -Path $Source -Destination $Destination
    Write-Host "Validated Vosk model: $ModelName"
}

Install-VoskModel "vosk-model-small-hi-0.22" "https://alphacephei.com/vosk/models/vosk-model-small-hi-0.22.zip"
Install-VoskModel "vosk-model-small-en-us-0.15" "https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip"

$Installer = Join-Path $TempRoot "tesseract-ocr-w64-setup-5.5.3.20260724.exe"
$InstallerUrl = "https://github.com/tesseract-ocr/tesseract/releases/download/5.5.3/tesseract-ocr-w64-setup-5.5.3.20260724.exe"
$ExpectedSha = "BEE9E3434BD94FD65387D9BE28CD467A41F61B1275383B55B0F59A1331270AE4"
Download-File $InstallerUrl $Installer
$ActualSha = (Get-FileHash -Path $Installer -Algorithm SHA256).Hash
if ($ActualSha -ne $ExpectedSha) { throw "Tesseract installer SHA-256 mismatch." }
$Install = Start-Process -FilePath $Installer -ArgumentList "/S" -Wait -PassThru
if ($Install.ExitCode -notin @(0, 3010)) { throw "Tesseract installer failed with exit code $($Install.ExitCode)" }

$InstalledRoot = Join-Path $env:ProgramFiles "Tesseract-OCR"
if (!(Test-Path (Join-Path $InstalledRoot "tesseract.exe"))) { throw "Tesseract install directory not found: $InstalledRoot" }
Get-ChildItem -Path $InstalledRoot -File | Copy-Item -Destination $TessOut -Force
foreach ($Dir in @("tessdata", "configs", "tessconfigs")) {
    $SourceDir = Join-Path $InstalledRoot $Dir
    if (Test-Path $SourceDir) { Copy-Item -Path $SourceDir -Destination $TessOut -Recurse -Force }
}
$TessData = Join-Path $TessOut "tessdata"
New-Item -ItemType Directory -Force -Path $TessData | Out-Null

$TessdataCommit = "87416418657359cb625c412a48b6e1d6d41c29bd"
foreach ($Language in @("eng", "hin", "osd")) {
    $Url = "https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/$TessdataCommit/$Language.traineddata"
    $Destination = Join-Path $TessData ($Language + ".traineddata")
    Download-File $Url $Destination
    if ((Get-Item $Destination).Length -lt 100KB) { throw "Tesseract language data failed: $Language" }
}
Download-File "https://www.apache.org/licenses/LICENSE-2.0.txt" (Join-Path $LicenseRoot "Apache-2.0.txt")

$Notice = @'
JARVIS PRO bundled runtime assets
Vosk models: Hindi vosk-model-small-hi-0.22 and English-US vosk-model-small-en-us-0.15 (Apache-2.0), source https://alphacephei.com/vosk/models
Tesseract OCR 5.5.3.20260724 (Apache-2.0), source https://github.com/tesseract-ocr/tesseract
Tesseract eng/hin/osd language data from tessdata_fast (Apache-2.0), pinned commit 87416418657359cb625c412a48b6e1d6d41c29bd
Tesseract installer SHA-256 verified by this script. Full Apache license: THIRD_PARTY_LICENSES/Apache-2.0.txt
'@
Set-Content -Path (Join-Path $VendorRoot "THIRD_PARTY_ASSETS.txt") -Value $Notice -Encoding UTF8

$BundledExe = Join-Path $TessOut "tesseract.exe"
$LangList = & $BundledExe --tessdata-dir $TessData --list-langs 2>&1 | Out-String
if ($LASTEXITCODE -ne 0 -or $LangList -notmatch "eng" -or $LangList -notmatch "hin" -or $LangList -notmatch "osd") {
    throw ("Bundled Tesseract language check failed: " + $LangList)
}
Write-Host "Bundled Tesseract ready with eng + hin + osd."
