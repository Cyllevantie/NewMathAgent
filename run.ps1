param([Parameter(ValueFromRemainingArguments = $true)][string[]]$LaunchArgs)
$ErrorActionPreference = 'Stop'
$env:PYTHONUTF8 = '1'

$root = $PSScriptRoot
$launch = Join-Path $root 'runtime\launch.py'
if (-not (Test-Path -LiteralPath $launch -PathType Leaf)) {
    throw 'Missing runtime\launch.py.'
}

$candidates = @(
    (Join-Path $root '.venv\Scripts\python.exe'),
    $(if ($env:CONDA_PREFIX) { Join-Path $env:CONDA_PREFIX 'python.exe' })
)

$condaEnvTxt = Join-Path $env:USERPROFILE '.conda\environments.txt'
if (Test-Path -LiteralPath $condaEnvTxt -PathType Leaf) {
    foreach ($line in (Get-Content -LiteralPath $condaEnvTxt -ErrorAction SilentlyContinue)) {
        $trimmed = $line.Trim()
        if ($trimmed -and ((Split-Path -Leaf $trimmed) -ieq 'NewMathAgent')) {
            $candidates += (Join-Path $trimmed 'python.exe')
        }
    }
}

$candidates += @(
    (Join-Path $env:USERPROFILE 'miniconda3\envs\NewMathAgent\python.exe'),
    (Join-Path $env:USERPROFILE 'anaconda3\envs\NewMathAgent\python.exe'),
    (Join-Path $env:USERPROFILE 'miniforge3\envs\NewMathAgent\python.exe'),
    (Join-Path $env:USERPROFILE 'mambaforge\envs\NewMathAgent\python.exe')
)

$py = $null
$pyPrefixArgs = @()
foreach ($c in $candidates) {
    if ($c -and ($c -notlike '*\WindowsApps\python*.exe') -and (Test-Path -LiteralPath $c -PathType Leaf)) {
        $py = $c
        break
    }
}
if (-not $py) {
    $pyLauncher = Get-Command py -ErrorAction SilentlyContinue
    if ($pyLauncher) {
        $py = $pyLauncher.Source
        $pyPrefixArgs = @('-3')
    }
}
if (-not $py) {
    $cmds = Get-Command python -All -ErrorAction SilentlyContinue
    foreach ($cmd in $cmds) {
        if ($cmd.Source -and ($cmd.Source -notlike '*\WindowsApps\python*.exe')) {
            $py = $cmd.Source
            break
        }
    }
}
if (-not $py) {
    throw 'No Python interpreter found. Activate your Python 3.11+ environment or create .venv.'
}

Push-Location $root
try {
    & $py @pyPrefixArgs $launch @LaunchArgs
    exit $LASTEXITCODE
} finally {
    Pop-Location
}
