# Retireconomist Installer for Windows
# Usage: irm https://raw.githubusercontent.com/retireconomist/retireconomist/main/install.ps1 | iex

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$Repo    = 'retireconomist/retireconomist'
$AppName = 'retireconomist'
$InstallDir = Join-Path $env:LOCALAPPDATA 'retireconomist'

function Write-Status($msg) { Write-Host "  $msg" -ForegroundColor Cyan }
function Write-Success($msg) { Write-Host "  $msg" -ForegroundColor Green }
function Write-Fail($msg)    { Write-Host "  $msg" -ForegroundColor Red }

Write-Host ""
Write-Host "Retireconomist Installer" -ForegroundColor White
Write-Host "========================" -ForegroundColor DarkGray
Write-Host ""

# --- PowerShell version check ---
if ($PSVersionTable.PSVersion.Major -lt 5) {
    Write-Fail "PowerShell 5.0 or later is required (found $($PSVersionTable.PSVersion))."
    exit 1
}

# --- Detect OS architecture ---
$arch = if ([Environment]::Is64BitOperatingSystem) { 'x64' } else { 'x86' }
Write-Status "Detected architecture: $arch"

# --- Fetch latest release from GitHub ---
Write-Status "Fetching latest release..."
try {
    $releaseUrl = "https://api.github.com/repos/$Repo/releases/latest"
    $release    = Invoke-RestMethod -Uri $releaseUrl -UseBasicParsing
} catch {
    Write-Fail "Failed to fetch release info: $_"
    exit 1
}

$version = $release.tag_name
Write-Status "Latest version: $version"

# --- Find the Windows asset ---
$assetPattern = "*windows*$arch*.zip"
$asset = $release.assets | Where-Object { $_.name -like $assetPattern } | Select-Object -First 1

if (-not $asset) {
    # Fallback: look for any zip
    $asset = $release.assets | Where-Object { $_.name -like '*.zip' } | Select-Object -First 1
}

if (-not $asset) {
    Write-Fail "No suitable Windows release asset found for version $version."
    Write-Fail "Available assets:"
    $release.assets | ForEach-Object { Write-Fail "  - $($_.name)" }
    exit 1
}

Write-Status "Downloading $($asset.name)..."

# --- Download ---
$tmpDir  = Join-Path $env:TEMP "retireconomist-install-$version"
$zipPath = Join-Path $tmpDir $asset.name

if (Test-Path $tmpDir) { Remove-Item $tmpDir -Recurse -Force }
New-Item -ItemType Directory -Path $tmpDir | Out-Null

try {
    Invoke-WebRequest -Uri $asset.browser_download_url -OutFile $zipPath -UseBasicParsing
} catch {
    Write-Fail "Download failed: $_"
    Remove-Item $tmpDir -Recurse -Force -ErrorAction SilentlyContinue
    exit 1
}

# --- Extract ---
Write-Status "Extracting..."
try {
    Expand-Archive -Path $zipPath -DestinationPath $tmpDir -Force
} catch {
    Write-Fail "Extraction failed: $_"
    Remove-Item $tmpDir -Recurse -Force -ErrorAction SilentlyContinue
    exit 1
}

# --- Install ---
Write-Status "Installing to $InstallDir..."
if (Test-Path $InstallDir) { Remove-Item $InstallDir -Recurse -Force }
New-Item -ItemType Directory -Path $InstallDir | Out-Null

# Copy everything except the zip itself
Get-ChildItem $tmpDir -Exclude '*.zip' | Copy-Item -Destination $InstallDir -Recurse -Force

# --- Add to PATH ---
$userPath = [Environment]::GetEnvironmentVariable('PATH', 'User')
if ($userPath -notlike "*$InstallDir*") {
    Write-Status "Adding $InstallDir to your PATH..."
    [Environment]::SetEnvironmentVariable('PATH', "$userPath;$InstallDir", 'User')
    $env:PATH += ";$InstallDir"
}

# --- Cleanup ---
Remove-Item $tmpDir -Recurse -Force -ErrorAction SilentlyContinue

# --- Verify ---
$exe = Get-Command $AppName -ErrorAction SilentlyContinue
if ($exe) {
    Write-Host ""
    Write-Success "Retireconomist $version installed successfully!"
    Write-Success "Run '$AppName' to get started."
} else {
    Write-Host ""
    Write-Success "Retireconomist $version installed to $InstallDir"
    Write-Host ""
    Write-Host "  Restart your terminal and run '$AppName' to get started." -ForegroundColor Yellow
}

Write-Host ""
