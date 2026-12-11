# Third-Party Notices

This repository incorporates or builds upon open-source software components listed below.

---

## 1. ZCode CLI Runtime (Apache-2.0)

- Project: ZCode (`zai-org/ZCode`)
- Version / Commit: `v4.2.0` (`@zcode/cli 0.18.4`, commit `82a618d43999f50b22115cfba5d602ec2c6b9e8b`)
- License: Apache License 2.0
- Usage: Single-file bundled agent CLI runtime (`runtime/zcode-custom/zcode-nma.cjs`) and provider registry (`runtime/zcode-custom/provider/zcode-builtin.json`), built via `tools/build_zcode_runtime/build_zcode_nma.ps1` with patches archived in `tools/build_zcode_runtime/patches/`.

## 2. Live Context Compaction Algorithm Reference (MIT)

- Project: `tranquillitatis-lab/dsh-live-compact` (`v1.1.18`, commit `4bf29f48c8767deee75bba7b1bde2d9dbbfe835a`)
- License: MIT License
- Usage: Prefix-preserving context compaction boundary planning, balanced tool-pair boundary alignment, and atomic shadow backup concepts adapted into the TypeScript runtime patch archived under `tools/build_zcode_runtime/patches/02_live_compact_engine.patch`.

## 3. KaTeX Math Rendering Library (MIT)

- Project: KaTeX (`KaTeX/KaTeX`)
- Version: `v0.19.1`
- License: MIT License
- Usage: Offline mathematical typesetting stylesheet, renderer scripts, and WOFF2 web fonts bundled under `core/figures/html_templates/katex/` for local headless vector PDF diagram export.

## 4. Transitive Bundled JS/TS Runtime Notices

The complete generated license notices for all transitive JavaScript/TypeScript packages bundled inside `runtime/zcode-custom/zcode-nma.cjs` are archived verbatim in `runtime/zcode-custom/THIRD-PARTY-NOTICES.md`.
