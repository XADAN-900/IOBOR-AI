# IOBOR AI installer for Windows (PowerShell)
#   irm <site>/install.ps1 | iex
# Optional: $env:IOBOR_URL = "<site>"  (where iobor.zip is downloaded from)
$ErrorActionPreference = 'Stop'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

$DefaultUrl = "https://raw.githubusercontent.com/XADAN-900/IOBOR-AI/main"
$Base = if ($env:IOBOR_URL) { $env:IOBOR_URL } else { $DefaultUrl }
$Base = $Base.TrimEnd('/')
$LocalZip = $null
if ($env:IOBOR_ZIP) { $LocalZip = $env:IOBOR_ZIP }
elseif ($PSScriptRoot -and (Test-Path (Join-Path $PSScriptRoot "iobor.zip"))) { $LocalZip = Join-Path $PSScriptRoot "iobor.zip" }
if (-not $Base -and -not $LocalZip) { Write-Host "IOBOR AI: put iobor.zip next to install.ps1, or use the command from the download page." -ForegroundColor Red; return }

$Home_ = if ($env:IOBOR_HOME) { $env:IOBOR_HOME } else { Join-Path $env:LOCALAPPDATA "IOBOR AI" }
$App = Join-Path $Home_ "app"
Write-Host ""
Write-Host "  IOBOR AI installer" -ForegroundColor Cyan
Write-Host "  ------------------" -ForegroundColor DarkCyan

Write-Host "  Downloading..." -ForegroundColor Cyan
$Tmp = Join-Path $env:TEMP "iobor_$([guid]::NewGuid().ToString('N')).zip"
if ($LocalZip) { Copy-Item $LocalZip $Tmp -Force } else { Invoke-WebRequest -Uri "$Base/iobor.zip" -OutFile $Tmp -UseBasicParsing }
New-Item -ItemType Directory -Force -Path $App | Out-Null
Expand-Archive -Path $Tmp -DestinationPath $App -Force   # keeps .venv and your data on updates
Remove-Item $Tmp -Force -ErrorAction SilentlyContinue

# `iobor` command (new terminals)
$Bin = Join-Path $Home_ "bin"
New-Item -ItemType Directory -Force -Path $Bin | Out-Null
Set-Content -Path (Join-Path $Bin "iobor.cmd") -Encoding ASCII -Value "@echo off`r`ncall `"$App\IOBOR.bat`" %*"
$UserPath = [Environment]::GetEnvironmentVariable("Path", "User")
if (($UserPath -split ';') -notcontains $Bin) {
    [Environment]::SetEnvironmentVariable("Path", ($UserPath.TrimEnd(';') + ";" + $Bin), "User")
}

# Desktop + Start menu shortcuts with the logo
$Icon = Join-Path $App "assets\iobor.ico"
$Sh = New-Object -ComObject WScript.Shell
foreach ($dir in @([Environment]::GetFolderPath("Desktop"), (Join-Path $env:APPDATA "Microsoft\Windows\Start Menu\Programs"))) {
    if (-not (Test-Path $dir)) { continue }
    $L = $Sh.CreateShortcut((Join-Path $dir "IOBOR AI.lnk"))
    $L.TargetPath = Join-Path $App "IOBOR.bat"
    $L.WorkingDirectory = $App
    $L.IconLocation = "$Icon,0"
    $L.Description = "IOBOR AI - AI that thinks by moonlight"
    $L.Save()
}
Write-Host "  Desktop icon created: IOBOR AI" -ForegroundColor Cyan
if ($env:IOBOR_NO_START) { Write-Host "  Installed. Type: iobor" -ForegroundColor Cyan; return }
Write-Host "  Installed. Starting IOBOR AI..." -ForegroundColor Cyan
Write-Host ""
Set-Location $App
& (Join-Path $App "IOBOR.bat")
