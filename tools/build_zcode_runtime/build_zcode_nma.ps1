<#
.SYNOPSIS
    Reproducible builder for the customized single-file ZCode CLI runtime (zcode-nma.cjs).
.DESCRIPTION
    Clones upstream ZCode at pinned commit 82a618d4 into an external build folder, applies the
    3 surgical patches under tools/build_zcode_runtime/patches/, runs vitest verification, builds
    the desktop-agent single-file bundle, and copies the artifacts into runtime/zcode-custom/.
#>
param(
    [string]$BuildRoot = "C:\Users\Cyl\Downloads\NewMathAgent-build",
    [string]$CommitSha = "82a618d43999f50b22115cfba5d602ec2c6b9e8b",
    [string]$Registry = "https://registry.npmmirror.com"
)

$ErrorActionPreference = "Stop"
$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$PatchDir = Join-Path $PSScriptRoot "patches"
$ZCodeDir = Join-Path $BuildRoot "zcode"
$RuntimeOut = Join-Path $RepoRoot "runtime\zcode-custom"

New-Item -ItemType Directory -Force -Path $BuildRoot | Out-Null

if (-not (Test-Path (Join-Path $ZCodeDir ".git"))) {
    New-Item -ItemType Directory -Force -Path $ZCodeDir | Out-Null
    & git -C $ZCodeDir init
    & git -C $ZCodeDir remote add origin https://github.com/zai-org/ZCode.git
    & git -C $ZCodeDir fetch --depth=1 origin $CommitSha
    & git -C $ZCodeDir checkout -B nma-v4.2.0 FETCH_HEAD
} else {
    & git -C $ZCodeDir checkout -- .
    & git -C $ZCodeDir clean -fd apps/zcode-cli/packages/core/src/compact apps/zcode-cli/packages/core/tests apps/zcode-cli/packages/bootstrap/tests
}

foreach ($patch in (Get-ChildItem $PatchDir -Filter "*.patch" | Sort-Object Name)) {
    Write-Host "Applying patch: $($patch.Name)"
    & git -C $ZCodeDir apply --whitespace=nowarn $patch.FullName
    if ($LASTEXITCODE -ne 0) { throw "Failed applying $($patch.Name)" }
}

$env:ELECTRON_SKIP_BINARY_DOWNLOAD = "1"
Set-Location $ZCodeDir
& pnpm.cmd install --frozen-lockfile --ignore-scripts --registry=$Registry --config.node-linker=isolated --filter '@zcode/cli...' --filter zcode-cli
if ($LASTEXITCODE -ne 0) { throw "pnpm install failed" }

& pnpm.cmd --filter '@zcode/cli^...' build
if ($LASTEXITCODE -ne 0) { throw "workspace build failed" }

& pnpm.cmd --filter '@zcode/core' exec vitest run tests/live-compact-nma.test.ts
if ($LASTEXITCODE -ne 0) { throw "core vitest failed" }

& pnpm.cmd --filter '@zcode/bootstrap' exec vitest run tests/compact-events-nma.test.ts
if ($LASTEXITCODE -ne 0) { throw "bootstrap vitest failed" }

& node.exe "apps\zcode-cli\packages\cli\scripts\build.mjs" --desktop-agent
if ($LASTEXITCODE -ne 0) { throw "desktop-agent bundle failed" }

$DistDir = Join-Path $ZCodeDir "apps\zcode-cli\packages\cli\dist"
New-Item -ItemType Directory -Force -Path (Join-Path $RuntimeOut "provider") | Out-Null
Copy-Item -Force (Join-Path $DistDir "zcode.cjs") (Join-Path $RuntimeOut "zcode-nma.cjs")
Copy-Item -Force (Join-Path $DistDir "provider\zcode-builtin.json") (Join-Path $RuntimeOut "provider\zcode-builtin.json")
Copy-Item -Force (Join-Path $DistDir "THIRD-PARTY-NOTICES.md") (Join-Path $RuntimeOut "THIRD-PARTY-NOTICES.md")

$env:ZCODE_BUILTIN_PROVIDER_CONFIG_FILE = Join-Path $RuntimeOut "provider\zcode-builtin.json"
$ver = & node.exe (Join-Path $RuntimeOut "zcode-nma.cjs") --version
if ($LASTEXITCODE -ne 0) { throw "zcode-nma.cjs --version smoke check failed" }
Write-Host "Successfully built and installed zcode-nma.cjs (version $ver) into $RuntimeOut"
