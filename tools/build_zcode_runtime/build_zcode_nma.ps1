# Build the pinned command-line runtime and verify its usage reporting.
param(
    [string]$BuildRoot = (Join-Path ([System.IO.Path]::GetTempPath()) ("NewMathAgent-build-" + [guid]::NewGuid().ToString("N"))),
    [string]$CommitSha = "82a618d43999f50b22115cfba5d602ec2c6b9e8b",
    [string]$Registry = "https://registry.npmmirror.com",
    [string]$RuntimeOut = (Join-Path $PSScriptRoot "..\..\runtime\zcode-custom")
)

$ErrorActionPreference = "Stop"
$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$PatchDir = Join-Path $PSScriptRoot "patches"
$VendorSource = (Resolve-Path (Join-Path $RepoRoot "vendor\zcode")).Path
& node.exe (Join-Path $PSScriptRoot "verify_zcode_source.mjs") verify $VendorSource $CommitSha
if ($LASTEXITCODE -ne 0) { throw "Vendored source contents do not match the locked commit" }
$RepoFullPath = [System.IO.Path]::GetFullPath($RepoRoot).TrimEnd([System.IO.Path]::DirectorySeparatorChar)
$SystemTempPath = [System.IO.Path]::GetTempPath()
$SystemTempPrefix = [System.IO.Path]::GetFullPath($SystemTempPath).TrimEnd([System.IO.Path]::DirectorySeparatorChar) + [System.IO.Path]::DirectorySeparatorChar
$BuildFullPath = [System.IO.Path]::GetFullPath($BuildRoot).TrimEnd([System.IO.Path]::DirectorySeparatorChar)
$ZCodeDir = Join-Path $BuildFullPath "zcode"
$RuntimeDefault = [System.IO.Path]::GetFullPath((Join-Path $RepoRoot "runtime\zcode-custom"))
$RuntimeOut = [System.IO.Path]::GetFullPath($RuntimeOut)
$RuntimeStageRoot = $BuildFullPath
$RuntimeStage = Join-Path $RuntimeStageRoot "runtime\zcode-custom"

if (-not $BuildFullPath.StartsWith($SystemTempPrefix, [System.StringComparison]::OrdinalIgnoreCase)) {
    throw "BuildRoot must be under the system temporary directory."
}
if ($BuildFullPath.StartsWith($RepoFullPath + [System.IO.Path]::DirectorySeparatorChar, [System.StringComparison]::OrdinalIgnoreCase)) {
    throw "BuildRoot cannot be inside the repository."
}
$VendorPrefix = $VendorSource.TrimEnd([System.IO.Path]::DirectorySeparatorChar) + [System.IO.Path]::DirectorySeparatorChar
if ($ZCodeDir.StartsWith($VendorPrefix, [System.StringComparison]::OrdinalIgnoreCase)) { throw "Build staging cannot be inside the vendored source tree." }
$BuildPrefix = $BuildFullPath.TrimEnd([System.IO.Path]::DirectorySeparatorChar) + [System.IO.Path]::DirectorySeparatorChar
if ($RuntimeOut -ne $RuntimeDefault -and -not $RuntimeOut.StartsWith($BuildPrefix, [System.StringComparison]::OrdinalIgnoreCase)) { throw "RuntimeOut must be the default path or a child of isolated BuildRoot." }
if (Test-Path -LiteralPath $BuildFullPath) { throw "BuildRoot already exists; use a fresh staging directory: $BuildFullPath" }
if (-not (Test-Path -LiteralPath $VendorSource)) { throw "Vendored ZCode source is missing." }

New-Item -ItemType Directory -Path $BuildFullPath | Out-Null
& robocopy $VendorSource $ZCodeDir /E /XD .git /COPY:DAT /DCOPY:DAT /R:1 /W:1 /NFL /NDL /NJH /NJS /NP
if ($LASTEXITCODE -ge 8) { throw "Failed copying verified source into staging" }
& node.exe (Join-Path $PSScriptRoot "verify_zcode_source.mjs") verify $ZCodeDir
if ($LASTEXITCODE -ne 0) { throw "Staged source verification failed" }

& git -C $ZCodeDir init
if ($LASTEXITCODE -ne 0) { throw "Staging git init failed" }

foreach ($patch in (Get-ChildItem $PatchDir -Filter "*.patch" | Sort-Object Name)) {
    Write-Host "Applying patch: $($patch.Name)"
    & git -C $ZCodeDir apply --whitespace=nowarn $patch.FullName
    if ($LASTEXITCODE -ne 0) { throw "Failed applying $($patch.Name)" }
}

$env:ELECTRON_SKIP_BINARY_DOWNLOAD = "1"
Set-Location $ZCodeDir
& pnpm.cmd install --frozen-lockfile --ignore-scripts --registry=$Registry --config.node-linker=isolated --filter 'zcode-cli' --filter '@zcode/cli...'
if ($LASTEXITCODE -ne 0) { throw "pnpm install failed" }

