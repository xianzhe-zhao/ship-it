#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ledger schema 3 历史轮快照的契约用例（v8.5.0 / #3）。"""
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BOARD = ROOT / "ship-it" / "board"
if str(BOARD) not in sys.path:
    sys.path.insert(0, str(BOARD))

import ledger as L

SPEC = {"status": "signed", "spec": "", "track": "bug", "mode": "单干",
        "issue": "", "revision": "1", "sign_hash": ""}


def _round(spec, issue=None, ws="dev-main"):
    ev = {"at": "2026-12-01T10:00:00+08:00", "type": "round", "by": "lead", "spec": spec, "workspace": ws}
    if issue is not None:
        ev["issue"] = issue
    return ev


def _ring(i, ws="dev-main"):
    return {"at": "2026-12-01T11:00:00+08:00", "type": "ring", "id": i,
            "state": "done", "by": "lead", "workspace": ws}


class C1SplitRoundsTest(unittest.TestCase):
    def test_c1_no_round_single_segment(self):
        segs = L.split_rounds([{"type": "ring", "id": 1}])
        self.assertEqual(len(segs), 1, "C1：无 round 事件必须返回单段")
        self.assertEqual(segs[0]["round"], 1)

    def test_c1_empty_events(self):
        segs = L.split_rounds([])
        self.assertEqual(len(segs), 1, "C1：空列表也必须返回单段")

    def test_c1_three_rounds_three_segments(self):
        events = [_round("a.md"), _ring(1), _round("b.md"), _ring(1), _round("c.md")]
        segs = L.split_rounds(events)
        self.assertEqual(len(segs), 3, "C1：3 个 round 事件必须是 3 段，不是 4 段")
        self.assertEqual([s["round"] for s in segs], [1, 2, 3], "C1：序号必须从 1 连续")

    def test_c1_order_preserved(self):
        events = [_round("a.md"), _ring(1), _ring(2)]
        segs = L.split_rounds(events)
        self.assertEqual(len(segs[0]["events"]), 3, "C1：段内事件顺序与数量不变")


class C2DeriveRoundsTest(unittest.TestCase):
    def test_c2_three_rounds(self):
        events = [_round("a.md", 101), _ring(1), _round("b.md", 102), _ring(2),
                  _round("c.md", 103), _ring(3)]
        with tempfile.TemporaryDirectory() as tmp:
            rounds = L.derive_rounds(events, SPEC, None, None, Path(tmp))
        self.assertEqual(len(rounds), 3, "C2：3 轮返回长度 3")
        self.assertEqual([r["issue"] for r in rounds], ["101", "102", "103"])

    def test_c2_rings_isolated(self):
        events = [_round("a.md", 101), _ring(1), _round("b.md", 102), _ring(2)]
        with tempfile.TemporaryDirectory() as tmp:
            rounds = L.derive_rounds(events, SPEC, None, None, Path(tmp))
        r1_done = [x["id"] for x in rounds[0]["rings"] if x.get("state") == "done"]
        r2_done = [x["id"] for x in rounds[1]["rings"] if x.get("state") == "done"]
        self.assertEqual(r1_done, [1], "C2：第 1 轮只含 ring 1")
        self.assertEqual(r2_done, [2], "C2：第 2 轮只含 ring 2")

    def test_c2_issue_missing(self):
        events = [_round("a.md"), _ring(1)]
        with tempfile.TemporaryDirectory() as tmp:
            rounds = L.derive_rounds(events, SPEC, None, None, Path(tmp))
        self.assertEqual(rounds[0]["issue"], "", "C2：round 事件缺 issue 时为空串，不崩")


