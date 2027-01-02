#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""issue_loop.py 的契约用例（v8.3.0 / #8）。"""
import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "ship-it" / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import issue_loop as L

NOW = datetime(2026, 12, 30, 12, 0, 0, tzinfo=timezone.utc)

class C1SyncTest(unittest.TestCase):
    def test_c1_build_queue_basic(self):
        issues = [{"number": 1, "title": "[P0] a", "labels": [{"name": "priority:P0"}],
                   "createdAt": NOW.isoformat(), "body": ""}]
        q, warnings, skipped = L.build_queue(issues, "r/r", NOW)
        self.assertEqual(q["total"], 1)
        self.assertEqual(skipped, 0)
        self.assertEqual(q["items"][0]["state"], "pending")

    def test_c1_skips_invalid_issue(self):
        issues = [{"number": 1, "title": "ok", "labels": [], "createdAt": NOW.isoformat(), "body": ""},
                  {"title": "缺 number"},
                  {"number": 3, "title": ""}]
        q, warnings, skipped = L.build_queue(issues, "r/r", NOW)
        self.assertEqual(skipped, 2)
        self.assertEqual(q["total"], 1)

    def test_c1_merge_preserves_state(self):
        old = {"items": [{"number": 1, "state": "done", "rounds": [{"round": 1, "state": "done"}]}]}
        new = {"items": [{"number": 1, "state": "pending"}, {"number": 2, "state": "pending"}]}
        merged = L.merge_preserved_states(new, old)
        self.assertEqual(merged["items"][0]["state"], "done")
        self.assertEqual(merged["items"][1]["state"], "pending")


class C2ScoreTest(unittest.TestCase):
    def test_c2_p0_base(self):
        s, r = L.compute_score(["priority:P0"], NOW.isoformat(), 0, NOW)
        self.assertEqual(s, 500)

    def test_c2_p1_with_dependents_and_wait(self):
        old = (NOW - timedelta(days=10)).isoformat()
        s, r = L.compute_score(["priority:P1"], old, 2, NOW)
        self.assertEqual(s, 400 + 100 + 20)

    def test_c2_p3_equals_no_label(self):
        s1, _ = L.compute_score(["priority:P3"], NOW.isoformat(), 0, NOW)
        s2, _ = L.compute_score([], NOW.isoformat(), 0, NOW)
        self.assertEqual(s1, s2)

    def test_c2_top_is_terminal(self):
        old = (NOW - timedelta(days=100)).isoformat()
        s, r = L.compute_score(["priority:top", "priority:P0"], old, 5, NOW)
        self.assertEqual(s, 1000)

    def test_c2_wait_days_capped(self):
        old = (NOW - timedelta(days=100)).isoformat()
        s, _ = L.compute_score(["priority:P2"], old, 0, NOW)
        self.assertEqual(s, 200 + 30 * 2)

    def test_c2_pure_function(self):
        a, _ = L.compute_score(["priority:P1"], NOW.isoformat(), 1, NOW)
        b, _ = L.compute_score(["priority:P1"], NOW.isoformat(), 1, NOW)
        self.assertEqual(a, b)

    def test_c2_reasons_explainable(self):
        s, r = L.compute_score(["priority:P0"], (NOW - timedelta(days=5)).isoformat(), 2, NOW)
        self.assertGreaterEqual(len(r), 3)


class C2DependencyTest(unittest.TestCase):
    def test_c2_parse_dependency_refs(self):
        body = "## 依赖\n- #61\n- #64\n\n## 目标\nxxx"
        self.assertEqual(L.parse_dependency_refs(body), {61, 64})

    def test_c2_parse_no_dependency(self):
        self.assertEqual(L.parse_dependency_refs("## 依赖\n无。\n"), set())
        self.assertEqual(L.parse_dependency_refs("## 目标\nxxx"), set())

    def test_c2_count_dependents(self):
        issues = [{"number": 1, "body": "## 依赖\n- #8"},
                  {"number": 2, "body": "## 依赖\n- #8\n- #3"},
                  {"number": 8, "body": ""}]
        self.assertEqual(L.count_dependents(8, issues), 2)
        self.assertEqual(L.count_dependents(3, issues), 1)


