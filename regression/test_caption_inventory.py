# -*- coding: utf-8 -*-
"""⑪ 首轮全量的机械图题清单（caption_inventory.py）。

它只枚举、不判真伪；但必须保证附录 `\appfigure` 这种最容易漏的面被列出来 ——
R7-01 就是前几轮只扫正文、没扫附录图题才拖到第 4 轮才发现的。
"""
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
SCRIPT = PROJECT / "skills/11Cross-question-check/scripts/caption_inventory.py"

spec = importlib.util.spec_from_file_location("caption_inventory", SCRIPT)
assert spec and spec.loader, SCRIPT
ci = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ci)


class CaptionInventoryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "paper/sections").mkdir(parents=True)
        (self.root / "paper_appendix/sections").mkdir(parents=True)
        (self.root / "figures").mkdir()
        (self.root / "paper/sections/a.tex").write_text(
            "\\paperfigure[0.8\\textwidth]{fig_main}{正文图题}{lbl}\n"
            "\\paperfigurepair{fig_left}{左图题}{lL}{fig_right}{右图题}{lR}\n"
            "\\paperfigurepairw{0.4\\textwidth}{fig_wl}{宽左题}{lWL}"
            "{0.5\\textwidth}{fig_wr}{宽右题}{lWR}\n"
            "\\paperfigurestack{fig_sa}{堆叠上图}{lS1}{fig_sb}{堆叠下图}{lS2}\n"
            "% \\paperfigure{fig_commented}{注释里的图题}{x}\n",
            encoding="utf-8")
        (self.root / "paper_appendix/sections/A.tex").write_text(
            "\\appfigure[0.92\\textwidth]{fig_app}{图 A1：附录题}\n",
            encoding="utf-8")
        (self.root / "figures/manifest.json").write_text(json.dumps({
            "schema_version": 1,
            "figures": {
                "fig_main": {"caption": "正文图题"},
                "fig_left": {"caption": "左图题"},
                "fig_right": {"caption": "右图题"},
                "fig_wl": {"caption": "宽左题"},
                "fig_wr": {"caption": "宽右题"},
                "fig_sa": {"caption": "堆叠上图"},
                "fig_sb": {"caption": "堆叠下图"},
                "fig_app": {"caption": "图 A1：附录题"},
            },
        }, ensure_ascii=False), encoding="utf-8")

    def test_all_figure_macros_and_appendix_are_enumerated(self):
        out = ci.build(self.root)
        got = {(x["file"], x["macro"], x["figure"], x["caption"]) for x in out["tex"]}
        expected = {
            ("paper/sections/a.tex", "paperfigure", "fig_main", "正文图题"),
            ("paper/sections/a.tex", "paperfigurepair", "fig_left", "左图题"),
            ("paper/sections/a.tex", "paperfigurepair", "fig_right", "右图题"),
            ("paper/sections/a.tex", "paperfigurepairw", "fig_wl", "宽左题"),
            ("paper/sections/a.tex", "paperfigurepairw", "fig_wr", "宽右题"),
            ("paper/sections/a.tex", "paperfigurestack", "fig_sa", "堆叠上图"),
            ("paper/sections/a.tex", "paperfigurestack", "fig_sb", "堆叠下图"),
            ("paper_appendix/sections/A.tex", "appfigure", "fig_app", "图 A1：附录题"),
        }
        self.assertEqual(got, expected)
        self.assertFalse(any(x["figure"] == "fig_commented" for x in out["tex"]),
                         "行注释里的图宏不应被算进交付面")
        self.assertEqual(len(out["manifest"]), 8)
        self.assertEqual(out["warnings"], [])

    def test_manifest_gap_is_reported_but_not_judged(self):
        (self.root / "figures/manifest.json").write_text(json.dumps({
            "schema_version": 1,
            "figures": {"fig_main": {"caption": "正文图题"}},
        }, ensure_ascii=False), encoding="utf-8")
        out = ci.build(self.root)
        self.assertTrue(any("manifest.json 里没有" in w for w in out["warnings"]))
        self.assertEqual(len(out["tex"]), 8, "缺 manifest 不许多报或少报 tex 面")

    @unittest.skipUnless(
        (PROJECT / "paper_appendix").is_dir()
        and (PROJECT / "figures/manifest.json").is_file(),
        "干净检出没有 paper_appendix/ 与 figures/manifest.json；附录宏由夹具用例覆盖",
    )
    def test_real_repo_inventory_reaches_the_appendix(self):
        sections = PROJECT / "paper_appendix" / "sections"
        calls = []
        for path in sorted(sections.glob("*.tex")):
            for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
                calls.append(line.split("%", 1)[0])
        if "\\appfigure" not in "\n".join(calls):
            self.skipTest("当前工作区没有实际的 \\appfigure 调用")
        out = ci.build(PROJECT)
        self.assertTrue(any(x["file"].startswith("paper_appendix/")
                            and x["macro"] == "appfigure" for x in out["tex"]),
                        "真实仓库的附录图题必须被清单列出（R7-01 的教训）")
        self.assertTrue(out["manifest"], "figures/manifest.json 的 caption 必须进清单")

    def test_duplicate_figure_number_and_label_are_reported(self):
        (self.root / "paper/sections/a.tex").write_text(
            "\\paperfigure[0.8\\textwidth]{fig_main}{图 2：主图}{dup_lbl}\n"
            "\\paperfigure[0.8\\textwidth]{fig_left}{图 2：另一张图}{other_lbl}\n",
            encoding="utf-8")
        (self.root / "paper/sections/b.tex").write_text(
            "\\label{fig:dup_lbl}\n",
            encoding="utf-8")
        out = ci.build(self.root)
        kinds = {(d["kind"], d["key"]) for d in out["duplicates"]}
        self.assertIn(("figure_number", "2"), kinds)
        self.assertIn(("label", "fig:dup_lbl"), kinds)
        self.assertTrue(any("显式图号重复" in w for w in out["warnings"]))
        self.assertTrue(any("重复 \\label" in w for w in out["warnings"]))

    def test_server_check_caption_duplicates_catches_and_passes(self):
        from lib.web.server import _check_caption_duplicates
        (self.root / "paper/sections/a.tex").write_text(
            "\\paperfigure[0.8\\textwidth]{fig_main}{图 1：主图}{l1}\n"
            "\\paperfigure[0.8\\textwidth]{fig_other}{图 1：副图}{l2}\n",
            encoding="utf-8",
        )
        dups = _check_caption_duplicates(self.root)
        self.assertTrue(any("figure_number" in d for d in dups))
        (self.root / "paper/sections/a.tex").write_text(
            "\\paperfigure[0.8\\textwidth]{fig_main}{图 1：主图}{l1}\n"
            "\\paperfigure[0.8\\textwidth]{fig_other}{图 2：副图}{l2}\n",
            encoding="utf-8",
        )
        self.assertEqual(_check_caption_duplicates(self.root), [])


if __name__ == "__main__":
    unittest.main()
