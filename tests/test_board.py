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
import re
import shutil
import subprocess
import sys
import tempfile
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
                  "--chosen", "A", "--by", "user", "--evidence", "docs/specs/2026-12-04-t.md")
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


if __name__ == "__main__":
    unittest.main(verbosity=2)
