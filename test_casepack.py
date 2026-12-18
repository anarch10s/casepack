import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from casepack import validate


class CasepackTests(unittest.TestCase):
    def scenario(self, evidence):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "clue.txt").write_text("Case evidence")
            (root / "alias.txt").symlink_to(root / "clue.txt")
            manifest = root / "case.json"
            manifest.write_text(json.dumps(dict(title="Demo", evidence=evidence)))
            return validate(manifest)

    def test_demo(self):
        root = Path(__file__).resolve().parent
        r = subprocess.run([sys.executable, str(root / "casepack.py"), str(root / "case.json")],
                           capture_output=True, text=True)
        self.assertEqual((r.returncode, r.stdout), (0, "1 evidence entries ready\n"))

    def test_duplicate_and_missing(self):
        rows = [dict(id="note", kind="document", file=file) for file in ("clue.txt", "missing.txt")]
        self.assertEqual(self.scenario(rows)[1], [
            "note: duplicate ID", "note: missing or invalid evidence file"])

    def test_audio_requires_transcript(self):
        self.assertEqual(self.scenario([dict(id="audio", kind="audio", file="clue.txt")])[1],
                         ["audio: audio needs a local .txt or .md transcript"])

    def test_refuses_unsafe_manifest_paths(self):
        for name in ("../clue.txt", "/clue.txt", "alias.txt", "dir//clue.txt"):
            with self.subTest(name=name):
                self.assertTrue(self.scenario([dict(id="note", kind="document", file=name)])[1])
