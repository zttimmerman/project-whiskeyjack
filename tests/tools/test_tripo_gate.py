#!/usr/bin/env python3
"""Tests for the Tripo gate in scripts/pipeline.py: no paid `tripo` command is printed unless the brief's
`tripo_reason` says why the free routes don't fit. Nothing is generated: the pipeline only ever prints commands.
Pure Python: python3 tests/tools/test_tripo_gate.py"""
import contextlib
import io
import json
import shlex
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import pipeline as P  # noqa: E402

GENERATED = """asset_id: demo
type: character
brief: "A horned toad."
prompt: "A horned toad."
face_limit: 1000
tripo_model: P1-20260311
triangle_budget: 1100
texture_size: 256
target_size_m: 1.0
pivot: base
palette: [Wet Slate]
"""
REASON = 'tripo_reason: "No CC0 horned toad in the packs we have; scripts can\'t shape a creature."\n'
PAID_STEPS = ("concept", "refine", "variants", "multiview", "model", "rig")


class Gate(unittest.TestCase):
    def setUp(self):
        # Inside the repo because the pipeline records repo-relative paths
        tmp = tempfile.TemporaryDirectory(dir=ROOT / "assets" / "briefs")
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        self.out = self.dir / "out" / "demo"
        for name, value in (("BRIEFS", self.dir), ("MANIFESTS", self.dir / "manifests"), ("TRIPO_OUT", self.dir / "out"),
                            ("_versions", {})):  # {}: don't start Blender or Godot to ask their versions
            patch = mock.patch.object(P, name, value)
            patch.start()
            self.addCleanup(patch.stop)

    def run_pipeline(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.object(sys, "argv", ["pipeline.py", "demo", *argv]), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = P.main()
        return code, out.getvalue(), err.getvalue()

    def brief(self, text):
        (self.dir / "demo.yaml").write_text(text)

    def attempt(self, name, *files, command=None):
        (self.out / name).mkdir(parents=True)
        for f in files:
            (self.out / name / f).write_bytes(f.encode())
        if command:
            (self.out / f"{name}.spend.json").write_text(json.dumps({"status": "generated", "command": command}))
        return self.out / name / files[0]

    def ready_for(self, step):
        """Puts on disk what `step` builds on, and returns the arguments that make it print its paid command."""
        if step == "rig":
            self.attempt("attempt-1", "model.glb")
        elif step in ("refine", "multiview", "model"):
            image = self.attempt("concept-1", "concept.png")
            if step != "refine":
                self.assertEqual(self.run_pipeline("--approve-concept", "1")[0], P.EXIT_OK)
            if step == "model":
                self.attempt("multiview-1", "front_view.png", "back_view.png",
                             command=f"tripo generate image-to-multiview {shlex.quote(P.rel(image))}")
        return {"refine": ["--stage", "concept", "--refine", "1", "--edit", "Shorter horns"],
                "variants": ["--stage", "concept", "--variants", "2"]}.get(step, ["--stage", step])

    def assert_refused(self, result):
        code, out, err = result
        self.assertEqual(code, P.EXIT_ERROR)
        self.assertNotIn("tripo generate", out + err)
        self.assertNotIn("tripo make", out + err)
        self.assertNotIn("tripo anim", out + err)
        for hint in ("tripo_reason", "Pick the route first", "scripted", "shared body", "CC0"):
            self.assertIn(hint, err)


def per_step(check):
    """One test per paid step, each with its own fresh folder."""
    def add(cls):
        for step in PAID_STEPS:
            setattr(cls, f"test_{check.__name__}_{step}", lambda self, step=step: check(self, step))
        return cls
    return add


def refused_without_a_reason(self, step):
    self.brief(GENERATED)
    args = self.ready_for(step)
    manifest = self.dir / "manifests" / "demo.json"
    before = manifest.read_text() if manifest.exists() else None
    self.assert_refused(self.run_pipeline(*args))
    self.assert_refused(self.run_pipeline(*args, "--dry-run"))
    self.assertEqual(manifest.read_text() if manifest.exists() else None, before, "a refusal records nothing")


def allowed_with_a_reason(self, step):
    self.brief(GENERATED + REASON)
    code, out, err = self.run_pipeline(*self.ready_for(step))
    self.assertEqual((code, err), (P.EXIT_AWAITING, ""))
    self.assertRegex(out, r"\n  tripo (generate|make|anim rig) ")
    self.assertIn("No CC0 horned toad", out, "the reason is shown with the command, for the user's confirmation")


@per_step(refused_without_a_reason)
@per_step(allowed_with_a_reason)
class PaidSteps(Gate):
    def test_an_empty_or_non_text_reason_is_no_reason(self):
        for value in ("", '""', '"  "', "true", "null", "[scripts, body]", "|\n  Line one\n  line two"):
            with self.subTest(value):
                self.brief(GENERATED + f"tripo_reason: {value}\n")
                self.assert_refused(self.run_pipeline("--stage", "concept"))


class FreeSteps(Gate):
    def test_a_shipped_asset_needs_no_reason(self):
        self.brief(GENERATED)
        model = self.attempt("attempt-1", "model.glb")
        self.attempt("rig-1", "rigged.glb", command=f"tripo anim rig {shlex.quote(P.rel(model))}")
        for stage in ("concept", "multiview", "model", "rig"):
            with self.subTest(stage):
                self.assertEqual(self.run_pipeline("--stage", stage)[::2], (P.EXIT_OK, ""))
                code, out, _ = self.run_pipeline("--stage", stage)
                self.assertEqual((code, out.splitlines()[0]), (P.EXIT_OK, f"{stage}: up to date"))

    def test_choosing_among_concepts_needs_no_reason(self):
        self.brief(GENERATED)
        self.attempt("concept-1", "concept.png")
        self.assertEqual(self.run_pipeline("--stage", "concept")[0], P.EXIT_AWAITING_APPROVAL)
        self.assertEqual(self.run_pipeline("--approve-concept", "1")[0], P.EXIT_OK)

    def test_committed_scripted_and_sourced_briefs_need_no_reason(self):
        for asset in ("crypt_wall_a", "kaykit_dungeon_wall"):
            (self.dir / "demo.yaml").write_text(
                (ROOT / "assets" / "briefs" / f"{asset}.yaml").read_text().replace(f"asset_id: {asset}", "asset_id: demo"))
            for stage in ("concept", "multiview", "rig"):
                with self.subTest(asset=asset, stage=stage):
                    self.assertEqual(self.run_pipeline("--stage", stage, "--dry-run")[::2], (P.EXIT_OK, ""))


if __name__ == "__main__":
    unittest.main()