class C3RoundsInBoardTest(unittest.TestCase):
    def test_c3_rounds_written_when_round_events(self):
        events = [_round("a.md", 101), _ring(1), _round("b.md", 102), _ring(2)]
        with tempfile.TemporaryDirectory() as tmp:
            b = L.derive(events, SPEC, None, None, Path(tmp))
        self.assertIn("rounds", b, "C3：有 round 事件必须写 rounds[]")
        self.assertEqual(len(b["rounds"]), 2, "C3：长度 = round 事件数")

    def test_c3_rounds_absent_without_round_events(self):
        events = [_ring(1)]
        with tempfile.TemporaryDirectory() as tmp:
            b = L.derive(events, SPEC, None, None, Path(tmp))
        self.assertNotIn("rounds", b, "C3/C6：无 round 事件不写 rounds[]（逐字节兼容）")

    def test_c3_existing_top_level_keys_unchanged(self):
        events = [_round("a.md", 101), _ring(1)]
        with tempfile.TemporaryDirectory() as tmp:
            b = L.derive(events, SPEC, None, None, Path(tmp))
        for key in ("schema", "meta", "stats", "gates", "recent", "workspaces"):
            self.assertIn(key, b, "C3：既有顶层字段 %s 必须仍在" % key)


class C4NewEventTypesTest(unittest.TestCase):
    def test_c4_four_new_types_accepted(self):
        for t in ("change", "merge", "release", "revert"):
            errs = L.validate_event({"at": "x", "type": t, "by": "lead"})
            self.assertEqual(errs, [], "C4：%s 必须被接受，实际 %r" % (t, errs))

    def test_c4_existing_types_still_work(self):
        errs = L.validate_event({"at": "x", "type": "ring", "id": 1, "state": "done", "by": "lead"})
        self.assertEqual(errs, [], "C4：既有 ring 事件校验不变")

    def test_c4_unknown_type_still_rejected(self):
        errs = L.validate_event({"at": "x", "type": "bogus", "by": "lead"})
        self.assertTrue(errs, "C4：未知类型必须仍被拒")


class C5NewRoundIssueTest(unittest.TestCase):
    def test_c5_round_issue_read_back(self):
        ev = _round("a.md", 123)
        self.assertEqual(L._round_issue({"round": 1, "events": [ev]}), "123",
                         "C5：--issue 写入后必须能读回")

    def test_c5_no_issue_empty(self):
        ev = _round("a.md")
        self.assertEqual(L._round_issue({"round": 1, "events": [ev]}), "",
                         "C5：不传 --issue 时为空串")

    def test_c5_issue_optional_in_parser(self):
        ap = L.build_parser()
        args = ap.parse_args(["new-round", "--spec", "docs/specs/x.md"])
        self.assertIsNone(args.issue, "C5：--issue 必须可选")

    def test_c5_issue_accepted_in_parser(self):
        ap = L.build_parser()
        args = ap.parse_args(["new-round", "--spec", "docs/specs/x.md", "--issue", "123"])
        self.assertEqual(args.issue, 123)


class C6BackwardCompatTest(unittest.TestCase):
    def test_c6_no_round_no_rounds_key(self):
        """C6：无 round 事件时 derive() 不写 rounds[]，输出与改动前一致。"""
        events = [_ring(1), {"at": "x", "type": "gate", "name": "g", "by": "gate", "exit": 0}]
        with tempfile.TemporaryDirectory() as tmp:
            b = L.derive(events, SPEC, None, None, Path(tmp))
        self.assertNotIn("rounds", b, "C6：无 round 事件不得写 rounds[]")

    def test_c6_legacy_branch_schema_unchanged(self):
        """C6：legacy 分支（无 workspace 字段）schema 仍是 2。"""
        events = [{"at": "x", "type": "ring", "id": 1, "state": "done", "by": "lead"}]
        with tempfile.TemporaryDirectory() as tmp:
            b = L.derive(events, SPEC, None, None, Path(tmp))
        self.assertEqual(b.get("schema"), 2, "C6：legacy 分支 schema 不变")

    def test_c6_no_infinite_recursion(self):
        """C6：有 round 事件时 derive() 不能无限递归。"""
        events = [_round("a.md", 101), _ring(1)]
        with tempfile.TemporaryDirectory() as tmp:
            b = L.derive(events, SPEC, None, None, Path(tmp))
        self.assertIn("rounds", b, "C6：必须能正常返回")


class C7VersionTest(unittest.TestCase):
    def test_c7_version_format(self):
        skill = (ROOT / "ship-it" / "SKILL.md").read_text(encoding="utf-8")
        self.assertRegex(skill, r"(?m)^version: \d+\.\d+\.\d+$")


if __name__ == "__main__":
    unittest.main()
