# Development-only GitHub CLI access through an existing Git Credential Manager login.
# No credentials are persisted or printed. This script is excluded from the Docker image.
param(
    [Parameter(Mandatory = $true)] [string] $Account,
    [Parameter(Mandatory = $true)] [string[]] $GhArgs
)
$ErrorActionPreference = 'Stop'
$taskRoot = Split-Path -Parent $PSScriptRoot
$ghExecutable = Join-Path $taskRoot '.tools/github-cli/bin/gh.exe'
if (-not (Test-Path -LiteralPath $ghExecutable)) {
    throw 'Workspace GitHub CLI is missing; use the official release or an installed gh CLI.'
}
$previousToken = [Environment]::GetEnvironmentVariable('GH_TOKEN', 'Process')
$previousGcm = [Environment]::GetEnvironmentVariable('GCM_INTERACTIVE', 'Process')
$previousPrompt = [Environment]::GetEnvironmentVariable('GIT_TERMINAL_PROMPT', 'Process')
try {
    $env:GCM_INTERACTIVE = 'never'
    $env:GIT_TERMINAL_PROMPT = '0'
    $credentialInput = @('protocol=https', 'host=github.com', "username=$Account", '', '') -join [Environment]::NewLine
    $credentialLines = $credentialInput | git credential fill
    if ($LASTEXITCODE -ne 0) { throw 'Existing GitHub authentication is unavailable; sign in through a trusted GitHub flow.' }
    $credentialMap = @{}
    foreach ($line in $credentialLines) {
        $parts = $line -split '=', 2
        if ($parts.Count -eq 2) { $credentialMap[$parts[0]] = $parts[1] }
    }
    if (-not $credentialMap['password']) { throw 'Git Credential Manager returned no usable GitHub credential.' }
    $env:GH_TOKEN = $credentialMap['password']
    & $ghExecutable @GhArgs
    $githubExitCode = $LASTEXITCODE
} finally {
    [Environment]::SetEnvironmentVariable('GH_TOKEN', $previousToken, 'Process')
    [Environment]::SetEnvironmentVariable('GCM_INTERACTIVE', $previousGcm, 'Process')
    [Environment]::SetEnvironmentVariable('GIT_TERMINAL_PROMPT', $previousPrompt, 'Process')
    $credentialLines = $null
    $credentialMap = $null
}
exit $githubExitCode