& pnpm.cmd --filter '@zcode/cli^...' build
if ($LASTEXITCODE -ne 0) { throw "workspace build failed" }

& pnpm.cmd --filter '@zcode/core' exec vitest run tests/live-compact-nma.test.ts tests/live-replay.test.ts
if ($LASTEXITCODE -ne 0) { throw "core vitest failed" }

& pnpm.cmd --filter '@zcode/bootstrap' exec vitest run tests/compact-events-nma.test.ts
if ($LASTEXITCODE -ne 0) { throw "bootstrap vitest failed" }

& node.exe (Join-Path $ZCodeDir "apps\zcode-cli\packages\cli\scripts\build.mjs") --desktop-agent
if ($LASTEXITCODE -ne 0) { throw "desktop-agent bundle failed" }

$DistDir = Join-Path $ZCodeDir "apps\zcode-cli\packages\cli\dist"
& node.exe (Join-Path $PSScriptRoot "preserve_cache_reporting.mjs") (Join-Path $DistDir "zcode.cjs")
if ($LASTEXITCODE -ne 0) { throw "Cache field presence check failed" }
& node.exe (Join-Path $PSScriptRoot "pdf_page_fallback.mjs") (Join-Path $DistDir "zcode.cjs")
if ($LASTEXITCODE -ne 0) { throw "PDF page fallback patch failed" }
& node.exe --test (Join-Path $PSScriptRoot "math_live.test.mjs")
if ($LASTEXITCODE -ne 0) { throw "Math policy tests failed" }
& node.exe (Join-Path $PSScriptRoot "install_math_live.mjs") (Join-Path $DistDir "zcode.cjs")
if ($LASTEXITCODE -ne 0) { throw "Math live integration failed" }
New-Item -ItemType Directory -Force -Path (Join-Path $RuntimeStage "provider") | Out-Null
Copy-Item -Force (Join-Path $DistDir "zcode.cjs") (Join-Path $RuntimeStage "zcode-nma.cjs")
Copy-Item -Force (Join-Path $DistDir "provider\zcode-builtin.json") (Join-Path $RuntimeStage "provider\zcode-builtin.json")
Copy-Item -Force (Join-Path $DistDir "THIRD-PARTY-NOTICES.md") (Join-Path $RuntimeStage "THIRD-PARTY-NOTICES.md")


$env:ZCODE_BUILTIN_PROVIDER_CONFIG_FILE = Join-Path $RuntimeStage "provider\zcode-builtin.json"
$env:NMA_SMOKE_RUNTIME_ENTRY = Join-Path $RuntimeStage "zcode-nma.cjs"
$env:NMA_SMOKE_BUILTIN_CONFIG = Join-Path $RuntimeStage "provider\zcode-builtin.json"
$ver = & node.exe (Join-Path $RuntimeStage "zcode-nma.cjs") --version
if ($LASTEXITCODE -ne 0) { throw "zcode-nma.cjs --version smoke check failed" }
$env:NMA_SMOKE_APP_ROOT = $RuntimeStageRoot
try {
    & (Join-Path $RepoRoot ".venv\Scripts\python.exe") -m pytest -q (Join-Path $RepoRoot "tests\test_zcode_runtime_smoke.py") (Join-Path $RepoRoot "tests\test_math_live_cli.py") (Join-Path $RepoRoot "tests\test_capture_runtime.py")
    if ($LASTEXITCODE -ne 0) { throw "Embedded runtime integration smoke failed" }
} finally {
    Remove-Item Env:\NMA_SMOKE_APP_ROOT -ErrorAction SilentlyContinue
    Remove-Item Env:\NMA_SMOKE_RUNTIME_ENTRY -ErrorAction SilentlyContinue
    Remove-Item Env:\NMA_SMOKE_BUILTIN_CONFIG -ErrorAction SilentlyContinue
}
if ([System.IO.Path]::GetFullPath($RuntimeOut) -ne [System.IO.Path]::GetFullPath($RuntimeStage)) {
    $RuntimeParent = Split-Path -Parent $RuntimeOut
    New-Item -ItemType Directory -Force -Path $RuntimeParent | Out-Null
    $RuntimeOld = "$RuntimeOut.previous-$([guid]::NewGuid().ToString("N"))"
    $HadRuntime = Test-Path -LiteralPath $RuntimeOut
    try {
        if ($HadRuntime) { Move-Item -LiteralPath $RuntimeOut -Destination $RuntimeOld }
        Move-Item -LiteralPath $RuntimeStage -Destination $RuntimeOut
    } catch {
        if ($HadRuntime -and -not (Test-Path -LiteralPath $RuntimeOut)) { Move-Item -LiteralPath $RuntimeOld -Destination $RuntimeOut }
        throw
    }
    if ($HadRuntime) { Remove-Item -LiteralPath $RuntimeOld -Recurse -Force }
}
Write-Host "Successfully built and integration-tested zcode-nma.cjs (version $ver) into $RuntimeOut"
