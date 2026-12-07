# -*- coding: utf-8 -*-
"""P6.4: select a mechanism schematic from a claim description."""
from __future__ import annotations

import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
DIRECTOR = PROJECT / "skills" / "research-figures" / "director"
if str(DIRECTOR) not in sys.path:
    sys.path.insert(0, str(DIRECTOR))

import check_synthesis_print as PRINT  # noqa: E402
import mechanism_select as M  # noqa: E402
import schematic_ir as S  # noqa: E402
import synthesis_candidates as C  # noqa: E402
import synthesis_planner as P  # noqa: E402
from render_synth import render_ir  # noqa: E402

# One description per schematic kind.  These are claim statements, not
# template names: the selector must infer the kind from the words alone.
CASES = {
    "incline": "斜面上放一个物块，受重力、支持力与摩擦力，倾角 30°。",
    "block": "水平地面上的物块受支持力 N、重力 mg、摩擦力 f 与斜向上推力 F。",
    "pulley": "定滑轮与动滑轮组成的提升装置，绳绕过两轮，动滑轮下挂重物。",
    "cylinder_section": "沿轴线剖开空心圆筒，剖面标注壁厚、内径、外径与长度。",
    "force_diagram": "对小球作受力分析，力箭头按角度与长度从中心向外画出。",
    "flange": "带中心孔与均布螺栓孔的法兰盘，标注外径与厚度。",
    "concentric": "同心多层圆筒的横截面，三层同心环，各层壁厚不同。",
    "nozzle": "收敛-扩张喷管的轴对称剖面，标注喉部与出口尺寸。",
    "quarter_sphere": "球体去掉四分之一，画出球面经纬线与两个剖切面。",
    "spring": "弹簧振子由墙经水平弹簧连接物块，标出平衡位置与位移 x。",
    "connected_blocks": "水平桌面上物块经桌边滑轮用绳连接悬挂物块，形成连接体。",
    "cart": "水平轨道上的小车，车顶小旗，速度箭头向右，轨道下方标位移。",
    "three_force": "两根绳从天花板两个固定点汇于 C 点，下方悬挂重物，三力平衡。",
    "polar_rose": "极坐标下绘制心脏线 r = a(1+cosθ)，极角每 30° 一条网格线。",
    "cycloid": "圆沿直线滚动，圆周上一点 P 的轨迹为摆线，标出滚动圆与半径。",
    "conic_panels": "同一行并置椭圆、抛物线与双曲线，标出焦点与准线。",
    "conic_section": "双圆锥的二维投影，斜截面截出椭圆，交线加粗。",
    "entity_graph": "实体关系示意图，给出流程、结构关系、边界条件与变量关系。",
    "cylinder_assembly": "空心圆筒的外观整体，不剖切，用渐变表现体积。",
    "radial_cylinder": "纵剖圆柱并镜像径向场，几何与径向湿度场同屏。",
    "quadric3d": "展示单叶双曲面与双叶双曲面的三维形状。",
    "transparent_cylinder": "透明线框显示空心圆筒，中部开窗露出内孔与内部贯通关系。",
    "oblique_section": "圆柱被斜平面切开，橙色标出斜切面与可见母线。",
    "hollow_cylinder": "等轴测线框画空心圆筒，中部开窗，标注壁厚与内孔。",
    "sphere_assembly": "半球壳剖切，画出外球面、内球面与环形剖切面。",
    "quarter_sphere_section": "圆环体去掉四分之一，画出环面网格、管径与环半径。",
    "radial_control_volumes": "圆截面上的中心控制体、内部环形控制体与表面控制体，画出同心圆与热湿边界箭头。",
    "radial_fv_strip": "把径向网格沿半径展开成有限体积条带，标出节点与界面位置。",
    "radial_fv_pair": "圆截面控制体与半径展开的有限体积网格并置，说明径向离散。",
    "cylinder_radial_pair": "圆柱几何与径向截面的传递方向：顶部热空气传入，底部水分传出，右侧画出环形微元。",
    "region_overlap": "两条无信号记录共同排除后，剩下的公共区域是两圆的交集。",
    "coverage_layout": "21 个站点按环形布点，覆盖圆半径 1800 m，近站凸包覆盖目标区域。",
    "sector_region": "第二站候选区域是张角 37° 的扇形，方位角左右对称。",
    "route_map": "清扫路径按访问顺序连接，起点和终点都在目标边界内。",
    "geometry_construction": "作辅助线得到垂足，利用相似三角形和切线关系证明。",
    "axonometric_sketch": "用轴测斜投影画三维点、线与平面，虚线表示遮挡边。",
    "process_steps": "把策略分成四步，先构造候选集，再联合选择，最后检查结束条件。",
    "graph_count": "用几个小图枚举三角形与一条边两种情形，按顶点覆盖计数。",
}


