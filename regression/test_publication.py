"""Physical page counts, current-PDF binding, and release gate fault injection."""
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from lib.publication.checks import (A4_TOLERANCE_MM, appendix_pdf_issues, bind_map, classify,
                                    effective_policy, inspect, sha)
from lib.visualization.evidence import write_json

POLICY = {"schema_version": 1, "max_counted_pages": 30, "target_counted_pages": 28,
          "counted_kinds": ["abstract", "body", "references"], "rule_basis": "fixture"}


def span(kind, first, last):
    return {"kind": kind, "first": first, "last": last, "title": kind}


# 边界页那一族要的配置：起始标记 + 判"落在页面上部"的比例（照 config/publication.json 的形状）。
# 标记故意用 **ASCII**：夹具靠 `page.insert_text()` 造 PDF，而 PyMuPDF 的默认字体
#    **编码不了中日韩字** —— 写进去的 CJK 回读成 `···`，`search_for("八、")` 命中 0，
#    于是"认不出标记就不判"那条分支会把整条判据变成恒真，夹具假绿。
#    真实稿子是 xelatex 排的、文字可抽取，能报出正确百分比。
POLICY_MARKS = dict(POLICY,
                    kind_start_markers={"abstract": ["ABSTRACT"], "body": ["1. BODY"],
                                        "ai_statement": ["8. AI"], "appendix": ["APPENDIX"]},
                    boundary_top_tol=6)


class EffectivePolicyTests(unittest.TestCase):
    """P1：structure.json 的 page_kinds / page_markers 覆盖 publication 默认值。"""

    def _root(self, structure=None):
        root = Path(tempfile.mkdtemp())
        if structure is not None:
            (root / "paper").mkdir(parents=True)
            (root / "paper/structure.json").write_text(
                json.dumps(structure, ensure_ascii=False), encoding="utf-8")
        return root

    def test_missing_structure_keeps_legacy_policy(self):
        policy = copy.deepcopy(POLICY_MARKS)
        self.assertEqual(effective_policy(self._root(), policy), policy)

    def test_structure_markers_and_kinds_override(self):
        root = self._root({
            "page_kinds": {"abstract": ["title", "abstract"], "body": ["restatement"]},
            "page_markers": {"abstract": ["ABSTRACT"], "body": ["2. BODY"]},
        })
        policy = dict(copy.deepcopy(POLICY_MARKS),
                      max_group_pages=[{"kinds": ["ai_statement", "references"], "limit": 1}],
                      require_appendix=True)
        out = effective_policy(root, policy)
        self.assertEqual(out["kind_start_markers"],
                         {"abstract": ["ABSTRACT"], "body": ["2. BODY"]})
        self.assertFalse(out["require_appendix"])
        self.assertEqual(out["max_group_pages"], [])

    def test_references_only_group_survives_when_ai_disabled(self):
        root = self._root({
            "page_kinds": {"abstract": ["title", "abstract"], "body": ["restatement"],
                           "references": ["references"]},
            "page_markers": {"abstract": ["ABSTRACT"], "body": ["1. BODY"],
                             "references": ["8. REFERENCES"]},
        })
        policy = dict(copy.deepcopy(POLICY_MARKS),
                      max_group_pages=[{"kinds": ["ai_statement", "references"], "limit": 1}])
        out = effective_policy(root, policy)
        self.assertEqual(out["max_group_pages"],
                         [{"kinds": ["references"], "limit": 1}])
        self.assertEqual(out["kind_start_markers"]["references"], ["8. REFERENCES"])


