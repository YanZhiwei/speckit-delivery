#Requires -Version 7.0
<#
Guided Spec Kit + speckit-delivery bootstrap for Windows.
Every install command is printed and requires confirmation unless -Yes is passed.

Usage:
  pwsh -NoProfile -File scripts/bootstrap-sd.ps1 -Integration opencode
  pwsh -NoProfile -File scripts/bootstrap-sd.ps1 -Yes
  pwsh -NoProfile -File scripts/bootstrap-sd.ps1 -DryRun
#>
[CmdletBinding()]
param(
    [string]$Version,
    [ValidateSet("codex", "claude", "opencode", "copilot", "gemini", "cursor-agent", "generic")]
    [string]$Integration,
    [ValidateSet("sh", "ps")]
    [string]$Script,
    [switch]$Yes,
    [switch]$DryRun,
    [switch]$NoInit,
    [string]$Root,
    [string]$Specify,
    [string]$Uv
)

$ErrorActionPreference = 'Stop'
$core = Join-Path $PSScriptRoot 'bootstrap_sd.py'
$forward = @()
if ($Version) { $forward += @('--version', $Version) }
if ($Integration) { $forward += @('--integration', $Integration) }
if ($Script) { $forward += @('--script', $Script) }
if ($Yes) { $forward += '--yes' }
if ($DryRun) { $forward += '--dry-run' }
if ($NoInit) { $forward += '--no-init' }
if ($Root) { $forward += @('--root', $Root) }
if ($Specify) { $forward += @('--specify', $Specify) }
if ($Uv) { $forward += @('--uv', $Uv) }

$python = Get-Command python -ErrorAction SilentlyContinue
if (-not $python) {
    $python = Get-Command python3 -ErrorAction SilentlyContinue
}
if ($python) {
    & $python.Source $core @forward
    exit $LASTEXITCODE
}

$uv = Get-Command uv -ErrorAction SilentlyContinue
if ($uv) {
    & $uv.Source run --python 3.11 python $core @forward
    exit $LASTEXITCODE
}

Write-Error @'
Bootstrap needs Python 3.11+ or uv.
Install uv first:
  powershell -NoProfile -ExecutionPolicy Bypass -Command "irm https://astral.sh/uv/install.ps1 | iex"
Then rerun this script.
'@
exit 1
