"""Regression tests for the restored unified AI usage PDF generator and delivery checks."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pymupdf
import pytest

from lib.delivery.checks import _ai_pdf_template_issues
from lib.validators import make_ai_tools_pdf as gen


def _sample_zh_data() -> dict:
    return {
        "competition": "全国大学生数学建模竞赛（2026 年）",
        "problem": "A 题：塔式定日镜场太阳锥光线追踪评估与布局优化设计",
        "use_date": "2026-09-05 至 2026-09-08",
        "tools": [
            {
                "name": "DeepSeek",
                "version": "DeepSeek-V4.1-Flash-1214",
                "developer": "深度求索（DeepSeek）",
                "access": "命令行与编辑器插件",
                "purpose": "文献题录核对、公式排版、代码调试与语言润色",
            }
        ],
        "records": [
            {
                "title": "光学效率链 LaTeX 公式排版",
                "prompt": "请将推导出的定日镜光学效率链公式转成 LaTeX 代码，保持上下标与符号不变。",
                "equation": r"\eta_{i,t} = \eta_{\mathrm{sb}}\,\eta_{\cos}\,\eta_{\mathrm{at}}\,\eta_{\mathrm{trunc}}\,\eta_{\mathrm{ref}}",
                "ai": "给出了对应 LaTeX 公式代码，并建议将多字符下标置为正体。",
                "member": "逐符号核对物理量、下标与量纲一致性，公式本身由队员推导。",
                "adoption": "约 80%",
                "check": "全部下标、乘积顺序与量纲和队员手工推导逐项一致",
            },
            {
                "title": "向量化光线求交代码调试",
                "prompt": "请排查批量射线与圆柱受光面求交函数在判别式接近零时的数值分支处理。",
                "ai_code": "disc = np.maximum(b * b - 4.0 * a * c, 0.0)",
                "member": "补充外侧首个正根筛选条件并用 2000 组抽样算例独立复算验证。",
                "adoption": "约 50%",
                "check": "约束残差低于 1e-13，与独立复算偏差为 0",
            },
        ],
        "code_rows": [
            {"part": "数据读取与坐标预处理", "ai": "AI 给出读表框架；队员确认全部 1745 面坐标后固化"},
            {"part": "光线追踪与优化求解器", "ai": "由队员主导建模、算法设计与参数设定；AI 仅辅助调试"},
            {"part": "论文文字与图表", "ai": "队员撰写并核对全部数值；AI 仅做排版与语言润色"},
        ],
        "manual_note": "除上述辅助环节外，选题、模型建立、算法设计、参数选择、结果分析与结论均由队员完成。",
    }


def _sample_en_data() -> dict:
    return {
        "competition": "2026 APMCM",
        "problem": "Problem B: Thermal-Moisture Coupled Drying Optimization",
        "use_date": "2026-11-20 to 2026-11-24",
        "tools": [
            {
                "name": "DeepSeek",
                "version": "DeepSeek-V4.1",
                "developer": "DeepSeek",
                "access": "IDE plugin",
                "purpose": "LaTeX formatting, code debugging, and language polishing",
            }
        ],
        "records": [
            {
                "title": "LaTeX equation formatting",
                "prompt": "Please convert our radial diffusion PDE into clean LaTeX without changing symbols.",
                "equation": r"\frac{\partial C}{\partial t} = \frac{1}{r}\frac{\partial}{\partial r}\left(r D \frac{\partial C}{\partial r}\right)",
                "ai": "Returned LaTeX code with radial derivative formatting.",
                "member": "Checked every symbol, boundary condition, and unit against team derivations.",
                "adoption": "About 80%",
                "check": "Verified term-by-term against analytical radial balance",
            }
        ],
        "code_rows": [
            {"part": "Core FVM solver", "ai": "Designed and verified by team; AI assisted only with debugging"},
        ],
    }


def test_build_tex_zh_and_en_and_forbidden_guards() -> None:
    tex_zh = gen.build_tex(_sample_zh_data())
    for marker in (
        "一、基本信息",
        "二、使用原则与范围",
        "三、具体使用记录",
        "四、采纳与人工核验",
        "五、代码与数据说明",
        "六、人工主导说明",
        "DeepSeek（DeepSeek-V4.1-Flash-1214，深度求索（DeepSeek））",
        "使用日期：2026-09-05 至 2026-09-08",
        r"\textbf{提示词：}",
        r"\textbf{队员：}",
    ):
        assert marker in tex_zh

    tex_en = gen.build_tex_en(_sample_en_data())
    for marker in (
        "1.\\quad AI Tools and Scope",
        "2.\\quad Principles and Scope",
        "3.\\quad Representative Usage Records",
        "4.\\quad Adoption and Human Verification",
        "5.\\quad Code and Data Statement",
        "6.\\quad Human-Led Work and Responsibility",
        "Dates of use: 2026-11-20 to 2026-11-24.",
    ):
        assert marker in tex_en

    # ZCode as tool or developer MUST be rejected
    bad_zcode = _sample_zh_data()
    bad_zcode["tools"][0]["developer"] = "ZCode"
    with pytest.raises(ValueError, match="ZCode"):
        gen.build_tex(bad_zcode)

    # Forbidden phrase in ordinary text rejected
    bad_phrase = _sample_zh_data()
    bad_phrase["records"][0]["member"] = "我们逐项核对，本参赛队确认无误。"
    with pytest.raises(ValueError, match="禁用表述"):
        gen.build_tex(bad_phrase)

    # CJK in English statement rejected
    bad_en = _sample_en_data()
    bad_en["records"][0]["prompt"] = "请翻译公式"
    with pytest.raises(ValueError, match="中文"):
        gen.build_tex_en(bad_en)


def test_no_compile_removes_stale_pdf(tmp_path: Path) -> None:
    work = tmp_path / "work"
    (work / "reports").mkdir(parents=True)
    (work / "paper" / "ai_tools").mkdir(parents=True)
    (work / "reports" / "AI_TOOL_USAGE.json").write_text(
        json.dumps(_sample_zh_data(), ensure_ascii=False), encoding="utf-8"
    )
    stale = work / "paper" / "ai_tools" / "AI工具使用详情.pdf"
    stale.write_bytes(b"%PDF-1.4 stale")
    rc = gen.main(["--root", str(work), "--no-compile"])
    assert rc == 0
    assert (work / "paper" / "ai_tools" / "AI工具使用详情.tex").is_file()
    assert not stale.exists()


@pytest.mark.skipif(not shutil.which("xelatex"), reason="xelatex not installed")
def test_compile_zh_pdf_and_delivery_template_check(tmp_path: Path) -> None:
    work = tmp_path / "work"
    (work / "reports").mkdir(parents=True)
    (work / "reports" / "AI_TOOL_USAGE.json").write_text(
        json.dumps(_sample_zh_data(), ensure_ascii=False), encoding="utf-8"
    )
    rc = gen.main(["--root", str(work)])
    assert rc == 0
    pdf_path = work / "paper" / "ai_tools" / "AI工具使用详情.pdf"
    assert pdf_path.is_file()
    with pymupdf.open(pdf_path) as doc:
        assert len(doc) >= 2
        text = "\n".join(p.get_text("text") for p in doc)
        assert "使用原则与范围" in text.replace(" ", "")
        assert "具体使用记录" in text.replace(" ", "")
        assert "人工主导说明" in text.replace(" ", "")
    # Delivery template check passes on unified PDF
    assert _ai_pdf_template_issues(work, pdf_path) == []

    # Bare improvised 1-page PDF must be rejected when AI_TOOL_USAGE.json has real tools
    bare_pdf = tmp_path / "bare.pdf"
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((72, 72), "AI Usage Summary\nWe used DeepSeek for polishing and debugging.")
    doc.save(bare_pdf)
    doc.close()
    issues = _ai_pdf_template_issues(work, bare_pdf)
    assert issues and "make_ai_tools_pdf" in issues[0]