class PageCountTests(unittest.TestCase):
    def test_references_above_one_page_is_rejected(self):
        mapping = {"schema_version": 1, "spans": [
            span("abstract", 1, 1), span("body", 2, 2),
            span("references", 3, 4)]}
        with self.assertRaisesRegex(ValueError, "References 最多 1 页"):
            classify(4, mapping, copy.deepcopy(POLICY))

    def test_references_policy_max_kind_pages_overrides_default_limit(self):
        mapping = {"schema_version": 1, "spans": [
            span("abstract", 1, 1), span("body", 2, 2),
            span("references", 3, 4)]}
        p2 = copy.deepcopy(POLICY)
        p2["max_kind_pages"] = {"references": 2}
        self.assertEqual(classify(4, mapping, p2)["counts"]["references"], 2)

        p_unlim = copy.deepcopy(POLICY)
        p_unlim["max_kind_pages"] = {"references": None}
        self.assertEqual(classify(4, mapping, p_unlim)["counts"]["references"], 2)

    def test_cumcm_electronic_profile_counts_abstract_and_body(self):
        """计页额度 = **摘要 + 正文**（赛区补充规定）。

        国赛《格式规范》只写「正文（一～七）不超过30页」「摘要单独成页1页」，**没写摘要算不算**；
        若按「不算」（`counted_kinds: ["body"]`）计，一份 摘要1+正文30 的稿子会被判成合规，
        而赛区是「算」⇒ 实际超 1 页。这条测试钉住「算」这个口径。

        仍**不计**的：八、AI 工具使用说明 / 九、参考文献（另有 `max_group_pages` 合计 ≤1 页）、
        附录（不限页）、目录与封面（`forbidden_kinds`）。
        """
        policy = json.loads((Path(__file__).resolve().parents[1] / "config/publication.json").read_text(encoding="utf-8"))
        mapping = {"schema_version": 1, "spans": [span("abstract", 1, 1), span("body", 2, 31),
                   span("ai_statement", 32, 32), span("appendix", 33, 36)]}
        result = classify(36, mapping, policy)
        self.assertEqual(result["counted_pages"], 31, "摘要 1 + 正文 30 = 31，应计入")
        self.assertEqual(result["over_limit"], 1, "31 > 30，必须判超页 —— 旧口径在这里漏掉的那一页")
        # 收掉一页（正文压到 29）就回到限内
        ok = {"schema_version": 1, "spans": [span("abstract", 1, 1), span("body", 2, 30),
              span("ai_statement", 31, 31), span("appendix", 32, 35)]}
        self.assertEqual(classify(35, ok, policy)["over_limit"], 0)
        # 结构类错误照旧不许蒙混（缺摘要段 / 摘要超一页 / 出现目录或封面）
        for spans in ([span("abstract", 1, 1), span("contents", 2, 2), span("body", 3, 34), span("appendix", 35, 35)],
                      [span("cover", 1, 1), span("abstract", 2, 2), span("body", 3, 34), span("appendix", 35, 35)],
                      [span("abstract", 1, 2), span("body", 3, 34), span("appendix", 35, 35)]):
            with self.assertRaises(ValueError): classify(35, {"schema_version": 1, "spans": spans}, policy)

    def test_ai_statement_and_references_share_one_page(self):
        """模板原文「九写在8下面，加起来不超过1页」—— 八+九 是**合计**上限。

        同占一页（映射里归成 ai_statement）合格；分开占两页即超。这正是为什么
        `max_kind_pages` 表达不了、需要 `max_group_pages`。
        """
        policy = json.loads((Path(__file__).resolve().parents[1] / "config/publication.json").read_text(encoding="utf-8"))
        shared = {"schema_version": 1, "spans": [span("abstract", 1, 1), span("body", 2, 31),
                  span("ai_statement", 32, 32), span("appendix", 33, 33)]}
        self.assertEqual(classify(33, shared, policy)["counts"]["ai_statement"], 1)
        split = {"schema_version": 1, "spans": [span("abstract", 1, 1), span("body", 2, 31),
                 span("ai_statement", 32, 32), span("references", 33, 33), span("appendix", 34, 34)]}
        with self.assertRaises(ValueError) as cm:
            classify(34, split, policy)
        self.assertIn("合计 2 页", str(cm.exception))

    def test_body_below_floor_is_flagged_but_does_not_fail(self):
        """篇幅下限（写满 30、宁多不少）：低于下限只出 warning，不判 FAIL。

        国赛规则本身没有下限，这条是**本项目的写作口径** —— 多了能压缩，少了是真少。
        所以它不能变成一道会拦下合法交付的硬门。
        """
        policy = json.loads((Path(__file__).resolve().parents[1] / "config/publication.json").read_text(encoding="utf-8"))
        thin = {"schema_version": 1, "spans": [span("abstract", 1, 1), span("body", 2, 21),
                span("appendix", 22, 24)]}
        result = classify(24, thin, policy)
        self.assertEqual(result["counted_pages"], 21, "摘要 1 + 正文 20")
        self.assertEqual(result["below_min"], policy["min_counted_pages"] - 21)
        self.assertEqual(result["over_limit"], 0, "低于下限不该被判超限")
        # 打满：摘要 1 + 正文 29 = 30 ⇒ 既不超限也不低于下限
        full = {"schema_version": 1, "spans": [span("abstract", 1, 1), span("body", 2, 30),
                span("appendix", 31, 33)]}
        f = classify(33, full, policy)
        self.assertEqual(f["below_min"], 0)
        self.assertEqual(f["over_limit"], 0)

    def test_invalid_floor_cannot_exceed_target(self):
        for floor in (0, -1, 31, "25"):
            policy = copy.deepcopy(POLICY)
            policy["min_counted_pages"] = floor
            with self.assertRaises(ValueError):
                classify(1, {"schema_version": 1, "spans": [span("body", 1, 1)]}, policy)

    def test_appendix_and_contents_excluded_but_references_counted(self):
        mapping = {"schema_version": 1, "spans": [span("abstract", 1, 1), span("contents", 2, 3),
                   span("body", 4, 31), span("references", 32, 32), span("appendix", 33, 45)]}
        result = classify(45, mapping, POLICY)
        self.assertEqual(result["counted_pages"], 30)
        self.assertEqual(result["over_limit"], 0)

    def test_35_body_pages_fail_even_with_large_appendix(self):
        result = classify(40, {"schema_version": 1, "spans": [span("body", 1, 35), span("appendix", 36, 40)]}, POLICY)
        self.assertEqual(result["over_limit"], 5)

    def test_gap_overlap_unknown_category_rejected(self):
        for spans in ([span("body", 1, 2)], [span("body", 1, 3), span("appendix", 3, 3)],
                      [span("body", 1, 2), span("unknown", 3, 3)]):
            with self.assertRaises(ValueError): classify(3, {"schema_version": 1, "spans": spans}, POLICY)

    def test_invalid_policy_cannot_disable_body_count(self):
        policy = copy.deepcopy(POLICY)
        policy["counted_kinds"] = ["references"]
        with self.assertRaises(ValueError):
            classify(1, {"schema_version": 1, "spans": [span("body", 1, 1)]}, policy)


def project_policy():
    return json.loads((Path(__file__).resolve().parents[1] / "config/publication.json")
                      .read_text(encoding="utf-8-sig"))


def build_pdf(path, abstract_lines, body_pages=1, fitz=None):
    """造一份「版心撑得开」的稿子：正文页 35 行铺满纸面，摘要页只写 abstract_lines 行。

    版心靠正文页量出来（`_text_frame` 取全稿非页脚块的最小 top ~ 最大 bottom），
    所以夹具不需要知道 geometry —— 判据怎么量，夹具就怎么给。
    末页是附录：本项目的口径要求正文之后必须有附录（`require_appendix`）。
    """
    doc = fitz.open()
    abstract = doc.new_page()
    for i in range(abstract_lines):
        abstract.insert_text((50.0, 100.0 + 20.0 * i), "摘要正文行 " * 3)
    for _ in range(body_pages):
        page = doc.new_page()
        for i in range(35):
            page.insert_text((50.0, 70.0 + 20.0 * i), "正文行 " * 4)
    doc.new_page().insert_text((50.0, 100.0), "附录：支撑材料清单")
    doc.save(path)
    doc.close()


