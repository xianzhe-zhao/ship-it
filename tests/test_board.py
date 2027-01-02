#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""看板（ship-it/board）行为级测试。

为什么要这一套：看板已是 9 步流程每环的必跑件（SKILL.md「看板」节），
但它自己没有一条自动化用例。这里按 README 的 A/B/C 三层各打一遍，
每条都用「变异 → 期望判红」的方式验，不做实现细节断言。

覆盖：
  emit 写入权限（gate 只能闸门写）、A2 时间单调与格式、A4 完成有据、
  A5 决策依据限域、A6 幂等（手改必抓）、spec 锁定、status 冲突退出码、
  check_board 退出码 0/1/2、gen-board 四视图产物、样式设计锁。
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BOARD = ROOT / "ship-it" / "board"
LEDGER = BOARD / "ledger.py"
CHECK = BOARD / "check_board.py"
GEN = BOARD / "gen-board.mjs"
EXAMPLE = BOARD / "example"
NODE = shutil.which("node")

SPEC_DRAFT = """---
name: board-test
status: draft
revision: 1
---

# 测试用 spec（draft：看板允许停在 Step 1–2）
"""

SPEC_SIGNED = """---
name: board-test
status: signed
revision: 1
sign_hash: 3f9a1c0b7d2e4f68
---

# 测试用 spec（signed：看板允许停在 Step 3–6）
"""

SPEC_ACCEPTED = """---
name: board-test
status: accepted
revision: 1
sign_hash: 3f9a1c0b7d2e4f68
---

# 测试用 spec（accepted：看板只允许停在 Step 7–9）
"""


def run(args, cwd) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, *[str(a) for a in args]],
        cwd=str(cwd),
        text=True,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
        timeout=120,
    )


class BoardCase(unittest.TestCase):
    """每个用例一个干净项目根：docs/specs + docs/reviews + 空 ledger。"""

    spec_status = "draft"

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="ship-it-board-")
        self.root = Path(self._tmp.name)
        (self.root / "docs" / "specs").mkdir(parents=True)
        (self.root / "docs" / "reviews").mkdir(parents=True)
        (self.root / "docs" / "reviews" / "gate.log").write_text("ok\n", encoding="utf-8")
        (self.root / "README.md").write_text("# demo\n", encoding="utf-8")
        body = {"draft": SPEC_DRAFT, "signed": SPEC_SIGNED, "accepted": SPEC_ACCEPTED}
        self.spec = self.root / "docs" / "specs" / "2026-12-04-t.md"
        self.spec.write_text(body[self.spec_status], encoding="utf-8")

    def tearDown(self) -> None:
        self._tmp.cleanup()

    # ---------------- 便捷动作

    def emit(self, *args, at=None) -> subprocess.CompletedProcess:
        cmd = [LEDGER, "emit", *args, "--root", self.root]
        if at:
            cmd = [LEDGER, "--root", self.root, "--at", at, "emit", *args]
        return run(cmd, self.root)

    def derive(self) -> subprocess.CompletedProcess:
        return run([LEDGER, "derive", "--root", self.root], self.root)

    def status(self) -> subprocess.CompletedProcess:
        return run([LEDGER, "status", "--root", self.root], self.root)

    def check(self, *extra) -> subprocess.CompletedProcess:
        return run([CHECK, "--root", self.root, *extra], self.root)

    def board_json(self) -> dict:
        return json.loads((self.root / "docs" / "board" / "board.json").read_text(encoding="utf-8"))

    def ledger_lines(self) -> list[dict]:
        p = self.root / "docs" / "board" / "ledger.jsonl"
        if not p.exists():
            return []
        return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]

    def gate(self, step, at=None, exit_code=0):
        return self.emit(
            "gate", "--by", "gate", "--name", "check_roles", "--stage", "start",
            "--step", str(step), "--exit", str(exit_code), "--log", "docs/reviews/gate.log", at=at,
        )

    def ring(self, rid, state="done", at=None):
        return self.emit("ring", "--id", str(rid), "--state", state, at=at)

    def happy_path(self) -> None:
        """signed spec + 环 1、2 完成（各有 exit=0 门禁）→ 看板停在 Step 3。"""
        self.assertEqual(self.gate(1).returncode, 0)
        self.assertEqual(self.ring(1).returncode, 0)
        self.assertEqual(self.gate(2).returncode, 0)
        self.assertEqual(self.ring(2).returncode, 0)
        self.assertEqual(self.derive().returncode, 0)


class TimezoneTest(BoardCase):
    """C1 / C2：写入口归一为北京时间；既有非 +08:00 判红。"""

    def test_c1_utc_input_normalized_to_beijing(self) -> None:
        r = self.gate(1, at="2026-12-04T03:00:00Z")
        self.assertEqual(r.returncode, 0, r.stdout)
        at = self.ledger_lines()[0]["at"]
        self.assertEqual(at, "2026-12-04T11:00:00+08:00", "UTC 输入必须归一成 +08:00 且时刻不变")

    def test_c1_foreign_offset_normalized(self) -> None:
        r = self.gate(1, at="2026-12-03T22:00:00-05:00")
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertEqual(self.ledger_lines()[0]["at"], "2026-12-04T11:00:00+08:00")

    def test_c1_naive_input_treated_as_beijing(self) -> None:
        r = self.gate(1, at="2026-12-04T11:00:00")
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertEqual(self.ledger_lines()[0]["at"], "2026-12-04T11:00:00+08:00")

    def test_c1_default_at_is_beijing(self) -> None:
        self.assertEqual(self.gate(1).returncode, 0)
        at = self.ledger_lines()[0]["at"]
        self.assertTrue(at.endswith("+08:00"), "默认时间必须是 +08:00，实际 %s" % at)

    def test_c2_foreign_offset_in_ledger_is_red(self) -> None:
        self.assertEqual(self.gate(1).returncode, 0)
        self.assertEqual(self.derive().returncode, 0)
        p = self.root / "docs" / "board" / "ledger.jsonl"
        lines = p.read_text(encoding="utf-8").splitlines()
        ev = json.loads(lines[0])
        ev["at"] = "2026-12-04T03:00:00+00:00"          # 手改成 UTC
        lines[0] = json.dumps(ev, ensure_ascii=False)
        p.write_text("\n".join(lines) + "\n", encoding="utf-8")
        r = self.check()
        self.assertEqual(r.returncode, 1, "手改成非 +08:00 必须判红")
        self.assertIn("+08:00", r.stdout)

    def test_c2_missing_offset_is_red(self) -> None:
        self.assertEqual(self.gate(1).returncode, 0)
        self.assertEqual(self.derive().returncode, 0)
        p = self.root / "docs" / "board" / "ledger.jsonl"
        lines = p.read_text(encoding="utf-8").splitlines()
        ev = json.loads(lines[0])
        ev["at"] = "2026-12-04T11:00:00"                # 手写丢了时区
        lines[0] = json.dumps(ev, ensure_ascii=False)
        p.write_text("\n".join(lines) + "\n", encoding="utf-8")
        r = self.check()
        self.assertEqual(r.returncode, 1)
        self.assertIn("缺时区", r.stdout)

    def test_c2_garbage_time_is_red(self) -> None:
        self.assertEqual(self.gate(1).returncode, 0)
        self.assertEqual(self.derive().returncode, 0)
        p = self.root / "docs" / "board" / "ledger.jsonl"
        lines = p.read_text(encoding="utf-8").splitlines()
        ev = json.loads(lines[0])
        ev["at"] = "昨天下午"
        lines[0] = json.dumps(ev, ensure_ascii=False)
        p.write_text("\n".join(lines) + "\n", encoding="utf-8")
        r = self.check()
        self.assertEqual(r.returncode, 1)
        self.assertIn("ISO 8601", r.stdout)


@unittest.skipUnless(NODE, "需要 node 才能生成看板")
class GenBoardTimezoneTest(BoardCase):
    """C3：无论浏览器/机器时区，看板都渲染北京时间。"""

    def test_c3_renders_beijing_time(self) -> None:
        self.assertEqual(self.gate(1, at="2026-12-04T03:00:00Z").returncode, 0)
        self.assertEqual(self.derive().returncode, 0)
        r = subprocess.run([NODE, str(GEN)], cwd=str(self.root), text=True, encoding="utf-8",
                           errors="replace", capture_output=True, timeout=120)
        self.assertEqual(r.returncode, 0, r.stderr)
        html = (self.root / "docs" / "board" / "BOARD.html").read_text(encoding="utf-8")
        self.assertIn("2026-12-04 11:00", html, "03:00Z 必须显示成北京时间 11:00")
        self.assertNotIn("2026-12-04 03:00", html, "不能显示 UTC 时间")


class EvidenceScopeTest(BoardCase):
    """依据限域：只认 specs / reviews 目录，但允许内嵌一层（ship-it/docs/specs/...）。"""

    def test_nested_docs_specs_is_accepted(self) -> None:
        nested = self.root / "ship-it" / "docs" / "specs"
        nested.mkdir(parents=True)
        (nested / "x.md").write_text("---\nstatus: draft\n---\n", encoding="utf-8")
        r = self.emit("decision", "--id", "D-001", "--question", "q", "--chosen", "A",
                      "--by", "user", "--evidence", "ship-it/docs/specs/x.md")
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertEqual(self.derive().returncode, 0)
        out = self.check()
        self.assertNotIn("依据不合规", out.stdout, "内嵌 docs/specs 也属于允许目录：%s" % out.stdout)

    def test_evidence_scope_rule(self) -> None:
        sys.path.insert(0, str(BOARD))
        import ledger  # noqa: PLC0415

        self.assertTrue(ledger.evidence_in_scope("docs/specs/a.md"))
        self.assertTrue(ledger.evidence_in_scope("ship-it/docs/reviews/b.md"))
        self.assertFalse(ledger.evidence_in_scope("ship-it/board/ledger.py"))
        self.assertFalse(ledger.evidence_in_scope("README.md"))


@unittest.skipUnless(NODE, "需要 node 才能生成看板")
class ExpressLayerTest(BoardCase):
    """C1–C4：时间线正序 / 环事件详细化 / 待办可关闭 / 时间线全量折叠。"""

    def render_html(self) -> str:
        self.assertEqual(self.derive().returncode, 0)
        r = subprocess.run([NODE, str(GEN)], cwd=str(self.root), text=True, encoding="utf-8",
                           errors="replace", capture_output=True, timeout=120)
        self.assertEqual(r.returncode, 0, r.stderr)
        return (self.root / "docs" / "board" / "BOARD.html").read_text(encoding="utf-8")

    def evidence(self) -> str:
        p = self.root / "docs" / "reviews" / "e.md"
        p.write_text("证据\n", encoding="utf-8")
        return "docs/reviews/e.md"

    # ---------------- C1

    def test_c1_timeline_is_descending(self) -> None:
        """C6（v6.3.0）：时间线最新在上（渲染层倒序；board.json 的 recent 仍是追加序）。"""
        for step in (1, 2, 3):
            at = "2026-12-04T0%d:00:00+08:00" % (step + 1)
            self.assertEqual(self.gate(step, at=at).returncode, 0)
        html = self.render_html()
        times = re.findall(r"<time>(\d{2}:\d{2})</time>", html)
        self.assertGreaterEqual(len(times), 3)
        self.assertEqual(times, sorted(times, reverse=True), "时间线必须从上往下 = 时间倒序（最新在上）")
        self.assertEqual(times[0], "04:00", "首条必须是最后发生的事件")

    # ---------------- C2

    def test_c2_ring_event_shows_name_and_detail(self) -> None:
        self.assertEqual(self.gate(1).returncode, 0)
        r = self.emit("ring", "--id", "1", "--state", "done", "--gate", "check_roles start", "--elapsed", "18m")
        self.assertEqual(r.returncode, 0, r.stdout)
        html = self.render_html()
        self.assertIn("环 1 需求分析", html, "环事件必须带环名")
        self.assertIn("check_roles start", html, "环事件必须带门禁名")
        self.assertIn("18m", html, "环事件必须带用时")
        self.assertNotIn("undefined", html)

    # ---------------- C3

    def test_c3_close_requires_evidence(self) -> None:
        self.assertEqual(self.emit("backlog", "--id", "B-1", "--desc", "x").returncode, 0)
        bad = self.emit("backlog", "--id", "B-1", "--desc", "x", "--state", "done")
        self.assertEqual(bad.returncode, 1, "无依据关闭必须在写入口被拒")
        self.assertIn("evidence", bad.stdout)

    def test_c3_closed_moves_to_closed_bucket(self) -> None:
        ev = self.evidence()
        self.assertEqual(self.emit("backlog", "--id", "B-1", "--desc", "x").returncode, 0)
        self.assertEqual(self.emit("backlog", "--id", "B-1", "--desc", "x",
                                   "--state", "done", "--evidence", ev).returncode, 0)
        self.assertEqual(self.emit("block", "--id", "K-1", "--desc", "y").returncode, 0)
        self.assertEqual(self.emit("block", "--id", "K-1", "--desc", "y",
                                   "--state", "resolved", "--evidence", ev).returncode, 0)
        self.assertEqual(self.derive().returncode, 0)
        board = self.board_json()
        self.assertEqual([x["id"] for x in board["backlog"]], [], "关闭后不再出现在待办区")
        self.assertEqual([x["id"] for x in board["backlog_closed"]], ["B-1"])
        self.assertEqual([x["id"] for x in board["blocks_closed"]], ["K-1"])
        html = self.render_html()
        self.assertIn("已完成", html)

    def test_c3_hand_written_close_without_evidence_is_red(self) -> None:
        self.assertEqual(self.gate(1).returncode, 0)
        self.assertEqual(self.derive().returncode, 0)
        p = self.root / "docs" / "board" / "ledger.jsonl"
        lines = p.read_text(encoding="utf-8").splitlines()
        forged = {"at": "2026-12-05T10:00:00+08:00", "type": "backlog", "by": "lead",
                  "id": "B-9", "desc": "手工塞进来的关闭", "severity": "P2", "state": "done"}
        lines.append(json.dumps(forged, ensure_ascii=False))
        p.write_text("\n".join(lines) + "\n", encoding="utf-8")
        self.assertEqual(self.derive().returncode, 0)
        r = self.check()
        self.assertEqual(r.returncode, 1, "绕过 emit 的关闭必须判红")
        self.assertIn("缺依据", r.stdout)

    # ---------------- C4

    def test_c4_all_events_present_with_toggle(self) -> None:
        for step in range(1, 26):
            at = "2026-12-04T%02d:00:00+08:00" % (step % 24)
            self.gate(1, at=at)
        self.assertEqual(self.derive().returncode, 0)
        board = self.board_json()
        self.assertEqual(len(board["recent"]), board["stats"]["events"], "recent 必须是全量")
        self.assertEqual(board["stats"]["events"], 25)
        html = self.render_html()
        self.assertEqual(len(re.findall(r"<time>\d{2}:\d{2}</time>", html)), 25,
                         "全量事件都要在 HTML 里")
        self.assertIn('data-toggle-row="1"', html, "超过 20 条要有「展开更早」控件")
        self.assertEqual(html.count('class="tl-early"'), 20, "默认折叠 25-5=20 条（C5：默认只展开最近 5 条）")

    def test_c10_progress_matches_current_step(self) -> None:
        """C10：进度卡同时给「已完成 N/9」与「当前第 M 步」，且 M ∈ {N, N+1}。"""
        self.assertEqual(self.gate(1).returncode, 0)
        self.assertEqual(self.ring(1).returncode, 0)
        html = self.render_html()
        board = self.board_json()
        done = sum(1 for r in board["rings"] if r["state"] in ("done", "skip"))
        step = board["current"]["step"]
        self.assertIn("已完成", html)
        self.assertIn("当前第", html)
        self.assertIn("%d / 9 步" % done, html, "进度卡必须显示已完成 N/9")
        self.assertIn("%d 步 · %s" % (step, board["current"]["name"]), html, "进度卡必须显示当前第 M 步及名称")
        self.assertIn(step, {done, done + 1}, "M 必须等于 N 或 N+1")

    def test_c4_no_toggle_when_few_events(self) -> None:
        self.assertEqual(self.gate(1).returncode, 0)
        html = self.render_html()
        self.assertNotIn('data-toggle-row="1"', html, "≤20 条不该出现折叠控件")


class DecisionPackTest(BoardCase):
    """C6：决策包三项（轨道 / 形态 / issue）写进 config 与看板徽标。"""

    def set_pack(self) -> None:
        r = run([LEDGER, "config", "--track", "feature", "--mode", "0 单干",
                 "--issue", "记录并跟进", "--root", self.root], self.root)
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_config_writes_meta(self) -> None:
        self.set_pack()
        self.assertEqual(self.derive().returncode, 0)
        meta = self.board_json()["meta"]
        self.assertEqual(meta["track"], "feature")
        self.assertEqual(meta["mode"], "0 单干")
        self.assertEqual(meta["issue"], "记录并跟进")

    @unittest.skipUnless(NODE, "需要 node 才能生成看板")
    def test_badge_in_html(self) -> None:
        self.set_pack()
        self.assertEqual(self.derive().returncode, 0)
        r = subprocess.run([NODE, str(GEN)], cwd=str(self.root), text=True, encoding="utf-8",
                           errors="replace", capture_output=True, timeout=120)
        self.assertEqual(r.returncode, 0, r.stderr)
        html = (self.root / "docs" / "board" / "BOARD.html").read_text(encoding="utf-8")
        for token in ("轨道", "feature", "形态", "0 单干", "issue", "记录并跟进"):
            self.assertIn(token, html, "看板顶部缺 %s 徽标" % token)


@unittest.skipUnless((ROOT / "docs").is_dir(), "发布仓无 docs/，跳过流程记录用例（v7.0.0 C11）")
class ProcessRuleTest(unittest.TestCase):
    """C5 / C7 / C8 / C9：流程规则的机器可查证据（断言文档与记录状态，不靠自觉）。"""

    def read(self, rel: str) -> str:
        return (ROOT / rel).read_text(encoding="utf-8")

    def test_c5_file_card_delivery(self) -> None:
        skill = self.read("ship-it/SKILL.md")
        spec = self.read("docs/specs/2026-12-04-board-express-layer.md")
        self.assertIn("可点击文件卡片", skill, "C5：SKILL.md 必须写明汇报用文件卡片")
        self.assertIn("禁止用截图代替", skill, "C5：必须禁止用截图代替")
        self.assertIn("可点击文件卡片", spec, "C5：契约里必须有该条款")

    def test_c7_dor_is_defined_and_recorded(self) -> None:
        skill = self.read("ship-it/SKILL.md")
        spec = self.read("docs/specs/2026-12-04-board-express-layer.md")
        record = self.read("docs/reviews/2026-12-04-r1-clarification.md")
        for token in ("五问", "范围锁定", "草稿复核"):
            self.assertIn(token, skill, "C7：SKILL.md 缺 %s" % token)
        self.assertIn("范围清单（9 条", spec, "C7：spec §1 缺范围清单")
        self.assertIn("五问", record, "C7：R 轮记录缺五问")
        self.assertIn("R1", record)
        self.assertIn("R2", record)

    def test_c8_reminder_once_rule(self) -> None:
        skill = self.read("ship-it/SKILL.md")
        spec = self.read("docs/specs/2026-12-04-board-express-layer.md")
        self.assertIn("签约提醒的时机与次数", skill, "C8：SKILL.md 必须写明提醒时机与次数")
        self.assertIn("只出现一次", spec, "C8：契约必须写明只提醒一次")

    def test_c9_selector_questioning(self) -> None:
        skill = self.read("ship-it/SKILL.md")
        record = self.read("docs/reviews/2026-12-04-r1-clarification.md")
        self.assertIn("选择器", skill, "C9：SKILL.md 必须写明用选择器提问")
        self.assertIn("选择器提问", record, "C9：R 轮记录必须写明选择器")


