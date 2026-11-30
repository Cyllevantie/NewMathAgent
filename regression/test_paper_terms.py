# -*- coding: utf-8 -*-
"""English terminology generator: notation/data sources, no translation."""
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT))

from lib.paper_content import generate_terms  # noqa: E402


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def write_json(path: Path, value) -> None:
    write(path, json.dumps(value, ensure_ascii=False, indent=2))


NOTATION = r"""
\section{Notations}
\begin{longtable}{@{}p{0.18\textwidth}p{0.62\textwidth}p{0.16\textwidth}@{}}
\toprule
Symbol & Description & Unit \\
\midrule
\endhead
$C$ & Moisture content & kg/kg \\
$T$ & Temperature & °C \\
\bottomrule
\end{longtable}
"""


def make_root() -> Path:
    root = Path(tempfile.mkdtemp(prefix="paper_terms_"))
    write(root / "config/paper_terms_vocabulary.json",
          (PROJECT / "config/paper_terms_vocabulary.json").read_text(encoding="utf-8"))
    write(root / "paper/sections/3_notations.tex", NOTATION)
    write_json(root / "figures/DATA_MANIFEST.json", {
        "schema_version": 2,
        "figures": {"f": {"fields": {
            "C": {"unit": "kg/kg"},
            "T": {"unit": "°C"},
            "C_surface": {"unit": "kg/kg"},
            "t_h": {"unit": "h"},
            "level": {"unit": "1"},
            "rho_s": {"unit": "kg/m^3"},
        }}},
    })
    return root


class PaperTermsTests(unittest.TestCase):
    def setUp(self):
        self.root = make_root()
        self.addCleanup(shutil.rmtree, self.root, True)

    def terms(self):
        return json.loads((self.root / "reports/PAPER_TERMS.json")
                          .read_text(encoding="utf-8"))["terms"]

    def by_id(self):
        return {t["id"]: t for t in self.terms()}

    def test_notation_and_data_sources_are_merged(self):
        result = generate_terms(self.root)
        self.assertEqual(result["status"], "PASS")
        terms = self.by_id()
        self.assertEqual(terms["moisture_content"]["english"], "Moisture content")
        self.assertEqual(terms["moisture_content"]["symbol"], "C")
        self.assertEqual(terms["temperature"]["english"], "Temperature")
        self.assertEqual(terms["surface_moisture_content"]["english"],
                         "surface moisture content")
        self.assertEqual(terms["time"]["english"], "time")
        self.assertNotIn("unit", terms["time"])
        self.assertEqual(terms["solid_density"]["english"], "solid density")
        self.assertNotIn("level", terms)
        self.assertNotIn("description", terms)

    def test_existing_manual_terms_win_and_are_reported_as_conflicts(self):
        write_json(self.root / "reports/PAPER_TERMS.json", {
            "schema_version": 1,
            "terms": [
                {"id": "moisture_content", "english": "water content"},
                {"id": "custom_term", "english": "custom term",
                 "source": "https://example.org/terms#custom"},
            ],
        })
        result = generate_terms(self.root)
        terms = self.by_id()
        self.assertEqual(terms["moisture_content"]["english"], "water content")
        self.assertEqual(terms["custom_term"]["english"], "custom term")
        self.assertEqual(terms["custom_term"]["source"],
                         "https://example.org/terms#custom")
        self.assertTrue(any(c["id"] == "moisture_content" for c in result["conflicts"]))
        self.assertGreaterEqual(result["added"], 1)

    def test_force_rebuilds_from_sources(self):
        write_json(self.root / "reports/PAPER_TERMS.json", {
            "schema_version": 1,
            "terms": [{"id": "custom_term", "english": "custom term"}],
        })
        generate_terms(self.root, force=True)
        terms = self.by_id()
        self.assertNotIn("custom_term", terms)
        self.assertIn("moisture_content", terms)

    def test_chinese_notation_is_not_translated(self):
        path = self.root / "paper/sections/3_notations.tex"
        path.write_text(NOTATION.replace("Moisture content", "含水率"),
                        encoding="utf-8")
        result = generate_terms(self.root)
        terms = self.terms()
        self.assertTrue(all(not any("一" <= ch <= "鿿" for ch in
                                    str(t.get("english", ""))) for t in terms))
        # Data manifest still supplies the English moisture concept.
        self.assertIn("moisture_content", self.by_id())
        self.assertTrue(any(x["source"].endswith("3_notations.tex")
                            for x in result["unresolved"]), result["unresolved"])

    def test_missing_vocabulary_leaves_data_fields_for_the_writer(self):
        (self.root / "config/paper_terms_vocabulary.json").unlink()
        result = generate_terms(self.root)
        unresolved = {x["key"] for x in result["unresolved"]}
        self.assertIn("C_surface", unresolved)
        self.assertIn("t_h", unresolved)
        # The English notation table still supplies the concepts it defines.
        self.assertIn("moisture_content", self.by_id())

    def test_unknown_data_fields_are_listed_for_the_writer(self):
        write_json(self.root / "figures/DATA_MANIFEST.json", {
            "schema_version": 2,
            "figures": {"f": {"fields": {
                "C": {"unit": "kg/kg"},
                "mystery_field": {"unit": "1"},
                "level": {"unit": "1"},
            }}},
        })
        result = generate_terms(self.root)
        unresolved = {x["key"]: x for x in result["unresolved"]}
        self.assertIn("mystery_field", unresolved)
        self.assertNotIn("level", unresolved)
        self.assertIn("DATA_MANIFEST", unresolved["mystery_field"]["source"])


if __name__ == "__main__":
    unittest.main()