class AbstractFillTests(unittest.TestCase):
    """摘要「写满那一页」＝ 版心填充率判据。

    纯按字符数下限（如 `min_kind_chars.abstract = 900`）守不住：919 字符的坏样本能从下面
    穿过去，而且只出 warning（本仓库没有一处读 warning）⇒ ⑨ 的返修单里永远不会有这一条，
    摘要欠写就会一路放行。下面这几条把这个口径钉住。
    """

    def setUp(self):
        try:
            import pymupdf as fitz
        except ImportError:
            self.skipTest("Requires PyMuPDF")
        self.fitz = fitz
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "paper").mkdir()
        write_json(self.root / "config/publication.json", project_policy())

    def inspect_with(self, abstract_lines, policy=None):
        if policy is not None:
            write_json(self.root / "config/publication.json", policy)
        build_pdf(self.root / "paper/main.pdf", abstract_lines, fitz=self.fitz)
        write_json(self.root / "spec.json",
                   {"schema_version": 1,
                    "spans": [span("abstract", 1, 1), span("body", 2, 2), span("appendix", 3, 3)]})
        bind_map(self.root, self.root / "spec.json")
        return inspect(self.root)

    def test_a_short_abstract_page_is_a_hard_failure_marked_as_prose(self):
        """阈值必须**高于**已知坏样本。

        摘要页 919 字符时占版心 78.4%，下限若定在 900，判据就会对它沉默。
        """
        result = self.inspect_with(abstract_lines=1)
        fill = result["kind_fills"]["abstract"]["fill"]
        self.assertLess(fill, 0.80, "夹具要点：够短才落得到 hard 之下")
        self.assertEqual(result["status"], "FAIL")
        self.assertTrue(any("版心" in i for i in result["issues"]), result["issues"])
        self.assertEqual(result["prose_issues"], result["issues"],
                         "摘要欠写是**文字**缺陷 ⇒ 必须打 prose 标记，否则会被判给 ⑭ 打转")

    def test_a_full_abstract_page_is_clean(self):
        result = self.inspect_with(abstract_lines=33)
        self.assertGreaterEqual(result["kind_fills"]["abstract"]["fill"], 0.90)
        self.assertEqual(result["status"], "PASS")
        self.assertFalse([w for w in result["warnings"] if "版心" in w], result["warnings"])

    def test_a_slightly_short_abstract_page_only_warns(self):
        """[hard, target) 只提示：差一点就别把小时级的链拖回去。"""
        result = self.inspect_with(abstract_lines=29)
        self.assertTrue(0.80 <= result["kind_fills"]["abstract"]["fill"] < 0.90,
                        result["kind_fills"])
        self.assertEqual(result["status"], "PASS")
        self.assertTrue([w for w in result["warnings"] if "版心" in w], result["warnings"])
        self.assertEqual(result["issues"], [])

    def test_the_char_floor_defers_to_the_fill_criterion(self):
        """两把尺子不许同时开火：量得出填充率时，chars 那条闭嘴（否则同一件事报两遍）。"""
        result = self.inspect_with(abstract_lines=29)
        self.assertLess(result["kind_fills"]["abstract"]["chars"], 1040, "夹具要点：字符数应低于兜底下限")
        self.assertFalse([w for w in result["warnings"] if "低于下限" in w], result["warnings"])

    def test_an_unmeasurable_frame_falls_back_to_the_char_floor(self):
        """量不出版心（整份就两三行字的样张）时，字符数下限照旧兜底。"""
        doc = self.fitz.open()
        for text in ("摘要只有一行", "正文只有一行", "附录只有一行"):
            doc.new_page().insert_text((50.0, 100.0), text)
        doc.save(self.root / "paper/main.pdf")
        doc.close()
        write_json(self.root / "spec.json",
                   {"schema_version": 1, "spans": [span("abstract", 1, 1), span("body", 2, 2),
                                                   span("appendix", 3, 3)]})
        bind_map(self.root, self.root / "spec.json")
        result = inspect(self.root)
        self.assertEqual(result["kind_fills"], {}, "版心高不足 400pt ⇒ 量不出来")
        self.assertTrue([w for w in result["warnings"] if "低于下限" in w], result["warnings"])

    def test_a_stale_formula_review_is_also_marked_as_prose(self):
        """公式复核记录过期 ⇒ 同样打 prose 标记。

        它也是"读公式"的活（只有 ⑨ 能重签这份记录）⇒ 判给 ⑭排版必然下一轮再报同一条。
        """
        (self.root / "paper/sections").mkdir(parents=True)
        (self.root / "paper/sections/x.tex").write_text(
            "前文。\n$$a=b$$\n后文。\n", encoding="utf-8")
        write_json(self.root / "paper/formula-review.json",
                   {"pdf_sha256": "0" * 64, "items": []})
        build_pdf(self.root / "paper/main.pdf", 33, fitz=self.fitz)
        write_json(self.root / "spec.json",
                   {"schema_version": 1, "spans": [span("abstract", 1, 1), span("body", 2, 2),
                                                   span("appendix", 3, 3)]})
        bind_map(self.root, self.root / "spec.json")
        result = inspect(self.root)
        stale = [i for i in result["issues"] if "公式复核记录未绑定" in i]
        self.assertTrue(stale, result["issues"])
        self.assertIn(stale[0], result["prose_issues"])

    def test_audit_still_returns_a_plain_list(self):
        from lib.publication.checks import audit
        build_pdf(self.root / "paper/main.pdf", 1, fitz=self.fitz)
        write_json(self.root / "spec.json",
                   {"schema_version": 1, "spans": [span("abstract", 1, 1), span("body", 2, 2), span("appendix", 3, 3)]})
        bind_map(self.root, self.root / "spec.json")
        self.assertIsInstance(audit(self.root), list)
        self.assertIsInstance(audit(self.root, detail=True), dict)


