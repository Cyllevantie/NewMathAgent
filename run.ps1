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
    'E:\miniconda3\envs\NewMathAgent\python.exe',
    (Join-Path $env:USERPROFILE 'miniconda3\envs\NewMathAgent\python.exe'),
    (Join-Path $env:USERPROFILE 'anaconda3\envs\NewMathAgent\python.exe')
)

$py = $null
foreach ($c in $candidates) {
    if ($c -and (Test-Path -LiteralPath $c -PathType Leaf)) {
        $py = $c
        break
    }
}
if (-not $py) {
    $cmd = Get-Command python -ErrorAction SilentlyContinue
    if ($cmd) { $py = $cmd.Source }
}
if (-not $py) {
    throw 'No Python interpreter found. Activate your Python 3.10+ environment or create .venv.'
}

Push-Location $root
try {
    & $py $launch @LaunchArgs
    exit $LASTEXITCODE
} finally {
    Pop-Location
}
