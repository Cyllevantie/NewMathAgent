"""把前端**真跑一遍**（桩 DOM + node），而不是只做字符串断言。

为什么要有这一层：纯字符串哨兵只能钉"某个字面量还在"，钉不住**行为**。有两类缺陷
它必然漏过去 ——
  · 勾选框"把后缀写进模型框"：字符串哨兵只验到"函数在、change 接了、别处没重复拼"，
    而**写回那一行**被删掉时它照样绿；桩 DOM 那条会当场变红。
  · ⓪ 重跑后确认页卡在旧读题上：纯字符串验不到"换了那份读题到底重不重画"。

两个 JS 夹具（`frontend_render_check.js` / `frontend_splash_check.js`）是**可执行的判据**：
它们把 `index.html` 里那几段函数抠出来，配上桩 `document`/`fetch`/定时器跑一遍，自己断言
（标签配平、元素齐不齐、启动门控、勾选框效果、换读题要重画），rc≠0 即失败。
依赖 `node`（仓库的 `lib/web/healthcheck.py` 早就用它做 JS 语法检查，所以这不是新依赖）。
"""
import shutil
import subprocess
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
HERE = PROJECT / "regression"


def _run(fixture):
    node = shutil.which("node")
    if node is None:
        raise unittest.SkipTest("没有 node —— 跳过前端真跑（healthcheck 也用它，装了才有这层）")
    r = subprocess.run([node, str(HERE / fixture)], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", cwd=str(PROJECT))
    return r.returncode, (r.stdout or "") + (r.stderr or "")


class FrontendRenderTests(unittest.TestCase):
    def test_reported_stage_costs_render_with_coverage(self):
        """阶段用量徽章区分有回报、部分回报与未报告的费用。"""
        rc, out = _run("frontend_cost_check.js")
        self.assertEqual(rc, 0, "阶段成本徽章夹具失败：\n" + out[-1500:])

    def test_the_intake_panel_renders_balanced_and_complete(self):
        """确认页那几段真跑：四种输入下标签配平、不抛错、该有的都在、无机械残留。"""
        rc, out = _run("frontend_render_check.js")
        self.assertEqual(rc, 0, "确认页渲染夹具失败：\n" + out[-1500:])

    def test_the_splash_requires_zcode_provider_config_before_starting_main_ui(self):
        """开屏页真跑：ZCode 配置可用后才进主界面；未配置时不建 SSE、不启动状态轮询。"""
        rc, out = _run("frontend_splash_check.js")
        self.assertEqual(rc, 0, "开屏页夹具失败：\n" + out[-1500:])

    def test_the_log_pane_splits_real_tool_lines_and_has_all_theme_rules(self):
        """日志拆段真跑：真实 tool 行拆成 lt/tk/cmd/lx 四段，五套皮肤的配色规则都在。

        ★ 这个 JS 夹具早就存在，但**一直没有测试调用它**（2026-10-20 审出来的漏网）：
        它自己 rc≠0 也没人看 ⇒ 拆段逻辑被改坏、配色规则被删，回归照样全绿。
        """
        rc, out = _run("frontend_log_check.js")
        self.assertEqual(rc, 0, "日志拆段夹具失败：\n" + out[-1500:])

    def test_no_top_level_lookup_runs_before_its_element_exists(self):
        """脚本顶层 `$('x')` 抓的元素必须出现在脚本标签之前。

        把赠言浮层放到 `</script>` 之后 ⇒ `$('gh_close')` 是 null ⇒ 那一行抛
        `TypeError` ⇒ **整段脚本连同 `boot()` 一起没了**：面板"什么都没了"
        （阶段列表空、日志空、SSE 不建）。这条夹具就是钉那个类别。
        """
        rc, out = _run("frontend_id_order_check.js")
        self.assertEqual(rc, 0, "标记与脚本的先后顺序不符：\n" + out[-1500:])

    def test_the_viewer_switches_to_the_report_when_a_report_is_clicked(self):
        """查看器页签真跑：先开图片/PDF、再点左侧报告，必须跳回「报告查看」（用户 2026-10-16 报的）。

        纯字符串哨兵钉不住这个（`if(curTab!=='md')` 写没写、条件写反没有，只有真跑才看得出）；
        夹具里两条对照：非 md 页签下 renderFile 仍走原文、`img=true` 的图片路径不受影响。
        """
        rc, out = _run("frontend_viewer_check.js")
        self.assertEqual(rc, 0, "查看器切页签夹具失败：\n" + out[-1500:])

    def test_redo_asks_before_clearing_and_never_starts_a_doomed_late_stage(self):
        """「从所选阶段重跑」真跑：清空前先预检，输入已变更时确认框说清「只能从 ①」，
        确认后只清空、不再拿注定 409 的 from_stage 去起跑；取消则一个文件都不动。

        这条是 2026-10-21 用户要求的「弹提示框询问是否确认清空该阶段及之后产物，
        确认后再执行」——纯字符串哨兵钉不住“先清空还是先预检”。
        """
        rc, out = _run("frontend_redo_check.js")
        self.assertEqual(rc, 0, "「从所选阶段重跑」夹具失败：\n" + out[-1500:])

    def test_hil_expands_audit_gaps_and_verdict_issues(self):
        """「🛠 手工修复」必须逐条显示 ⑤ 的契约缺口/图 spec/soft 建议。

        2026-10-28 用户报：面板只有一条 `implementation_fidelity` 摘要，让人去
        `IMPLEMENTATION_AUDIT.json` 里看 —— 等于把“7 条缺口 + 2 类问题”藏进文件。
        夹具同时覆盖旧驱动的摘要 issue 与新驱动的 details。
        """
        rc, out = _run("frontend_hil_check.js")
        self.assertEqual(rc, 0, "HIL 逐条明细夹具失败：\n" + out[-1500:])

    def test_intake_surfaces_keep_theme_colors_after_inline_style_serialization(self):
        """确认页的深色块按 class 上色，不按内联色值；改 style.display 后 #0d1117 会变成 rgb(...)。"""
        html = (PROJECT / "lib/web/static/index.html").read_text(encoding="utf-8")
        self.assertIn('id="ik_view" class="markdown ik-surface"', html)
        self.assertIn('class="ik-field"', html)
        for theme in ("sketch", "blueprint", "pixel", "editorial"):
            self.assertIn(f'html[data-theme="{theme}"] #dc_intake .ik-surface', html)
            self.assertIn(f'html[data-theme="{theme}"] #dc_intake .ik-field', html)

    def test_the_github_badge_sits_centered_with_a_closable_card(self):
        """第二排正中的 GitHub 标识 + 赠言浮层。

        「居中」这条不是靠读 CSS 猜的：夹具查 `.auxrow` 是 `1fr auto 1fr` 三栏、
          标识钉在中间那栏、**且**没有 `space-between` —— 后者会让标识
          偏离行中心 **103px**（无头 Chrome 量出来的），所以"还在不在"是会被改回去的硬判据。
        """
        rc, out = _run("frontend_github_check.js")
        self.assertEqual(rc, 0, "GitHub 标识/赠言浮层夹具失败：\n" + out[-1500:])


if __name__ == "__main__":
    unittest.main()