class PublicationRollbackTargetTests(unittest.TestCase):
    """publication 机械地板只在 ⑮ 跑，且只处理版式那一半。

    · 页数/映射/裁切（非 prose）是版式问题：⑮ 判、回 ⑭。
    · 摘要欠写（prose）是内容问题：⑨ 的收尾自检负责；⑮ 只记「前序漏检」，不回 ⑨。
    · ⑫ 已收成风味门禁，不跑 publication 地板。
    """

    def setUp(self):
        try:
            import pymupdf as fitz
        except ImportError:
            self.skipTest("Requires PyMuPDF")
        from test_workflow import load_server
        self.fitz = fitz
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "paper").mkdir()
        write_json(self.root / "spec.json",
                   {"schema_version": 1, "spans": [span("abstract", 1, 1), span("body", 2, 2), span("appendix", 3, 3)]})
        write_json(self.root / "config/publication.json", project_policy())
        self.s = load_server(self.root)
        self.verify = next(st for st in self.s.STAGES if st["id"] == "verify")
        self.rubric = next(st for st in self.s.STAGES if st["id"] == "rubric")

    def floor(self, abstract_lines, tweak=None, stage=None):
        build_pdf(self.root / "paper/main.pdf", abstract_lines, fitz=self.fitz)
        policy = project_policy()
        if tweak:
            tweak(policy)
        write_json(self.root / "config/publication.json", policy)
        bind_map(self.root, self.root / "spec.json")
        return self.s._mechanical_floor(stage or self.verify)

    def test_a_prose_defect_at_rubric_is_ignored(self):
        """⑫ 不再跑 publication 地板；摘要欠写由 ⑨ 的收尾自检负责。"""
        self.assertIsNone(self.floor(1, stage=self.rubric),
                          "⑫ 又跑了 publication 地板")

    def test_an_unbound_page_map_at_verify_goes_to_format(self):
        """页数/映射/裁切归 ⑭；检查跑不起来也不能静默放行。"""
        build_pdf(self.root / "paper/main.pdf", 1, fitz=self.fitz)
        write_json(self.root / "config/publication.json", project_policy())
        # 故意不 bind_map：paper/page-map.json 缺失/未绑定
        decision = self.s._mechanical_floor(self.verify)
        self.assertIsNotNone(decision, "page-map 未绑定时 ⑮ 静默放行了")
        self.assertEqual(decision["reason"], "publication_check_failed")
        self.assertEqual(decision["target"], "format")

    def test_a_pure_layout_defect_still_goes_to_the_format_stage(self):
        decision = self.floor(33, tweak=lambda p: p.update(max_pdf_bytes=10))
        self.assertEqual(decision["reason"], "publication_check_failed")
        self.assertEqual(decision["target"], "format")

    def test_a_mixed_bag_at_verify_still_goes_to_format(self):
        """⑮ 只处理版式那一半；摘要欠写不再让 ⑮ 回 ⑨。"""
        decision = self.floor(1, tweak=lambda p: p.update(max_pdf_bytes=10))
        self.assertEqual(decision["target"], "format")
        self.assertIn("前序漏检", decision["issues"][0].get("fix", ""))

    def test_a_mixed_bag_at_rubric_is_ignored(self):
        """⑫ 不再跑 publication 地板；版式/内容都留给 ⑭/⑨。"""
        self.assertIsNone(self.floor(1, tweak=lambda p: p.update(max_pdf_bytes=10),
                                     stage=self.rubric))

    def test_a_prose_only_defect_at_verify_is_not_a_repair_request(self):
        """摘要欠写在前序门禁就应拦住；⑮ 不能又变回内容返修口。"""
        self.assertIsNone(self.floor(1), "⑮ 把摘要欠写判成了常规返修，内容判据又漏回最后一关")


