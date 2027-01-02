#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_roles 报告绑定的契约用例（v8.4.0 / B-121）。"""
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "ship-it" / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import check_roles as CR

N = chr(10)


class C1SpecHashMatchTest(unittest.TestCase):
    def _dir(self, tmp):
        d = Path(tmp)
        (d / "2026-12-30-auditor.md").write_text("spec_hash: aaaa" + N, encoding="utf-8")
        (d / "2026-12-30-v822-auditor.md").write_text("spec_hash: bbbb" + N, encoding="utf-8")
        return d

    def test_c1_matches_by_hash(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = self._dir(tmp)
            r = CR.resolve_report_filename(d, "2026-12-30", "auditor", "bbbb")
            self.assertEqual(r, "2026-12-30-v822-auditor.md")

    def test_c1_exact_name_when_hash_matches(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = self._dir(tmp)
            r = CR.resolve_report_filename(d, "2026-12-30", "auditor", "aaaa")
            self.assertEqual(r, "2026-12-30-auditor.md")

    def test_c1_exact_name_without_hash_wins(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            (d / "2026-12-30-auditor.md").write_text("no hash here" + N, encoding="utf-8")
            (d / "2026-12-30-v822-auditor.md").write_text("spec_hash: bbbb" + N, encoding="utf-8")
            r = CR.resolve_report_filename(d, "2026-12-30", "auditor", "cccc")
            self.assertEqual(r, "2026-12-30-auditor.md")

    def test_c1_none_when_no_candidate(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            r = CR.resolve_report_filename(d, "2026-12-30", "nope", "aaaa")
            self.assertIsNone(r)


class C2LegacyFallbackTest(unittest.TestCase):
    def test_c2_no_hash_falls_back_to_mtime(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            (d / "2026-12-30-x-auditor.md").write_text("no hash" + N, encoding="utf-8")
            r = CR.resolve_report_filename(d, "2026-12-30", "auditor", "cccc")
            self.assertIsNotNone(r)

    def test_c2_read_spec_hash(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            f = d / "x.md"
            f.write_text("spec_hash: ABCD" + N, encoding="utf-8")
            self.assertEqual(CR._read_spec_hash(f), "abcd")
            f2 = d / "y.md"
            f2.write_text("no hash" + N, encoding="utf-8")
            self.assertIsNone(CR._read_spec_hash(f2))


class C3DateOptionalTest(unittest.TestCase):
    def test_c3_date_optional_parser(self):
        p = CR.build_parser()
        args = p.parse_args(["--spec", "docs/specs/2026-12-30-x.md", "--stage", "sign"])
        self.assertIsNone(args.date)

    def test_c3_date_still_accepted(self):
        p = CR.build_parser()
        args = p.parse_args(["--date", "2026-12-30", "--stage", "sign"])
        self.assertEqual(args.date, "2026-12-30")


class C4PathSafetyTest(unittest.TestCase):
    def test_c4_read_missing_returns_none(self):
        missing = Path("/nonexistent/xxx.md")
        self.assertIsNone(CR._read_spec_hash(missing))


class C5VersionTest(unittest.TestCase):
    def test_c5_version_format(self):
        skill = (SCRIPTS.parent / "SKILL.md").read_text(encoding="utf-8")
        self.assertRegex(skill, r"(?m)^version: \d+\.\d+\.\d+$")


if __name__ == "__main__":
    unittest.main()
