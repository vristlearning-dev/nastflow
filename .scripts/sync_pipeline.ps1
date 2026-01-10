param (
    [Parameter(Mandatory=$true)] [string]$SourcePath,
    [Parameter(Mandatory=$true)] [string]$DestPath
)

if (-not (Test-Path $SourcePath)) {
    Write-Error "Error: Source pipeline file not found at '$SourcePath'"
    exit 1
}

$destDir = Split-Path -Path $DestPath -Parent
if (-not (Test-Path $destDir)) {
    New-Item -ItemType Directory -Force -Path $destDir | Out-Null
}

Copy-Item -Path $SourcePath -Destination $DestPath -Force
Write-Host "Successfully synced: $SourcePath -> $DestPath"