class BoundaryPageTests(unittest.TestCase):
    """边界页归属：`classify` 只信声明的区间，**看不出「某一页横跨两个类别」**。

    一份声明 `body 2–30` / `ai_statement 31` 的映射，若第 31 页**开头还是正文**
    （表9 + 七的用法段），照样算出 30 页、判 PASS —— 正文被少数一页、`八+九 ≤1 页`
    的合计上限被多数一页。这一族测试钉的就是这个口子：跨界页必须报出来，
    而合规的映射不许被误伤。
    """

    def setUp(self):
        try:
            import pymupdf as fitz
        except ImportError:
            self.skipTest("Requires PyMuPDF")
        self.fitz = fitz
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "paper").mkdir()
        write_json(self.root / "config/publication.json", POLICY_MARKS)

    def _pdf(self, shared):
        """`shared=True` ⇒ 第 3 页先写一整页正文、「8. AI」压到半页才开始（跨界页）。"""
        doc = self.fitz.open()
        doc.new_page().insert_text((50, 100), "ABSTRACT")
        doc.new_page().insert_text((50, 70), "1. BODY")
        page = doc.new_page()
        if shared:
            for i in range(18):
                page.insert_text((50, 70 + 20 * i), "body line body line")
            page.insert_text((50, 430), "8. AI statement")     # 半页处才起 ⇒ 横跨两类别
        else:
            page.insert_text((50, 70), "8. AI statement")      # 页首起 ⇒ 边界干净
        doc.new_page().insert_text((50, 70), "APPENDIX file list")
        doc.save(self.root / "paper/main.pdf")
        doc.close()
        mapping = {"schema_version": 1,
                   "spans": [span("abstract", 1, 1), span("body", 2, 2),
                             span("ai_statement", 3, 3), span("appendix", 4, 4)]}
        # 手工绑 SHA：这一族要验的正是"`bind_map` 会拒绑"（见最后一条），不能借它来绑。
        mapping["pdf_sha256"] = sha(self.root / "paper/main.pdf")
        return mapping

    def test_classify_alone_cannot_see_a_shared_page(self):
        """对照组：这**不是** `classify` 的活 —— 它算出来是"没超"。"""
        mapping = self._pdf(shared=True)
        self.assertEqual(classify(4, mapping, POLICY_MARKS)["over_limit"], 0)

    def test_a_page_shared_by_two_kinds_is_reported(self):
        write_json(self.root / "paper/page-map.json", self._pdf(shared=True))
        r = inspect(self.root)
        self.assertEqual(r["status"], "FAIL", "跨界页没被判出来")
        self.assertTrue(any("上面还有文字" in i and "横跨两个类别" in i for i in r["issues"]),
                        f"报的不是边界页那条：{r['issues']}")

    def test_a_clean_boundary_is_not_false_flagged(self):
        """反面同样要钉住：误报会让一份**合规**的稿子连映射都绑不上。"""
        write_json(self.root / "paper/page-map.json", self._pdf(shared=False))
        r = inspect(self.root)
        self.assertEqual(r["status"], "PASS", f"合规的映射被误伤了：{r['issues']}")

    def test_a_few_lines_of_the_previous_kind_still_count(self):
        """只漏两行的跨界页也要拦住 —— 宽松的判据抓不到它。

        p31 的「八、」在 **14.9%** 处（上面只漏了两行正文）时，若判据是"标记落在页面前
        30%"，它就会判过 ⇒ 正文仍到 p31、计入 31 页、**超限静默放行**。判据收紧成
        "标记必须是这一页**最上面那块文字**"才拦得住。
        这条与上面那条的区别：上面那份漏了 18 行（两种判据都会拦），**这条只漏两行**。
        """
        doc = self.fitz.open()
        doc.new_page().insert_text((50, 100), "ABSTRACT")
        doc.new_page().insert_text((50, 70), "1. BODY")
        page = doc.new_page()
        page.insert_text((50, 70), "body tail line one")
        page.insert_text((50, 90), "body tail line two")     # ← 只漏两行（≈ 14%）
        page.insert_text((50, 120), "8. AI statement")
        doc.new_page().insert_text((50, 70), "APPENDIX file list")
        doc.save(self.root / "paper/main.pdf")
        doc.close()
        write_json(self.root / "paper/page-map.json",
                   {"schema_version": 1, "pdf_sha256": sha(self.root / "paper/main.pdf"),
                    "spans": [span("abstract", 1, 1), span("body", 2, 2),
                              span("ai_statement", 3, 3), span("appendix", 4, 4)]})
        r = inspect(self.root)
        self.assertEqual(r["status"], "FAIL",
                         "起始页上只漏两行就没报 —— 那正是用户在 14.9% 处抓到的那个漏网")

    def test_bind_map_refuses_a_dishonest_map(self):
        """关键落点：`bind_map` 绑之前就校验 ⇒ **不诚实的映射根本落不了盘**。
        只放进 `inspect` 的话，那份"整页判给后一类"的映射照样绑得上、照样显示 30 页 PASS。"""
        write_json(self.root / "spec.json", self._pdf(shared=True))
        with self.assertRaises(ValueError):
            bind_map(self.root, self.root / "spec.json")

    def test_whitespace_normalized_marker_still_catches_shared_page(self):
        doc = self.fitz.open()
        doc.new_page().insert_text((50, 100), "ABSTRACT")
        doc.new_page().insert_text((50, 70), "1. BODY")
        page = doc.new_page()
        page.insert_text((50, 70), "body tail line one")
        page.insert_text((50, 120), "8.   AI   statement")
        doc.new_page().insert_text((50, 70), "APPENDIX file list")
        doc.save(self.root / "paper/main.pdf")
        doc.close()
        write_json(self.root / "paper/page-map.json",
                   {"schema_version": 1, "pdf_sha256": sha(self.root / "paper/main.pdf"),
                    "spans": [span("abstract", 1, 1), span("body", 2, 2),
                              span("ai_statement", 3, 3), span("appendix", 4, 4)]})
        r = inspect(self.root)
        self.assertEqual(r["status"], "FAIL", r["issues"])

    def test_english_formula_clearance_catches_tight_gap_and_passes_normal_gap(self):
        from lib.publication.checks import formula_clearance_issues

        doc = self.fitz.open()
        p1 = doc.new_page()
        p1.insert_text((50, 80), "Consider the following constraint:")
        p1.insert_text((200, 105), "x + y = 1")
        p1.insert_text((500, 105), "(1)")
        p1.insert_text((50, 107), "This prose line overlaps the formula.")

        p2 = doc.new_page()
        p2.insert_text((50, 80), "Consider the following constraint:")
        p2.insert_text((200, 105), "x + y = 1")
        p2.insert_text((500, 105), "(2)")
        p2.insert_text((50, 128), "This prose line has normal spacing.")
        try:
            issues = formula_clearance_issues(doc)
        finally:
            doc.close()
        self.assertEqual(len(issues), 1, issues)
        self.assertIn("第 1 页公式 (1)", issues[0])

    def test_english_formula_clearance_catches_section_numbered_and_same_line_eqnum(self):
        from lib.publication.checks import formula_clearance_issues

        doc = self.fitz.open()
        p1 = doc.new_page()
        p1.insert_text((50, 80), "Let the cost function satisfy:")
        p1.insert_text((200, 105), "J(u) = min (a + b)          (3.1)")
        p1.insert_text((50, 112), "This prose line overlaps equation (3.1).")
        p2 = doc.new_page()
        p2.insert_text((50, 80), "Consider the normal equation:")
        p2.insert_text((200, 105), "x + y = 1          (3.2)")
        p2.insert_text((50, 130), "This prose line has normal spacing.")
        try:
            issues = formula_clearance_issues(doc)
        finally:
            doc.close()
        self.assertEqual(len(issues), 1, issues)
        self.assertIn("第 1 页公式 (3.1)", issues[0])

    def test_english_style_hints_flags_bare_pointers_and_checks_result_value_bolding(self):
        from lib.publication.checks import style_hints

        (self.root / "paper/sections").mkdir(parents=True, exist_ok=True)
        (self.root / "paper/blocks").mkdir(parents=True, exist_ok=True)
        (self.root / "paper/sections/4_model.tex").write_text(
            "\\section{Model Development}\n"
            "The sensitivity results are shown in Figure \\ref{fig:1}.\n"
            "See Table 2 for details.\n"
            "Figure \\ref{fig:1} shows that total cost drops by 18.4\\% under Policy B.\n"
            "Compared with the baseline, the model reduces RMSE from 4.2 to 2.1 (see Fig. 3).\n"
            "The optimal dispatch reaches \\textbf{\\ResultValue{q1_opt}} MW.\n",
            encoding="utf-8",
        )
        (self.root / "paper/blocks/summary.tex").write_text(
            "Policy B achieves \\textbf{\\ResultValue{q1_opt}} MW across Peak Hours.\n",
            encoding="utf-8",
        )
        hints = style_hints(self.root)
        pointer_hints = [h for h in hints if "指路" in h["message"]]
        self.assertEqual([h["line"] for h in pointer_hints], [2, 3], hints)
        bold_hints = [h for h in hints if "加粗" in h["message"]]
        self.assertEqual(bold_hints, [], hints)

        # Removing bolded ResultValue in summary.tex should trigger summary bold hint
        (self.root / "paper/blocks/summary.tex").write_text(
            "Policy B achieves \\ResultValue{q1_opt} MW across Peak Hours.\n",
            encoding="utf-8",
        )
        hints2 = style_hints(self.root)
        self.assertTrue(
            any("summary.tex" in h["file"] and "摘要里含数字的加粗" in h["message"] for h in hints2),
            hints2,
        )

    def test_task_document_page_issues_supports_page_kind_and_uncounted(self):
        from lib.publication.checks import _task_document_page_issues

        (self.root / "reports").mkdir(parents=True, exist_ok=True)
        (self.root / "reports/TASK_CONTRACT.json").write_text(json.dumps({
            "schema_version": 1,
            "requirements": [
                {"id": "req_app", "paper_document": {"role": "memo", "audience": "Committee", "page_kind": "appendix"}},
                {"id": "req_unc", "paper_document": {"role": "flyer", "audience": "Public", "counted": False}},
            ],
        }), encoding="utf-8")
        mapping = {"schema_version": 1, "spans": [span("body", 1, 1), span("appendix", 2, 3)]}

        class _FakePdf:
            def __len__(self):
                return 3

            def resolve_names(self):
                return {
                    "fma-doc-req_app-start": {"page": 1},
                    "fma-doc-req_app-end": {"page": 1},
                    "fma-doc-req_unc-start": {"page": 2},
                    "fma-doc-req_unc-end": {"page": 2},
                }

        self.assertEqual(_task_document_page_issues(self.root, _FakePdf(), mapping), [])

        class _BadPdf(_FakePdf):
            def resolve_names(self):
                d = super().resolve_names()
                d["fma-doc-req_app-start"] = {"page": 0}
                d["fma-doc-req_app-end"] = {"page": 0}
                return d

        bad = _task_document_page_issues(self.root, _BadPdf(), mapping)
        self.assertTrue(any("appendix" in x for x in bad), bad)

    def test_chinese_abstract_binding_issues_catches_unknown_metric_and_missing_scope(self):
        from lib.publication.checks import chinese_abstract_binding_issues

        (self.root / "paper/blocks").mkdir(parents=True, exist_ok=True)
        (self.root / "results").mkdir(parents=True, exist_ok=True)
        (self.root / "reports").mkdir(parents=True, exist_ok=True)
        (self.root / "results/registry.json").write_text(json.dumps({
            "schema_version": 1,
            "metrics": {"q1_opt": {"display": "42.5%"}},
        }), encoding="utf-8")
        (self.root / "reports/CLAIMS.json").write_text(json.dumps({
            "schema_version": 2,
            "claims": [{
                "claim_id": "Q1.1",
                "level": "primary",
                "metric_ids": ["q1_opt"],
                "subset": ["高峰时段"],
                "entity": ["方案B"],
            }],
        }, ensure_ascii=False), encoding="utf-8")
        (self.root / "paper/blocks/abstract.tex").write_text(
            "\\abstractcn{本研究得到 \\ResultValue{q1_opt} 与 \\ResultValue{missing_id}。}",
            encoding="utf-8",
        )
        issues = chinese_abstract_binding_issues(self.root)
        self.assertTrue(any("missing_id" in x for x in issues), issues)
        self.assertTrue(any("高峰时段" in x for x in issues), issues)
        self.assertTrue(any("方案B" in x for x in issues), issues)

        (self.root / "paper/blocks/abstract.tex").write_text(
            "\\abstractcn{针对方案B在高峰时段的调度，得到 \\ResultValue{q1_opt}。}",
            encoding="utf-8",
        )
        self.assertEqual(chinese_abstract_binding_issues(self.root), [])

    def test_header_metadata_catches_wrong_team_problem_year_and_cross_page_drift(self):
        from lib.publication.checks import boundary_marker_warnings, header_metadata_issues

        (self.root / "paper/structure.json").write_text(json.dumps({
            "team_number": "2611328",
            "problem_chosen": "A",
            "contest_year": "2026",
        }), encoding="utf-8")
        policy = dict(POLICY_MARKS, profile="mcm_icm_2026", header_band_pt=60)
        doc = self.fitz.open()
        p1 = doc.new_page()
        p1.insert_text((50, 40), "2025 MCM/ICM Summary Sheet")
        p1.insert_text((50, 100), "Team Control Number: 2611327   Problem Chosen: B")
        p2 = doc.new_page()
        p2.insert_text((50, 35), "Team # 2611328")
        p2.insert_text((50, 100), "Body prose starts here without marker.")
        mapping = {"schema_version": 1, "spans": [span("abstract", 1, 1), span("body", 2, 2)]}
        try:
            issues = header_metadata_issues(self.root, doc, mapping, policy)
            warnings = boundary_marker_warnings(doc, mapping, policy)
        finally:
            doc.close()
        self.assertTrue(any("2611327" in x and "2611328" in x for x in issues), issues)
        self.assertTrue(any("题号为 'B'" in x for x in issues), issues)
        self.assertTrue(any("年份为 '2025'" in x for x in issues), issues)
        self.assertTrue(any("跨页抬头队号不一致" in x for x in issues), issues)
        self.assertTrue(any("未识别出任何预设起始标记" in w for w in warnings), warnings)

        doc_ok = self.fitz.open()
        q1 = doc_ok.new_page()
        q1.insert_text((50, 40), "2026 MCM/ICM Summary Sheet")
        q1.insert_text((50, 100), "Team Control Number: 2611328   Problem Chosen: A")
        q2 = doc_ok.new_page()
        q2.insert_text((50, 35), "Team # 2611328")
        q2.insert_text((50, 90), "1. BODY")
        try:
            self.assertEqual(header_metadata_issues(self.root, doc_ok, mapping, policy), [])
            self.assertEqual(boundary_marker_warnings(doc_ok, mapping, policy), [])
        finally:
            doc_ok.close()


