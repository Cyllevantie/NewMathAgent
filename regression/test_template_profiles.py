# -*- coding: utf-8 -*-
"""The synthesizer dictionary covers every panel/subfigure, and stays fresh."""
from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
DIRECTOR = PROJECT / "skills" / "research-figures" / "director"
if str(DIRECTOR) not in sys.path:
    sys.path.insert(0, str(DIRECTOR))

import build_template_profiles as B  # noqa: E402
import check_template_profiles as C  # noqa: E402


def _manifest(atlas: str) -> dict:
    atlas_root = PROJECT / B.ATLAS_REL
    taxonomy = json.loads((atlas_root / "taxonomy.json").read_text(
        encoding="utf-8-sig"))
    row = next(item for item in taxonomy["figures"]
               if item["index"] == atlas)
    path = atlas_root / row["folder"] / "manifest.json"
    return json.loads(path.read_text(encoding="utf-8-sig"))


class TemplateProfileTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = B.build(PROJECT)

    def test_every_panel_subfigure_has_a_profile(self):
        profiles = self.data["profiles"]
        self.assertEqual(len(profiles), 134)
        self.assertEqual(self.data["scope"]["template_count"], 134)
        for atlas, profile in profiles.items():
            self.assertEqual(profile["atlas"], atlas)
            self.assertIn(profile["medium"], ("panel", "subfigure"))
            self.assertTrue(profile["purpose"].strip())

    def test_profiles_are_deterministic(self):
        self.assertEqual(self.data, B.build(PROJECT))

    def test_generated_config_is_fresh(self):
        result = C.check(PROJECT)
        self.assertTrue(result["ok"], result["issues"])
        self.assertEqual(result["issues"], [])
        self.assertEqual(result["counts"]["templates"], 134)

    def test_mvp_wave_has_only_bindable_families(self):
        profiles = self.data["profiles"]
        eligible = [p for p in profiles.values()
                    if p["synthesis"]["eligible"]]
        self.assertEqual(len(eligible), 51)
        p4 = [p for p in profiles.values()
              if p["synthesis"].get("p4_eligible")]
        self.assertEqual(len(p4), 12)
        for profile in profiles.values():
            expected = ((profile["family"] in B.MVP_FAMILIES
                         or (profile["family"] == "category"
                             and profile["atlas"] in B.CATEGORY_SYNTH))
                        and profile["atlas"] not in B.NON_SYNTH_TEMPLATES
                        and profile["adaptation"]["status"] in ("bind", "recipe")
                        and bool(profile["slots"]["core"]))
            self.assertEqual(profile["synthesis"]["eligible"], expected,
                             profile["atlas"])
            if profile["synthesis"]["eligible"]:
                self.assertIn(profile["synthesis"]["wave"], ("mvp", "category"))
                self.assertTrue(profile["synthesis"]["operations"])

    def test_slots_have_a_role_and_kind(self):
        for atlas, profile in self.data["profiles"].items():
            for slot in (profile["slots"]["core"]
                         + profile["slots"]["optional"]):
                with self.subTest(atlas=atlas, slot=slot.get("name")):
                    self.assertIn(slot["role"], C.ROLES)
                    self.assertIn(slot["kind"], C.KINDS)
                    self.assertNotEqual(slot["role"], "other")
                    self.assertTrue(slot["source"])

    def test_core_slots_match_their_source(self):
        for atlas, profile in self.data["profiles"].items():
            manifest = _manifest(atlas)
            core = [slot["name"] for slot in profile["slots"]["core"]]
            if profile["slots"]["core_source"] == "required_fields":
                expected = [name.split("[", 1)[0].split(".", 1)[0]
                            for name in (manifest.get("required_fields") or [])]
                self.assertEqual(core, list(dict.fromkeys(expected)), atlas)
            else:
                self.assertEqual(manifest.get("required_fields") or [], [], atlas)
                self.assertTrue(core, atlas)

    def test_figure_only_templates_are_not_profiles(self):
        excluded = self.data["excluded_figure_only"]
        self.assertEqual(len(excluded), 8)
        self.assertFalse(set(excluded) & set(self.data["profiles"]))

    def test_known_metadata_gaps_are_declared(self):
        gaps = self.data["summary"]["gaps"]
        self.assertEqual(
            gaps.get("manifest:required_fields_empty"),
            ["D31", "D34", "D35", "D44", "D48", "D83", "D94"])
        self.assertEqual(
            gaps.get("slots:from_draw_body"),
            ["D31", "D34", "D35", "D44", "D48", "D83", "D94"])
        self.assertEqual(
            gaps.get("manifest:data_shape_empty"),
            ["D31", "D34", "D35", "D37", "D44", "D48"])
        self.assertEqual(
            gaps.get("purpose:name_only"),
            ["D31", "D34", "D35", "D37", "D44", "D48"])


if __name__ == "__main__":
    unittest.main()
