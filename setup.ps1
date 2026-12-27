# Run from a trusted checkout. This only prints settings and tests local stdio.
param([string]$NodePath, [string]$CliPath)
$ErrorActionPreference = 'Stop'
$relative = 'node_modules\@tencent-ai\codebuddy-code\bin\codebuddy'
if (!$NodePath) {
    $versions = Join-Path $HOME '.workbuddy\binaries\node\versions'
    $dirs = Get-ChildItem -LiteralPath $versions -Directory -ErrorAction SilentlyContinue |
        Sort-Object LastWriteTime -Descending
    foreach ($dir in $dirs) {
        $candidate = Join-Path $dir.FullName 'node.exe'
        if ((Test-Path -LiteralPath $candidate) -and (Test-Path -LiteralPath (Join-Path $dir.FullName $relative))) {
            $NodePath = $candidate
            break
        }
    }
}
if (!$NodePath) { $NodePath = (Get-Command node.exe -CommandType Application).Source }
$node = (Resolve-Path -LiteralPath $NodePath).Path
if (!$CliPath) { $CliPath = Join-Path (Split-Path $node) $relative }
if (!(Test-Path -LiteralPath $CliPath -PathType Leaf)) {
    throw 'CodeBuddy CLI not found. Supply -NodePath and -CliPath (absolute JavaScript entry point).'
}
$cli = (Resolve-Path -LiteralPath $CliPath).Path
$server = Join-Path $PSScriptRoot 'server.cjs'
$previous = $env:CODEBUDDY_CLI
try {
    $env:CODEBUDDY_CLI = $cli
    $request = '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"check_codebuddy","arguments":{"model":false}}}'
    $response = $request | & $node $server | ConvertFrom-Json
    if ($LASTEXITCODE -ne 0 -or $response.result.content[0].text -notmatch 'LOCAL_OK MODEL_NOT_RUN') {
        throw 'Local check failed'
    }
    Write-Host $response.result.content[0].text
    Write-Host "Name: codebuddy-local"
    Write-Host "Type: STDIO"
    Write-Host "Command: $node"
    Write-Host "Argument (one row): $server"
    Write-Host "Environment: CODEBUDDY_CLI=$cli"
    Write-Host "Working directory: $PSScriptRoot"
} finally { $env:CODEBUDDY_CLI = $previous }