class C3NextTest(unittest.TestCase):
    def test_c3_picks_highest_score(self):
        q = {"items": [{"number": 1, "score": 100, "state": "pending"},
                       {"number": 2, "score": 500, "state": "pending"}]}
        it, err = L.pick_next(q)
        self.assertIsNone(err)
        self.assertEqual(it["number"], 2)

    def test_c3_tie_takes_smallest_number(self):
        q = {"items": [{"number": 9, "score": 500, "state": "pending"},
                       {"number": 3, "score": 500, "state": "pending"}]}
        it, err = L.pick_next(q)
        self.assertEqual(it["number"], 3)

    def test_c3_empty_returns_error(self):
        it, err = L.pick_next({"items": []})
        self.assertIsNone(it)
        self.assertIsNotNone(err)

    def test_c3_ignores_non_pending(self):
        q = {"items": [{"number": 1, "score": 500, "state": "done"},
                       {"number": 2, "score": 100, "state": "pending"}]}
        it, err = L.pick_next(q)
        self.assertEqual(it["number"], 2)


class C4MarkTest(unittest.TestCase):
    def test_c4_apply_mark(self):
        q = {"items": [{"number": 1, "state": "pending"}]}
        q, err = L.apply_mark(q, 1, "done", 3, NOW)
        self.assertIsNone(err)
        self.assertEqual(q["items"][0]["state"], "done")
        self.assertEqual(q["items"][0]["rounds"][0]["round"], 3)

    def test_c4_invalid_state_rejected(self):
        q = {"items": [{"number": 1, "state": "pending"}]}
        q, err = L.apply_mark(q, 1, "bogus", 1, NOW)
        self.assertIsNotNone(err)

    def test_c4_issue_not_in_queue(self):
        q = {"items": []}
        q, err = L.apply_mark(q, 99, "done", 1, NOW)
        self.assertIsNotNone(err)

    def test_c4_idempotent(self):
        q = {"items": [{"number": 1, "state": "pending"}]}
        q, _ = L.apply_mark(q, 1, "in_progress", 1, NOW)
        q, _ = L.apply_mark(q, 1, "in_progress", 1, NOW)
        self.assertEqual(len(q["items"][0]["rounds"]), 1)


class C5RegisterTest(unittest.TestCase):
    def test_c5_priority_from_title_prefix(self):
        import re
        m = re.match(r"^\[(P[0-3])\]", "[P1] xxx")
        self.assertIsNotNone(m)
        self.assertEqual(m.group(1), "P1")

    def test_c5_gh_available_or_reports(self):
        code, out, err = L.run_gh(["--version"])
        self.assertIn(code, (0, 127))


class C6NoLabelTest(unittest.TestCase):
    def test_c6_no_label_gets_100_and_warns(self):
        issues = [{"number": 1, "title": "无标签", "labels": [], "createdAt": NOW.isoformat(), "body": ""},
                  {"number": 2, "title": "[P0] 有", "labels": [{"name": "priority:P0"}],
                   "createdAt": NOW.isoformat(), "body": ""}]
        q, warnings, _ = L.build_queue(issues, "r/r", NOW)
        self.assertEqual(len(warnings), 1)
        self.assertIn("没打 priority 标签", warnings[0])
        self.assertIn("#1", warnings[0])
        n1 = [i for i in q["items"] if i["number"] == 1][0]
        self.assertEqual(n1["priority"], 100)

    def test_c6_p3_no_warning(self):
        issues = [{"number": 1, "title": "[P3] x", "labels": [{"name": "priority:P3"}],
                   "createdAt": NOW.isoformat(), "body": ""}]
        q, warnings, _ = L.build_queue(issues, "r/r", NOW)
        self.assertEqual(len(warnings), 0)


if __name__ == "__main__":
    unittest.main()