def _claim(statement: str, **extra) -> dict:
    return {"claim_id": "M-test", "claim_type": "mechanism",
            "evidence_shape": "geometry", "statement": statement, **extra}


class MechanismSelectTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.profiles = P.load_profiles(PROJECT)
        cls.grammar = P.load_grammar(PROJECT)
        cls.figures = {
            "q1_field": {
                "figure_id": "q1_field",
                "fields": {
                    "r_cm": {"shape": [5], "roles": ["spatial"], "unit": "cm"},
                    "t_s": {"shape": [6], "roles": ["time"], "unit": "s"},
                    "T_field": {"shape": [6, 5], "roles": ["value"], "unit": "°C"},
                },
                "structures": [
                    {"kind": "grid", "x": "r_cm", "y": "t_s", "value": "T_field"},
                ],
            },
        }

    def test_signatures_cover_every_mechanism_template(self):
        mechanism = {str(profile.get("atlas"))
                     for profile in self.profiles.values()
                     if profile.get("family") == "mechanism"}
        signatures = M.signature_templates()
        self.assertEqual(set(signatures.values()), mechanism)
        self.assertEqual(set(signatures), S.SCHEMATIC_KINDS)

    def test_every_description_selects_its_kind(self):
        for expected, statement in CASES.items():
            with self.subTest(kind=expected):
                got = M.select(_claim(statement), self.profiles)
                self.assertTrue(got, statement)
                self.assertEqual(got[0]["kind"], expected,
                                 [(item["kind"], item["score"]) for item in got])
                self.assertGreaterEqual(got[0]["score"], M.MIN_SCORE)

    def test_data_claim_never_gets_a_schematic(self):
        claim = {
            "claim_id": "Q1.1", "claim_type": "spatial_structure",
            "evidence_shape": "grid",
            "statement": "预热 1800 s 内温度场由均匀 28.0 °C 发展为表面 "
                         "36.786 °C、中心 33.577 °C。",
            "evidence_refs": [{"bundle": "q1_field", "structure": "grid",
                               "fields": {"x": "r_cm", "y": "t_s",
                                          "value": "T_field"}}],
        }
        self.assertFalse(M.is_mechanism_claim(claim))
        self.assertEqual(M.select(claim, self.profiles), [])
        items = C.candidates_for_claim(claim, self.figures,
                                       profiles=self.profiles,
                                       grammar=self.grammar)
        self.assertTrue(items, "有充分网格输入时仍应给出数据图候选")
        self.assertFalse(any(item["family"] == "mechanism" for item in items))

    def test_mechanism_claim_without_a_cue_gets_no_candidate(self):
        claim = _claim("该过程说明了机理。")
        self.assertEqual(M.select(claim, self.profiles), [])
        self.assertEqual(C.candidates_for_claim(
            claim, self.figures, profiles=self.profiles,
            grammar=self.grammar), [])

    def test_radial_pair_candidate_renders(self):
        claim = _claim("圆截面控制体与半径展开的有限体积网格并置，说明径向离散。")
        items = C.candidates_for_claim(claim, self.figures,
                                       profiles=self.profiles,
                                       grammar=self.grammar)
        item = next(item for item in items
                    if item["synth"]["template"] == "D110")
        self.assertEqual(item["synth"]["ir"]["mark"]["kind"],
                         "radial_fv_pair")
        self.assertEqual(item["synth"]["ir"]["layout"]["width_mm"], 160.0)
        with tempfile.TemporaryDirectory(prefix="radial_pair_") as td:
            out = Path(td) / "radial_pair.png"
            render_ir(item["synth"]["ir"], PROJECT, out)
            self.assertTrue(out.is_file())
            self.assertGreater(out.stat().st_size, 8_000)

    def test_suggest_from_methods_scans_methods_and_added_methods(self):
        methods_doc = {
            "schema_version": 1,
            "methods": [{
                "method_id": "M-FVM",
                "name": "径向控制体离散",
                "kind": "numerical",
                "problem": "Q1",
                "statement": "采用同心圆控制体与径向离散进行有限体积积分。",
                "objects": ["中心控制体", "环形微元"],
                "relations": ["热湿通量平衡"],
                "where_used": ["3.1"],
            }],
        }
        notes_doc = {
            "schema_version": 1,
            "notes": [{
                "method_id": "M-FVM",
                "status": "implemented",
                "implemented_as": "按径向网格展开有限体积步长",
                "where": "code/q1.py:solve",
            }],
            "added_methods": [{
                "method_id": "M-CODE-HEUR",
                "name": "两阶段混合启发式重加权",
                "kind": "algorithm",
                "problem": "Q2",
                "statement": "先构造候选集再进行多阶段迭代重加权与收敛判断。",
                "objects": ["候选集", "权重向量"],
                "relations": ["迭代更新"],
                "where_used": ["4.2"],
                "implemented_as": "在主求解器中新增两阶段重加权循环",
                "where": "code/q2.py:reweight",
            }],
        }
        doc = M.suggest_from_methods(methods_doc, notes_doc, profiles=self.profiles)
        self.assertEqual(doc["method_count"], 2)
        self.assertEqual(doc["suggested_count"], 2)
        by_id = {s["method_id"]: s for s in doc["suggestions"]}
        self.assertIn("spatial_boundary", by_id["M-FVM"]["triggers"])
        self.assertIn("non_trivial_discretization", by_id["M-FVM"]["triggers"])
        self.assertEqual(by_id["M-FVM"]["recommended_route"], "atlas_schematic")
        self.assertTrue(by_id["M-FVM"]["template_matches"])
        self.assertIn("added_code_algorithm", by_id["M-CODE-HEUR"]["triggers"])
        self.assertIn(by_id["M-CODE-HEUR"]["recommended_route"], {"drawio_block", "atlas_schematic"})

    def test_cli_scans_methods_and_notes_markdown(self):
        with tempfile.TemporaryDirectory(prefix="mech_cli_") as td:
            root = Path(td)
            (root / "reports").mkdir()
            (root / "reports" / "METHODS.json").write_text(json.dumps({
                "schema_version": 1,
                "methods": [{
                    "method_id": "M-GEO",
                    "name": "覆盖圆交集",
                    "kind": "mechanism",
                    "problem": "Q1",
                    "statement": "两条无信号记录共同排除后，剩下的公共区域是两圆的交集。",
                    "objects": ["圆 A", "圆 B"],
                    "relations": ["交集"],
                    "where_used": ["3.1"],
                }],
            }, ensure_ascii=False), encoding="utf-8")
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = M.main(["--root", str(root), "--markdown", "--out", "reports/mech_scan.json"])
            self.assertEqual(rc, 0)
            self.assertIn("M-GEO", buf.getvalue())
            out = json.loads((root / "reports" / "mech_scan.json").read_text(encoding="utf-8"))
            self.assertEqual(out["method_count"], 1)

    def test_mechanism_candidate_carries_ir_and_renders(self):
        claim = _claim("斜面上放一个物块，受重力、支持力与摩擦力，倾角 30°。")
        items = C.candidates_for_claim(claim, self.figures,
                                       profiles=self.profiles,
                                       grammar=self.grammar)
        self.assertTrue(items)
        item = items[0]
        self.assertEqual(item["synth"]["template"], "D82")
        ir = item["synth"]["ir"]
        self.assertEqual(ir["mark"]["kind"], "incline")
        self.assertEqual(item["synth"]["plan"]["mode"], "synthesize")
        self.assertEqual(item["atlas"], "custom:" + ir["id"])
        self.assertEqual(PRINT._check_one(
            ir, PROJECT, self.profiles["D82"]), [])
        with tempfile.TemporaryDirectory(prefix="mechanism_") as td:
            out = Path(td) / "incline.png"
            render_ir(ir, PROJECT, out)
            self.assertTrue(out.is_file())
            self.assertGreater(out.stat().st_size, 8_000)

    def test_suggest_from_methods_scans_methods_and_added_methods(self):
        methods_doc = {
            "schema_version": 1,
            "methods": [{
                "method_id": "M-FVM",
                "name": "径向控制体离散",
                "kind": "numerical",
                "problem": "Q1",
                "statement": "采用同心圆控制体与径向离散进行有限体积积分。",
                "objects": ["中心控制体", "环形微元"],
                "relations": ["热湿通量平衡"],
                "where_used": ["3.1"],
            }],
        }
        notes_doc = {
            "schema_version": 1,
            "notes": [{
                "method_id": "M-FVM",
                "status": "implemented",
                "implemented_as": "按径向网格展开有限体积步长",
                "where": "code/q1.py:solve",
            }],
            "added_methods": [{
                "method_id": "M-CODE-HEUR",
                "name": "两阶段混合启发式重加权",
                "kind": "algorithm",
                "problem": "Q2",
                "statement": "先构造候选集再进行多阶段迭代重加权与收敛判断。",
                "objects": ["候选集", "权重向量"],
                "relations": ["迭代更新"],
                "where_used": ["4.2"],
                "implemented_as": "在主求解器中新增两阶段重加权循环",
                "where": "code/q2.py:reweight",
            }],
        }
        doc = M.suggest_from_methods(methods_doc, notes_doc, profiles=self.profiles)
        self.assertEqual(doc["method_count"], 2)
        self.assertEqual(doc["suggested_count"], 2)
        by_id = {s["method_id"]: s for s in doc["suggestions"]}
        self.assertIn("spatial_boundary", by_id["M-FVM"]["triggers"])
        self.assertIn("non_trivial_discretization", by_id["M-FVM"]["triggers"])
        self.assertEqual(by_id["M-FVM"]["recommended_route"], "atlas_schematic")
        self.assertTrue(by_id["M-FVM"]["template_matches"])
        self.assertIn("added_code_algorithm", by_id["M-CODE-HEUR"]["triggers"])
        self.assertIn(by_id["M-CODE-HEUR"]["recommended_route"], {"drawio_block", "atlas_schematic"})

    def test_cli_scans_methods_and_notes_markdown(self):
        with tempfile.TemporaryDirectory(prefix="mech_cli_") as td:
            root = Path(td)
            (root / "reports").mkdir()
            (root / "reports" / "METHODS.json").write_text(json.dumps({
                "schema_version": 1,
                "methods": [{
                    "method_id": "M-GEO",
                    "name": "覆盖圆交集",
                    "kind": "mechanism",
                    "problem": "Q1",
                    "statement": "两条无信号记录共同排除后，剩下的公共区域是两圆的交集。",
                    "objects": ["圆 A", "圆 B"],
                    "relations": ["交集"],
                    "where_used": ["3.1"],
                }],
            }, ensure_ascii=False), encoding="utf-8")
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = M.main(["--root", str(root), "--markdown", "--out", "reports/mech_scan.json"])
            self.assertEqual(rc, 0)
            self.assertIn("M-GEO", buf.getvalue())
            out = json.loads((root / "reports" / "mech_scan.json").read_text(encoding="utf-8"))
            self.assertEqual(out["method_count"], 1)


if __name__ == "__main__":
    unittest.main()