class EmitPermissionTest(BoardCase):
    """写入权限：错的人写错的事件，emit 当场拒，不留垃圾行。"""

    def test_forged_gate_is_rejected(self) -> None:
        r = self.emit("gate", "--by", "lead", "--name", "check_roles", "--step", "1", "--exit", "0")
        self.assertEqual(r.returncode, 1, "agent 伪造 gate 必须被拒")
        self.assertIn("只允许 by=gate", r.stdout)
        self.assertEqual(self.ledger_lines(), [], "被拒的事件不能落盘")

    def test_decision_without_evidence_is_rejected(self) -> None:
        r = self.emit("decision", "--id", "D-001", "--question", "q", "--chosen", "A")
        self.assertEqual(r.returncode, 1)
        self.assertIn("必须带 evidence", r.stdout)

    def test_ring_without_id_is_rejected(self) -> None:
        r = self.emit("ring", "--state", "done")
        self.assertEqual(r.returncode, 1)

    def test_ring_state_must_be_known(self) -> None:
        r = run([LEDGER, "emit", "ring", "--id", "1", "--state", "finished", "--root", self.root], self.root)
        self.assertNotEqual(r.returncode, 0, "未知 state 必须拒绝")


class EventLayerTest(BoardCase):
    """A 层：时间、完成有据、依据限域、幂等。"""

    def test_time_inversion_is_caught(self) -> None:
        self.assertEqual(self.gate(1, at="2026-12-04T10:00:00+08:00").returncode, 0)
        self.assertEqual(self.ring(1, at="2026-12-04T09:00:00+08:00").returncode, 0)
        self.assertEqual(self.derive().returncode, 0)
        r = self.check()
        self.assertEqual(r.returncode, 1, "事后补记更早的事件必须判红")
        self.assertIn("时间倒序", r.stdout)

    def test_mixed_timezone_is_ordered_by_instant(self) -> None:
        # 10:00+08:00 比 03:00Z 早一小时；写入归一后两者都应是 +08:00
        self.assertEqual(self.gate(1, at="2026-12-04T10:00:00+08:00").returncode, 0)
        self.assertEqual(self.ring(1, at="2026-12-04T03:00:00Z").returncode, 0)
        self.assertEqual(self.derive().returncode, 0)
        r = self.check()
        self.assertEqual(r.returncode, 0, "混时区输入归一后不该误报倒序：%s" % r.stdout)

    def test_bad_timestamp_rejected_at_write(self) -> None:
        r = self.gate(1, at="昨天下午")
        self.assertEqual(r.returncode, 1, "解析不了的 --at 必须在写入口被拒")
        self.assertIn("emit 被拒绝", r.stdout)
        self.assertEqual(self.ledger_lines(), [], "被拒的事件不能落盘")

    def test_ring_done_without_gate_is_caught(self) -> None:
        self.assertEqual(self.ring(1).returncode, 0)
        self.assertEqual(self.derive().returncode, 0)
        r = self.check()
        self.assertEqual(r.returncode, 1, "无门禁的完成必须判红")
        self.assertIn("没有 exit=0", r.stdout)

    def test_gate_must_precede_ring(self) -> None:
        self.assertEqual(self.ring(1, at="2026-12-04T10:00:00+08:00").returncode, 0)
        self.assertEqual(self.gate(1, at="2026-12-04T11:00:00+08:00").returncode, 0)
        self.assertEqual(self.derive().returncode, 0)
        r = self.check()
        self.assertEqual(r.returncode, 1, "门禁晚于「完成」不算证据")

    def test_decision_evidence_must_be_in_scope(self) -> None:
        r = self.emit(
            "decision", "--id", "D-001", "--question", "选哪个", "--chosen", "A",
            "--by", "user", "--evidence", "README.md",
        )
        self.assertEqual(r.returncode, 0, "emit 不校验路径范围（那是 check 的事）")
        self.assertEqual(self.derive().returncode, 0)
        out = self.check()
        self.assertEqual(out.returncode, 1)
        self.assertIn("不在 docs/specs", out.stdout)

    def test_derive_is_idempotent(self) -> None:
        self.happy_path_signed()
        first = (self.root / "docs" / "board" / "board.json").read_bytes()
        self.assertEqual(self.derive().returncode, 0)
        second = (self.root / "docs" / "board" / "board.json").read_bytes()
        self.assertEqual(first, second, "同一 ledger 两次 derive 必须字节一致")

    def happy_path_signed(self) -> None:
        self.spec.write_text(SPEC_SIGNED, encoding="utf-8")
        self.happy_path()

    def test_hand_edited_board_is_caught(self) -> None:
        self.happy_path_signed()
        p = self.root / "docs" / "board" / "board.json"
        data = json.loads(p.read_text(encoding="utf-8"))
        data["current"]["step"] = 7
        p.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        r = self.check()
        self.assertEqual(r.returncode, 1, "手改 board.json 必须被幂等校验抓出来")
        self.assertIn("不是 ledger 的派生结果", r.stdout)

    def test_happy_path_passes_clean(self) -> None:
        self.happy_path_signed()
        r = self.check()
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("0 错误 / 0 警告", r.stdout)
        board = self.board_json()
        self.assertEqual(board["current"]["step"], 3)
        self.assertEqual(board["stats"]["done"], 2)
        self.assertEqual(board["conflicts"], [], "一致的项目不该有冲突")


class SpecPinTest(BoardCase):
    """spec 选取：不锁会被新 spec 带跑，锁了才稳。"""

    spec_status = "signed"

    def test_pinned_spec_survives_new_spec(self) -> None:
        self.happy_path()
        self.assertEqual(run([LEDGER, "config", "--spec", "docs/specs/2026-12-04-t.md",
                              "--root", self.root], self.root).returncode, 0)
        newer = self.root / "docs" / "specs" / "2026-12-05-next.md"
        newer.write_text(SPEC_DRAFT, encoding="utf-8")
        self.assertEqual(self.derive().returncode, 0)
        self.assertEqual(self.board_json()["meta"]["spec"], "docs/specs/2026-12-04-t.md")
        r = self.check()
        self.assertEqual(r.returncode, 0, "锁定后新增 spec 不该让看板变红：%s" % r.stdout)

    def test_unpinned_selection_switch_is_explained(self) -> None:
        # 不锁 spec 时，新 spec 一落盘，同一条 ledger 就派生不出原来的看板
        self.happy_path()
        newer = self.root / "docs" / "specs" / "2026-12-05-next.md"
        newer.write_text(SPEC_DRAFT, encoding="utf-8")
        r = self.check()
        self.assertEqual(r.returncode, 1, "未锁定时会被改选，应当判红而不是静默")
        self.assertIn("config --spec", r.stdout, "判红时要给出「去锁 spec」的提示")

    def test_config_rejects_missing_spec(self) -> None:
        r = run([LEDGER, "config", "--spec", "docs/specs/nope.md", "--root", self.root], self.root)
        self.assertEqual(r.returncode, 1)


class StatusTest(BoardCase):
    """status 是给人看的一行自检，冲突时不能报「可用」。"""

    spec_status = "signed"

    def test_status_ok_on_consistent_board(self) -> None:
        self.happy_path()
        r = self.status()
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("看板数据可用", r.stdout)

    def test_status_reports_conflict(self) -> None:
        self.happy_path()
        # 契约被提前改成 accepted，看板还停在 Step 3 → 冲突
        self.spec.write_text(SPEC_ACCEPTED, encoding="utf-8")
        self.assertEqual(self.derive().returncode, 0)
        board = self.board_json()
        self.assertTrue(board["conflicts"], "derive 应算出状态冲突")
        r = self.status()
        self.assertEqual(r.returncode, 1, "有冲突时 status 必须非零退出")
        self.assertIn("冲突", r.stdout)
        self.assertNotIn("看板数据可用", r.stdout)


class CheckCliTest(BoardCase):
    """check_board 的退出码与机器可读输出。"""

    spec_status = "signed"

    def test_skip_exit_code_2_when_nothing_exists(self) -> None:
        with tempfile.TemporaryDirectory(prefix="ship-it-empty-") as d:
            r = run([CHECK, "--root", d], d)
            self.assertEqual(r.returncode, 2, "没有 ledger 也没有 board 时按 SKIP 处理")
            self.assertIn("SKIP", r.stdout)

    def test_json_output_is_machine_readable(self) -> None:
        self.happy_path()
        r = self.check("--json")
        self.assertEqual(r.returncode, 0, r.stdout)
        payload = json.loads(r.stdout)
        for key in ("ok", "root", "spec", "passes", "warnings", "errors"):
            self.assertIn(key, payload, "JSON 输出缺字段 %s" % key)
        self.assertTrue(payload["ok"])

    def test_strict_style_passes_on_shipped_example(self) -> None:
        r = run([CHECK, "--root", EXAMPLE, "--strict-style"], EXAMPLE)
        self.assertEqual(r.returncode, 0, "样式规范默认只告警，但自带的 example 必须干净：%s" % r.stdout)

    def test_design_lock_matches_css(self) -> None:
        lock = json.loads((BOARD / "design.lock.json").read_text(encoding="utf-8"))
        digest = hashlib.sha256((BOARD / "board.css").read_bytes()).hexdigest()
        self.assertEqual(lock["board_css_sha256"], digest,
                         "board.css 改了就要更新 design.lock.json（并 +1 design_version）")


@unittest.skipUnless(NODE, "需要 node 才能生成看板")
class GenBoardTest(BoardCase):
    """gen-board.mjs 是纯产物生成：四视图 + 导出钩子 + 文本版。"""

    spec_status = "signed"

    def setUp(self) -> None:
        super().setUp()
        self.happy_path()
        self.emit("decision", "--id", "D-001", "--step", "3", "--question", "选 A 还是 B",
                  "--chosen", "A", "--by", "user", "--evidence", "docs/reviews/quote.md")
        self.emit("review", "--by", "referee", "--role", "referee", "--stage", "J3",
                  "--verdict", "PASS", "--report", "docs/reviews/gate.log")
        self.emit("test", "--by", "tester", "--clauses", "C1,C2", "--cases", "5", "--pass", "5",
                  "--fail", "0", "--skip", "0", "--report", "docs/reviews/gate.log")

    def test_generates_html_and_markdown(self) -> None:
        r = subprocess.run([NODE, str(GEN)], cwd=str(self.root), text=True, encoding="utf-8",
                           errors="replace", capture_output=True, timeout=120)
        self.assertEqual(r.returncode, 0, "gen-board 失败：%s%s" % (r.stdout, r.stderr))
        html = (self.root / "docs" / "board" / "BOARD.html").read_text(encoding="utf-8")
        md = (self.root / "docs" / "board" / "BOARD.md").read_text(encoding="utf-8")
        for view in ("概览", "契约", "测试", "监督"):
            self.assertIn(view, html, "看板缺 %s 视图" % view)
        self.assertIn("__boardExport", html, "缺导出钩子")
        self.assertIn("Step 3", html)
        self.assertTrue(md.strip(), "BOARD.md 不能是空文件")
        self.assertNotIn("undefined", html, "占位符没替换")


@unittest.skipUnless(NODE, "需要 node 才能生成看板")
class GenBoardNoSpecTest(BoardCase):
    """没有 spec 的项目（本仓库自己就是这样）：看板照样能画，且不出现空字段。"""

    def test_board_without_spec_says_unlinked(self) -> None:
        self.spec.unlink()
        self.assertEqual(self.gate(1).returncode, 0)
        self.assertEqual(self.derive().returncode, 0)
        board = self.board_json()
        self.assertFalse(board["meta"]["spec"], "没有 spec 时 meta.spec 应为空")
        r = subprocess.run([NODE, str(GEN)], cwd=str(self.root), text=True, encoding="utf-8",
                           errors="replace", capture_output=True, timeout=120)
        self.assertEqual(r.returncode, 0, r.stderr)
        html = (self.root / "docs" / "board" / "BOARD.html").read_text(encoding="utf-8")
        self.assertIn("未关联 spec", html, "没有 spec 时要写明「未关联」，不能留空字段")
        self.assertNotIn("undefined", html)


def write_extra_spec(root, name, status="draft"):
    """C1（v5.5.0）测试辅助：在 fixture 项目里再放一份 spec，返回相对路径。"""
    p = root / "docs" / "specs" / name
    p.write_text("---\nname: %s\nstatus: %s\nrevision: 1\n---\n\n# %s\n" % (name, status, name),
                 encoding="utf-8")
    return "docs/specs/" + name


def do_new_round(root, spec_rel, note=None):
    cmd = [LEDGER, "new-round", "--spec", spec_rel, "--root", str(root)]
    if note:
        cmd += ["--note", note]
    return run(cmd, root)


class NewRoundTest(BoardCase):
    """v5.5.0 C1：new-round 一键开新一轮（issue #40）。

    验收口径（issue 原句）：同一 ledger 上跑两次 new-round，看板进度分别归零且旧轮事件仍可查。
    """

    spec_status = "signed"

    def test_c1_new_round_resets_progress(self) -> None:
        self.happy_path()
        self.assertEqual(self.board_json()["current"]["step"], 3, "前置：第 1 轮走到 Step 3")
        spec2 = write_extra_spec(self.root, "2026-12-05-u.md")
        r = do_new_round(self.root, spec2)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        board = self.board_json()
        self.assertEqual(board["meta"]["rounds"], 2, "C1：meta.rounds 应递增")
        self.assertEqual(board["current"]["step"], 1, "C1：进度归零")
        self.assertTrue(all(x["state"] == "pending" for x in board["rings"]), "C1：九环全归 pending")
        self.assertTrue(all(not x["gate"] and not x["elapsed"] and not x["note"] for x in board["rings"]),
                        "C1：复位要清空 gate/elapsed/note")
        self.assertEqual(board["meta"]["spec"], spec2, "C1：new-round 应锁定新契约")
        self.assertEqual(board["meta"]["status"], "draft")
        self.assertEqual(len(board["gates"]), 2, "C1：旧轮门禁全量保留")
        self.assertEqual(len(board["recent"]), len(self.ledger_lines()), "C1：时间线保留全量事件")
        self.assertEqual(self.check().returncode, 0, "C1：复位后看板应全绿（draft ↔ Step 1）")

    def test_c1_two_rounds_each_reset(self) -> None:
        self.happy_path()
        self.assertEqual(do_new_round(self.root, write_extra_spec(self.root, "2026-12-05-u.md")).returncode, 0)
        self.assertEqual(self.gate(1).returncode, 0)
        self.assertEqual(self.ring(1).returncode, 0)
        self.assertEqual(self.derive().returncode, 0)
        self.assertEqual(self.board_json()["current"]["step"], 2, "前置：第 2 轮走到 Step 2")
        self.assertEqual(do_new_round(self.root, write_extra_spec(self.root, "2026-12-06-v.md")).returncode, 0)
        board = self.board_json()
        self.assertEqual(board["meta"]["rounds"], 3, "C1：两轮 new-round 后 rounds=3")
        self.assertEqual(board["current"]["step"], 1, "C1：第 3 轮进度独立归零")
        self.assertTrue(all(x["state"] == "pending" for x in board["rings"]))
        kinds = [e.get("type") for e in board["recent"]]
        self.assertEqual(kinds.count("round"), 2, "C1：两次开轮标记都可查")
        self.assertEqual(self.check().returncode, 0)

    def test_c1_gate_trace_only_within_round(self) -> None:
        self.happy_path()
        self.assertEqual(do_new_round(self.root, write_extra_spec(self.root, "2026-12-05-u.md")).returncode, 0)
        self.assertEqual(self.ring(1).returncode, 0)   # 新一轮直接标 done，没有本轮门禁
        self.assertEqual(self.derive().returncode, 0)
        r = self.check()
        self.assertEqual(r.returncode, 1, "C1：新一轮的环 done 不得借用上一轮的门禁")
        self.assertIn("环 1", r.stdout)

    def test_c1_new_round_missing_spec_rejected(self) -> None:
        before = len(self.ledger_lines())
        r = do_new_round(self.root, "docs/specs/nope.md")
        self.assertEqual(r.returncode, 1, "C1：spec 不存在必须拒绝")
        self.assertIn("不存在", r.stdout)
        self.assertEqual(len(self.ledger_lines()), before, "C1：拒绝时不得写任何文件")

    def test_c1_emit_round_validation(self) -> None:
        r = self.emit("round", "--by", "lead")
        self.assertEqual(r.returncode, 1, "C1：round 事件必须带 spec")
        r2 = self.emit("round", "--by", "lead", "--spec", "docs/specs/2026-12-04-t.md")
        self.assertEqual(r2.returncode, 0, r2.stdout + r2.stderr)
        last = self.ledger_lines()[-1]
        self.assertEqual(last["type"], "round")
        self.assertEqual(last["spec"], "docs/specs/2026-12-04-t.md", "C1：spec 应存相对路径")
        r3 = self.emit("round", "--by", "gate", "--spec", "docs/specs/2026-12-04-t.md")
        self.assertEqual(r3.returncode, 1, "C1：round 只允许 lead/user 写")

    def test_c1_legacy_ledger_unchanged(self) -> None:
        self.happy_path()   # 无 round 事件的旧 ledger
        board = self.board_json()
        self.assertNotIn("rounds", board["meta"],
                         "C1：旧 ledger 不得多出 rounds 字段（derive 输出保持逐字节兼容）")
        raw1 = (self.root / "docs" / "board" / "board.json").read_bytes()
        self.assertEqual(self.derive().returncode, 0)
        raw2 = (self.root / "docs" / "board" / "board.json").read_bytes()
        self.assertEqual(raw1, raw2, "C1：derive 幂等且逐字节不变")


