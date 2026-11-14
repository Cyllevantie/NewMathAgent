param([Parameter(ValueFromRemainingArguments=$true)][string[]]$PythonArgs)
$ErrorActionPreference = 'Stop'
# Missing config must fail with the *useful* message, not Get-Content's "Cannot find path":
# on a fresh machine the file is absent, and this script's own hint below is written for
# exactly that case -- but before the guard it was unreachable. Template ships next to it.
# ASCII only: Windows PowerShell 5.1 reads .ps1 as ANSI/GBK, non-ASCII breaks parsing.
$configPath = Join-Path $PSScriptRoot 'config/runtime.local.json'
if (-not (Test-Path -LiteralPath $configPath -PathType Leaf)) {
    throw ('Missing config/runtime.local.json. Copy config/runtime.local.json.example to ' +
           'config/runtime.local.json and fill in "python" + "tool_directories" ' +
           '(see docs/ENVIRONMENT.md).')
}
$runtimeConfig = Get-Content -LiteralPath $configPath -Raw | ConvertFrom-Json
$projectPython = $runtimeConfig.python
if (-not (Test-Path -LiteralPath $projectPython -PathType Leaf)) {
    throw 'Project Python not found. See docs/ENVIRONMENT.md and config/runtime.local.json.'
}
if (-not $PythonArgs) { $PythonArgs = @('runtime/doctor.py') }
$previousPath = $env:PATH
$previousVenv = $env:VIRTUAL_ENV
$projectPythonDir = Split-Path $projectPython -Parent
# VIRTUAL_ENV is the environment root, not its Scripts/bin directory.  bootstrap.py
# writes .venv\Scripts\python.exe on Windows; conda envs keep python.exe at the root.
$projectVenv = $projectPythonDir
if ((Split-Path $projectPythonDir -Leaf) -in @('Scripts', 'bin')) {
    $projectVenv = Split-Path $projectPythonDir -Parent
}
$env:VIRTUAL_ENV = $projectVenv
$toolDirectories = @($runtimeConfig.tool_directories | Where-Object { Test-Path -LiteralPath $_ -PathType Container })
# Git for Windows puts only Git\cmd on PATH, while writing_check.sh needs bash.exe
# from Git\bin (or Git\usr\bin).  If bash is already reachable, keep that one;
# otherwise add the first standard install we find.
$gitBashDirs = @()
if (-not (Get-Command bash -ErrorAction SilentlyContinue)) {
    foreach ($root in @($env:ProgramFiles, ${env:ProgramFiles(x86)}, $env:LOCALAPPDATA)) {
        if (-not $root) { continue }
        foreach ($rel in @('Git\bin', 'Git\usr\bin', 'Programs\Git\bin')) {
            $candidate = Join-Path $root $rel
            if ((Test-Path -LiteralPath (Join-Path $candidate 'bash.exe') -PathType Leaf) -and
                ($gitBashDirs -notcontains $candidate)) {
                $gitBashDirs += $candidate
            }
        }
    }
}
if ($gitBashDirs.Count -gt 0) { $toolDirectories = @($gitBashDirs[0]) + $toolDirectories }
$env:PATH = (@($projectPythonDir) + $toolDirectories + @($env:PATH)) -join [IO.Path]::PathSeparator
Push-Location $PSScriptRoot
try {
    & $projectPython @PythonArgs
    $resultCode = $LASTEXITCODE
} finally {
    Pop-Location
    $env:PATH = $previousPath
    $env:VIRTUAL_ENV = $previousVenv
}
exit $resultCode
