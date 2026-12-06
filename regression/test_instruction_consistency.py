# -*- coding: utf-8 -*-
"""跨阶段提示词一致性哨兵（2026-10-20 审计后固化）。

这里只钉**已经确认并修过的真矛盾**，防止后续编辑把旧口径又写回来。
不是全文语法检查；每条都对应一次实际冲突。
"""
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]


def text(rel):
    p = PROJECT / rel
    parts = [p.read_text(encoding="utf-8")]
    if p.name == "SKILL.md" and (p.parent / "references").is_dir():
        parts.extend(rf.read_text(encoding="utf-8") for rf in sorted((p.parent / "references").glob("*.md")))
    return "\n".join(parts)


class InstructionConsistencyTests(unittest.TestCase):
    def test_page_quota_is_abstract_plus_body(self):
        t = text("skills/14Layout-and-format/SKILL.md")
        self.assertIn("摘要 + 正文（一～七）合计 ≤30 页", t)
        self.assertIn("正文 ≤29 页", t)
        self.assertIn("摘要 1 页 + 正文（一～七）29 页", t)
        self.assertNotIn("正文（一～七）≤30 页", t)
        self.assertNotIn("31 页正文", t)
        self.assertIn("摘要 + 正文（一～七）合计 ≤30 页",
                      text("skills/12Rubric-final/references/precedence.md"))

    def test_appendix_can_take_tables_and_derivations(self):
        t = text("skills/14Layout-and-format/SKILL.md")
        self.assertIn("能迁的只有补充内容（补充图、补充表、完整推导块、更细的参数表）", t)
        self.assertNotIn("能迁的只有「补充图」", t)

    def test_appendix_does_not_contain_full_source(self):
        for rel in ("skills/15Verification/SKILL.md", "skills/9Paper-writing/SKILL.md"):
            t = text(rel)
            self.assertNotIn("附录完整代码", t, rel)
            self.assertIn("源码不排进论文", t, rel)

    def test_audit_precedes_robustness(self):
        t = text("skills/3Modeling-review-gate/SKILL.md")
        self.assertIn("先由 ⑤ 结果可信度审计", t)
        self.assertNotIn("代码跑完后 6Robustness 再做", t)

    def test_route_diagram_canvas_and_colors_come_from_config(self):
        t = text("skills/7Route-diagram/references/route-diagram.md")
        self.assertIn("图宽按 §0 定", t)
        self.assertNotIn("1200–1500", t)
        self.assertIn("色值一律从 `config/visualization.json`", t)
        self.assertNotIn("#66BB6A", t)

    def test_figure_gate_font_size_comes_from_tokens(self):
        t = text("skills/8Figure-gate/SKILL.md")
        self.assertIn("style.tokens.json", t)
        self.assertIn("typography.<lang>[_half].min_pt", t)

    def test_report_figure_ownership_is_data_layer_only(self):
        t = text("skills/0Start-mathmodel/SKILL.md")
        self.assertIn("只交数据层", t)
        self.assertNotIn("负责生成所有依赖计算结果或实验输出的数据图", t)
        self.assertIn("数据图的唯一渲染者", t)

    def test_figure_inputs_are_verified_before_drawing(self):
        t = text("skills/0Start-mathmodel/SKILL.md")
        self.assertIn("⑤⑥在开画前完成数据验收", t)
        self.assertNotIn("由驱动直接回 4Coding-and-computation", t)

    def test_gate_list_is_current(self):
        t = text("skills/_references/stage_discipline.md")
        self.assertIn("（③⑤⑧⑩⑪⑫⑮）", t)
        self.assertNotIn("（③⑤⑦⑧⑩⑪⑫⑮）", t)

    def test_verification_is_read_only_and_runs_before_demo_only(self):
        t = text("skills/15Verification/SKILL.md")
        self.assertIn("其后只有一段", t)
        self.assertNotIn("其后还有三段", t)
        self.assertIn("检查（发现问题只记录；仅「收尾自修」白名单内的文字/格式项可直接改）", t)
        self.assertIn("除「收尾自修」白名单外，本阶段不改稿", t)
        self.assertNotIn("编译用 xelatex 跑两遍", t)

    def test_multi_agent_is_limited_to_independence_steps(self):
        """多 agent 只给关键独立性步骤；顺序生产/返修默认单 agent（2026-10-29）。

        用户观察：⑨/⑬ 的返修轮各自再起 2 路/多轮复核，只重复门禁判词，拖慢 20–40 分钟。
        """
        d = text("skills/_references/stage_discipline.md")
        self.assertIn("## 十、多 agent 的适用边界", d)
        self.assertIn("⑨ 的回执返修轮", d)
        self.assertIn("⑬ 按判词返修", d)
        self.assertIn("不得为“自证”再起 Agent/Workflow", d)

        nine = text("skills/9Paper-writing/SKILL.md")
        self.assertIn("仅完整首写使用", nine)
        self.assertIn("跳过这两个审稿子 agent", nine)

        fix = text("skills/13Repair-by-rubric-verdict/SKILL.md")
        self.assertIn("这是返修，不是复审", fix)
        self.assertIn("不得为自证再开 Agent/Workflow", fix)
        self.assertIn("allowed-tools: PowerShell, Read, Write, Edit, Grep, Glob\n",
                      fix, "⑬ 不应再声明 Agent 工具")

    def test_gate_recheck_is_full_first_then_incremental_only(self):
        """⑪ 首轮必须扫完所有交付面；复评只复核清单，不扫新面（2026-10-29）。

        病根：旧提示写着「发现清单外的新问题照旧报，该 FAIL 就 FAIL」⇒ 门禁每轮扩大
        扫描面，R4→R5→R6→R7 永远收敛不了。新口径：首轮全量（含附录图题），
        复评轮清单外的新 soft/claim 只进 advisories。
        """
        cross = text("skills/11Cross-question-check/SKILL.md")
        for needle in ("首轮全量、复评增量", "paper_appendix/sections/*.tex",
                       "\\appfigure", "figures/manifest.json", "advisories",
                       "沿用原 ID", "caption_inventory.py", "不得写进 `issues`"):
            self.assertIn(needle, cross, f"⑪ SKILL 缺复评口径：{needle!r}")
        self.assertTrue(
            (PROJECT / "skills/11Cross-question-check/scripts/caption_inventory.py").is_file(),
            "⑪ 首轮全量的机械图题清单脚本不存在")
        d = text("skills/_references/stage_discipline.md")
        self.assertIn("## 十一、门禁复评：首轮全量、复评增量", d)
        self.assertIn("复评轮只做两件事，不扫新面", d)
        self.assertIn("hard 但属首轮漏扫的既有项", d)
        src = text("lib/web/server.py")
        self.assertIn("_demote_new_soft_on_recheck", src)
        self.assertIn("preserve_fix_rounds", src)
        self.assertIn("首轮全量、复评增量", src)

    def test_text_gates_do_not_reopen_full_panels_on_recheck(self):
        """⑪/⑫/⑮ 的复评轮：不重开子 agent 面板，只复核上一轮清单 + diff（2026-10-29）。

        用户观察：⑪/⑮ 这类文字门禁每轮把全篇重扫、重开维度子 agent，20–40 分钟一轮，
        而大部分判词上一轮已经判过。复评轮必须由主 agent 做增量复核；首轮才拆维度。
        """
        twelve = text("skills/12Rubric-final/SKILL.md")
        self.assertIn("复评轮（第 2+ 轮）", twelve)
        self.assertIn("不重开风味面板", twelve)
        self.assertIn("沿用上一轮结论", twelve)

        eleven = text("skills/11Cross-question-check/SKILL.md")
        self.assertIn("复评轮不得再 spawn", eleven)
        self.assertIn("仅首轮", eleven)

        fifteen = text("skills/15Verification/SKILL.md")
        self.assertIn("不要重开这四个", fifteen)
        self.assertIn("仅首轮", fifteen)

        d = text("skills/_references/stage_discipline.md")
        self.assertIn("⑪ 跨问一致性（仅首轮）", d)
        self.assertIn("⑫ 风味门禁（仅首轮）", d)
        self.assertIn("⑮ 验收（仅首轮）", d)
        self.assertIn("复评轮**（第 2+ 轮", d)

        src = text("lib/web/server.py")
        for needle in ("fix_required_owner", "fix_handoff_appendix",
                       "_handoff_appendix_moved", "_is_recheckable_failure",
                       "不要为复评重开子 agent 面板"):
            self.assertIn(needle, src, f"驱动缺复评/交接判据：{needle!r}")

    def test_fix_stage_accepts_all_three_judge_handoffs(self):
        """⑬ 不再只服务 ⑫：交接单写 ⑪/⑫/⑮ 任一关，且不默认读 RUBRIC_REVIEW。"""
        fix = text("skills/13Repair-by-rubric-verdict/SKILL.md")
        for needle in ("CROSS_QUESTION_REVIEW.md", "RUBRIC_REVIEW.md",
                       "VERIFY_REPORT.md", "判词来源以驱动注入", "不要默认读"):
            self.assertIn(needle, fix, f"⑬ SKILL 缺交接来源：{needle!r}")
        src = text("lib/web/server.py")
        self.assertIn("本轮交接单（驱动注入，判词来源以此为准）", src)

    def test_code_stage_forbids_decorative_comment_banners(self):
        """④ 生成代码的注释要简洁，禁止 `# ----- 标题 -----` 装饰横幅（2026-10-29）。"""
        code = text("skills/4Coding-and-computation/SKILL.md")
        for needle in ("代码风格：注释简洁", "禁止", "# --------------------------------------------------------------------------- #",
                       "check_comment_style.py", "不要为了统一风格重写整份代码"):
            self.assertIn(needle, code, f"④ SKILL 缺注释风格规则：{needle!r}")
        self.assertTrue((PROJECT / "skills/4Coding-and-computation/scripts/"
                         "check_comment_style.py").is_file())
        src = text("lib/web/server.py")
        self.assertIn("【注释风格（硬要求）】", src)
        self.assertIn("check_comment_style.py", src)

    def test_code_stage_optional_tools_self_degrade(self):
        """平铺提交件不带 skills/lib/config；可选图数据层脚本必须缺工具自动跳过。"""
        code = text("skills/4Coding-and-computation/SKILL.md")
        for needle in ("平铺提交件兼容", "studio = None", "return 0",
                       "不要伪造一个假 studio", "不要为此打印"):
            self.assertIn(needle, code, f"④ SKILL 缺平铺兼容规则：{needle!r}")
        src = text("lib/web/server.py")
        self.assertIn("【平铺提交件兼容（硬要求）】", src)
        self.assertIn("静默 return 0", src)

    def test_text_stages_get_incremental_repair_note(self):
        """⑨/⑩/⑬/⑭ 的返修轮也要明确只改点名处，不整篇重做。"""
        src = text("lib/web/server.py")
        self.assertIn("_incremental_repair_note", src)
        for needle in ("不要重写全文", "未变条目沿用上一轮", "不要重新通读全篇",
                       "改动页 + 抽检"):
            self.assertIn(needle, src)

    def test_innovation_no_adoption_key_processing_is_wired(self):
        """⑮ 允许“无 adopted 但有关键处理”的诚实论文（2026-10-29）。

        四条 contribution 被 ④/⑤/⑥ 按 kill_if 降级后，⑨ 不应被逼着 post-hoc 改回
        adopted；用 key_processing/note 证明 §2.4 有关键处理，证据缺口回 ⑨。
        """
        chk = text("lib/web/check_innovation.py")
        for needle in ("key_processing", "_paper_key_processing", "_downstream_failed",
                       "_paper_note_ok"):
            self.assertIn(needle, chk)
        paper = text("skills/9Paper-writing/SKILL.md")
        for needle in ("key_processing", "关键处理X", "不要再回 ②"):
            self.assertIn(needle, paper, f"⑨ SKILL 缺 {needle!r}")
        model = text("skills/2Modeling-design/SKILL.md")
        self.assertIn("key_processing", model)
        ledge = text("skills/2Modeling-design/references/innovation-ledger.md")
        self.assertIn("key_processing", ledge)
        self.assertIn("完全无创新", text("skills/12Rubric-final/references/precedence.md"))
        self.assertIn("key_processing", text("skills/12Rubric-final/references/precedence.md"))

    def test_verify_has_a_narrow_final_polish_whitelist(self):
        """⑮ 可以在收尾改文字/格式，但白名单外仍然只审不改（2026-10-29）。

        用户口径：都收尾了，为了一个括号回 ⑨ 重跑整条链不合适。但自修不能变成
        自证/洗白：数值、模型、公式、结论、图元、数据、代码一律不许动。
        """
        t = text("skills/15Verification/SKILL.md")
        for needle in ("## 收尾自修（仅限文字/格式白名单）",
                       "解释型括号", "名称/符号与实现或公式指标不一致",
                       "图表浮动越界", "FINAL_POLISH.json",
                       "任何数值、单位、阈值、模型、公式、结论",
                       "除「收尾自修」白名单外，本阶段不改稿",
                       "不要回滚改动", "输入指纹"):
            self.assertIn(needle, t, f"⑮ 收尾自修白名单缺 {needle!r}")

    def test_driver_prompt_allows_only_the_verify_final_polish_whitelist(self):
        """驱动给门禁的只读提示必须给 ⑮ 的收尾自修开一个明确例外。"""
        src = text("lib/web/server.py")
        self.assertIn('if sid == "verify":', src)
        self.assertIn("【⑮ 收尾自修例外】", src)
        self.assertIn("FINAL_POLISH.json", src)
        self.assertIn("白名单外仍只读", src)

    def test_rubric_does_not_run_a_full_content_scan(self):
        """⑫ 只做风味：不再跑 writing_check.sh 的成稿硬错误扫描。"""
        t = text("skills/12Rubric-final/SKILL.md")
        self.assertNotIn("writing_check.sh", t)
        self.assertIn("只读 ③/⑤/⑥/⑩/⑪ 的最终裁决", t)
        self.assertIn("不重跑结果契约、创新台账", t)

    def test_innovation_panel_uses_simplicity_and_explain_filters(self):
        """② 借外部 ideation 框架时只加收敛过滤器，不把 10–20 条发散流程搬进来。"""
        t = text("skills/2Modeling-design/SKILL.md")
        for needle in ("| 简洁性 |", "| 两句话 |", "收敛过滤器", "不新增 agent", "3–5 份",
                       "ideation-lenses.md"):
            self.assertIn(needle, t, f"② 创新面板缺收敛规则：{needle!r}")

    def test_rubric_judgments_are_grounded_in_the_problem(self):
        """⑫/⑬ 的判词不能只「格式像评分标」：AI 痕迹只改表达，claim 必须三对照。"""
        twelve = text("skills/12Rubric-final/SKILL.md")
        for needle in ("AI 痕迹（`rubric_trace`）只判表达，不判内容",
                       "A 不行所以 B", "三对照", "没有第 2 条依据",
                       "not_reproduced", "撤销原判词",
                       "request/problem.md", "ANALYSIS_MODELING_REPORT.md",
                       "PROBLEM_CONTRACT.json", "RESULTS_REPORT.md"):
            self.assertIn(needle, twelve, f"⑫ 缺判词依据规则：{needle!r}")
        precedence = text("skills/12Rubric-final/references/precedence.md")
        for needle in ("判词三对照", "AI 痕迹只改表达", "request/problem.md"):
            self.assertIn(needle, precedence, f"⑫ 仲裁文件缺判词依据规则：{needle!r}")
        trace = text("skills/12Rubric-final/references/rubric_trace.md")
        self.assertIn("AI 痕迹只判表达，不判内容", trace, "⑫ AI 痕迹 lens 缺表达-only 口径")
        thirteen = text("skills/13Repair-by-rubric-verdict/SKILL.md")
        for needle in ("判词三对照", "前后各一段", "A 不行所以 B",
                       "not_reproduced", "out_of_scope",
                       "判词引用真实 ≠ 判词结论正确",
                       "request/problem.md", "ANALYSIS_MODELING_REPORT.md",
                       "PROBLEM_CONTRACT.json", "RESULTS_REPORT.md"):
            self.assertIn(needle, thirteen, f"⑬ 缺判词三对照规则：{needle!r}")

    def test_write_and_fix_prompts_carry_the_repair_boundary(self):
        src = text("lib/web/server.py")
        self.assertIn("【返修轮边界】", src)
        self.assertIn("【返修边界】", src)
        self.assertIn("不得 spawn Agent/Workflow 做自证", src)

    def test_demo_3d_is_physical_only_and_has_clear_mesh_rules(self):
        """2026-10-29：物理建模类才强制三维；非物理类默认二维；引擎每帧清屏、网格 ≥64。"""
        t = text("skills/16Web-demo/SKILL.md")
        self.assertIn("物理建模类 → 必须三维", t)
        self.assertIn("非物理类 → 默认二维", t)
        self.assertIn("不要求", t)
        self.assertIn("每帧四边形 ≤ 12000", t)
        self.assertIn("≥64×64", t)
        self.assertIn("残影", t)
        self.assertIn("若本页有物理三维主视图", t)
        self.assertIn("shot_1_default.png", t)
        self.assertNotIn("shot_default.png", t)

    def test_route_d_does_not_use_geogebra(self):
        for rel in ("skills/7Route-diagram/SKILL.md",
                    "skills/7Route-diagram/references/physical-3d.md",
                    "docs/GEOMETRY.md"):
            self.assertNotIn("GeoGebra", text(rel), rel)

    def test_writing_has_no_redundant_symbol_intro_or_arabic_assumption(self):
        self.assertNotIn("全表约定", text("skills/9Paper-writing/SKILL.md"))
        tmpl = text("skills/9Paper-writing/templates/zh/cumcm-latex/sections/3_assumptions.tex")
        self.assertNotIn("假设 N", tmpl)
        self.assertIn("假设\\chinese{enumi}", tmpl)

    def test_ai_usage_pdf_is_not_scored(self):
        # 只删“AI 使用说明/声明真实性”的评分；AI 痕迹、内容人工核验、数据真实性保留。
        official = text("skills/12Rubric-final/references/rubric_official.md")
        self.assertNotIn("AI使用说明", official)
        redline = text("skills/12Rubric-final/references/rubric_redline.md")
        self.assertNotIn("AI声明真实性", redline)
        self.assertIn("6 维 25 条红线", redline)
        skill = text("skills/12Rubric-final/SKILL.md")
        self.assertNotIn("AI 声明真实性", skill)
        self.assertIn("25 条", skill)
        self.assertNotIn("AI声明真实性", text("docs/CONTENT_QUALITY.md"))

    def test_word_version_is_not_promised(self):
        t = text("docs/WORKFLOW_RELIABILITY.md")
        self.assertNotIn("Word 仍为可选导出", t)
        self.assertIn("不产出 Word/docx", t)

    def test_abstract_is_judged_by_fill_not_600_chars(self):
        t = text("skills/12Rubric-final/references/precedence.md")
        self.assertNotIn("<600 字", t)
        self.assertIn("版心填充率 < hard", t)

    def test_parentheses_allow_four_categories(self):
        t = text("skills/9Paper-writing/SKILL.md")
        self.assertIn("数字/误差、附录引用、单位或首次定义", t)

    def test_caption_rule_is_short_noun_phrase(self):
        t = text("skills/12Rubric-final/SKILL.md")
        self.assertNotIn("图表标题是否有洞察", t)
        self.assertIn("图表标题是否点明对象/对比", t)

    def test_roadmap_reference_templates_are_packaged(self):
        """flow1/flow2 必须在项目资产里，且 route 文档明确优先级。"""
        base = PROJECT / "skills/7Route-diagram/assets/roadmap_templates"
        for name in ("flow1.png", "flow2.png"):
            self.assertTrue((base / name).is_file(), name)
        self.assertTrue((PROJECT / "skills/7Route-diagram/scripts/flow1_roadmap.py").is_file())
        t = text("skills/7Route-diagram/references/route-diagram.md")
        self.assertIn("flow1.png", t)
        self.assertIn("flow2.png", t)
        self.assertIn("优先按 flow1", t)

    def test_figure_director_is_wired_into_stage7(self):
        """主图必须走 claim → figure_map → figure-director 流水线，不再有 plate 脚本。"""
        t = text("skills/7Route-diagram/SKILL.md")
        for needle in ("reports/figure_map.json", "director/build_specs.py",
                       "director/build_panel_plan.py", "reports/panel_plan.json",
                       "VISUAL_REVIEW.md", "director/render_panels.py", "assert_fit"):
            self.assertIn(needle, t, f"⑦ SKILL 缺 figure-director 口径：{needle!r}")
        for rel in ("skills/research-figures/director/gate.py",
                    "skills/research-figures/director/build_specs.py",
                    "skills/research-figures/director/build_panel_plan.py",
                    "skills/research-figures/director/check_panel_plan.py",
                    "skills/research-figures/director/check_visual_review.py",
                    "skills/research-figures/director/check_visual_repetition.py",
                    "skills/research-figures/director/render_panels.py",
                    "skills/research-figures/data-figures/assets/recipe_atlas_map.json",
                    "skills/research-figures/data-figures/scripts/check_recipe_atlas.py",
                    "skills/research-figures/data-figures/scripts/atlas_adapter.py",
                    "skills/research-figures/director/page.py",
                    "skills/research-figures/PHASE1C_CONTRACT.md"):
            self.assertTrue((PROJECT / rel).is_file(), rel)
        self.assertIn("figure_map", text("skills/4Coding-and-computation/SKILL.md"))

    def test_stage7_driver_prompt_uses_panel_candidates(self):
        """驱动注入的 ⑦ prompt 也要先跑候选池，不能只写在 SKILL 里。"""
        t = text("lib/web/server.py")
        start = t.index("图导演链·硬顺序")
        end = t.index("【视觉编码权·硬要求】", start)
        block = t[start:end]
        self.assertIn("director/recommend_panels.py", block)
        self.assertIn("reports/panel_candidates.json", block)
        self.assertIn("候选池不是 figure_map", block)
        self.assertLess(block.index("recommend_panels.py"),
                        block.index("director/build_specs.py"))

    def test_reference_images_are_vendored_inside_the_project(self):
        """Skills must not depend on reference images outside the repo.

        The user deletes external reference folders between runs.  Style
        references must live under ``skills/*/assets/``; a hard-coded
        ``...Downloads/test/...`` path is a broken skill waiting to happen.
        """
        import re
        offenders = []
        pattern = re.compile(r"[A-Za-z]:[\\/][^\s`\"']*Downloads[\\/]test")
        for path in (PROJECT / "skills").rglob("*.md"):
            body = path.read_text(encoding="utf-8", errors="replace")
            if pattern.search(body):
                offenders.append(str(path.relative_to(PROJECT)))
        self.assertEqual(offenders, [], f"仍引用项目外参考图：{offenders}")

    def test_figure_selection_is_claim_driven_not_quota_driven(self):
        """旧 quota 不许回流；候选池与 hero 检查器必须存在。"""
        import json
        cfg = json.loads(text("config/visualization.json"))
        cm = cfg["chart_mix"]
        self.assertNotIn("require_one_non_line_per_question", cm)
        self.assertNotIn("min_data_figures_per_question", cm)
        self.assertTrue((PROJECT / "skills/research-figures/director/check_figure_map.py").is_file())
        self.assertTrue((PROJECT / "skills/research-figures/director/check_atlas_reachability.py").is_file())
        for q in ("Q1", "Q2", "Q3", "Q4"):
            self.assertIn("stroke", cfg["question_palette"][q])

    def test_rubric_scores_are_internal_and_do_not_predict_awards(self):
        paths = ("skills/12Rubric-final/references/rubric_official.md",
                 "skills/12Rubric-final/references/rubric_adaptation.md")
        stale = ("省奖稳拿", "国赛获奖率", "国奖获奖率", "预期获奖等级",
                 "获奖预测必须", "获奖预测直接", "获奖等级预测是否给出",
                 "综合判断论文的获奖潜力", "省一潜力", "省二/省三潜力")
        for rel in paths:
            body = text(rel)
            self.assertIn("内部", body, rel)
            self.assertIn("获奖样本校准", body, rel)
            self.assertIn("已验证优势", body, rel)
            self.assertIn("核心短板", body, rel)
            for phrase in stale:
                self.assertNotIn(phrase, body, rel)
        official = text(paths[0])
        self.assertIn("内部参考权重", official)
        self.assertNotIn("国赛官方四大评分标准", official)
        self.assertNotIn("以下为原文照录", official)
        skill = text("skills/12Rubric-final/SKILL.md")
        self.assertIn("只写论文呈现与表达层", skill)
        for phrase in stale:
            self.assertNotIn(phrase, skill)
        self.assertIn("16.5 优势与核心短板", official)
        self.assertIn("未经官方分值核验与获奖样本校准",
                      text("skills/12Rubric-final/references/precedence.md"))

    def test_writing_emphasis_keeps_meaning_without_count_quotas(self):
        for rel in ("skills/9Paper-writing/SKILL.md", "lib/web/server.py"):
            body = text(rel)
            self.assertIn("必要条件", body, rel)
            for phrase in ("至少 **8 处", "至少 **4 处",
                           "每个含结果数字的段落至少 1 处"):
                self.assertNotIn(phrase, body, rel)
        writing = text("docs/WRITING_QUALITY.md")
        self.assertIn("关键结论与数字要加粗", writing)
        self.assertNotIn("至少 8 处", writing)
        self.assertNotIn("至少 4 处", writing)

    def test_modeling_verification_and_evidence_contract_is_wired(self):
        """2/3 必须把数值路线、验证阶梯与证据尺度写成同一套口径。"""
        two = text("skills/2Modeling-design/SKILL.md")
        for needle in ("Step 3.4b", "数值路线卡", "验证阶梯", "证据层",
                       "单因子", "负控制", "公平对照", "敏感性计划",
                       "派生诊断", "坐标"):
            self.assertIn(needle, two, f"② 缺建模验证口径：{needle!r}")
        three = text("skills/3Modeling-review-gate/SKILL.md")
        for needle in ("数值方案与事件/守恒审查", "事件/输出语义",
                       "敏感性覆盖", "归因是否单因子", "派生诊断",
                       "公平对照", "证据尺度"):
            self.assertIn(needle, three, f"③ 缺建模验证审计：{needle!r}")
        norms = text("skills/_references/math_modeling_norms.md")
        self.assertIn("## D. 建模验证与证据尺度", norms)
        self.assertIn("敏感性计划", norms)
        self.assertIn("派生诊断", norms)

    def test_three_layer_boundary_is_documented(self):
        """设计数学→③、结果数学→⑤、论文证明/一致性→⑩；⑩ 只回 ⑨。"""
        three = text("skills/3Modeling-review-gate/SKILL.md")
        self.assertIn("设计数学与证明义务", three)
        self.assertIn("design_proof", three)
        five = text("skills/5Result-credibility-audit/SKILL.md")
        self.assertIn("结果层数学一致性", five)
        self.assertIn("result_proof", five)
        ten = text("skills/10Math-proof-gate/SKILL.md")
        for needle in ("只判论文侧", "⑩ 只允许", "不要写 `implementation`",
                       "③ 判设计数学，⑤ 判代码/结果，⑩ 判论文一致性/证明"):
            self.assertIn(needle, ten, f"⑩ SKILL 缺三层边界：{needle!r}")
        doc = text("docs/CONTENT_QUALITY.md")
        self.assertIn("design_proof", doc)
        self.assertIn("result_proof", doc)
        self.assertIn("只判论文侧", doc)

    def test_protocol_conflicts_are_implementation_owned(self):
        """预注册协议 vs 代码冲突：⑤ 判 implementation→④，不能改设计句放行。

        这类冲突曾以 `report_wording`/info 记成“建议改设计句”，⑤ 放行后由 ⑩ 在成稿里
        才发现论文方法句与代码相反。职责固定为：设计是规范 → ④ 改代码；只有报告自述
        与代码冲突才回 ② 改报告。
        """
        five = text("skills/5Result-credibility-audit/SKILL.md")
        for needle in ("数据驱动量", "训练掩膜", "预注册协议",
                       "category=implementation", "contract_gap",
                       "④ 改代码", "报告自述与代码冲突"):
            self.assertIn(needle, five, f"⑤ SKILL 缺协议归属口径：{needle!r}")
        four = text("skills/4Coding-and-computation/SKILL.md")
        self.assertIn("协议量必须全登记", four)
        self.assertIn("重采样内重估", four)
        three = text("skills/3Modeling-review-gate/SKILL.md")
        self.assertIn("协议不可事后改", three)
        self.assertIn("协议量清单", three)
        nine = text("skills/9Paper-writing/SKILL.md")
        self.assertIn("论文写的是**实际执行**的协议", nine)
        ten = text("skills/10Math-proof-gate/SKILL.md")
        self.assertIn("⑩ **不判“代码/设计谁错”**", ten)
        doc = text("docs/CONTENT_QUALITY.md")
        self.assertIn("不改预注册协议", doc)
        self.assertIn("论文方法句与交付代码不一致", doc)


if __name__ == "__main__":
    unittest.main()