def write_appendix_pdf(root, width=595.276, height=841.89, fitz=None):
    """写 `paper_appendix/main.pdf`（默认 A4 单页）。"""
    (root / "paper_appendix").mkdir(parents=True, exist_ok=True)
    doc = fitz.open()
    doc.new_page(width=width, height=height)
    doc.save(root / "paper_appendix/main.pdf")
    doc.close()


class AppendixPdfTests(unittest.TestCase):
    """附录 PDF 是**另一个工程、另一个 PDF**：主 PDF 的 A4/大小判据覆盖不到它。

    `inspect()` 只打开 `paper/main.pdf`。附录排成 Letter、或超过 20MB，此前的任何
    机械判据都不会报 —— 一路绿到交付。这一族把两条判据钉住，并保留"缺库就跳过"的口径。
    """

    def setUp(self):
        try:
            import pymupdf as fitz
        except ImportError:
            self.skipTest("Requires PyMuPDF")
        self.fitz = fitz
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def _policy(self, **extra):
        write_json(self.root / "config/publication.json",
                   {"schema_version": 1, "paper_size_mm": [210, 297],
                    "max_pdf_bytes": 20_000_000, **extra})

    def test_an_a4_appendix_passes(self):
        self._policy()
        write_appendix_pdf(self.root, fitz=self.fitz)
        self.assertEqual(appendix_pdf_issues(self.root), [])

    def test_a_letter_sized_appendix_is_flagged(self):
        """负对照：A4 容差与主 PDF 同一把尺子（0.5mm），Letter 差 6mm。"""
        self._policy()
        write_appendix_pdf(self.root, width=612, height=792, fitz=self.fitz)
        issues = appendix_pdf_issues(self.root)
        self.assertEqual(len(issues), 1, issues)
        self.assertIn("附录", issues[0])
        self.assertIn("A4", issues[0])
        # 容差常量本身也要与主 PDF 共用 —— 这里钉住小数位（0.5mm），防两处各写一个数
        self.assertEqual(A4_TOLERANCE_MM, 0.5)

    def test_an_oversized_appendix_is_flagged(self):
        self._policy(max_pdf_bytes=10)
        write_appendix_pdf(self.root, fitz=self.fitz)
        issues = appendix_pdf_issues(self.root)
        self.assertTrue(any("上限" in i and "附录" in i for i in issues), issues)

    def test_a_missing_appendix_is_not_checked(self):
        self._policy()
        self.assertEqual(appendix_pdf_issues(self.root), [])

    def test_without_pymupdf_it_skips_instead_of_failing(self):
        """环境缺库 ≠ 附录不合格：返回空清单（与 `inspect` 的 UNVERIFIED 区分开）。"""
        self._policy()
        write_appendix_pdf(self.root, width=612, height=792, fitz=self.fitz)
        with mock.patch.dict(sys.modules, {"pymupdf": None}):
            self.assertEqual(appendix_pdf_issues(self.root), [])

    def test_appendix_overflow_text_is_flagged(self):
        self._policy()
        (self.root / "paper_appendix").mkdir(parents=True, exist_ok=True)
        doc = self.fitz.open()
        page = doc.new_page(width=595.276, height=841.89)
        page.insert_text((585, 100), "Overflowing text past right margin")
        doc.save(self.root / "paper_appendix/main.pdf")
        doc.close()
        issues = appendix_pdf_issues(self.root)
        self.assertTrue(any("超出纸面的内容" in x for x in issues), issues)