@unittest.skipUnless(NODE, "需要 node 才能生成看板")
class NewRoundRenderTest(BoardCase):
    """v5.5.0 C1 渲染侧：时间线轮次分隔线 + 进度行轮次徽标。"""

    spec_status = "signed"

    def test_c1_round_divider_in_html_and_md(self) -> None:
        self.happy_path()
        self.assertEqual(do_new_round(self.root, write_extra_spec(self.root, "2026-12-05-u.md")).returncode, 0)
        r = subprocess.run([NODE, str(GEN)], cwd=str(self.root), text=True, encoding="utf-8",
                           errors="replace", capture_output=True, timeout=120)
        self.assertEqual(r.returncode, 0, r.stderr)
        html = (self.root / "docs" / "board" / "BOARD.html").read_text(encoding="utf-8")
        md = (self.root / "docs" / "board" / "BOARD.md").read_text(encoding="utf-8")
        self.assertIn("第 2 轮", html, "C1：时间线应有轮次分隔线")
        self.assertIn("2026-12-05-u", html, "C1：分隔线应带新契约短名")
        self.assertIn("第 2 轮", md, "C1：BOARD.md 进度行应带轮次")
        self.assertNotIn("undefined", html, "占位符没替换")


class ProtectEvidenceTest(BoardCase):
    """v5.5.0 C7：--protect-evidence 事前证据白名单（issue #46：清理误删闸门日志）。"""

    def test_c7_lists_referenced_evidence(self) -> None:
        self.assertEqual(self.gate(1).returncode, 0)
        self.emit("decision", "--id", "D-001", "--step", "1", "--question", "q", "--chosen", "A",
                  "--by", "user", "--evidence", "docs/reviews/gate.log")
        self.emit("review", "--by", "referee", "--role", "referee", "--stage", "J3",
                  "--verdict", "PASS", "--report", "docs/reviews/gate.log")
        r = self.check("--protect-evidence")
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("docs/reviews/gate.log", r.stdout)
        self.assertIn("OK", r.stdout)
        self.assertEqual(r.stdout.count("docs/reviews/gate.log"), 1, "C7：同一文件应去重只列一次")

    def test_c7_missing_evidence_is_red(self) -> None:
        self.assertEqual(self.gate(1).returncode, 0)
        (self.root / "docs" / "reviews" / "gate.log").unlink()   # 模拟 Step 9 误删
        r = self.check("--protect-evidence")
        self.assertEqual(r.returncode, 1, "C7：被引用证据缺失必须退出码 1")
        self.assertIn("MISSING", r.stdout)
        self.assertIn("docs/reviews/gate.log", r.stdout)

    def test_c7_json_output(self) -> None:
        self.assertEqual(self.gate(1).returncode, 0)
        r = self.check("--protect-evidence", "--json")
        self.assertEqual(r.returncode, 0, r.stdout)
        data = json.loads(r.stdout)
        self.assertIn("docs/reviews/gate.log", data["files"])
        self.assertEqual(data["missing"], [])

    def test_c7_no_ledger_skips(self) -> None:
        r = self.check("--protect-evidence")
        self.assertEqual(r.returncode, 2, "C7：无 ledger 按 SKIP 语义退出码 2")


class ArgsFileTest(BoardCase):
    """v5.5.0 C8：emit --args-file JSON 传参 + 写后回读（issue #47：shell 吃参静默失败）。"""

    def write_args(self, data, name="ev.json") -> Path:
        p = self.root / name
        p.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        return p

    def emit_file(self, path, *extra):
        return run([LEDGER, "emit", "--args-file", str(path), "--root", str(self.root), *extra], self.root)

    def test_c8_tricky_chars_roundtrip(self) -> None:
        note = '用户回复「签约」（严格两字）；跑了 check_board(self) 得到 `退出码 0`；$env 与;分号 | 管道'
        p = self.write_args({"type": "ring", "by": "lead", "id": 1, "state": "active", "note": note})
        r = self.emit_file(p)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        last = self.ledger_lines()[-1]
        self.assertEqual(last["note"], note, "C8：中文引号/全角括号/反引号必须逐字节无损落盘")
        self.assertEqual(last["id"], 1)
        self.assertIn("回读: at=", r.stdout, "C8：emit 成功必须回读打印 at/type/id")
        self.assertIn("type=ring", r.stdout)

    def test_c8_bad_json_rejected(self) -> None:
        p = self.root / "bad.json"
        p.write_text("{not json", encoding="utf-8")
        r = self.emit_file(p)
        self.assertEqual(r.returncode, 1)
        self.assertIn("JSON", r.stdout)
        self.assertEqual(self.ledger_lines(), [], "C8：拒绝时不得写 ledger")

    def test_c8_missing_type_rejected(self) -> None:
        p = self.write_args({"by": "lead", "id": 1})
        r = self.emit_file(p)
        self.assertEqual(r.returncode, 1)
        self.assertIn("type", r.stdout)
        self.assertEqual(self.ledger_lines(), [])

    def test_c8_args_file_wins_with_warn(self) -> None:
        p = self.write_args({"type": "backlog", "id": "B-1", "desc": "文件版本", "severity": "P2"})
        r = run([LEDGER, "emit", "--args-file", str(p), "--root", str(self.root),
                 "--id", "B-2", "--desc", "命令行版本"], self.root)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("WARN", r.stdout, "C8：冲突要打一行 WARN")
        last = self.ledger_lines()[-1]
        self.assertEqual(last["id"], "B-1", "C8：冲突以 --args-file 为准")
        self.assertEqual(last["desc"], "文件版本")

    def test_c8_validation_not_bypassed(self) -> None:
        """args-file 不绕过 validate_event：gate 事件 by≠gate 仍被拒。"""
        p = self.write_args({"type": "gate", "by": "lead", "name": "x", "step": 1, "exit": 0})
        r = self.emit_file(p)
        self.assertEqual(r.returncode, 1)
        self.assertIn("by=gate", r.stdout)
        self.assertEqual(self.ledger_lines(), [])

    def test_c8_decision_lists_roundtrip(self) -> None:
        p = self.write_args({"type": "decision", "by": "user", "id": "D-001", "step": 2,
                             "question": "选 A 还是 B", "options": ["A", "B"], "chosen": "A",
                             "evidence": ["docs/reviews/gate.log"]})
        r = self.emit_file(p)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        last = self.ledger_lines()[-1]
        self.assertEqual(last["options"], ["A", "B"])
        self.assertEqual(last["evidence"], ["docs/reviews/gate.log"])


@unittest.skipUnless(NODE, "需要 node 才能生成看板")
class SizeDegradeTest(BoardCase):
    """v5.5.0 C2：HTML 体积阈值守护（300KB）与退化（只嵌入/渲染最近 200 条）。"""

    LIMIT_BYTES = 300 * 1024
    TOLERANCE_BYTES = 315 * 1024   # 阈值 + 5%（提示语浮动）

    def synth_ledger(self, n: int, decision_every: int = 0) -> None:
        """合成 n 条事件的 ledger（ring/gate 为主，可选每 decision_every 条一个 decision）。"""
        lines = []
        kid = 0
        for i in range(n):
            at = "2026-12-05T%02d:%02d:00+08:00" % (i // 60 % 24, i % 60)
            step = (i % 9) + 1
            kind = i % 3
            if decision_every and i % decision_every == decision_every - 1:
                kid += 1
                lines.append({"at": at, "type": "decision", "by": "user", "id": "D-%03d" % kid,
                              "step": step, "question": "第 %d 个决策问题：选 A 还是选 B，理由是什么" % kid,
                              "options": ["A 方案（推荐）", "B 方案"], "chosen": "A 方案（推荐）",
                              "rationale": "合成数据：用于体积实测", "evidence": ["docs/reviews/gate.log"],
                              "reversible": True})
            elif kind == 0:
                lines.append({"at": at, "type": "ring", "by": "lead", "id": step, "state": "active",
                              "gate": "", "elapsed": "", "note": ""})
            elif kind == 1:
                lines.append({"at": at, "type": "gate", "by": "gate", "name": "check_synth",
                              "stage": "s%d" % step, "step": step, "exit": 0,
                              "log": "docs/reviews/gate.log"})
            else:
                lines.append({"at": at, "type": "ring", "by": "lead", "id": step, "state": "done",
                              "gate": "check_synth", "elapsed": "1m", "note": "合成事件 %d" % i})
        p = self.root / "docs" / "board" / "ledger.jsonl"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in lines) + "\n", encoding="utf-8")

    def gen(self) -> subprocess.CompletedProcess:
        return subprocess.run([NODE, str(GEN)], cwd=str(self.root), text=True, encoding="utf-8",
                              errors="replace", capture_output=True, timeout=180)

    def html(self) -> str:
        return (self.root / "docs" / "board" / "BOARD.html").read_text(encoding="utf-8")

    def test_c2_constants_pinned(self) -> None:
        src = GEN.read_text(encoding="utf-8")
        self.assertIn("SIZE_LIMIT_KB = 300", src, "C2：阈值必须是具名常量 300KB")
        self.assertIn("EMBED_LIMIT = 200", src, "C2：截断条数必须是具名常量 200")

    def test_c2_under_limit_full_embed(self) -> None:
        self.synth_ledger(150)
        self.assertEqual(self.derive().returncode, 0)
        r = self.gen()
        self.assertEqual(r.returncode, 0, r.stderr)
        html = self.html()
        self.assertLess(len(html.encode("utf-8")), self.LIMIT_BYTES, "C2：150 条应在阈值内")
        self.assertNotIn("未嵌入", html, "C2：未超阈值必须全量嵌入（行为同现行）")
        self.assertEqual(html.count("<li data-kind=") + html.count('<li hidden class="tl-early" data-kind='),
                         150, "C2：150 条应全部渲染")

    def test_c2_over_limit_degrades(self) -> None:
        self.synth_ledger(900)
        self.assertEqual(self.derive().returncode, 0)
        r = self.gen()
        self.assertEqual(r.returncode, 0, r.stderr)
        html = self.html()
        size = len(html.encode("utf-8"))
        self.assertLessEqual(size, self.TOLERANCE_BYTES,
                             "C2：900 条退化后单文件必须 ≤315KB，实际 %d 字节" % size)
        self.assertIn("未嵌入", html, "C2：退化必须有提示语")
        self.assertIn("board.json", html, "C2：提示语必须指向全量真源")
        rendered = html.count('<li data-kind=') + html.count('<li hidden class="tl-early" data-kind=')
        self.assertLessEqual(rendered, 200, "C2：退化后时间线只渲染最近 200 条，实际 %d" % rendered)
        board = self.board_json()
        self.assertEqual(len(board["recent"]), 900, "C2：board.json 必须保持全量真源（derive 不截断）")

    def test_c2_decision_heavy_fallback_degrades(self) -> None:
        """决策卡占比高的病态数据：预估未触发时由构建后实测兜底（--degrade 二次构建）。"""
        self.synth_ledger(400, decision_every=2)
        self.assertEqual(self.derive().returncode, 0)
        r = self.gen()
        self.assertEqual(r.returncode, 0, r.stderr)
        html = self.html()
        size = len(html.encode("utf-8"))
        self.assertLessEqual(size, self.TOLERANCE_BYTES,
                             "C2：病态构成也必须守住 ≤315KB，实际 %d 字节" % size)
        self.assertIn("未嵌入", html)


class HubLockTest(BoardCase):
    """v5.5.0 C10：hub 快照+锁——check_board S10 三方指纹一致性（issue #25 H2）。

    C 层校验读的是「check_board.py 所在目录」的 board.css/design.lock.json/hub.json，
    所以把工具目录拷到 fixture 里改 hub.json，不污染真实仓库。
    """

    def copy_tool(self) -> Path:
        tool = Path(self._tmp.name) / "tool"
        tool.mkdir(exist_ok=True)
        for item in BOARD.iterdir():
            if item.name == "example":
                continue
            if item.is_dir():
                shutil.copytree(item, tool / item.name)
            else:
                shutil.copy2(item, tool / item.name)
        return tool

    def prepare_board(self) -> None:
        self.assertEqual(self.gate(1).returncode, 0)
        self.assertEqual(self.derive().returncode, 0)

    def run_check(self, tool: Path):
        return run([tool / "check_board.py", "--root", str(self.root), "--strict-style"], self.root)

    def test_c10_consistent_hub_passes(self) -> None:
        tool = self.copy_tool()
        self.assertTrue((tool / "hub.json").is_file(), "前置：工具目录应带 hub.json")
        self.prepare_board()
        r = self.run_check(tool)
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("hub 锁一致", r.stdout, "C10：三方指纹一致应 PASS 并留痕")

    def test_c10_fingerprint_mismatch_is_red(self) -> None:
        tool = self.copy_tool()
        hub = json.loads((tool / "hub.json").read_text(encoding="utf-8"))
        hub["css_sha256"] = "0" * 64
        (tool / "hub.json").write_text(json.dumps(hub, ensure_ascii=False, indent=2), encoding="utf-8")
        self.prepare_board()
        r = self.run_check(tool)
        self.assertEqual(r.returncode, 1, "C10：hub.json 指纹与本地 board.css 不一致必须判红")
        self.assertIn("hub 锁不一致", r.stdout)

    def test_c10_css_tampered_is_red(self) -> None:
        tool = self.copy_tool()
        css = tool / "board.css"
        css.write_text(css.read_text(encoding="utf-8") + "\n/* tampered */\n", encoding="utf-8")
        self.prepare_board()
        r = self.run_check(tool)
        self.assertEqual(r.returncode, 1, "C10：board.css 被改一字节，设计锁与 hub 锁都应判红")
        self.assertIn("hub 锁不一致", r.stdout)

    def test_c10_no_hub_json_unaffected(self) -> None:
        tool = self.copy_tool()
        (tool / "hub.json").unlink()
        self.prepare_board()
        r = self.run_check(tool)
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertNotIn("hub 锁", r.stdout, "C10：无 hub.json 的工具目录（如 example 场景）不受影响")


# ===========================================================================
# v8.0.2 C1–C8（#24）：多工作区共享 ledger
# ===========================================================================

GIT = shutil.which("git")


def run_git(args, cwd) -> subprocess.CompletedProcess:
    return subprocess.run(
        [GIT, *[str(a) for a in args]],
        cwd=str(cwd),
        text=True,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
        timeout=120,
    )


@unittest.skipUnless(GIT, "需要 git 才能建 worktree")
class WorkspaceCase(BoardCase):
    """主仓库 + 一个真实 worktree（`git worktree add`）：C1/C2/C4/C7/C8 的前置。"""

    spec_status = "signed"

    def setUp(self) -> None:
        super().setUp()
        # 主仓库：BoardCase 建的临时目录直接 git init，再挂一个 worktree
        self.assertEqual(run_git(["init", "-q", "."], self.root).returncode, 0)
        run_git(["config", "user.email", "t@example.com"], self.root)
        run_git(["config", "user.name", "t"], self.root)
        run_git(["config", "commit.gpgsign", "false"], self.root)
        run_git(["add", "-A"], self.root)
        self.assertEqual(run_git(["commit", "-qm", "init"], self.root).returncode, 0)
        run_git(["branch", "-m", "dev-main"], self.root)
        self.wt = self.root.parent / (self.root.name + "-wt")
        if self.wt.exists():
            shutil.rmtree(self.wt, ignore_errors=True)
        r = run_git(["worktree", "add", "-q", str(self.wt), "-b", "feat-a"], self.root)
        self.assertEqual(r.returncode, 0, "worktree add 失败：%s%s" % (r.stdout, r.stderr))
        self.main_ledger = self.root / "docs" / "board" / "ledger.jsonl"

    def tearDown(self) -> None:
        # 顺序很重要：先摘 worktree 再删临时目录（addCleanup 在 tearDown 之后跑，那时 root 已不存在）
        try:
            if getattr(self, "wt", None) is not None and self.root.exists():
                run_git(["worktree", "remove", "--force", str(self.wt)], self.root)
                run_git(["worktree", "prune"], self.root)
        except OSError:
            pass
        shutil.rmtree(getattr(self, "wt", self.root), ignore_errors=True)
        super().tearDown()

    def emit_at(self, cwd: Path, *args) -> subprocess.CompletedProcess:
        return run([LEDGER, "emit", *args, "--root", cwd], cwd)

    def derive_at(self, cwd: Path) -> subprocess.CompletedProcess:
        return run([LEDGER, "derive", "--root", cwd], cwd)

    def board_at(self, cwd: Path) -> dict:
        return json.loads((cwd / "docs" / "board" / "board.json").read_text(encoding="utf-8"))

    def board_path_at(self, cwd: Path) -> Path:
        """C5（v8.2.0）：逐字节比较需要路径本身，不只是解析后的 dict。"""
        return cwd / "docs" / "board" / "board.json"


