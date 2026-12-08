# -*- coding: utf-8 -*-
"""Catalog assets must be in the checkout, not only on the author's disk.

The atlas component directories live below a ``figures/`` path.  A root-output
ignore rule written without a leading slash also matched that nested path, so a
clean clone had catalog.json but no figure.py/manifest.json/example.png.  The
director imports these files while building its binder table.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
ATLAS = PROJECT / "skills" / "research-figures" / "atlas"
CATALOG = ATLAS / "catalog.json"
ASSET_FIELDS = ("figure", "manifest", "example")


class AtlasRepoAssetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        git = shutil.which("git")
        if not git or not (PROJECT / ".git").exists():
            raise unittest.SkipTest("需要 git checkout 才能检查 atlas 资产是否入库")
        cls.components = json.loads(CATALOG.read_text(encoding="utf-8-sig")).get("components") or []
        proc = subprocess.run(
            [git, "-C", str(PROJECT), "ls-files", "-z", "--",
             "skills/research-figures/atlas/figures"],
            capture_output=True,
        )
        if proc.returncode:
            raise unittest.SkipTest("git ls-files 不可用")
        cls.tracked = {
            item for item in proc.stdout.decode("utf-8").split("\0") if item
        }

    def test_every_catalog_asset_is_tracked(self):
        missing = []
        for component in self.components:
            atlas_id = component.get("index") or component.get("id") or "?"
            for field in ASSET_FIELDS:
                rel = component.get(field)
                if not rel:
                    missing.append(f"{atlas_id}: 缺 {field} 字段")
                    continue
                path = ATLAS / rel
                tracked = (Path("skills") / "research-figures" / "atlas" / rel).as_posix()
                if not path.is_file():
                    missing.append(f"{atlas_id}: {rel} 在盘上不存在")
                elif tracked not in self.tracked:
                    missing.append(f"{atlas_id}: {rel} 未入库")
        self.assertEqual(missing, [], "atlas 组件资产不完整：" + "; ".join(missing[:8]))


if __name__ == "__main__":
    unittest.main()