class AppendixWordingTests(unittest.TestCase):
    """`require_appendix` 的报错文案：附录登记的是**支撑材料清单**，源码散装提交。

    旧文案写「登记支撑文件清单与完整源程序」—— 与现行提交口径冲突（源码以 .py 平铺，
    不排进论文附录）。判据本身照旧要拦「正文之后没有附录」。
    """

    def test_the_error_asks_for_support_material_not_full_source(self):
        policy = dict(POLICY, require_appendix=True)
        mapping = {"schema_version": 1, "spans": [span("body", 1, 2)]}
        with self.assertRaises(ValueError) as cm:
            classify(2, mapping, policy)
        message = str(cm.exception)
        self.assertIn("支撑材料清单", message)
        self.assertIn("散装 .py", message)
        self.assertNotIn("完整源程序", message)
        # 反向对照：补上附录就放行 —— 上面失败是因为缺附录，不是文案把判据改坏了
        ok = {"schema_version": 1, "spans": [span("body", 1, 1), span("appendix", 2, 2)]}
        self.assertEqual(classify(2, ok, policy)["counts"]["appendix"], 1)


class PdfBindingTests(unittest.TestCase):
    def setUp(self):
        try:
            import pymupdf as fitz
        except ImportError:
            self.skipTest("Requires PyMuPDF")
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "paper").mkdir()
        write_json(self.root / "config/publication.json", POLICY)
        doc = fitz.open()
        page = doc.new_page()
        page.insert_text((50, 60), "Test body")
        doc.save(self.root / "paper/main.pdf")
        doc.close()
        write_json(self.root / "spec.json", {"schema_version": 1, "spans": [span("body", 1, 1)]})

    def test_missing_mapping_unverified_then_current_binding_passes(self):
        self.assertEqual(inspect(self.root)["status"], "UNVERIFIED")
        bind_map(self.root, self.root / "spec.json")
        self.assertEqual(inspect(self.root)["status"], "PASS")

    def test_changed_pdf_invalidates_mapping(self):
        bind_map(self.root, self.root / "spec.json")
        with (self.root / "paper/main.pdf").open("ab") as stream:
            stream.write(b"\n% new build\n")
        self.assertEqual(inspect(self.root)["status"], "UNVERIFIED")

    def test_pdf_file_size_limit_blocks(self):
        policy = copy.deepcopy(POLICY)
        policy["max_pdf_bytes"] = 10
        write_json(self.root / "config/publication.json", policy)
        bind_map(self.root, self.root / "spec.json")
        self.assertEqual(inspect(self.root)["status"], "FAIL")

    def test_task_documents_measure_named_physical_pages_and_count_as_body(self):
        import pymupdf as fitz

        task = self.root / "reports/TASK_CONTRACT.json"
        requirements = [
            {"id": "request-memo", "paper_document": {
                "role": "memo", "audience": "city council", "min_pages": 1, "max_pages": 2}},
            {"id": "request-flyer", "paper_document": {
                "role": "flyer", "audience": "residents", "max_pages": 1}},
        ]
        write_json(task, {"schema_version": 1, "requirements": requirements})
        spec = self.root / "spec.json"
        write_json(spec, {"schema_version": 1, "spans": [span("body", 1, 4)]})
        pdf = self.root / "paper/main.pdf"
        with fitz.open() as doc:
            for text in ("Body", "Memo starts", "Memo ends", "Flyer"):
                doc.new_page().insert_text((55, 65), text)
            named = {
                "fma-doc-request-memo-start": 1, "fma-doc-request-memo-end": 2,
                "fma-doc-request-flyer-start": 3, "fma-doc-request-flyer-end": 3,
            }
            entries = " ".join(f"({name}) [{doc.page_xref(page)} 0 R /Fit]"
                               for name, page in sorted(named.items()))
            doc.xref_set_key(doc.pdf_catalog(), "Names", f"<< /Dests << /Names [{entries}] >> >>")
            doc.save(pdf)
        bind_map(self.root, spec)
        result = inspect(self.root)
        self.assertEqual(result["status"], "PASS", result["issues"])
        self.assertEqual(result["counted_pages"], 4)

        requirements[0]["paper_document"]["max_pages"] = 1
        write_json(task, {"schema_version": 1, "requirements": requirements})
        with self.assertRaisesRegex(ValueError, "request-memo.*实占 2 页.*上限 1 页"):
            bind_map(self.root, spec)
        result = inspect(self.root)
        self.assertEqual(result["status"], "FAIL")
        self.assertEqual(result["prose_issues"], [])

        requirements[0]["paper_document"]["max_pages"] = 2
        write_json(task, {"schema_version": 1, "requirements": requirements})
        write_json(spec, {"schema_version": 1, "spans": [
            span("body", 1, 3), span("appendix", 4, 4),
        ]})
        with self.assertRaisesRegex(ValueError, "request-flyer.*body"):
            bind_map(self.root, spec)

    def test_task_document_without_pdf_anchors_is_rejected(self):
        write_json(self.root / "reports/TASK_CONTRACT.json", {
            "schema_version": 1, "requirements": [
                {"id": "agency-letter", "paper_document": {"role": "letter", "audience": "agency"}},
            ],
        })
        with self.assertRaisesRegex(ValueError, "agency-letter.*缺有效的 PDF 起止锚点"):
            bind_map(self.root, self.root / "spec.json")

    def test_overall_pass_cannot_bypass_missing_page_map(self):
        from test_workflow import load_server
        s = load_server(self.root)
        stage = next(st for st in s.STAGES if st["id"] == "verify")
        (s.REPORTS / stage["report"]).write_text("PASS\n" + "evidence "*30)
        self.assertEqual(s._gate_decision(stage)["reason"], "publication_check_failed")
        bind_map(self.root, self.root / "spec.json")
        self.assertEqual(s.gate_result(stage), "ok")

    def test_duplicate_caption_issues_flags_repeats_but_ignores_narrative_and_contents(self):
        import pymupdf as fitz

        pdf = self.root / "paper/main.pdf"
        with fitz.open() as doc:
            p1 = doc.new_page()
            p1.insert_text((50, 60), "Figure 2: Contents listing")
            p2 = doc.new_page()
            p2.insert_text((50, 60), "Figure 2: First real caption")
            p2.insert_text((50, 80), "Figure 2 shows the trend in detail.")
            p3 = doc.new_page()
            p3.insert_text((50, 60), "Figure 2: Duplicate English caption")
            p3.insert_text((50, 90), "图 3：中文图题一", fontname="china-s")
            p3.insert_text((50, 120), "图 3：中文图题二", fontname="china-s")
            p3.insert_text((50, 150), "图 3 所示为正常正文引用", fontname="china-s")
            doc.save(pdf)
        spec = self.root / "spec.json"
        write_json(spec, {"schema_version": 1, "spans": [
            span("contents", 1, 1), span("body", 2, 3),
        ]})
        bind_map(self.root, spec)
        result = inspect(self.root)
        self.assertEqual(result["status"], "FAIL")
        self.assertTrue(any("Figure 2" in x and "第 2, 3 页" in x for x in result["issues"]),
                        result["issues"])
        self.assertTrue(any("图 3" in x for x in result["issues"]), result["issues"])
        self.assertEqual(len([x for x in result["issues"] if "图/表编号重复" in x]), 2)


if __name__ == "__main__":
    unittest.main()