class C1SharedLedgerTest(WorkspaceCase):
    """C1：所有工作区共享主仓库同一份 ledger，事件带 workspace / workspace_path。"""

    def test_c1_shared_ledger_across_worktrees(self) -> None:
        r1 = self.emit_at(self.root, "gate", "--by", "gate", "--name", "g-main", "--step", "1",
                          "--exit", "0", "--log", "docs/reviews/gate.log")
        self.assertEqual(r1.returncode, 0, r1.stdout)
        r2 = self.emit_at(self.wt, "gate", "--by", "gate", "--name", "g-wt", "--step", "1",
                          "--exit", "0", "--log", "docs/reviews/gate.log")
        self.assertEqual(r2.returncode, 0, r2.stdout)

        lines = [json.loads(x) for x in self.main_ledger.read_text(encoding="utf-8").splitlines() if x.strip()]
        self.assertEqual(len(lines), 2, "C1：两个工作区的事件必须写进同一个 ledger.jsonl")
        self.assertEqual([x["name"] for x in lines], ["g-main", "g-wt"])
        self.assertEqual(lines[0]["workspace"], "dev-main")
        self.assertEqual(lines[0]["workspace_path"], ".")
        self.assertEqual(lines[1]["workspace"], "feat-a")
        self.assertTrue(lines[1]["workspace_path"].endswith(self.wt.name),
                        "C1：workspace_path 必须是相对主仓库根的路径，实际 %r" % lines[1]["workspace_path"])
        self.assertFalse((self.wt / "docs" / "board" / "ledger.jsonl").exists(),
                         "C1：worktree 里不得再产生第二份 ledger")

    def test_c1_non_git_fixture_has_no_workspace_fields(self) -> None:
        # C6 的另一半：非 git 目录不写两个字段，路径退回 <root>/docs/board/
        # 注意 plain 必须放在 self.root **之外**——放里面会被 git 向上找到 .git，就不是非 git 环境了
        plain = self.root.parent / (self.root.name + "-plain")
        shutil.rmtree(plain, ignore_errors=True)
        self.addCleanup(lambda: shutil.rmtree(plain, ignore_errors=True))
        (plain / "docs" / "specs").mkdir(parents=True)
        (plain / "docs" / "reviews").mkdir(parents=True)
        (plain / "docs" / "reviews" / "gate.log").write_text("ok\n", encoding="utf-8")
        (plain / "docs" / "specs" / "2026-12-04-t.md").write_text(SPEC_SIGNED, encoding="utf-8")
        r = self.emit_at(plain, "gate", "--by", "gate", "--name", "g", "--step", "1",
                         "--exit", "0", "--log", "docs/reviews/gate.log")
        self.assertEqual(r.returncode, 0, r.stdout)
        lines = [json.loads(x) for x in (plain / "docs" / "board" / "ledger.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
        self.assertEqual(len(lines), 1)
        self.assertNotIn("workspace", lines[0], "C6：非 git 环境不得写 workspace 字段")
        self.assertNotIn("workspace_path", lines[0], "C6：非 git 环境不得写 workspace_path 字段")


class C2GroupingTest(WorkspaceCase):
    """C2：board.json 按工作区分组，workspaces[] 八键 + current_workspace + workspace_count。"""

    def test_c2_board_groups_by_workspace(self) -> None:
        self.assertEqual(self.emit_at(self.root, "ring", "--id", "1", "--state", "done").returncode, 0)
        self.assertEqual(self.emit_at(self.wt, "ring", "--id", "1", "--state", "active").returncode, 0)
        self.assertEqual(self.emit_at(self.wt, "ring", "--id", "2", "--state", "done").returncode, 0)

        self.assertEqual(self.derive_at(self.wt).returncode, 0)
        board = self.board_at(self.wt)
        # C1（v8.1.0）：产物不再含 current_workspace，当前工作区改由渲染层运行时从 git 取
        self.assertNotIn("current_workspace", board, "C1：产物不得含 current_workspace")
        self.assertNotIn("root", board["meta"], "C1：产物不得含 meta.root")
        self.assertEqual(board["meta"]["workspace_count"], 2)
        names = [w["name"] for w in board["workspaces"]]
        self.assertEqual(sorted(names), ["dev-main", "feat-a"])

        # C4（v8.2.0）：每项九键（八键 + rounds）
        for w in board["workspaces"]:
            for key in ("name", "path", "spec", "rounds", "current", "rings", "stats", "updated", "artifacts"):
                self.assertIn(key, w, "C4：workspaces 每项必须有 %s 键" % key)
            self.assertEqual([r["id"] for r in w["rings"]], list(range(1, 10)))
            self.assertGreaterEqual(w["rounds"], 1, "C4：rounds 必须是 >=1 的整数")

        by_name = {w["name"]: w for w in board["workspaces"]}
        self.assertEqual(by_name["dev-main"]["stats"]["events"], 1)
        self.assertEqual(by_name["feat-a"]["stats"]["events"], 2)
        # C1/C2（v8.2.0）：顶层不再代言任何工作区——没有 current / rings / conflicts，
        # stats 是全量口径（dev-main 1 条 + feat-a 2 条 = 3 条）
        self.assertNotIn("current", board, "C1：顶层不得有 current")
        self.assertNotIn("rings", board, "C1：顶层不得有 rings")
        self.assertNotIn("conflicts", board, "C1：顶层不得有 conflicts")
        self.assertEqual(board["schema"], 3, "C1：新形状 schema 为 3")
        self.assertEqual(board["stats"]["events"], 3, "C2：顶层 stats.events 必须是全量")
        self.assertEqual(sorted(board["meta"].keys()),
                         ["issue", "mode", "project", "track", "updated", "workspace_count"],
                         "C3：meta 只留位置无关六键")

        # 不变式：换到主仓库 derive，workspaces[] 的九键逐字段一致
        self.assertEqual(self.derive_at(self.root).returncode, 0)
        main_board = self.board_at(self.root)
        self.assertNotIn("current_workspace", main_board, "C1：主仓库产物也不得含 current_workspace")
        self.assertNotIn("root", main_board["meta"], "C1：主仓库产物也不得含 meta.root")
        # C5（v8.2.0）：两份产物必须逐字节相同（这是 B-101 的最终判据）
        self.assertEqual(
            self.board_path_at(self.wt).read_bytes(),
            self.board_path_at(self.root).read_bytes(),
            "C5：任一 checkout 派生出的 board.json 必须逐字节相同",
        )
        for key in ("name", "path", "spec", "rounds", "current", "rings", "stats", "updated", "artifacts"):
            self.assertEqual(
                [w[key] for w in board["workspaces"]],
                [w[key] for w in main_board["workspaces"]],
                "C4：workspaces[] 的 %s 在不同工作区 derive 必须一致" % key,
            )
        self.assertEqual(board["workspaces"], main_board["workspaces"],
                         "C4：workspaces[] 整份深度比较也必须相等")

    def test_c2_legacy_events_go_to_legacy_workspace(self) -> None:
        # 旧事件（无 workspace 字段）归入 config.json 的 legacy_workspace
        cfg = self.root / "docs" / "board" / "config.json"
        cfg.parent.mkdir(parents=True, exist_ok=True)
        cfg.write_text(json.dumps({"legacy_workspace": "dev-main"}, ensure_ascii=False), encoding="utf-8")
        legacy = {"at": "2026-12-04T10:00:00+08:00", "type": "gate", "by": "gate", "name": "old",
                  "stage": "", "step": 1, "exit": 0, "log": "docs/reviews/gate.log"}
        fresh = {"at": "2026-12-04T10:01:00+08:00", "type": "gate", "by": "gate", "name": "new",
                 "stage": "", "step": 1, "exit": 0, "log": "docs/reviews/gate.log",
                 "workspace": "feat-a", "workspace_path": self.wt.name}
        self.main_ledger.parent.mkdir(parents=True, exist_ok=True)
        self.main_ledger.write_text(
            "".join(json.dumps(e, ensure_ascii=False) + "\n" for e in (legacy, fresh)), encoding="utf-8")
        self.assertEqual(self.derive_at(self.root).returncode, 0)
        board = self.board_at(self.root)
        self.assertEqual(sorted(w["name"] for w in board["workspaces"]), ["dev-main", "feat-a"],
                         "C2：无 workspace 字段的旧事件归入 legacy_workspace")


class C3PickerTest(WorkspaceCase):
    """C3：概览页顶部工作区切换器（role=tablist + role=tab），默认选中 current_workspace。"""

    @unittest.skipUnless(NODE, "需要 node")
    def test_c3_workspace_picker_rendered(self) -> None:
        self.assertEqual(self.emit_at(self.root, "ring", "--id", "1", "--state", "done").returncode, 0)
        self.assertEqual(self.emit_at(self.wt, "ring", "--id", "1", "--state", "done").returncode, 0)
        self.assertEqual(self.derive_at(self.wt).returncode, 0)
        r = subprocess.run([NODE, str(GEN)], cwd=str(self.wt), text=True, encoding="utf-8",
                           errors="replace", capture_output=True, timeout=180)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        html = (self.wt / "docs" / "board" / "BOARD.html").read_text(encoding="utf-8")

        m = re.search(r'<div class="ws-picker" id="ws-picker" role="tablist"[^>]*>(.*?)</div>', html, re.S)
        self.assertIsNotNone(m, "C3：概览页必须有工作区切换器（role=tablist）")
        tabs = re.findall(r'role="tab" data-ws="([^"]+)"', m.group(1))
        self.assertEqual(sorted(tabs), ["dev-main", "feat-a"], "C3：每个工作区一个 role=tab 按钮")
        active = re.search(r'data-ws="([^"]+)" class="is-active" aria-selected="true"', m.group(1))
        self.assertIsNotNone(active, "C3：必须有一个默认选中的工作区")
        self.assertEqual(active.group(1), "feat-a", "C3：默认选中 current_workspace")
        self.assertIn("__wsOverview", html, "C3：切换数据必须随页面嵌入")

    @unittest.skipUnless(NODE, "需要 node")
    def test_c2_fallback_to_first_when_branch_not_in_list(self) -> None:
        """C2 失败行为②：当前分支不在 workspaces[] 名单时，is-active 回退到名单第一项。

        gen-board.mjs 的 `activeWs = wsList.some(...) ? curWs : wsList[0]?.name` 必须有证明——
        旧写法 `curWs || wsList[0].name` 在「curWs 非空但不在名单」时会零个选中。
        """
        # 两个工作区都有事件，但当前分支（feat-a）在 config 里被改成不在名单的名字
        self.assertEqual(self.emit_at(self.root, "ring", "--id", "1", "--state", "done").returncode, 0)
        self.assertEqual(self.emit_at(self.wt, "ring", "--id", "1", "--state", "done").returncode, 0)
        # 把当前分支改成名单外的名字（模拟「分支名不在 workspaces[]」）
        r = run_git(["checkout", "-q", "-b", "feat-zzz"], self.wt)
        self.assertEqual(r.returncode, 0, "建分支失败：%s%s" % (r.stdout, r.stderr))
        self.assertEqual(self.derive_at(self.wt).returncode, 0)

        r = subprocess.run([NODE, str(GEN)], cwd=str(self.wt), text=True, encoding="utf-8",
                           errors="replace", capture_output=True, timeout=180)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        html = (self.wt / "docs" / "board" / "BOARD.html").read_text(encoding="utf-8")

        m = re.search(r'<div class="ws-picker" id="ws-picker" role="tablist"[^>]*>(.*?)</div>', html, re.S)
        self.assertIsNotNone(m, "C2：必须有切换器")
        actives = re.findall(r'data-ws="([^"]+)" class="is-active"', m.group(1))
        self.assertEqual(len(actives), 1,
                         "C2 失败行为②：当前分支不在名单时必须有且仅有一个 is-active，实际 %r" % (actives,))
        names = re.findall(r'role="tab" data-ws="([^"]+)"', m.group(1))
        self.assertEqual(actives[0], names[0],
                         "C2 失败行为②：应回退到名单第一项 %r，实际 %r" % (names[0], actives[0]))

    @unittest.skipUnless(NODE, "需要 node")
    def test_c3_picker_switch_has_no_js_error(self) -> None:
        """C3 不变式：页面 JS 异常数为 0，且点另一个工作区后概览四块真的换成该工作区数据。

        BLOCK-2（J1 复审）：spec 要求「页面 JS 异常数为 0」，但降级声明曾写「无 JS 异常断言」，
        两者互相否定。这里补上断言；Playwright 缺失时按 browser_available() 跳过。

        2026-12-21 测试员补强（原断言是假绿）：旧版断的是 `ov-status` 的 `textContent`
        切换前后不等。但初始 HTML 里状态条的 span 之间带换行缩进、JS 重绘用紧凑字符串，
        两个工作区数据**完全相同**时 textContent 也不等——实测 innerText 归一后两者一模一样。
        现在改成：① 夹具让两个工作区四块数据**确实不同**；② 用 `innerText` 归一空白后
        断言四块（状态条 / 进度卡 / 环进度 / 产出物）的**具体值**；③ 切回来验证往返一致。
        """
        from tests.test_v6_3_0_board_discovery import browser_available, open_page
        if not browser_available():
            self.skipTest("本机没有可用的 Playwright Chromium（C12：真实环境缺失）")
        # 两个工作区数据必须真的不同：主仓库走 3 环（Step 4），worktree 停在 2 环（Step 2）
        self.assertEqual(self.emit_at(self.root, "ring", "--id", "1", "--state", "done").returncode, 0)
        self.assertEqual(self.emit_at(self.root, "ring", "--id", "2", "--state", "done").returncode, 0)
        self.assertEqual(self.emit_at(self.root, "ring", "--id", "3", "--state", "done").returncode, 0)
        self.assertEqual(self.emit_at(self.wt, "ring", "--id", "1", "--state", "done").returncode, 0)
        self.assertEqual(self.emit_at(self.wt, "ring", "--id", "2", "--state", "active").returncode, 0)
        (self.root / "docs" / "reviews" / "2026-12-04-main-analysis.html").write_text(
            "<html>MAIN</html>\n", encoding="utf-8")
        (self.wt / "docs" / "reviews" / "2026-12-04-wt-analysis.html").write_text(
            "<html>WT</html>\n", encoding="utf-8")
        self.assertEqual(self.derive_at(self.wt).returncode, 0)
        r = subprocess.run([NODE, str(GEN)], cwd=str(self.wt), text=True, encoding="utf-8",
                           errors="replace", capture_output=True, timeout=180)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        html_path = self.wt / "docs" / "board" / "BOARD.html"

        # 读四块：状态条 / 进度卡（大数字 + 当前第）/ 环进度 / 产出物；空白归一后再比
        READ = """() => {
          const t = (id) => {
            const el = document.getElementById(id);
            return el ? el.innerText.replace(/\\s+/g, ' ').trim() : '(missing:' + id + ')';
          };
          return {status: t('ov-status'), big: t('ov-big'), curstep: t('ov-curstep'),
                  events: t('ov-events'), steps: t('ov-steps'), art: t('artlist'),
                  active: (document.querySelector('#ws-picker button.is-active') || {}).dataset?.ws || ''};
        }"""

        with open_page(html_path, 1280, 900) as (page, errors):
            self.assertEqual(errors, [], "C3：切换器页面不应有 JS 异常")
            feat = page.evaluate(READ)
            self.assertEqual(feat["active"], "feat-a", "C3：默认选中 current_workspace")
            self.assertIn("Step 2", feat["status"], "C3：feat-a 状态条必须是 Step 2，实际 %r" % feat["status"])
            self.assertIn("1/ 9 步", feat["big"])
            self.assertIn("2 条", feat["events"])

            page.click('#ws-picker button[data-ws="dev-main"]')
            page.wait_for_timeout(120)
            main = page.evaluate(READ)
            self.assertEqual(main["active"], "dev-main", "C3：点击后该按钮必须变为选中态")
            self.assertIn("Step 4", main["status"],
                          "C3：切到 dev-main 后状态条必须换成 Step 4，实际 %r" % main["status"])
            self.assertIn("3/ 9 步", main["big"], "C3：进度卡必须换成 dev-main 的 3 环")
            self.assertIn("3 条", main["events"])
            self.assertIn("4 步", main["curstep"])
            # 产出物：切到 dev-main 后必须是主仓库目录里的那份（C3 四块之一）
            self.assertIn("2026-12-04-main-analysis.html", main["art"],
                          "C3：dev-main 的产出物必须换成主仓库目录里的分析页，实际 %r" % main["art"])
            self.assertEqual(errors, [], "C3：点击切换后不应产生 JS 异常")

            # 切回去：四块换回 feat-a 自己的数据（含产出物指向它自己目录的那份）
            page.click('#ws-picker button[data-ws="feat-a"]')
            page.wait_for_timeout(120)
            back = page.evaluate(READ)
            self.assertIn("Step 2", back["status"], "C3：切回 feat-a 后状态条必须还原为 Step 2")
            self.assertIn("1/ 9 步", back["big"])
            self.assertIn("2 条", back["events"])
            self.assertIn("2026-12-04-wt-analysis.html", back["art"],
                          "C3：切回 feat-a 后产出物必须是它自己目录里的分析页，实际 %r" % back["art"])
            # 四块在两个工作区之间必须真的不同（比真实内容，不是空白差异）
            for key in ("status", "big", "curstep", "events", "steps", "art"):
                self.assertNotEqual(back[key], main[key],
                                    "C3：两个工作区的 %s 块必须不同（都是 %r）" % (key, main[key]))
            self.assertEqual(errors, [], "C3：切回后不应产生 JS 异常")

    @unittest.skipUnless(NODE, "需要 node")
    def test_c3_no_picker_when_single_workspace(self) -> None:
        # 只有主仓库一条事件 → workspaces[] 长度 1 → 不渲染切换器（失败行为）
        self.assertEqual(self.emit_at(self.root, "ring", "--id", "1", "--state", "done").returncode, 0)
        self.assertEqual(self.derive_at(self.root).returncode, 0)
        r = subprocess.run([NODE, str(GEN)], cwd=str(self.root), text=True, encoding="utf-8",
                           errors="replace", capture_output=True, timeout=180)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        html = (self.root / "docs" / "board" / "BOARD.html").read_text(encoding="utf-8")
        self.assertNotIn('id="ws-picker"', html, "C3：workspaces 长度 ≤1 时不渲染切换器")


class C4ArtifactsTest(WorkspaceCase):
    """C4：产出物跟随工作区；链接不越出「主仓库根 ∪ 各工作区根」。"""

    @unittest.skipUnless(NODE, "需要 node")
    def test_c4_artifacts_follow_workspace(self) -> None:
        # 两个工作区各放一份不同的方案分析，看板要按工作区各显示各的
        (self.root / "docs" / "reviews" / "2026-12-04-main-analysis.html").write_text("<html>MAIN</html>\n", encoding="utf-8")
        (self.wt / "docs" / "reviews" / "2026-12-04-wt-analysis.html").write_text("<html>WT</html>\n", encoding="utf-8")
        self.assertEqual(self.emit_at(self.root, "gate", "--by", "gate", "--name", "g", "--step", "1",
                                      "--exit", "0", "--log", "docs/reviews/gate.log").returncode, 0)
        self.assertEqual(self.emit_at(self.wt, "gate", "--by", "gate", "--name", "g", "--step", "1",
                                      "--exit", "0", "--log", "docs/reviews/gate.log").returncode, 0)
        self.assertEqual(self.derive_at(self.wt).returncode, 0)
        r = subprocess.run([NODE, str(GEN)], cwd=str(self.wt), text=True, encoding="utf-8",
                           errors="replace", capture_output=True, timeout=180)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        html = (self.wt / "docs" / "board" / "BOARD.html").read_text(encoding="utf-8")

        m = re.search(r'const BOARD = (\{.*?\});\nwindow', html, re.S)
        self.assertIsNotNone(m)
        data = json.loads(m.group(1).replace("\\u003c", "<").replace("\\u2028", " ").replace("\\u2029", " "))
        ws = {w["name"]: w for w in data["__wsOverview"]}
        main_arts = {a["label"]: a for a in ws["dev-main"]["artifacts"]}
        wt_arts = {a["label"]: a for a in ws["feat-a"]["artifacts"]}
        self.assertIn("2026-12-04-main-analysis.html", main_arts["方案分析"]["rel"],
                      "C4：主仓库的方案分析要从主仓库目录发现")
        self.assertIn("2026-12-04-wt-analysis.html", wt_arts["方案分析"]["rel"],
                      "C4：worktree 的方案分析要从 worktree 目录发现")
        for a in list(main_arts.values()) + list(wt_arts.values()):
            if a["href"]:
                target = (self.wt / "docs" / "board" / a["href"]).resolve()
                inside = str(target).startswith(str(self.root.resolve())) or str(target).startswith(str(self.wt.resolve()))
                self.assertTrue(inside, "C4：产出物链接不得越出主仓库根 ∪ 工作区根（%s → %s）" % (a["rel"], target))

    def test_c4_artifacts_outside_roots_are_missing(self) -> None:
        # 越界路径按缺失处理（C15 containment 口径不变）
        outside = Path(self._tmp.name).parent / ("outside-%s" % self.root.name)
        outside.mkdir(parents=True, exist_ok=True)
        self.addCleanup(lambda: shutil.rmtree(outside, ignore_errors=True))
        (outside / "secret.html").write_text("<html>SECRET</html>\n", encoding="utf-8")
        self.assertEqual(self.emit_at(self.root, "gate", "--by", "gate", "--name", "g", "--step", "1",
                                      "--exit", "0", "--log", "docs/reviews/gate.log").returncode, 0)
        self.assertEqual(self.emit_at(self.wt, "gate", "--by", "gate", "--name", "g", "--step", "1",
                                      "--exit", "0", "--log", "docs/reviews/gate.log").returncode, 0)
        self.assertEqual(self.derive_at(self.wt).returncode, 0)
        board_path = self.wt / "docs" / "board" / "board.json"
        data = json.loads(board_path.read_text(encoding="utf-8"))
        for w in data["workspaces"]:
            w["artifacts"]["gate_log"] = "../../../%s/secret.html" % outside.name
        board_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        if not NODE:
            self.skipTest("需要 node")
        r = subprocess.run([NODE, str(GEN)], cwd=str(self.wt), text=True, encoding="utf-8",
                           errors="replace", capture_output=True, timeout=180)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        html = (self.wt / "docs" / "board" / "BOARD.html").read_text(encoding="utf-8")
        self.assertNotIn("SECRET", html, "C4：越界文件不得被读取")
        self.assertNotIn(outside.name, html, "C4：越界路径不得生成链接")


class C5CheckBoardTest(WorkspaceCase):
    """C5：check_board 三层适配 workspaces，A6 排除运行态字段。"""

    def test_c5_check_board_adapts_workspaces(self) -> None:
        self.assertEqual(self.emit_at(self.root, "gate", "--by", "gate", "--name", "g", "--step", "1",
                                      "--exit", "0", "--log", "docs/reviews/gate.log").returncode, 0)
        self.assertEqual(self.emit_at(self.root, "ring", "--id", "1", "--state", "done").returncode, 0)
        self.assertEqual(self.emit_at(self.root, "gate", "--by", "gate", "--name", "g", "--step", "2",
                                      "--exit", "0", "--log", "docs/reviews/gate.log").returncode, 0)
        self.assertEqual(self.emit_at(self.root, "ring", "--id", "2", "--state", "done").returncode, 0)
        self.assertEqual(self.emit_at(self.wt, "gate", "--by", "gate", "--name", "g", "--step", "1",
                                      "--exit", "0", "--log", "docs/reviews/gate.log").returncode, 0)
        self.assertEqual(self.emit_at(self.wt, "ring", "--id", "1", "--state", "done").returncode, 0)
        # signed 只允许 Step 3..6：worktree 也要走到 Step 3，否则撞的是状态区间（与本条款无关）
        self.assertEqual(self.emit_at(self.wt, "gate", "--by", "gate", "--name", "g", "--step", "2",
                                      "--exit", "0", "--log", "docs/reviews/gate.log").returncode, 0)
        self.assertEqual(self.emit_at(self.wt, "ring", "--id", "2", "--state", "done").returncode, 0)
        self.assertEqual(self.derive_at(self.wt).returncode, 0)
        r = run([CHECK, "--root", str(self.wt), "--strict-style"], self.wt)
        self.assertEqual(r.returncode, 0, "C5：有 workspaces 的看板必须能过 check_board：%s" % r.stdout)
        self.assertIn("工作区分组", r.stdout, "C5：B 层必须校验并留痕 workspaces 结构")

        # A6：换个工作区重算，current_workspace / meta.root 变了，但不应误报
        self.assertEqual(self.derive_at(self.root).returncode, 0)
        r2 = run([CHECK, "--root", str(self.root), "--strict-style"], self.root)
        self.assertEqual(r2.returncode, 0, "C5：运行态字段（current_workspace / meta.root）不得撞 A6：%s" % r2.stdout)

        # 手改 workspaces 里的 rings 必须被抓（B 层）
        board_path = self.wt / "docs" / "board" / "board.json"
        data = json.loads(board_path.read_text(encoding="utf-8"))
        data["workspaces"][0]["current"]["step"] = 99
        board_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        r3 = run([CHECK, "--root", str(self.wt)], self.wt)
        self.assertEqual(r3.returncode, 1, "C5：workspaces 结构非法必须判红")
        self.assertIn("current.step 非法", r3.stdout)


class Step9RetroTest(BoardCase):
    """v8.0.4（SKILL.md Step 9 第 7 条）：走完 Step 9 的工作区必须有本轮复盘。

    spec_status 必须是 accepted：只有 accepted 允许 Step 7..9（STATUS_RANGE）。

    判据：`docs/reviews/` 下存在 `*retrospective*.md`，且其头部 `spec:` 字段指向该工作区的 spec。
    按 spec **文件名**比对（worktree 内的副本与主仓同文件不同路径）。
    """

    spec_status = "accepted"

    def _walk_to_step9(self) -> None:
        """把当前工作区推到 Step 9 全 done（spec.status=accepted）。"""
        for step in range(1, 10):
            r = run([LEDGER, "emit", "gate", "--by", "gate", "--name", "g", "--step", str(step),
                     "--exit", "0", "--log", "docs/reviews/gate.log", "--root", self.root], self.root)
            self.assertEqual(r.returncode, 0, r.stdout)
            r = run([LEDGER, "emit", "ring", "--id", str(step), "--state", "done",
                     "--root", self.root], self.root)
            self.assertEqual(r.returncode, 0, r.stdout)
        self.assertEqual(run([LEDGER, "derive", "--root", self.root], self.root).returncode, 0)

    def _write_retro(self, name: str, spec_line: str) -> None:
        path = self.root / "docs" / "reviews" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        nl = chr(10)
        path.write_text("# 复盘" + nl + nl + "spec: %s" % spec_line + nl + nl + "正文" + nl, encoding="utf-8")

    def test_step9_without_retro_is_red(self) -> None:
        """Step 9 done 但没有复盘 → 判红，并指明是哪个工作区。"""
        self._walk_to_step9()
        r = run([CHECK, "--root", str(self.root), "--strict-style"], self.root)
        self.assertEqual(r.returncode, 1, "Step 9 done 缺复盘必须判红：%s" % r.stdout)
        self.assertIn("Step 9 复盘缺失", r.stdout)

    def test_step9_with_retro_is_green(self) -> None:
        """补上指向本轮 spec 的复盘 → 转绿。"""
        self._walk_to_step9()
        self._write_retro("2026-12-22-retrospective-x.md", "docs/specs/%s" % self.spec.name)
        r = run([CHECK, "--root", str(self.root), "--strict-style"], self.root)
        self.assertEqual(r.returncode, 0, "补了复盘必须转绿：%s" % r.stdout)
        self.assertIn("Step 9 复盘", r.stdout)

    def test_retro_for_other_spec_does_not_count(self) -> None:
        """复盘指向别的 spec → 不算覆盖本轮。"""
        self._walk_to_step9()
        self._write_retro("2026-12-22-retrospective-y.md", "docs/specs/1999-01-01-other.md")
        r = run([CHECK, "--root", str(self.root), "--strict-style"], self.root)
        self.assertEqual(r.returncode, 1, "别的 spec 的复盘不能算数：%s" % r.stdout)
        self.assertIn("Step 9 复盘缺失", r.stdout)

    def test_retro_not_required_before_step9(self) -> None:
        """没走到 Step 9 不要求复盘（不误伤进行中的轮次）。"""
        r = run([LEDGER, "emit", "gate", "--by", "gate", "--name", "g", "--step", "1",
                 "--exit", "0", "--log", "docs/reviews/gate.log", "--root", self.root], self.root)
        self.assertEqual(r.returncode, 0, r.stdout)
        r = run([LEDGER, "emit", "ring", "--id", "1", "--state", "done", "--root", self.root], self.root)
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertEqual(run([LEDGER, "derive", "--root", self.root], self.root).returncode, 0)
        r = run([CHECK, "--root", str(self.root), "--strict-style"], self.root)
        self.assertNotIn("Step 9 复盘缺失", r.stdout, "未到 Step 9 不应要求复盘：%s" % r.stdout)


class Step9RetroClauseTest(unittest.TestCase):
    """C1 / C5 / C6：SKILL.md 条款、版本号一致、历史复盘不被追改。

    这三条校验的是仓库文件本身，不需要临时 git 仓库，用仓库根即可。
    """

    ROOT = Path(__file__).resolve().parent.parent

    def _read(self, rel: str) -> str:
        return (self.ROOT / rel).read_text(encoding="utf-8")

    def test_c1_skill_step9_has_retro_clause(self) -> None:
        """C1：Step 9 段落含第 7 条「归纳总结」，四个字样与路径模板齐全。"""
        text = self._read("ship-it/SKILL.md")
        start = text.find("## Step 9")
        self.assertGreaterEqual(start, 0, "C1：SKILL.md 必须有 ## Step 9 段落")
        end = text.find("## 版本号规则", start)
        self.assertGreater(end, start, "C1：Step 9 段落后面应有 ## 版本号规则")
        section = text[start:end]

        self.assertIn("7.", section, "C1：Step 9 必须有编号 7 的条目")
        for token in ("归纳总结", "本轮改了什么", "有没有可优化的", "该记哪些 issue"):
            self.assertIn(token, section, "C1：Step 9 第 7 条缺字样「%s」" % token)
        self.assertIn("YYYY-MM-DD-retrospective.md", section,
                      "C1：Step 9 第 7 条必须给出复盘路径模板")
        # 不变式：1..6 条仍在
        for n in range(1, 7):
            self.assertIn("%d." % n, section, "C1 不变式：Step 9 的第 %d 条不得被删" % n)

    def test_c5_version_consistent(self) -> None:
        """C5：版本号在四处一致（以 SKILL.md frontmatter 为唯一来源，不写死具体版本号）。

        为什么不再硬编码：版本号每轮都会升，写死会让「升版本」这件事必然打破测试——
        测试该校验的是「四处一致」这个不变式，不是某一个具体值。
        """
        skill = self._read("ship-it/SKILL.md")
        m = re.search(r"^version:\s*(\S+)", skill, re.M)
        self.assertIsNotNone(m, "C5：SKILL.md frontmatter 必须有 version")
        want = m.group(1)
        self.assertRegex(want, r"^\d+\.\d+\.\d+$", "C5：版本号必须是 x.y.z")

        self.assertIn("## %s" % want, self._read("ship-it/CHANGELOG.md"),
                      "C5：ship-it/CHANGELOG.md 顶部必须有 %s" % want)
        self.assertIn("## %s" % want, self._read("CHANGELOG.md"),
                      "C5：根 CHANGELOG.md 顶部必须有 %s" % want)
        self.assertIn(want, self._read("README.md"), "C5：README.md 必须引用 %s" % want)

    @unittest.skipUnless((ROOT / "docs" / "reviews").is_dir(),
                         "发布仓无 docs/reviews/，跳过历史复盘用例（v8.0.1 C2 口径）")
    def test_c6_history_not_rewritten(self) -> None:
        """C6：v8.0.1 之前的旧复盘没有被追改（判据：文件头是否含 spec: 行）。

        边界不写死具体日期：从 v8.0.1（2026-12-17）起，每轮复盘都带 spec: 字段是
        正常做法；**真正要守的不变式是「v8.0.1 之前的复盘一个字都没动」**。
        原先写成「只有 2026-12-17 那份有 spec:」，每新增一轮复盘就必然红一次，
        与本条要守的不变式无关——故改为按日期上界判定。
        """
        reviews = self.ROOT / "docs" / "reviews"
        retros = sorted(reviews.rglob("*retrospective*.md"))
        self.assertGreater(len(retros), 10, "C6：docs/reviews/ 下应有十余份复盘")

        # 历史 = 早于 v8.0.1 那轮（2026-12-17）的复盘；此后每轮带 spec: 属正常
        cutoff = "2026-12-17"
        history = [p for p in retros if p.name[:10] < cutoff]
        self.assertGreater(len(history), 0, "C6：应存在 v8.0.1 之前的历史复盘")
        with_spec = [p for p in history if re.search(r"^spec:", p.read_text(encoding="utf-8"), re.M)]
        self.assertEqual(with_spec, [],
                         "C6：v8.0.1 之前的历史复盘不得被追改（不该有 spec: 字段），实际 %r"
                         % ([p.name for p in with_spec],))
        # 不变式：v8.0.1 那轮本身仍带 spec: 字段（它是这一约定的起点）
        anchor = reviews / "2026-12-17-retrospective-p0-gate-fixes.md"
        self.assertTrue(anchor.is_file(), "C6：v8.0.1 的复盘文件应存在")
        self.assertRegex(anchor.read_text(encoding="utf-8"), r"(?m)^spec:",
                         "C6：v8.0.1 的复盘应带 spec: 字段（这一约定的起点）")


class C6BackCompatTest(BoardCase):
    """C6：非 git / 无 workspace 字段时 derive 输出与 v8.0.1 逐字节一致。"""

    # C6 判据 (c)：改造前的 meta 基线键集合（显式固化，不引用不存在的 v8.0.1 基线）
    META_BASELINE = {"project", "spec", "revision", "sign_hash", "status",
                     "track", "mode", "issue", "updated"}

    def test_c6_legacy_output_unchanged(self) -> None:
        self.happy_path()
        board = self.board_json()
        # (a) 四个新键一个都不能出现
        for key in ("workspaces", "current_workspace"):
            self.assertNotIn(key, board, "C6：旧 ledger 不得多出 %s 键" % key)
        for key in ("workspace_count", "root"):
            self.assertNotIn(key, board["meta"], "C6：旧 ledger 不得多出 meta.%s 键" % key)
        # (c) meta 键集合等于基线（本 fixture 无 round 事件，所以不含 rounds）
        self.assertEqual(set(board["meta"]), self.META_BASELINE,
                         "C6：meta 键集合必须等于改造前基线，实际多出 %r、缺少 %r"
                         % (set(board["meta"]) - self.META_BASELINE,
                            self.META_BASELINE - set(board["meta"])))
        # (b) 同一 ledger 两次 derive 字节一致
        p = self.root / "docs" / "board" / "board.json"
        first = p.read_bytes()
        self.assertEqual(self.derive().returncode, 0)
        self.assertEqual(first, p.read_bytes(), "C6：同一 ledger 两次 derive 必须字节一致")

    def test_c6_meta_baseline_adds_rounds_only(self) -> None:
        # 有 round 事件时基线加 rounds 一个键，不多不少
        self.happy_path()
        self.assertEqual(do_new_round(self.root, "docs/specs/2026-12-04-t.md", note="C6 基线复核").returncode, 0)
        meta = self.board_json()["meta"]
        self.assertEqual(set(meta), self.META_BASELINE | {"rounds"},
                         "C6：有 round 时 meta 只允许多出 rounds 一个键，实际 %r" % (set(meta),))


class C7ConcurrentTest(WorkspaceCase):
    """C7：并发 emit 不交错、不丢行；回读定位失败退出码 1。"""

    WORKER = """
import sys, time
sys.path.insert(0, sys.argv[1])
import ledger as L
from pathlib import Path
root = Path(sys.argv[2])
n = int(sys.argv[3])
tag = sys.argv[4]
if len(sys.argv) > 5:                     # 可选：等一个起跑信号，让多进程的写窗口真正重叠
    gate = Path(sys.argv[5])
    while not gate.exists():
        time.sleep(0.002)
for i in range(n):
    L.append_event(root, {"at": "2026-12-04T10:00:00+08:00", "type": "backlog", "by": "lead",
                          "id": "B-%s-%03d" % (tag, i), "desc": "并发写入 " + "x" * 300,
                          "severity": "P2", "source": "", "state": "open", "evidence": []})
"""

    def _run_round(self, tag: str, workers: int, per_worker: int, script: Path) -> list[str]:
        """跑一轮并发写：workers 个进程各写 per_worker 行，返回 ledger 的全部行。

        R-10（安全评审 P1）：上一版是「2 进程 × 15 次 × 单次运行」，在无锁实现下
        40 轮实测 0 次检出——进程太少、窗口太窄，防复发能力等于零。
        现在每轮用起跑信号让各进程同时开写，并把「多轮 × 多进程」放在外层循环里。
        """
        gate = Path(self._tmp.name) / ("go-%s" % tag)
        procs = []
        for w in range(workers):
            cwd = self.root if w == 0 else self.wt
            procs.append(subprocess.Popen(
                [sys.executable, str(script), str(BOARD), str(cwd), str(per_worker),
                 "%s-%d" % (tag, w), str(gate)],
                cwd=str(cwd), stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                text=True, encoding="utf-8", errors="replace",
            ))
        time.sleep(0.25)  # 让所有进程都进到「等起跑信号」那一步
        gate.write_text("go\n", encoding="utf-8")
        for p in procs:
            _out, err = p.communicate(timeout=180)
            self.assertEqual(p.returncode, 0, "C7：并发写入进程失败：%s" % err)
        return self.main_ledger.read_text(encoding="utf-8").splitlines()

    def test_c7_concurrent_emit_no_interleave(self) -> None:
        # 4 进程 × 12 次 × 3 轮（每轮独立 ledger）：进程数与重叠窗口都够，任一轮丢行即失败。
        # 直接调 append_event 而不是走 CLI：每个 CLI 进程要 2.5s 启动，量太大；
        # 被测的是 append_event 的并发契约，不是 argparse。
        workers, per_worker, rounds = 4, 12, 3
        script = Path(self._tmp.name) / "worker.py"
        script.write_text(self.WORKER, encoding="utf-8")
        for rnd in range(rounds):
            self.main_ledger.unlink(missing_ok=True)
            raw = self._run_round("r%d" % rnd, workers, per_worker, script)
            self.assertEqual(len(raw), rounds * 0 + workers * per_worker,
                             "C7：第 %d 轮事件数 %d ≠ 写入次数 %d（丢行）"
                             % (rnd + 1, len(raw), workers * per_worker))
            ids = []
            for line in raw:
                ev = json.loads(line)  # 每行都能解析 = 没有交错
                ids.append(ev["id"])
            expect = sorted("B-r%d-%d-%03d" % (rnd, w, i) for w in range(workers) for i in range(per_worker))
            self.assertEqual(sorted(ids), expect, "C7：第 %d 轮每一条写入都必须完整落盘" % (rnd + 1))

    def test_c7_short_write_is_rejected(self) -> None:
        # 不依赖概率的断言（R-10 建议②）：os.write 短写时 append_event 必须抛错，
        # 不能把「写了一半」当成功。直接覆盖 ledger.py 里 `written != len(line)` 那条分支。
        import importlib.util
        from unittest import mock

        spec = importlib.util.spec_from_file_location("board_ledger_short_write", LEDGER)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        ev = {"at": "2026-12-04T10:00:00+08:00", "type": "backlog", "by": "lead", "id": "B-001",
              "desc": "x", "severity": "P2", "source": "", "state": "open", "evidence": []}
        real_write = mod.os.write
        with mock.patch.object(mod.os, "write", lambda fd, data: real_write(fd, data[: len(data) // 2])):
            with self.assertRaises(OSError) as ctx:
                mod.append_event(self.root, ev)
        self.assertIn("不完整", str(ctx.exception), "C7：短写必须报「追加不完整」，不能静默成功")

    def test_c7_locate_event_reports_missing(self) -> None:
        # 回读定位失败 → 退出码 1（写入未确认，不假装成功）
        import importlib.util

        spec = importlib.util.spec_from_file_location("board_ledger_under_test", LEDGER)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        self.assertEqual(self.emit_at(self.root, "backlog", "--id", "B-001", "--desc", "真实写入",
                                      "--by", "lead").returncode, 0)
        code, got = mod.locate_event(self.root, {"at": "2026-12-04T10:00:00+08:00", "type": "backlog",
                                                 "id": "B-999"})
        self.assertEqual(code, 1, "C7：末 20 条里找不到自己的事件必须返回退出码 1")
        self.assertIsNone(got)
        code2, got2 = mod.locate_event(self.root, {"id": "B-001"})
        self.assertEqual(code2, 0, "C7：写进去了就要能定位到")
        self.assertEqual(got2["id"], "B-001")


class C9LedgerMergeTest(WorkspaceCase):
    """C9（#24）：ledger 合并语义 —— merge=union + 读取后按时间稳定排序。

    为什么需要这条：共享单文件 ledger 是 git 跟踪文件，普通合并会「选边」丢事件
    （本轮实测丢过 9 条与 6 条）。`.gitattributes` 的 `merge=union` 让两边追加都保留，
    但合并后的**文件顺序不保证按时间**，所以读取时必须按 at 稳定排序。
    """

    def test_c9_gitattributes_declares_union(self) -> None:
        attrs = (ROOT / ".gitattributes").read_text(encoding="utf-8")
        self.assertIn("docs/board/ledger.jsonl merge=union", attrs,
                      "C9：.gitattributes 必须声明 ledger.jsonl merge=union")

    def test_c9_load_sorts_by_time_not_file_order(self) -> None:
        # 直接在文件里写「晚的在前」，模拟 union 合并后的错序
        self.main_ledger.parent.mkdir(parents=True, exist_ok=True)
        late = json.dumps({"at": "2026-12-04T11:00:00+08:00", "type": "gate", "by": "gate",
                           "name": "late", "stage": "", "step": 1, "exit": 0,
                           "log": "docs/reviews/gate.log"}, ensure_ascii=False)
        early = json.dumps({"at": "2026-12-04T10:00:00+08:00", "type": "gate", "by": "gate",
                            "name": "early", "stage": "", "step": 1, "exit": 0,
                            "log": "docs/reviews/gate.log"}, ensure_ascii=False)
        self.main_ledger.write_text(late + "\n" + early + "\n", encoding="utf-8", newline="\n")
        import importlib.util
        spec = importlib.util.spec_from_file_location("board_ledger_merge", LEDGER)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        events = mod.load_ledger(self.root)
        self.assertEqual([e["name"] for e in events], ["early", "late"],
                         "C9：load_ledger 必须按 at 排序，不是按文件顺序")
        raw = mod.load_ledger(self.root, sort=False)
        self.assertEqual([e["name"] for e in raw], ["late", "early"],
                         "C9：sort=False 必须保持文件原始顺序")
        # A2 仍要能抓出文件里的真实倒序（用 _line，不是排序后序号）
        self.assertEqual(self.derive_at(self.root).returncode, 0)
        r = run([CHECK, "--root", str(self.root)], self.root)
        self.assertEqual(r.returncode, 1, "C9：文件里的真实倒序仍必须被 A2 抓出")
        self.assertIn("时间倒序", r.stdout)

    def test_c9_union_merge_keeps_both_sides(self) -> None:
        """真实 git 合并：两个分支各追加事件，merge=union 后两边都在，且 load 后按时间序。

        上一版是假绿的（J1 第 5 轮 F2 抓出）：`git commit -qam` 在 `docs/board/` 未跟踪时
        返回 1，导致后面的 `git merge` 变成 `Already up to date`——从未真正合并，
        两行都在只是因为都 append 到了同一个文件。所以这里显式：
        ① 先 `git add docs/board`（否则 -a 不覆盖未跟踪文件）；② 断言每次 commit 的 rc；
        ③ 断言 merge 真的产生了合并提交（两个父提交）；④ 断言事件数 = 两边之和 + 基线。
        """
        base = self.root
        # 基线：先提交一份已跟踪的空 ledger + .gitattributes，后续 commit 才有意义
        self.main_ledger.parent.mkdir(parents=True, exist_ok=True)
        self.main_ledger.write_text("", encoding="utf-8", newline="\n")
        attrs = ROOT / ".gitattributes"
        if not (base / ".gitattributes").exists():
            shutil.copy2(attrs, base / ".gitattributes")
        run_git(["add", "-A"], base)
        self.assertEqual(run_git(["commit", "-qm", "c9 baseline"], base).returncode, 0,
                         "C9：基线提交必须成功")
        base_head = run_git(["rev-parse", "HEAD"], base).stdout.strip()

        # 分支 side：追加 1 条
        self.assertEqual(run_git(["checkout", "-q", "-b", "side"], base).returncode, 0)
        self.assertEqual(self.emit_at(base, "gate", "--by", "gate", "--name", "side-gate",
                                      "--step", "1", "--exit", "0", "--log", "docs/reviews/gate.log",
                                      "--at", "2026-12-04T12:00:00+08:00").returncode, 0)
        run_git(["add", "docs/board"], base)
        self.assertEqual(run_git(["commit", "-qm", "side"], base).returncode, 0,
                         "C9：side 分支提交必须成功（docs/board 必须先 add）")

        # 主分支 dev-main：追加 1 条
        self.assertEqual(run_git(["checkout", "-q", "dev-main"], base).returncode, 0)
        self.assertEqual(self.emit_at(base, "gate", "--by", "gate", "--name", "main-gate",
                                      "--step", "1", "--exit", "0", "--log", "docs/reviews/gate.log",
                                      "--at", "2026-12-04T13:00:00+08:00").returncode, 0)
        run_git(["add", "docs/board"], base)
        self.assertEqual(run_git(["commit", "-qm", "main"], base).returncode, 0,
                         "C9：主分支提交必须成功")

        r = run_git(["merge", "side", "-m", "merge side"], base)
        self.assertEqual(r.returncode, 0, "C9：merge=union 下合并必须无冲突：%s%s" % (r.stdout, r.stderr))
        # ③ 真的产生了合并提交（不是 Already up to date）
        parents = run_git(["rev-list", "--parents", "-n", "1", "HEAD"], base).stdout.split()
        self.assertEqual(len(parents), 3,
                         "C9：merge 必须产生两个父提交（实际 %r）——只有一个说明根本没合并" % (parents,))
        self.assertNotEqual(base_head, parents[1])

        # ④ 两边事件都在，且数量 = 基线 0 + side 1 + main 1
        lines = [json.loads(x) for x in self.main_ledger.read_text(encoding="utf-8").splitlines() if x.strip()]
        names = [e.get("name") for e in lines]
        self.assertIn("side-gate", names, "C9：合并后另一侧的事件必须保留")
        self.assertIn("main-gate", names, "C9：合并后本侧的事件必须保留")
        self.assertEqual(len(lines), 2, "C9：合并后事件数必须等于两边之和（实际 %d）" % len(lines))

        # ⑤ load_ledger 结果按 at 递增（union 后的文件顺序不保证时间序）
        import importlib.util
        spec = importlib.util.spec_from_file_location("board_ledger_union", LEDGER)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        loaded = mod.load_ledger(base)
        self.assertEqual([e["name"] for e in loaded], ["side-gate", "main-gate"],
                         "C9：load_ledger 必须按 at 排序（side 12:00 在 main 13:00 之前）")



class C8ConfigPerWorkspaceTest(WorkspaceCase):
    """C8：config 按工作区锁 spec，互不覆盖；find_spec 优先取本工作区的锁定值。"""

    def test_c8_config_per_workspace(self) -> None:
        second = self.root / "docs" / "specs" / "2026-12-05-second.md"
        second.write_text(SPEC_SIGNED, encoding="utf-8")
        r = run([LEDGER, "config", "--spec", "docs/specs/2026-12-05-second.md", "--root", self.root], self.root)
        self.assertEqual(r.returncode, 0, r.stdout)
        cfg = json.loads((self.root / "docs" / "board" / "config.json").read_text(encoding="utf-8"))
        self.assertIn("workspaces", cfg, "C8：有工作区时锁定值写到 workspaces.<名> 下")
        self.assertIn("dev-main", cfg["workspaces"])
        self.assertNotIn("spec", cfg, "C8：顶层 legacy spec 不得被覆盖")
        self.assertEqual(cfg["workspaces"]["dev-main"]["spec"], "docs/specs/2026-12-05-second.md")

        # 主仓库的锁定不影响 worktree：worktree 仍按自己的规则选（没有自身锁定时取文件名最新）
        self.assertEqual(self.derive_at(self.root).returncode, 0)
        self.assertEqual(self.board_at(self.root)["meta"]["spec"], "docs/specs/2026-12-05-second.md",
                         "C8：find_spec 必须优先取本工作区的锁定值")

        # worktree 再锁一份，两个工作区互不覆盖
        r2 = run([LEDGER, "config", "--spec", "docs/specs/2026-12-04-t.md", "--root", self.wt], self.wt)
        self.assertEqual(r2.returncode, 0, r2.stdout)
        cfg2 = json.loads((self.root / "docs" / "board" / "config.json").read_text(encoding="utf-8"))
        self.assertEqual(cfg2["workspaces"]["dev-main"]["spec"], "docs/specs/2026-12-05-second.md",
                         "C8：worktree 锁 spec 不得覆盖主仓库的锁定值")
        self.assertEqual(cfg2["workspaces"]["feat-a"]["spec"], "docs/specs/2026-12-04-t.md")


# ===========================================================================
# v8.1.0 C1/C3/C4/C5/C6/C7/C8/C9：看板产物与 checkout 解耦
# ===========================================================================

class CheckoutPurityTest(WorkspaceCase):
    """C1 / C3 / C4：产物不含 checkout 运行态字段，含了就判红。

    判据（spec §5 C1 / C3 / C4）：
      · derive 不写 `current_workspace` 与 `meta.root`；
      · `meta.project` = 主仓库根目录名，任一 worktree 派生相同；
      · check_board 对含这两个键的产物退出码 1 且文案含「重跑 derive」；
      · A6 幂等不再排除任何字段。
    """

    def _emit_gate_and_ring(self, cwd: Path, step: int) -> None:
        r = self.emit_at(cwd, "gate", "--by", "gate", "--name", "g", "--step", str(step),
                         "--exit", "0", "--log", "docs/reviews/gate.log")
        self.assertEqual(r.returncode, 0, r.stdout)
        r = self.emit_at(cwd, "ring", "--id", str(step), "--state", "done")
        self.assertEqual(r.returncode, 0, r.stdout)

    def _walk_to_step3(self, cwd: Path) -> None:
        """signed spec 只允许 Step 3..6：先走完 1、2 两环，避免撞上状态区间校验。"""
        self._emit_gate_and_ring(cwd, 1)
        self._emit_gate_and_ring(cwd, 2)

    def test_c1_no_checkout_fields_and_project_is_main_root_name(self) -> None:
        self._walk_to_step3(self.root)
        self._walk_to_step3(self.wt)
        self.assertEqual(self.derive_at(self.root).returncode, 0)
        self.assertEqual(self.derive_at(self.wt).returncode, 0)
        main_board = self.board_at(self.root)
        wt_board = self.board_at(self.wt)

        for label, board in (("主仓库", main_board), ("worktree", wt_board)):
            self.assertNotIn("current_workspace", board, "C1：%s 的产物不得含 current_workspace" % label)
            self.assertNotIn("root", board["meta"], "C1：%s 的产物不得含 meta.root" % label)
        self.assertEqual(main_board["meta"]["project"], self.root.name,
                         "C1：meta.project 必须是主仓库根目录名")
        self.assertEqual(wt_board["meta"]["project"], self.root.name,
                         "C1：worktree 里派生也必须得到主仓库根目录名（%r）" % wt_board["meta"]["project"])
        self.assertEqual(main_board["workspaces"], wt_board["workspaces"],
                         "C1 不变式②：workspaces[] 在任一 checkout 派生相同")

    def test_c3_board_with_runtime_fields_is_red(self) -> None:
        self._walk_to_step3(self.root)
        self.assertEqual(self.derive_at(self.root).returncode, 0)
        r = run([CHECK, "--root", str(self.root), "--no-style"], self.root)
        self.assertEqual(r.returncode, 0, "C3：干净产物必须 PASS：%s" % r.stdout)

        p = self.root / "docs" / "board" / "board.json"
        data = json.loads(p.read_text(encoding="utf-8"))
        data["current_workspace"] = "x"
        p.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        r = run([CHECK, "--root", str(self.root), "--no-style"], self.root)
        self.assertEqual(r.returncode, 1, "C3：含 current_workspace 必须退出码 1：%s" % r.stdout)
        self.assertIn("重跑 derive", r.stdout, "C3：错误文案必须包含「重跑 derive」")

    def test_c3_meta_root_is_red(self) -> None:
        self._walk_to_step3(self.root)
        self.assertEqual(self.derive_at(self.root).returncode, 0)
        p = self.root / "docs" / "board" / "board.json"
        data = json.loads(p.read_text(encoding="utf-8"))
        data["meta"]["root"] = ".."
        p.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        r = run([CHECK, "--root", str(self.root), "--no-style"], self.root)
        self.assertEqual(r.returncode, 1, "C3：含 meta.root 必须退出码 1：%s" % r.stdout)
        self.assertIn("meta.root", r.stdout)
        self.assertIn("重跑 derive", r.stdout)

    def test_c3_a6_no_longer_excludes_project(self) -> None:
        """C3 不变式：A6 不再排除 meta.project——手改它必须被判红。"""
        self._walk_to_step3(self.root)
        self.assertEqual(self.derive_at(self.root).returncode, 0)
        p = self.root / "docs" / "board" / "board.json"
        data = json.loads(p.read_text(encoding="utf-8"))
        data["meta"]["project"] = "someone-elses-checkout"
        p.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        r = run([CHECK, "--root", str(self.root), "--no-style"], self.root)
        self.assertEqual(r.returncode, 1, "C3：手改 meta.project 必须被 A6 抓出：%s" % r.stdout)
        self.assertIn("不是 ledger 的派生结果", r.stdout)

    def test_c4_pre_commit_blocks_runtime_fields(self) -> None:
        """C4：暂存区里的 board.json 含运行态字段 → pre_commit_check 退出码 1。

        必须按键路径解析判（不得子串匹配）：workspaces[].artifacts.root 是合法字段，
        正常产物里有 4 处 `"root":`，子串匹配会把它误判成违规。
        """
        pre_commit = ROOT / "ship-it" / "scripts" / "pre_commit_check.py"
        if not pre_commit.is_file():
            self.skipTest("缺 ship-it/scripts/pre_commit_check.py")
        self._walk_to_step3(self.root)
        self.assertEqual(self.derive_at(self.root).returncode, 0)
        board_path = self.root / "docs" / "board" / "board.json"

        # 合法产物（含 workspaces[].artifacts.root）不得被误判
        self.assertEqual(run_git(["add", "-A"], self.root).returncode, 0)
        r = run([pre_commit, "check", "--root", self.root, "--base", "HEAD",
                 "--allow-missing-origin-main"], self.root)
        self.assertNotIn("运行态字段", r.stdout,
                         "C4：正常产物里的 artifacts.root 不得被子串匹配误判：%s" % r.stdout)

        # 手工注入 current_workspace → 必须拦
        data = json.loads(board_path.read_text(encoding="utf-8"))
        data["current_workspace"] = "x"
        board_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        self.assertEqual(run_git(["add", "docs/board/board.json"], self.root).returncode, 0)
        r = run([pre_commit, "check", "--root", self.root, "--base", "HEAD",
                 "--allow-missing-origin-main"], self.root)
        self.assertEqual(r.returncode, 1, "C4：含 current_workspace 必须退出码 1：%s" % r.stdout)
        self.assertIn("current_workspace", r.stdout)

        # 换成 meta.root → 也必须拦
        data.pop("current_workspace")
        data["meta"]["root"] = ".."
        board_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        self.assertEqual(run_git(["add", "docs/board/board.json"], self.root).returncode, 0)
        r = run([pre_commit, "check", "--root", self.root, "--base", "HEAD",
                 "--allow-missing-origin-main"], self.root)
        self.assertEqual(r.returncode, 1, "C4：含 meta.root 必须退出码 1：%s" % r.stdout)
        self.assertIn("meta.root", r.stdout)


class WorktreeLivenessTest(WorkspaceCase):
    """C5：工作区存活以 `git worktree list` 为准，失效时回退主仓库根。"""

    def _decision_with_evidence(self, cwd: Path, did: str, rel: str, at: str) -> None:
        r = self.emit_at(cwd, "decision", "--id", did, "--step", "1", "--question", "q",
                         "--chosen", "A", "--by", "user", "--evidence", rel, "--at", at)
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_c5_live_worktree_resolves_from_its_own_root(self) -> None:
        (self.wt / "docs" / "reviews" / "wt-only.log").write_text("wt\n", encoding="utf-8")
        self._decision_with_evidence(self.wt, "D-901", "docs/reviews/wt-only.log",
                                     "2026-12-04T10:00:00+08:00")
        self.assertEqual(self.derive_at(self.root).returncode, 0)
        r = run([CHECK, "--root", str(self.root), "--no-style"], self.root)
        self.assertNotIn("D-901 的依据不合规", r.stdout,
                         "C5：存活 worktree 的 evidence 必须按它自己的根解析成功：%s" % r.stdout)

    def test_c5_shell_dir_is_not_trusted_and_falls_back(self) -> None:
        """空壳目录（已从 git 登记移除但目录还在）不得被信任。

        这条是 v8.0.4 的行为变更点：旧实现用 `is_dir()` 判存活，空壳会被当成有效工作区，
        于是空壳里的残留文件会被当成有效证据。正确行为是回退主仓库根，主仓库根也没有
        该文件时返回 `no-ws` 并**跳过判定**（spec §7：不判红）。

        可观察判据：主仓库根没有该文件时，输出出现「跳过 N 条来自已不存在工作区的依据」；
        若实现仍按空壳解析，这条 skip 不会出现（文件被判 ok）。
        """
        (self.wt / "docs" / "reviews" / "shell-only.log").write_text("shell\n", encoding="utf-8")
        self._decision_with_evidence(self.wt, "D-902", "docs/reviews/shell-only.log",
                                     "2026-12-04T10:00:00+08:00")
        # 从 git 登记里摘掉，但重建目录（模拟 worktree remove 后残留的空壳，里面还留着旧文件）
        self.assertEqual(run_git(["worktree", "remove", "--force", str(self.wt)], self.root).returncode, 0)
        (self.wt / "docs" / "reviews").mkdir(parents=True, exist_ok=True)
        (self.wt / "docs" / "reviews" / "shell-only.log").write_text("shell\n", encoding="utf-8")
        self.assertTrue(self.wt.is_dir(), "夹具前提：目录必须还在（空壳）")
        self.assertEqual(self.derive_at(self.root).returncode, 0)

        r = run([CHECK, "--root", str(self.root), "--no-style"], self.root)
        self.assertIn("跳过 1 条来自已不存在工作区的依据", r.stdout,
                      "C5：空壳目录不得被当成有效工作区（应回退主仓库根后判 no-ws）：%s" % r.stdout)
        self.assertNotIn("D-902 的依据不合规", r.stdout,
                         "C5：no-ws 是跳过判定，不判红：%s" % r.stdout)

        # 主仓库根补上同名文件 → 回退命中，不再算跳过
        (self.root / "docs" / "reviews" / "shell-only.log").write_text("main\n", encoding="utf-8")
        r2 = run([CHECK, "--root", str(self.root), "--no-style"], self.root)
        self.assertNotIn("D-902 的依据不合规", r2.stdout,
                         "C5：回退到主仓库根后命中必须标 ok：%s" % r2.stdout)
        self.assertNotIn("跳过", r2.stdout,
                         "C5：回退命中后不得再算 no-ws：%s" % r2.stdout)

    def test_c5_both_missing_returns_no_ws(self) -> None:
        """C5 后置条件原文：`ws_root/rel` 与 `base/rel` 都不存在 → `no-ws`，跳过判定。

        两种情况都必须返回 `no-ws`（不区分工作区是否存活）：
          ① 工作区已从 git 登记移除（worktree 被删）；
          ② 工作区**仍存活**（登记在册）但两侧都没有该文件。
        判据：输出出现「跳过 N 条来自已不存在工作区的依据」，且不判红。

        已知契约缺口（Step 9 复盘 + backlog）：② 里「存活但文件缺失」本应判红，
        当前按 spec 字面一律 no-ws。改成判红须另开契约。
        """
        # ① 工作区仍存活（登记在册）但两侧都没有该文件 → 同样 no-ws
        self._decision_with_evidence(self.wt, "D-904", "docs/reviews/never-existed.log",
                                     "2026-12-04T10:00:00+08:00")
        self.assertEqual(self.derive_at(self.root).returncode, 0)
        r = run([CHECK, "--root", str(self.root), "--no-style"], self.root)
        self.assertNotIn("D-904 的依据不合规", r.stdout,
                         "C5 后置条件：存活工作区两侧都不存在也必须返回 no-ws，不判红：%s" % r.stdout)
        self.assertIn("跳过 1 条来自已不存在工作区的依据", r.stdout,
                      "C5：存活工作区的 no-ws 也要计入跳过条数：%s" % r.stdout)

        # ② 工作区已删除：两侧都不存在
        (self.wt / "docs" / "reviews" / "gone.log").write_text("x\n", encoding="utf-8")
        self._decision_with_evidence(self.wt, "D-903", "docs/reviews/gone.log",
                                     "2026-12-04T10:00:01+08:00")
        self.assertEqual(run_git(["worktree", "remove", "--force", str(self.wt)], self.root).returncode, 0)
        shutil.rmtree(self.wt, ignore_errors=True)
        self.assertEqual(self.derive_at(self.root).returncode, 0)
        r2 = run([CHECK, "--root", str(self.root), "--no-style"], self.root)
        self.assertNotIn("D-903 的依据不合规", r2.stdout,
                         "C5：工作区已删除且两侧都不存在 → no-ws，跳过判定不判红：%s" % r2.stdout)
        self.assertIn("跳过 2 条来自已不存在工作区的依据", r2.stdout,
                      "C5：两条都应计入 no-ws 跳过条数：%s" % r2.stdout)

    def test_c5_live_worktrees_helper(self) -> None:
        """`live_worktrees` 的返回值口径：相对主仓库根的 POSIX 路径，主仓库归一为 `.`。"""
        import importlib.util
        spec = importlib.util.spec_from_file_location("board_ledger_live_wt", LEDGER)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        live = mod.live_worktrees(self.root)
        self.assertIn(".", live, "C5：主仓库本身必须归一为 '.'，实际 %r" % (live,))
        rel = Path(os.path.relpath(str(self.wt), str(self.root))).as_posix()
        self.assertIn(rel, live, "C5：worktree 必须按相对主仓库根的 POSIX 路径出现在集合里")

        # git 不可用 / 非 git 环境 → 空集合（= 存活未知）
        plain = self.root.parent / (self.root.name + "-nongit")
        shutil.rmtree(plain, ignore_errors=True)
        self.addCleanup(lambda: shutil.rmtree(plain, ignore_errors=True))
        plain.mkdir(parents=True)
        mod._WORKTREE_CACHE.clear()
        self.assertEqual(mod.live_worktrees(plain), set(),
                         "C5：非 git 环境必须返回空集合，不得抛错")


class EvidenceWaiveTest(WorkspaceCase):
    """C8 / C9：waive 事件字段约束 + 豁免生效与留痕。"""

    QUOTE = "用户原话：「加 waive 机制」"

    def _waive(self, *extra, at=None):
        args = ["waive", "--by", "user",
                "--target-at", "2026-12-04T10:00:00+08:00",
                "--target-type", "gate", "--target-name", "g",
                "--target-workspace", "dev-main",
                "--reason", "该 gate 的日志在 tmp 清理时丢失，经用户确认豁免并留痕",
                "--evidence", "docs/reviews/quote.md"]
        args.extend(extra)
        return self.emit_at(self.root, *args)

    def _prepare(self) -> None:
        """造一条「log 曾经存在、之后被清理掉」的历史 gate，供豁免。

        C6 第 ⑤ 步要求 emit gate 时文件已存在，所以必须先建再删——这正是 B-85 的真实场景
        （日志写在 tmp/ 下，清理 / 换机后消失）。
        """
        (self.root / "docs" / "reviews" / "quote.md").write_text(
            "# 决策\n\n" + self.QUOTE + "\n", encoding="utf-8")
        tmp_log = self.root / "docs" / "reviews" / "tmpgate.log"
        tmp_log.write_text("gate log\n", encoding="utf-8")
        r = self.emit_at(self.root, "gate", "--by", "gate", "--name", "g", "--step", "1",
                         "--exit", "0", "--log", "docs/reviews/tmpgate.log",
                         "--at", "2026-12-04T10:00:00+08:00")
        self.assertEqual(r.returncode, 0, r.stdout)
        tmp_log.unlink()
        r = self.emit_at(self.root, "ring", "--id", "1", "--state", "done",
                         "--at", "2026-12-04T10:00:01+08:00")
        self.assertEqual(r.returncode, 0, r.stdout)
        # signed spec 只允许 Step 3..6：再走一环到 Step 3，避免撞上状态区间校验（与本条款无关）
        r = self.emit_at(self.root, "gate", "--by", "gate", "--name", "g2", "--step", "2",
                         "--exit", "0", "--log", "docs/reviews/gate.log",
                         "--at", "2026-12-04T10:00:02+08:00")
        self.assertEqual(r.returncode, 0, r.stdout)
        r = self.emit_at(self.root, "ring", "--id", "2", "--state", "done",
                         "--at", "2026-12-04T10:00:03+08:00")
        self.assertEqual(r.returncode, 0, r.stdout)

    # ---------------- C8：字段约束

    def test_c8_reason_too_short_rejected(self) -> None:
        self._prepare()
        r = self._waive("--reason", "太短")
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("reason", r.stdout)

    def test_c8_target_type_must_be_gate(self) -> None:
        self._prepare()
        r = self._waive("--target-type", "decision")
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("target_type", r.stdout)

    def test_c8_by_must_be_lead_or_user(self) -> None:
        self._prepare()
        r = self._waive("--by", "gate")
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("by", r.stdout)

    def test_c8_target_at_requires_offset(self) -> None:
        self._prepare()
        r = self._waive("--target-at", "2026-12-04T10:00:00")
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("target_at", r.stdout)

    def test_c8_evidence_must_exist(self) -> None:
        self._prepare()
        r = self._waive("--evidence", "docs/reviews/does-not-exist.md")
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("不存在", r.stdout)

    def test_c8_evidence_must_contain_user_quote(self) -> None:
        self._prepare()
        # _prepare 会写好带原话的 quote.md，这里覆盖成「无原话」版本
        (self.root / "docs" / "reviews" / "quote.md").write_text("# 无引用\n", encoding="utf-8")
        r = self._waive()
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("用户原话", r.stdout)

    def test_c8_evidence_out_of_scope_rejected(self) -> None:
        self._prepare()
        r = self._waive("--evidence", "README.md")
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("不在 docs/specs 或 docs/reviews", r.stdout)

    def test_c8_rejected_waive_not_written(self) -> None:
        self._prepare()
        before = len(self.ledger_lines())
        self.assertEqual(self._waive("--reason", "短").returncode, 1)
        self.assertEqual(len(self.ledger_lines()), before, "C8：被拒的 waive 不得写 ledger")

    # ---------------- C9：豁免生效

    def test_c9_waive_skips_gate_log_check(self) -> None:
        self._prepare()
        self.assertEqual(self.derive_at(self.root).returncode, 0)
        r = run([CHECK, "--root", str(self.root), "--no-style"], self.root)
        self.assertEqual(r.returncode, 1, "C9：未豁免时日志缺失必须判红：%s" % r.stdout)
        self.assertIn("日志不存在", r.stdout)

        self.assertEqual(self._waive().returncode, 0)
        self.assertEqual(self.derive_at(self.root).returncode, 0)
        r = run([CHECK, "--root", str(self.root), "--no-style"], self.root)
        self.assertEqual(r.returncode, 0, "C9：豁免后普通模式必须返回 0：%s" % r.stdout)
        self.assertNotIn("日志不存在", r.stdout)
        self.assertIn("豁免", r.stdout, "C9：两种模式都要打印被豁免条数")

    def test_c9_strict_style_still_zero_with_waiver(self) -> None:
        self._prepare()
        self.assertEqual(self._waive().returncode, 0)
        self.assertEqual(self.derive_at(self.root).returncode, 0)
        r = run([CHECK, "--root", str(self.root), "--strict-style"], self.root)
        self.assertEqual(r.returncode, 0, "C9：--strict-style 有豁免仍返回 0：%s" % r.stdout)

    def test_c9_protect_evidence_marks_waived_and_exits_2(self) -> None:
        self._prepare()
        self.assertEqual(self._waive().returncode, 0)
        r = run([CHECK, "--root", str(self.root), "--protect-evidence"], self.root)
        self.assertEqual(r.returncode, 2, "C9：只有豁免无真缺失 → SKIP(2)：%s" % r.stdout)
        self.assertIn("WAIVED", r.stdout)
        self.assertIn("docs/reviews/tmpgate.log", r.stdout)
        self.assertNotIn("MISSING", r.stdout)

    def test_c9_real_missing_wins_over_waiver(self) -> None:
        self._prepare()
        self.assertEqual(self._waive().returncode, 0)
        # 再造一条「真缺失」且未被豁免的引用
        r = self.emit_at(self.root, "decision", "--id", "D-950", "--step", "1", "--question", "q",
                         "--chosen", "A", "--by", "user", "--evidence", "docs/reviews/real-missing.md",
                         "--at", "2026-12-04T10:00:04+08:00")
        self.assertEqual(r.returncode, 0, r.stdout)
        r = run([CHECK, "--root", str(self.root), "--protect-evidence"], self.root)
        self.assertEqual(r.returncode, 1, "C9：有真 MISSING 时必须优先返回 1：%s" % r.stdout)
        self.assertIn("MISSING", r.stdout)
        self.assertIn("WAIVED", r.stdout, "C9：真缺失不得掩盖已豁免项的留痕")

    def test_c9_orphan_waive_is_red(self) -> None:
        self._prepare()
        r = self._waive("--target-name", "no-such-gate")
        self.assertEqual(r.returncode, 0, "C8：orphan 在写入时是合法的（命中判定归 check_board）")
        self.assertEqual(self.derive_at(self.root).returncode, 0)
        r = run([CHECK, "--root", str(self.root), "--no-style"], self.root)
        self.assertEqual(r.returncode, 1, "C9：target 命中不到事件必须 A 层判红：%s" % r.stdout)
        self.assertIn("豁免指向的事件不存在", r.stdout)

    def test_c9_waive_appears_in_board_only_when_present(self) -> None:
        self._prepare()
        self.assertEqual(self.derive_at(self.root).returncode, 0)
        self.assertNotIn("waives", self.board_at(self.root),
                         "C8：无 waive 事件时不得出现 waives 键")
        self.assertEqual(self._waive().returncode, 0)
        self.assertEqual(self.derive_at(self.root).returncode, 0)
        board = self.board_at(self.root)
        self.assertIn("waives", board, "C8：有 waive 事件时必须输出 waives[]")
        self.assertEqual(len(board["waives"]), 1)
        self.assertEqual(board["waives"][0]["target_name"], "g")
        self.assertEqual(board["waives"][0]["target_workspace"], "dev-main")

    def test_c9_matching_uses_full_ledger_not_board_gates(self) -> None:
        """C9：匹配基于 load_ledger() 全量事件，不是 board.json 的 gates 视图。

        在 worktree 里造 gate，主仓库的 board.json 顶层 gates 看不到它；豁免仍必须生效。
        """
        (self.root / "docs" / "reviews" / "quote.md").write_text(
            "# 决策\n\n" + self.QUOTE + "\n", encoding="utf-8")
        wt_log = self.wt / "docs" / "reviews" / "wt-tmpgate.log"
        wt_log.write_text("wt gate log\n", encoding="utf-8")
        r = self.emit_at(self.wt, "gate", "--by", "gate", "--name", "g-wt", "--step", "1",
                         "--exit", "0", "--log", "docs/reviews/wt-tmpgate.log",
                         "--at", "2026-12-04T10:00:00+08:00")
        self.assertEqual(r.returncode, 0, r.stdout)
        wt_log.unlink()
        r = self.emit_at(self.wt, "ring", "--id", "1", "--state", "done",
                         "--at", "2026-12-04T10:00:01+08:00")
        self.assertEqual(r.returncode, 0, r.stdout)
        # signed spec 只允许 Step 3..6：再走一环到 Step 3（与本条款无关的状态区间校验）
        r = self.emit_at(self.wt, "gate", "--by", "gate", "--name", "g-wt2", "--step", "2",
                         "--exit", "0", "--log", "docs/reviews/gate.log",
                         "--at", "2026-12-04T10:00:02+08:00")
        self.assertEqual(r.returncode, 0, r.stdout)
        r = self.emit_at(self.wt, "ring", "--id", "2", "--state", "done",
                         "--at", "2026-12-04T10:00:03+08:00")
        self.assertEqual(r.returncode, 0, r.stdout)
        # 主仓库也要有事件并走到 Step 3：顶层 current 取当前工作区（dev-main）视角，
        # 主仓库一条事件都没有时顶层是空派生（Step 1），会撞 signed 的 Step 3..6 区间。
        for step, gate_sec, ring_sec in ((1, 4, 5), (2, 6, 7)):
            r = self.emit_at(self.root, "gate", "--by", "gate", "--name", "g-main%d" % step,
                             "--step", str(step), "--exit", "0", "--log", "docs/reviews/gate.log",
                             "--at", "2026-12-04T10:00:%02d+08:00" % gate_sec)
            self.assertEqual(r.returncode, 0, r.stdout)
            r = self.emit_at(self.root, "ring", "--id", str(step), "--state", "done",
                             "--at", "2026-12-04T10:00:%02d+08:00" % ring_sec)
            self.assertEqual(r.returncode, 0, r.stdout)
        r = self.emit_at(self.root, "waive", "--by", "user",
                         "--target-at", "2026-12-04T10:00:00+08:00", "--target-type", "gate",
                         "--target-name", "g-wt", "--target-workspace", "feat-a",
                         "--reason", "该 gate 的日志在 tmp 清理时丢失，经用户确认豁免并留痕",
                         "--evidence", "docs/reviews/quote.md")
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertEqual(self.derive_at(self.root).returncode, 0)
        r = run([CHECK, "--root", str(self.root), "--no-style"], self.root)
        self.assertEqual(r.returncode, 0,
                         "C9：别的工作区的 gate 也必须能被豁免（匹配走全量 ledger）：%s" % r.stdout)
        self.assertIn("豁免", r.stdout)


class LogPathGateTest(BoardCase):
    """C6 / C7：`--log` 五步校验对 step_gate 与 emit gate 同一口径；step_gate 自己写日志。

    spec_status 用 draft：本组用例只走 Step 1 / 2，draft 允许 Step 1..2；
    用 signed 会撞上「signed 只允许 Step 3..6」的状态区间校验（与本条款无关）。
    """

    spec_status = "draft"

    def _emit_gate(self, log: str):
        return self.emit("gate", "--by", "gate", "--name", "g", "--step", "1",
                         "--exit", "0", "--log", log)

    def test_c6_emit_gate_rejects_out_of_whitelist(self) -> None:
        (self.root / "tmp").mkdir(exist_ok=True)
        (self.root / "tmp" / "x.log").write_text("x\n", encoding="utf-8")
        r = self._emit_gate("tmp/x.log")
        self.assertEqual(r.returncode, 1, "C6：白名单外路径必须退出码 1：%s" % r.stdout)
        self.assertIn("docs/reviews", r.stdout)
        self.assertEqual(self.ledger_lines(), [], "C6：被拒的 gate 不得写 ledger")

    def test_c6_emit_gate_requires_existing_file(self) -> None:
        r = self._emit_gate("docs/reviews/nope.log")
        self.assertEqual(r.returncode, 1, "C6 第 ⑤ 步：emit gate 的 log 必须已存在")
        self.assertIn("不存在", r.stdout)

    def test_c6_emit_gate_rejects_unc_without_touching_fs(self) -> None:
        r = self._emit_gate("\\\\server\\share\\x.log")
        self.assertEqual(r.returncode, 1)
        self.assertIn("UNC", r.stdout)

    def test_c6_emit_gate_rejects_drive_relative(self) -> None:
        r = self._emit_gate("C:tmp/x.log")
        self.assertEqual(r.returncode, 1)
        self.assertIn("盘符相对", r.stdout)

    def test_c6_emit_gate_rejects_escape(self) -> None:
        r = self._emit_gate("docs/reviews/../../../outside.log")
        self.assertEqual(r.returncode, 1, "C6 第 ② 步：越出 --root 必须拒")

    def test_c6_emit_gate_accepts_existing_reviews_log(self) -> None:
        r = self._emit_gate("docs/reviews/gate.log")
        self.assertEqual(r.returncode, 0, "C6：合规路径必须放行：%s" % r.stdout)
        self.assertEqual(self.ledger_lines()[-1]["log"], "docs/reviews/gate.log")

    def test_c6_emit_gate_accepts_hash_suffix(self) -> None:
        r = self._emit_gate("docs/reviews/gate.log#L3")
        self.assertEqual(r.returncode, 0, "C6：`#` 后缀只用于定位，校验取 split('#',1)[0]")
        self.assertEqual(self.ledger_lines()[-1]["log"], "docs/reviews/gate.log#L3",
                         "C6：事件 log 字段存原样（含 # 后缀）")

    def test_c6_args_file_log_is_validated(self) -> None:
        """C6 不变式④：校验对象是 merge_args_file 合并之后的 args.log。"""
        p = self.root / "ev.json"
        p.write_text(json.dumps({"type": "gate", "by": "gate", "name": "g", "step": 1,
                                 "exit": 0, "log": "tmp/from-file.log"}), encoding="utf-8")
        r = run([LEDGER, "emit", "--args-file", str(p), "--root", str(self.root)], self.root)
        self.assertEqual(r.returncode, 1, "C6：--args-file 注入的 log 也必须被校验：%s" % r.stdout)
        self.assertIn("docs/reviews", r.stdout)

    def test_c7_step_gate_creates_log_and_refuses_existing(self) -> None:
        import importlib.util
        spec = importlib.util.spec_from_file_location("board_step_gate_c7", BOARD / "step_gate.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)

        log_rel = "docs/reviews/2026-12-22-step1-gate.log"
        argv = ["--step", "1", "--gate", "selfcheck", "--log", log_rel,
                "--root", str(self.root), "--", sys.executable, "-c", "print('ok')"]
        import contextlib
        import io
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = mod.main(argv)
        self.assertEqual(code, 0, "C7：成功路径退出码必须 0：%s" % out.getvalue())
        log_path = self.root / log_rel
        self.assertTrue(log_path.is_file(), "C7：docs/reviews/ 下目标不存在时必须创建")
        body = log_path.read_text(encoding="utf-8")
        self.assertIn("selfcheck", body, "C7：日志内容必须含 gate 名")
        self.assertIn("exit: 0", body, "C7：日志内容必须含校验命令退出码")
        first = log_path.read_bytes()

        # 同一路径重跑 → 退出码 2，且文件未被覆盖
        out2 = io.StringIO()
        with contextlib.redirect_stdout(out2):
            code2 = mod.main(argv)
        self.assertEqual(code2, 2, "C7：目标已存在必须退出码 2：%s" % out2.getvalue())
        self.assertEqual(log_path.read_bytes(), first, "C7：已存在的日志不得被覆盖")

    def test_c7_step_gate_rejects_tmp_log(self) -> None:
        import contextlib
        import importlib.util
        import io
        spec = importlib.util.spec_from_file_location("board_step_gate_c6", BOARD / "step_gate.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = mod.main(["--step", "1", "--gate", "selfcheck", "--log", "tmp/x.log",
                             "--root", str(self.root), "--", sys.executable, "-c", "print('ok')"])
        self.assertEqual(code, 2, "C6：step_gate 侧退出码 2：%s" % out.getvalue())
        self.assertIn("docs/reviews", out.getvalue())
        self.assertEqual(self.ledger_lines(), [], "C6：被拒时不得记 gate / ring")

    def test_c7_step_gate_rejects_bad_gate_name(self) -> None:
        import contextlib
        import importlib.util
        import io
        spec = importlib.util.spec_from_file_location("board_step_gate_gate_re", BOARD / "step_gate.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            with self.assertRaises(SystemExit) as ctx:
                mod.main(["--step", "1", "--gate", "check_board(self)", "--log", "docs/reviews/x.log",
                          "--root", str(self.root), "--", sys.executable, "-c", "print('ok')"])
        self.assertEqual(ctx.exception.code, 2, "C7 不变式③：--gate 只允许 [A-Za-z0-9_.-]")

    def test_c7_step_gate_specs_dir_is_read_only(self) -> None:
        """C7：docs/specs/ 下一律只读；目标不存在 → 退出码 2。"""
        import contextlib
        import importlib.util
        import io
        spec = importlib.util.spec_from_file_location("board_step_gate_specs", BOARD / "step_gate.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        missing = "docs/specs/2026-12-04-missing.md"
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = mod.main(["--step", "1", "--gate", "selfcheck", "--log", missing,
                             "--root", str(self.root), "--", sys.executable, "-c", "print('ok')"])
        self.assertEqual(code, 2, "C7：docs/specs/ 下目标不存在必须退出码 2：%s" % out.getvalue())
        self.assertFalse((self.root / missing).exists(), "C7：docs/specs/ 下不得创建文件")

    def test_c7_step_gate_no_log_creates_nothing(self) -> None:
        import contextlib
        import importlib.util
        import io
        spec = importlib.util.spec_from_file_location("board_step_gate_nolog", BOARD / "step_gate.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        before = sorted(p.name for p in (self.root / "docs" / "reviews").iterdir())
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = mod.main(["--step", "1", "--gate", "selfcheck",
                             "--root", str(self.root), "--", sys.executable, "-c", "print('ok')"])
        self.assertEqual(code, 0, "C7 不变式①：未提供 --log 时行为不变：%s" % out.getvalue())
        after = sorted(p.name for p in (self.root / "docs" / "reviews").iterdir())
        self.assertEqual(before, after, "C7 不变式①：--log 未提供时不得创建任何文件")
        self.assertEqual(self.ledger_lines()[-2]["log"], "", "C7：log 留空")

    def test_c6_gitignore_step_rejects_ignored_path(self) -> None:
        """C6 第 ④ 步：白名单内但被 .gitignore 忽略的路径也必须拒。

        必须在**真实 git 仓库**里跑——`validate_log_path` 第 ④ 步由 `_has_dot_git(root)`
        守卫，非 git 夹具会整块跳过，那样测到的只是「第 ④ 步不存在」，不是它生效。
        """
        if not GIT:
            self.skipTest("需要 git 才能验证第 ④ 步")
        self.assertEqual(run_git(["init", "-q", "."], self.root).returncode, 0)
        (self.root / ".gitignore").write_text("docs/reviews/ignored-*.log\n", encoding="utf-8")
        target = self.root / "docs" / "reviews" / "ignored-x.log"
        target.write_text("x\n", encoding="utf-8")
        r = self._emit_gate("docs/reviews/ignored-x.log")
        self.assertEqual(r.returncode, 1,
                         "C6 第 ④ 步：被 .gitignore 忽略的路径必须退出码 1：%s" % r.stdout)
        self.assertIn("gitignore", r.stdout, "C6：拒绝原因必须点明 gitignore：%s" % r.stdout)


class WaiveExtraTest(WorkspaceCase):
    """C8 / C9 的补充覆盖：空值字段、多豁免、B 层豁免键不与同刻同名撞车。"""

    spec_status = "draft"

    def setUp(self) -> None:
        super().setUp()
        # C8 要求 evidence 至少一条含用户原话摘录
        (self.root / "docs" / "reviews" / "quote.md").write_text(
            "# 授权记录\n\n用户答：加 waive 机制。\n", encoding="utf-8")

    def _waive(self, at: str, name: str, ws: str, extra=()):
        return self.emit("waive", "--by", "user", "--target-at", at, "--target-type", "gate",
                         "--target-name", name, "--target-workspace", ws,
                         "--reason", "测试用豁免理由至少十个字符",
                         "--evidence", "docs/reviews/quote.md", *extra)

    def test_c8_target_name_empty_rejected(self) -> None:
        r = self.emit("waive", "--by", "user", "--target-at", "2026-12-04T10:00:00+08:00",
                      "--target-type", "gate", "--target-name", "  ", "--target-workspace", "dev-main",
                      "--reason", "测试用豁免理由至少十个字符",
                      "--evidence", "docs/reviews/quote.md")
        self.assertEqual(r.returncode, 1, "C8：target_name 空值必须拒绝：%s" % r.stdout)

    def test_c8_target_workspace_empty_rejected(self) -> None:
        r = self.emit("waive", "--by", "user", "--target-at", "2026-12-04T10:00:00+08:00",
                      "--target-type", "gate", "--target-name", "g", "--target-workspace", "",
                      "--reason", "测试用豁免理由至少十个字符",
                      "--evidence", "docs/reviews/quote.md")
        self.assertEqual(r.returncode, 1, "C8：target_workspace 空值必须拒绝：%s" % r.stdout)

    def test_c9_multiple_waives_all_counted(self) -> None:
        """C9 / §7：**同一 target** 被多条 waive 豁免时都生效、按条计数、不报错。"""
        self.assertEqual(self.emit("gate", "--by", "gate", "--name", "g1", "--step", "1",
                                   "--exit", "0", "--log", "docs/reviews/gate.log").returncode, 0)
        lines = self.ledger_lines()
        g1 = [e for e in lines if e.get("name") == "g1"][0]
        ws = g1.get("workspace") or "dev-main"
        # 同一条 target 豁免两次
        for i in (1, 2):
            r = self._waive(g1["at"], "g1", ws)
            self.assertEqual(r.returncode, 0, "第 %d 条 waive 被拒：%s" % (i, r.stdout))
        self.assertEqual(self.derive().returncode, 0)
        self.assertEqual(len(self.board_json().get("waives") or []), 2,
                         "C9：同一 target 的两条 waive 都应出现在 waives[]")
        # 都生效、不报错
        r = self.check("--strict-style")
        self.assertEqual(r.returncode, 0,
                         "§7：同一 target 被多条 waive 豁免不得报错：%s" % r.stdout)

    def test_c9_b_layer_key_uses_log_not_triple(self) -> None:
        """F-1：同刻同名两条 gate，只豁免其一，另一条的真缺失不得被静默跳过。"""
        same_at = "2026-12-04T10:00:00+08:00"
        for name, log in (("check_spec", "docs/reviews/a-draft.log"),
                          ("check_spec", "docs/reviews/b-spec.log")):
            # C6 第 ⑤ 步：emit gate 要求文件已存在
            (self.root / log).write_text("x\n", encoding="utf-8")
            self.assertEqual(self.emit("gate", "--by", "gate", "--name", name, "--step", "1",
                                       "--exit", "0", "--log", log, at=same_at).returncode, 0)
        # 建完事件后删掉两个文件，模拟「历史证据已丢失」
        for log in ("docs/reviews/a-draft.log", "docs/reviews/b-spec.log"):
            (self.root / log).unlink()
        # 只豁免 a-draft.log（两者都不存在）
        self.assertEqual(self._waive(same_at, "check_spec", "dev-main").returncode, 0)
        self.assertEqual(self.derive().returncode, 0)
        r = self.check("--strict-style")
        self.assertEqual(r.returncode, 1,
                         "F-1：b-spec.log 未被豁免，其缺失必须判红：%s" % r.stdout)


class BoardTopLevelTest(WorkspaceCase):
    """C1–C5 / C7（v8.2.0）：顶层去工作区视角，任一 checkout 派生逐字节相同。

    判据（spec §5 C1–C5 / C7）：
      · C1 顶层无 current / rings / conflicts，schema = 3；
      · C2 顶层 stats 只含 events / gates / decisions，gates / recent 全量；
      · C3 meta 恰六键（project / workspace_count / track / mode / issue / updated）；
      · C4 workspaces[] 每项九键，rounds >= 1；
      · C5 两个 checkout 派生的 board.json 逐字节相同；
      · C7 A6 差异字段动态列出。
    """

    def _emit_gate_and_ring(self, cwd: Path, step: int) -> None:
        log = "docs/reviews/gate-%d.log" % step
        (cwd / log).parent.mkdir(parents=True, exist_ok=True)
        (cwd / log).write_text("x\n", encoding="utf-8")
        r = self.emit_at(cwd, "gate", "--by", "gate", "--name", "g%d" % step, "--step", str(step),
                         "--exit", "0", "--log", log)
        self.assertEqual(r.returncode, 0, r.stdout)
        r = self.emit_at(cwd, "ring", "--id", str(step), "--state", "done")
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_c1_top_level_has_no_view_keys(self) -> None:
        """C1：顶层不含 current / rings / conflicts，schema 为 3。"""
        self._emit_gate_and_ring(self.wt, 1)
        self._emit_gate_and_ring(self.wt, 2)
        self.assertEqual(self.derive_at(self.wt).returncode, 0)
        board = self.board_at(self.wt)
        self.assertEqual(board["schema"], 3, "C1：schema 必须为 3")
        for key in ("current", "rings", "conflicts"):
            self.assertNotIn(key, board, "C1：顶层不得有 %s" % key)
        # 它们必须出现在 workspaces[] 每项里
        for w in board["workspaces"]:
            self.assertIn("current", w, "C1：workspaces 每项必须有 current")
            self.assertIn("rings", w, "C1：workspaces 每项必须有 rings")

    def test_c2_stats_is_full_and_three_keys(self) -> None:
        """C2：stats 只含三键；gates / recent 为全量。"""
        self._emit_gate_and_ring(self.root, 1)
        self._emit_gate_and_ring(self.wt, 2)
        self.assertEqual(self.derive_at(self.wt).returncode, 0)
        board = self.board_at(self.wt)
        self.assertEqual(sorted(board["stats"].keys()), ["decisions", "events", "gates"],
                         "C2：stats 只含 events / gates / decisions")
        self.assertEqual(board["stats"]["events"], len(board["recent"]),
                         "C2：stats.events 必须等于全量 recent 长度")
        self.assertEqual(board["stats"]["gates"], len(board["gates"]),
                         "C2：stats.gates 必须等于全量 gates 长度")

    def test_c3_meta_is_position_independent(self) -> None:
        """C3：meta 恰六键，不含 spec 四件套与 rounds。"""
        self._emit_gate_and_ring(self.wt, 1)
        self.assertEqual(self.derive_at(self.wt).returncode, 0)
        board = self.board_at(self.wt)
        self.assertEqual(
            sorted(board["meta"].keys()),
            ["issue", "mode", "project", "track", "updated", "workspace_count"],
            "C3：meta 只留位置无关六键")
        for key in ("spec", "revision", "sign_hash", "status", "rounds"):
            self.assertNotIn(key, board["meta"], "C3：meta 不得有 %s" % key)

    def test_c4_workspaces_nine_keys_with_rounds(self) -> None:
        """C4：workspaces[] 每项九键，rounds >= 1。"""
        self._emit_gate_and_ring(self.wt, 1)
        self.assertEqual(self.derive_at(self.wt).returncode, 0)
        board = self.board_at(self.wt)
        for w in board["workspaces"]:
            self.assertEqual(
                sorted(w.keys()),
                ["artifacts", "current", "name", "path", "rings", "rounds", "spec", "stats", "updated"],
                "C4：每项恰九键")
            self.assertIsInstance(w["rounds"], int, "C4：rounds 必须是整数")
            self.assertGreaterEqual(w["rounds"], 1, "C4：rounds 必须 >= 1")

    def test_c5_byte_identical_across_checkouts(self) -> None:
        """C5：两个 checkout 派生的 board.json 逐字节相同（B-101 的最终判据）。"""
        self._emit_gate_and_ring(self.root, 1)
        self._emit_gate_and_ring(self.wt, 2)
        self.assertEqual(self.derive_at(self.root).returncode, 0)
        self.assertEqual(self.derive_at(self.wt).returncode, 0)
        self.assertEqual(
            self.board_path_at(self.root).read_bytes(),
            self.board_path_at(self.wt).read_bytes(),
            "C5：主仓与 worktree 的 board.json 必须逐字节相同")

    def test_c7_dynamic_diff_keys(self) -> None:
        """C7：手改任意字段都能被抓出，且文案列出该字段名（动态键，不是写死清单）。"""
        self._emit_gate_and_ring(self.wt, 1)
        self.assertEqual(self.derive_at(self.wt).returncode, 0)
        p = self.board_path_at(self.wt)
        data = json.loads(p.read_text(encoding="utf-8"))
        # 改 schema——旧版写死的十元组里没有 schema，动态键必须能列出来
        data["schema"] = 99
        p.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        r = run([CHECK, "--root", str(self.wt), "--no-style"], self.wt)
        self.assertEqual(r.returncode, 1, "C7：手改 schema 必须被判红：%s" % r.stdout)
        self.assertIn("schema", r.stdout, "C7：差异字段名必须包含 schema（动态键）")

    def test_c10_status_reads_selected_workspace_spec(self) -> None:
        """C10：status 必须按 workspaces[] 选中项取 spec，且用主仓库根解析路径。

        回归点（实测发现）：`workspaces[].spec` 是相对**主仓库根**的路径；若用当前
        `root` 拼，在 worktree 里会得到 `.claude/worktrees/x/.claude/worktrees/x/...`
        双前缀，status 就读不到 spec、`status=` 显示成 `—`。
        """
        # 先给 feat-a 锁一份 spec，否则该项 spec 为空、status 无从读起（不是本用例要测的）
        extra = self.wt / "docs" / "specs" / "2026-12-05-c10.md"
        extra.write_text(SPEC_SIGNED, encoding="utf-8")
        r0 = run([LEDGER, "config", "--spec", "docs/specs/2026-12-05-c10.md", "--root", str(self.wt)], self.wt)
        self.assertEqual(r0.returncode, 0, "C10 前置：给 feat-a 锁 spec：%s" % r0.stdout)
        # signed 允许 Step 3..6：走完 1、2 两环，避免撞上状态区间冲突（那不是本用例要测的）
        self._emit_gate_and_ring(self.wt, 1)
        self._emit_gate_and_ring(self.wt, 2)
        self.assertEqual(self.derive_at(self.wt).returncode, 0)
        board = self.board_at(self.wt)
        sel = next((w for w in board["workspaces"] if w["name"] == "feat-a"), None)
        self.assertIsNotNone(sel, "C10 前置：feat-a 必须在 workspaces[] 里")
        self.assertTrue(sel["spec"], "C10 前置：feat-a 的 spec 必须已锁")

        r = run([LEDGER, "status", "--root", str(self.wt)], self.wt)
        self.assertEqual(r.returncode, 0, "C10：status 必须退出码 0：%s" % r.stdout)
        self.assertIn("现在在哪", r.stdout, "C10：status 必须打印「现在在哪」行")
        self.assertNotIn("status=—", r.stdout,
                         "C10：status 必须读到选中工作区的 spec 状态（双前缀 bug 回归）：%s" % r.stdout)
        listed = [line for line in r.stdout.split("\n") if "Step" in line and line.strip().startswith(("*", " ", "  "))]
        self.assertEqual(len(listed), len(board["workspaces"]),
                         "C10：status 的工作区列表条目数必须等于 workspaces[] 长度")


if __name__ == "__main__":
    unittest.main(verbosity=2)
