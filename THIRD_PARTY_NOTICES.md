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

### Additional adaptation for the modeling workflow

- Reference [dsh-live-compact v1.1.20](https://github.com/tranquillitatis-lab/dsh-live-compact/tree/3c7cbf2bc5edf774397ee0b79be5b9fdf7276f75).
- The mid-turn budget and veto logic in tools/build_zcode_runtime/math_live.mjs
  and its embedded copy in the CLI adapt index.js for ZCode.

MIT License

Copyright (c) 2026 Merkyor

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.

## 3. KaTeX Math Rendering Library (MIT)

- Project: KaTeX (`KaTeX/KaTeX`)
- Version: `v0.19.1`
- License: MIT License
- Usage: Offline mathematical typesetting stylesheet, renderer scripts, and WOFF2 web fonts bundled under `core/figures/html_templates/katex/` for local headless vector PDF diagram export.

## 4. Transitive Bundled JS/TS Runtime Notices

The complete generated license notices for all transitive JavaScript/TypeScript packages bundled inside `runtime/zcode-custom/zcode-nma.cjs` are archived verbatim in `runtime/zcode-custom/THIRD-PARTY-NOTICES.md`.
