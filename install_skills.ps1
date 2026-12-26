param(
    [string]$TargetRoot = (Join-Path $HOME ".agents\skills")
)

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$SkillsSrc = Join-Path $RepoRoot "skills"

if (-not (Test-Path $TargetRoot)) {
    New-Item -ItemType Directory -Path $TargetRoot -Force | Out-Null
}

Get-ChildItem -Path $SkillsSrc -Directory | ForEach-Object {
    $dest = Join-Path $TargetRoot $_.Name
    if (Test-Path $dest) {
        Remove-Item -Path $dest -Recurse -Force
    }
    Copy-Item -Path $_.FullName -Destination $dest -Recurse -Force
    Write-Host "[OK] Installed skill '$($_.Name)' -> $dest"
}

Write-Host "`nAll GameAnatomy-Studio skills installed. Pair with REA (reverse-engineer-anything) on any machine."
