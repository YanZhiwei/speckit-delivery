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
    [switch]$InitExisting,
    [string]$Root,
    [string]$Specify,
    [string]$Uv
)

$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $false
$core = Join-Path $PSScriptRoot 'bootstrap_sd.py'
$forward = @()
if ($Version) { $forward += @('--version', $Version) }
if ($Integration) { $forward += @('--integration', $Integration) }
if ($Script) { $forward += @('--script', $Script) }
if ($Yes) { $forward += '--yes' }
if ($DryRun) { $forward += '--dry-run' }
if ($NoInit) { $forward += '--no-init' }
if ($InitExisting) { $forward += '--init-existing' }
if ($Root) { $forward += @('--root', $Root) }
if ($Specify) { $forward += @('--specify', $Specify) }
if ($Uv) { $forward += @('--uv', $Uv) }

$probe = 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)'
$candidates = Get-Command python, python3 -All -CommandType Application -ErrorAction SilentlyContinue |
    Select-Object -ExpandProperty Source -Unique
foreach ($candidate in $candidates) {
    # Windows App Execution Aliases can exist without a working Python install.
    if ($candidate -match '[\\/]Microsoft[\\/]WindowsApps[\\/]') { continue }
    try {
        & $candidate -c $probe *> $null
        if ($LASTEXITCODE -ne 0) { continue }
    }
    catch { continue }
    & $candidate $core @forward
    exit $LASTEXITCODE
}

$uvPath = $Uv
if (-not $uvPath) {
    $uvCommand = Get-Command uv -CommandType Application -ErrorAction SilentlyContinue
    if ($uvCommand) { $uvPath = $uvCommand.Source }
}
if ($uvPath) {
    # uv run may download Python. A dry run must not provision an interpreter.
    if ($DryRun) {
        $preview = @($uvPath, 'run', '--python', '3.11', 'python', $core) + $forward
        Write-Host 'No usable Python 3.11+ found. Would run (may download Python):'
        Write-Host ('  & ' + (($preview | ForEach-Object { "'" + $_.Replace("'", "''") + "'" }) -join ' '))
        exit 0
    }
    & $uvPath run --python 3.11 python $core @forward
    exit $LASTEXITCODE
}

Write-Error @'
Bootstrap needs Python 3.11+ or uv.
Install uv first:
  powershell -NoProfile -ExecutionPolicy Bypass -Command "irm https://astral.sh/uv/install.ps1 | iex"
Then rerun this script.
'@
exit 1
