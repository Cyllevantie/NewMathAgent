"""⑭ layout before/after capture and ⑮ version binding, without a model or XeLaTeX."""
import asyncio
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_workflow import load_server

from lib.delivery.checks import paper_figure_copy_issues
from lib.publication import layout_review as layout


class LayoutReviewTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        self.fixture = "\n".join((
            "The bound is limited to steady state.",
            r"\begin{figure}[t]",
            r"\includegraphics[width=.7\linewidth]{figures/field.pdf}",
            r"\caption{Recorded field}",
            r"\end{figure}",
            "The result is 21.",
        ))
        self.put("paper/main.tex", self.fixture)
        for path in ("paper/figures/field.pdf", "figures/field.pdf"):
            self.put(path, b"registered old figure")
        manifest = {"schema_version": 1, "figures": {"field": {
            "artifacts": ["figures/field.pdf"], "claim": "recorded field", "caption": "Recorded field"}}}
        self.put("figures/manifest.json", json.dumps(manifest))

    def put(self, rel, text):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode("utf-8") if isinstance(text, str) else text)

    def begin(self, author="revisionA"):
        return layout.begin(self.root, source_digest="source", author_receipts={"write": author})

    def test_whitespace_spacing_and_a_whole_float_move_are_pure_layout(self):
        before = self.begin()
        self.assertEqual(layout.finish(self.root, before)["changes"], [])
        self.put("paper/main.tex", "\n".join((
            "The bound is limited to steady state.",
            r"\vspace{4pt}",
            "The result is 21.",
            r"\begin{figure}[!h]",
            r"\includegraphics[width=.85\linewidth]{figures/field.pdf}",
            r"\caption{Recorded field}",
            r"\end{figure}",
        )))
        delta = layout.finish(self.root, before)
        self.assertEqual(delta["status"], "CLEAR")
        self.assertEqual(delta["changes"], [{"kind": "layout", "file": "paper/main.tex"}])
        self.assertEqual(delta["asset_version"], layout.current_asset_version(self.root))

    def test_content_changes_preserve_before_excerpt_through_retry(self):
        before = self.begin()
        self.put("paper/main.tex", self.fixture.replace("is limited to steady state", "is unrestricted"))
        retry_base = self.begin()
        self.assertEqual(retry_base["version"], before["version"])
        self.put("paper/main.tex", self.fixture.replace("21.", r"$x = 12$.").replace("limited to steady state", "unrestricted"))
        delta = layout.finish(self.root, retry_base)
        self.assertEqual(delta["status"], "REVIEW")
        self.assertEqual(delta["changes"][0]["kind"], "formula")
        self.assertTrue(any("limited to steady state" in line for line in delta["changes"][0]["excerpt"]))
        self.assertEqual(layout.finish(self.root, self.begin("revisionB"))["status"], "CLEAR")

    def test_root_and_paper_copies_updated_together_are_not_pure_layout(self):
        before = self.begin()
        recorded = layout.finish(self.root, before)
        self.put("paper/figures/field.pdf", b"different new figure")
        self.put("figures/field.pdf", b"different new figure")
        self.assertEqual(paper_figure_copy_issues(self.root), [])
        self.assertNotEqual(layout.current_asset_version(self.root), recorded["asset_version"])
        self.assertIn("figures/field.pdf", layout.verify_note(self.root))
        delta = layout.finish(self.root, before)
        self.assertEqual(delta["status"], "REVIEW")
        self.assertEqual({row["file"] for row in delta["changes"] if row["kind"] == "figure_asset"},
                         {"figures/field.pdf", "paper/figures/field.pdf"})

    def test_appendix_recorder_and_manifest_catch_change_through_custom_macro(self):
        self.put("paper_appendix/main.tex", r"\customplot")
        self.put("paper_appendix/generated/anchor.png", b"first output")
        self.put("paper_appendix/main.fls", "PWD " + str(self.root / "paper_appendix")
                 + '\nINPUT "generated/anchor.png"\n')
        manifest = json.loads((self.root / "figures/manifest.json").read_text(encoding="utf-8"))
        manifest["figures"]["anchored"] = {"artifacts": ["figures/anchor.png"], "claim": "old"}
        self.put("figures/manifest.json", json.dumps(manifest))
        self.put("figures/anchor.png", b"first output")
        before = self.begin()
        self.assertIn("paper_appendix/generated/anchor.png", before["assets"])
        self.assertIn("anchored", before["manifest"])
        manifest["figures"]["anchored"]["claim"] = "updated"
        self.put("figures/manifest.json", json.dumps(manifest))
        delta = layout.finish(self.root, before)
        self.assertIn("recorder", delta["coverage"]["paper_appendix"])
        self.assertEqual([(d["kind"], d["file"], d["figure_id"]) for d in delta["changes"]],
                         [("figure_manifest", "figures/manifest.json", "anchored")])

    def test_post_layout_source_change_does_not_keep_a_stale_clear_hint(self):
        self.assertEqual(layout.finish(self.root, self.begin())["status"], "CLEAR")
        self.put("paper/main.tex", self.fixture.replace("limited to steady state", "unrestricted"))
        hint = layout.verify_note(self.root)
        self.assertIn("content_or_unclassified", hint)
        self.assertIn("paper/main.tex", hint)
        self.assertNotIn("CLEAR", hint)

    def test_driver_captures_before_format_and_verify_digests_track_cited_assets(self):
        server = load_server(self.root)
        format_stage = server.STAGES[server.STAGE_IDX["format"]]
        verify_stage = server.STAGES[server.STAGE_IDX["verify"]]
        calls = []

        async def worker(prompt, sid, cap=None):
            calls.append(sid)
            self.assertTrue((self.root / layout.BASELINE_REL).is_file())
            self.put("paper/main.tex", self.fixture.replace("The result is 21.", "The result is 22."))
            self.put("reports/FORMAT_REPORT.md", "版式记录 " * 50)
            return 0, "", False

        server._call = worker
        self.assertEqual(asyncio.run(server.run_stage(format_stage)), "ok")
        self.assertEqual(calls, ["format"])
        diff = json.loads((self.root / layout.REPORT_REL).read_text(encoding="utf-8"))
        self.assertEqual(diff["changes"][0]["kind"], "numeric_literal")
        old_digest = server._input_digest(verify_stage)
        self.put("paper/figures/field.pdf", b"late figure copy")
        self.assertNotEqual(old_digest, server._input_digest(verify_stage))
