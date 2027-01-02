#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v6.3.0 看板可读性 + Discovery 契约用例（前端侧：C1–C8 / C14–C16）。

契约：docs/specs/2026-12-10-v6.3.0-board-discovery.md
写作用域：本文件由前端开发建；C9–C13 / C17 的用例由后端开发在本文件末尾追加
（见 spec §2「变更涉及的文件清单」），不要互相覆盖。

覆盖：
  C1  四段图例不拆词（320px 真实坐标断言）
  C2  概览交付物恰好六项 + 头部 spec 可点
  C3  头部版本迭代标题（读 SKILL.md / CHANGELOG.md，解析失败显示「—」）
  C4  完成态不显示「当前」
  C5  决策 / 测试 / 时间线默认各 5 条 + 折叠展开
  C6  时间线最新在上（board.json 仍是追加序）
  C7  工具栏与导出 MD
  C8  概览首屏重排（1280/320 真实坐标断言）
  C14 脚本注入转义（</script> 不截断脚本块）
  C15 路径 containment（越界按「缺失」处理，不生成 href、不读越界文件）
  C16 关闭事件描述为空（沿用上一条同 id 描述；看板与 BOARD.md 不出现 null）

真实环境（#78 / C12）：坐标类断言用 Python Playwright 量 getBoundingClientRect，
浏览器缺失时用例 skip（SKIP 语义退出码 2），不静默降级成属性断言。
"""

from __future__ import annotations

import atexit
import contextlib
import json
import os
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
GEN = BOARD / "gen-board.mjs"
NODE = shutil.which("node")

# C12：本机 Playwright 浏览器目录（存在才设，CI 无浏览器时用例自动 skip）
_MS_PLAYWRIGHT = Path(r"D:\project\ms-playwright")
_PW = None
_BROWSER = None
_BROWSER_OK = None


def _ensure_playwright_env() -> None:
    if "PLAYWRIGHT_BROWSERS_PATH" not in os.environ and _MS_PLAYWRIGHT.is_dir():
        os.environ["PLAYWRIGHT_BROWSERS_PATH"] = str(_MS_PLAYWRIGHT)


def _browser():
    """整个测试模块共用一个 Chromium（每次 launch 在 Windows 上要 1–3 秒）。"""
    global _PW, _BROWSER
    if _BROWSER is None:
        _ensure_playwright_env()
        from playwright.sync_api import sync_playwright  # noqa: PLC0415

        _PW = sync_playwright().start()
        _BROWSER = _PW.chromium.launch()
    return _BROWSER


def _close_browser() -> None:
    global _PW, _BROWSER
    try:
        if _BROWSER is not None:
            _BROWSER.close()
        if _PW is not None:
            _PW.stop()
    finally:
        _BROWSER = None
        _PW = None


atexit.register(_close_browser)


def browser_available() -> bool:
    """真启动一次浏览器确认可用（不是只看包是否 import 成功）。"""
    global _BROWSER_OK
    if _BROWSER_OK is None:
        try:
            _browser()
            _BROWSER_OK = True
        except Exception:  # noqa: BLE001 - 缺浏览器/缺包都按不可用处理
            _BROWSER_OK = False
    return _BROWSER_OK


@contextlib.contextmanager
def open_page(html_path, width: int, height: int):
    """在指定视口打开本地看板产物，产出 (page, js_errors)。"""
    browser = _browser()
    context = browser.new_context(viewport={"width": width, "height": height})
    page = context.new_page()
    errors: list[str] = []
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    page.goto(Path(html_path).resolve().as_uri())
    page.wait_for_timeout(120)
    try:
        yield page, errors
    finally:
        context.close()


def run_py(args, cwd) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, *[str(a) for a in args]],
        cwd=str(cwd),
        text=True,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
        timeout=180,
    )


SPEC_BODY = """---
name: board-v630-test
status: signed
revision: 1
sign_hash: 3f9a1c0b7d2e4f68
---

# 测试用 spec（v6.3.0 前端契约用例）

方案分析：`docs/reviews/r3/2026-12-10-v630-analysis.html`
前端演示：`docs/specs/2026-12-10-v6.3.0-preview.html`
"""


def ev_gate(step: int, at: str, log: str = "docs/reviews/gate.log", name: str = "check_roles") -> dict:
    return {"at": at, "type": "gate", "by": "gate", "name": name, "stage": "start",
            "step": step, "exit": 0, "log": log}


def ev_ring(step: int, at: str, state: str = "done") -> dict:
    return {"at": at, "type": "ring", "by": "lead", "id": step, "state": state,
            "gate": "", "elapsed": "", "note": ""}


def ev_decision(did: str, at: str) -> dict:
    return {"at": at, "type": "decision", "by": "user", "id": did, "step": 3,
            "question": "问题 %s：选 A 还是 B" % did, "options": [], "chosen": "A",
            "rationale": "", "evidence": ["docs/reviews/gate.log"], "reversible": True}


def ev_test(at: str) -> dict:
    return {"at": at, "type": "test", "by": "tester", "clauses": ["C1", "C2"], "cases": 5,
            "pass": 5, "fail": 0, "skip": 0, "report": "docs/reviews/gate.log"}


def ev_backlog_open(bid: str, at: str, desc: str) -> dict:
    return {"at": at, "type": "backlog", "by": "lead", "id": bid, "desc": desc,
            "severity": "P2", "source": "", "state": "open", "evidence": []}


def ev_backlog_close(bid: str, at: str) -> dict:
    # C16 前置：关闭事件不带 desc
    return {"at": at, "type": "backlog", "by": "lead", "id": bid, "state": "done",
            "evidence": ["docs/reviews/gate.log"]}


def ev_block_open(bid: str, at: str, desc: str) -> dict:
    return {"at": at, "type": "block", "by": "lead", "id": bid, "desc": desc, "since": at,
            "rounds": 1, "state": "open", "evidence": []}


def ev_block_close(bid: str, at: str) -> dict:
    return {"at": at, "type": "block", "by": "lead", "id": bid, "state": "resolved",
            "evidence": ["docs/reviews/gate.log"]}


@unittest.skipUnless(NODE, "需要 node 才能生成看板")
class BoardFixture(unittest.TestCase):
    """每个用例一个干净项目根：spec + reviews（r3）+ 直接合成 ledger（快）。"""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="ship-it-v630-")
        self.root = Path(self._tmp.name)
        for rel in ("docs/specs", "docs/reviews/r3", "ship-it"):
            (self.root / rel).mkdir(parents=True, exist_ok=True)
        self.spec = self.root / "docs" / "specs" / "2026-12-10-v6.3.0-board-discovery.md"
        self.spec.write_text(SPEC_BODY, encoding="utf-8")
        self.write("docs/reviews/r3/2026-12-10-discovery.md", "# 立项记录\n")
        self.write("docs/reviews/r3/2026-12-10-v630-analysis.html", "<html><body>分析</body></html>\n")
        self.write("docs/reviews/r3/2026-12-10-v6.3.0-test-report.md", "# 测试报告\n")
        self.write("docs/specs/2026-12-10-v6.3.0-preview.html", "<html><body>原型</body></html>\n")
        self.write("docs/reviews/gate.log", "ok\n")

    def tearDown(self) -> None:
        self._tmp.cleanup()

    # ---------------- 便捷动作

    def write(self, rel: str, text: str) -> Path:
        p = self.root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
        return p

    def write_ledger(self, events: list[dict]) -> None:
        """直接合成 ledger.jsonl（derive 只读不校验，省掉几十次进程启动）。"""
        p = self.root / "docs" / "board" / "ledger.jsonl"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("".join(json.dumps(e, ensure_ascii=False) + "\n" for e in events), encoding="utf-8")

    def derive(self) -> subprocess.CompletedProcess:
        return run_py([LEDGER, "derive", "--root", self.root], self.root)

    def prepare(self, events: list[dict]) -> None:
        self.write_ledger(events)
        r = self.derive()
        self.assertEqual(r.returncode, 0, "ledger derive 失败：%s%s" % (r.stdout, r.stderr))

    def gen(self) -> subprocess.CompletedProcess:
        return subprocess.run(
            [NODE, str(GEN)],
            cwd=str(self.root),
            text=True,
            encoding="utf-8",
            errors="replace",
            capture_output=True,
            timeout=180,
        )

    def render(self) -> str:
        r = self.gen()
        self.assertEqual(r.returncode, 0, "gen-board 失败：%s%s" % (r.stdout, r.stderr))
        return self.html()

    def html(self) -> str:
        return (self.root / "docs" / "board" / "BOARD.html").read_text(encoding="utf-8")

    def md(self) -> str:
        return (self.root / "docs" / "board" / "BOARD.md").read_text(encoding="utf-8")

    def board(self) -> dict:
        return json.loads((self.root / "docs" / "board" / "board.json").read_text(encoding="utf-8"))

    def board_path(self) -> Path:
        return self.root / "docs" / "board" / "board.json"

    def html_path(self) -> Path:
        return self.root / "docs" / "board" / "BOARD.html"

    def rel_href(self, target: str) -> str:
        """看板产物在 docs/board/，链接是相对它的路径。"""
        return os.path.relpath(self.root / target, self.root / "docs" / "board").replace("\\", "/")


# ===========================================================================
# C1 四段图例不拆词
# ===========================================================================

@unittest.skipUnless(NODE, "需要 node 才能生成看板")
class C1LegendNoBreakTest(BoardFixture):
    def test_c1_legend_no_break(self):
        """C1：320px 下四项图例各自单行（高度 ≤ 24px），容器不横向溢出。"""
        self.prepare([ev_gate(1, "2026-12-10T10:00:00+08:00")])
        self.render()
        if not browser_available():
            self.skipTest("本机没有可用的 Playwright Chromium（C12：真实环境缺失）")
        with open_page(self.html_path(), 320, 800) as (page, errors):
            items = page.evaluate(
                "[...document.querySelectorAll('.seglegend > span')].map((e) => {"
                "  const cs = getComputedStyle(e);"
                "  const r = e.getBoundingClientRect();"
                "  return {h: r.height, ws: cs.whiteSpace, text: e.textContent.trim()};"
                "})"
            )
            self.assertEqual(len(items), 4, "C1：图例必须四项（完成/进行/待开始/阻塞），实际 %r" % items)
            for it in items:
                self.assertLessEqual(it["h"], 24.0, "C1：图例项「%s」高度 %.1f > 24（被拆词）" % (it["text"], it["h"]))
                self.assertEqual(it["ws"], "nowrap", "C1：图例项「%s」必须 white-space:nowrap" % it["text"])
                self.assertTrue(it["text"], "C1：图例文案不能为空")
            box = page.evaluate(
                "(() => { const e = document.querySelector('.seglegend');"
                " return {sw: e.scrollWidth, cw: e.clientWidth}; })()"
            )
            self.assertLessEqual(box["sw"], box["cw"] + 1, "C1：320px 下图例容器横向溢出 %r" % box)
            self.assertEqual(errors, [], "C1：页面不应有 JS 异常")


# ===========================================================================
# C2 概览交付物恰好六项
# ===========================================================================

@unittest.skipUnless(NODE, "需要 node 才能生成看板")
class C2ArtifactsTest(BoardFixture):
    def artlist(self, html: str) -> str:
        m = re.search(r'<ul class="artlist" id="artlist">(.*?)</ul>', html, re.S)
        self.assertIsNotNone(m, 'C2：概览必须有「交付物 · 快速链接」卡（<ul id="artlist">）')
        return m.group(1)

    def test_c2_overview_artifacts(self):
        """C2：交付物卡恰好六项；存在给 target=_blank 链接，缺失显示「还没有」且不生成 <a>。"""
        for i in (1, 2, 3):
            self.write("docs/reviews/gate%d.log" % i, "ok\n")
        self.prepare([
            ev_gate(1, "2026-12-10T11:00:00+08:00", log="docs/reviews/gate1.log"),
            ev_gate(2, "2026-12-10T12:00:00+08:00", log="docs/reviews/gate2.log"),
            ev_gate(3, "2026-12-10T13:00:00+08:00", log="docs/reviews/gate3.log"),
        ])
        card = self.artlist(self.render())

        self.assertEqual(card.count('<li class="art">'), 6, "C2：交付物必须恰好六项")
        for label in ("契约 spec", "立项记录", "方案分析", "前端演示", "测试报告", "门禁日志"):
            self.assertIn(label, card, "C2：缺交付物项「%s」" % label)
        self.assertEqual(card.count('target="_blank"'), 6, "C2：存在的六项都要 target=_blank")
        self.assertEqual(card.count('rel="noopener"'), 6, "C2：外链必须带 rel=noopener")

        for rel in (
            "docs/specs/2026-12-10-v6.3.0-board-discovery.md",
            "docs/reviews/r3/2026-12-10-discovery.md",
            "docs/reviews/r3/2026-12-10-v630-analysis.html",
            "docs/specs/2026-12-10-v6.3.0-preview.html",
            "docs/reviews/r3/2026-12-10-v6.3.0-test-report.md",
            "docs/reviews/gate3.log",
        ):
            self.assertIn('href="%s"' % self.rel_href(rel), card, "C2：缺链接 %s" % rel)

        # 门禁日志只取 gates[] 最后一条，只渲染一行
        self.assertIn("gate3.log", card, "C2：门禁日志应取最后一条")
        self.assertNotIn("gate1.log", card, "C2：门禁日志不得渲染多条")
        self.assertNotIn("gate2.log", card, "C2：门禁日志不得渲染多条")

        # 头部 spec 路径必须可点
        head = re.search(r'<div class="meta-line">(.*?)</div>', self.html(), re.S)
        self.assertIsNotNone(head, "C2：头部 meta 行缺失")
        self.assertRegex(head.group(1), r'<a[^>]+href="%s"' % re.escape(self.rel_href(
            "docs/specs/2026-12-10-v6.3.0-board-discovery.md")),
            "C2：头部 spec 路径必须是 <a>")

        # 缺失 → 「还没有」且不生成 <a>
        (self.root / "docs" / "specs" / "2026-12-10-v6.3.0-preview.html").unlink()
        card2 = self.artlist(self.render())
        self.assertEqual(card2.count('<li class="art">'), 6, "C2：缺文件时行数仍恒等于 6")
        self.assertIn("还没有", card2, "C2：缺失项必须显示「还没有」")
        self.assertNotIn("2026-12-10-v6.3.0-preview.html", card2, "C2：缺失项不得生成死链/路径")
        self.assertEqual(card2.count('target="_blank"'), 5, "C2：只有存在的五项有链接")


# ===========================================================================
# C3 头部版本迭代标题
# ===========================================================================

@unittest.skipUnless(NODE, "需要 node 才能生成看板")
class C3HeaderVersionTest(BoardFixture):
    def test_c3_header_version(self):
        """C3：<h1> = ship-it 上一版 → 当前版 · CHANGELOG 当前块首行；解析失败显示「—」。"""
        self.write("ship-it/SKILL.md", "---\nname: ship-it\ndescription: x\nversion: 9.9.9\n---\n\n# x\n")
        self.write(
            "ship-it/CHANGELOG.md",
            "# Changelog — ship-it\n\n"
            "## 9.9.9（2026-12-10）\n\n**大改动摘要（#1 / #2）**：\n\n- 细节\n\n"
            "## 9.8.8（2026-12-09）\n\n**旧版本**：\n",
        )
        self.prepare([ev_gate(1, "2026-12-10T10:00:00+08:00")])
        html = self.render()
        h1 = re.search(r"<h1>(.*?)</h1>", html, re.S)
        self.assertIsNotNone(h1, "C3：缺 <h1>")
        title = re.sub(r"<[^>]+>", "", h1.group(1)).strip()
        self.assertEqual(title, "ship-it 9.8.8 → 9.9.9 · 大改动摘要（#1 / #2）",
                         "C3：头部应为「ship-it 上一版 → 当前版 · 摘要」，实际 %r" % title)
        self.assertNotIn("ship-it 看板", html, "C3：不再出现「ship-it 看板」")

        # 解析失败：不抛异常，显示「—」
        (self.root / "ship-it" / "SKILL.md").unlink()
        (self.root / "ship-it" / "CHANGELOG.md").unlink()
        title2 = re.sub(r"<[^>]+>", "", re.search(r"<h1>(.*?)</h1>", self.render(), re.S).group(1)).strip()
        self.assertEqual(title2, "ship-it — → — · —", "C3：版本/摘要缺失时显示「—」，实际 %r" % title2)


# ===========================================================================
# C4 完成态不显示「当前」
# ===========================================================================

@unittest.skipUnless(NODE, "需要 node 才能生成看板")
class C4DoneStateTest(BoardFixture):
    def test_c4_done_state(self):
        """C4：9 环全部 done/skip 时无「当前」徽标，状态条「交付完成」，「当前第」为「—」。"""
        events = []
        for step in range(1, 10):
            at = "2026-12-10T%02d:00:00+08:00" % (step + 1)
            events.append(ev_gate(step, at))
            events.append(ev_ring(step, at))
        self.prepare(events)
        board = self.board()
        self.assertTrue(all(r["state"] == "done" for r in board["rings"]), "前置：9 环应全部 done")

        html = self.render()
        self.assertNotIn('class="step-now"', html, "C4：完成态不得显示「当前」徽标")
        self.assertNotIn(">当前<", html, "C4：完成态不得显示「当前」文案")
        self.assertIn("交付完成", html, "C4：状态条必须显示「交付完成」")
        self.assertIn('当前第</span><span>—</span>', html, "C4：「当前第」必须显示「—」")
        self.assertIn("✓", html, "C4：完成环仍要显示 ✓")
        self.assertIn("完成", html, "C4：完成环仍要显示「完成」")


# ===========================================================================
# C5 最近 5 条 + 折叠
# ===========================================================================

@unittest.skipUnless(NODE, "需要 node 才能生成看板")
class C5RecentFiveTest(BoardFixture):
    def prepare_many(self) -> None:
        events = []
        for i in range(1, 8):
            events.append(ev_decision("D-%03d" % i, "2026-12-10T0%d:00:00+08:00" % i))
        for i in range(1, 8):
            events.append(ev_test("2026-12-10T1%d:00:00+08:00" % i))
        self.prepare(events)

    def test_c5_recent_five(self):
        """C5：决策 / 测试 / 时间线默认各 5 条，其余折叠为「展开全部 N 条」，数据不删。"""
        self.prepare_many()
        html = self.render()
        self.assertEqual(html.count('<article class="card"'), 7, "C5：决策卡必须全量渲染（折叠不删数据）")
        self.assertEqual(html.count('class="test-row"'), 7, "C5：测试行必须全量渲染")
        total_tl = html.count("<li data-kind=") + html.count('<li hidden class="tl-early" data-kind=')
        self.assertEqual(total_tl, 14, "C5：时间线事件必须全量渲染，实际 %d" % total_tl)
        self.assertEqual(html.count('data-folded="1"'), 4, "C5：默认折叠 2 张决策卡 + 2 行测试")
        for btn in ('id="df-old"', 'id="tf-old"', 'id="tl-toggle"'):
            self.assertIn(btn, html, "C5：缺折叠按钮 %s" % btn)
        self.assertIn("展开全部 7 条", html, "C5：决策/测试折叠按钮文案应为「展开全部 7 条」")
        self.assertIn("展开全部 14 条", html, "C5：时间线折叠按钮文案应为「展开全部 14 条」")

    def test_c5_fold_expand_click(self):
        """C5：点「展开全部」后全量可见（真实浏览器点击，不是只看 HTML）。"""
        self.prepare_many()
        self.render()
        if not browser_available():
            self.skipTest("本机没有可用的 Playwright Chromium（C12：真实环境缺失）")
        count = ("(() => ({cards: document.querySelectorAll('.grid2 .card:not([hidden])').length,"
                 " rows: document.querySelectorAll('#panel-test .test-row:not([hidden])').length,"
                 " tl: document.querySelectorAll('.tl li[data-kind]:not([hidden])').length}))()")
        with open_page(self.html_path(), 1280, 900) as (page, errors):
            before = page.evaluate(count)
            self.assertEqual(before, {"cards": 5, "rows": 5, "tl": 5}, "C5：默认各只显示最近 5 条，实际 %r" % before)
            page.evaluate("document.getElementById('df-old').click()")
            page.evaluate("document.getElementById('tf-old').click()")
            page.evaluate("document.getElementById('tl-toggle').click()")
            after = page.evaluate(count)
            self.assertEqual(after, {"cards": 7, "rows": 7, "tl": 14}, "C5：展开后必须全量可见，实际 %r" % after)
            self.assertEqual(errors, [], "C5：页面不应有 JS 异常")


# ===========================================================================
# C6 时间线最新在上
# ===========================================================================

@unittest.skipUnless(NODE, "需要 node 才能生成看板")
class C6TimelineDescTest(BoardFixture):
    def test_c6_timeline_desc(self):
        """C6：时间线首条时间 ≥ 末条；board.json 的 recent 仍是追加序。"""
        self.prepare([
            ev_gate(1, "2026-12-10T02:00:00+08:00"),
            ev_gate(2, "2026-12-10T03:00:00+08:00"),
            ev_gate(3, "2026-12-10T04:00:00+08:00"),
        ])
        board = self.board()
        self.assertEqual([e["at"] for e in board["recent"]],
                         sorted(e["at"] for e in board["recent"]), "C6：board.json 的 recent 必须仍是追加序")
        html = self.render()
        times = re.findall(r"<time>(\d{2}:\d{2})</time>", html)
        self.assertGreaterEqual(len(times), 3, "C6：至少 3 条事件")
        self.assertEqual(times, sorted(times, reverse=True), "C6：时间线必须从上往下 = 最新在上，实际 %r" % times)
        self.assertEqual(times[0], "04:00", "C6：首条必须是最后发生的事件")


@unittest.skipUnless(NODE, "需要 node 才能生成看板")
class C6DaySeparatorTest(BoardFixture):
    """C6 验收修复：跨天时间线插日期分隔行（人眼不再把「09:12 → 16:25」看成乱序）。"""

    def test_c6_timeline_day_separator(self):
        """C6：跨天插日期分隔行；<time> 仍只放 HH:MM；分隔行不带 data-kind；折叠跟随事件。"""
        self.prepare([
            ev_gate(1, "2026-12-08T09:00:00+08:00"),
            ev_gate(2, "2026-12-09T10:00:00+08:00"),
            ev_gate(3, "2026-12-10T11:00:00+08:00"),
        ])
        html = self.render()
        days = re.findall(r'<li class="tl-day"><b>── (\d{4}-\d{2}-\d{2}) ──</b></li>', html)
        self.assertEqual(days, ["2026-12-10", "2026-12-09", "2026-12-08"],
                         "C6：日期分隔行必须按倒序插入且恰好 3 条，实际 %r" % days)
        self.assertEqual(len(re.findall(r'<li class="tl-day', html)), 3, "C6：日期分隔行总数")
        self.assertEqual(re.findall(r'<li class="tl-day[^"]*"[^>]*data-kind', html), [],
                         "C6：日期分隔行不得带 data-kind（会污染事件计数）")
        self.assertEqual(re.findall(r"<time>(\d{2}:\d{2})</time>", html), ["11:00", "10:00", "09:00"],
                         "C6：<time> 里仍然只放 HH:MM")

        # 折叠：默认 5 条事件；第 6 条起的事件与它们上方的日期分隔行一起隐藏
        # 注意 ledger 必须是时间升序（追加序）：先 12-09 再 12-10，倒序后 12-10 才在最上面
        events = [ev_gate(2, "2026-12-09T0%d:00:00+08:00" % i) for i in range(1, 4)]
        events += [ev_gate(1, "2026-12-10T0%d:00:00+08:00" % i) for i in range(1, 6)]
        self.prepare(events)
        html2 = self.render()
        self.assertEqual(re.findall(r'<li class="tl-day"><b>── (\S+) ──</b></li>', html2), ["2026-12-10"],
                         "C6：默认视图只显示第一天的分隔行")
        self.assertEqual(len(re.findall(r'<li class="tl-day tl-early" hidden>', html2)), 1,
                         "C6：被折叠的日期分隔行必须带 hidden 且跟随事件")
        self.assertIn("── 2026-12-09 ──", html2, "C6：折叠的日期分隔行仍在 DOM 里（不删数据）")

        if not browser_available():
            self.skipTest("本机没有可用的 Playwright Chromium（C12：真实环境缺失）")
        with open_page(self.html_path(), 1280, 900) as (page, errors):
            before = page.evaluate("document.querySelectorAll('.tl li.tl-day:not([hidden])').length")
            self.assertEqual(before, 1, "C6：默认视图可见日期分隔行应为 1，实际 %r" % before)
            page.evaluate("document.getElementById('tl-toggle').click()")
            after = page.evaluate("document.querySelectorAll('.tl li.tl-day:not([hidden])').length")
            self.assertEqual(after, 2, "C6：展开后可见日期分隔行应为 2，实际 %r" % after)
            self.assertEqual(errors, [], "C6：页面不应有 JS 异常")


# ===========================================================================
# C7 工具栏与导出 MD
# ===========================================================================

@unittest.skipUnless(NODE, "需要 node 才能生成看板")
class C7ToolbarTest(BoardFixture):
    def test_c7_toolbar_export_md(self):
        """C7：删「打印 / PDF」「复制 __boardExport()」，加「导出 MD」→ BOARD.md；保留导出钩子。"""
        self.prepare([ev_gate(1, "2026-12-10T10:00:00+08:00")])
        html = self.render()
        self.assertNotIn("打印 / PDF", html, "C7：不得再有「打印 / PDF」按钮")
        self.assertNotIn("复制 __boardExport()", html, "C7：不得再有「复制 __boardExport()」按钮")
        self.assertNotIn('id="copy"', html, "C7：复制按钮的 DOM 也应删除")
        self.assertIn("导出 MD", html, "C7：必须有「导出 MD」")
        self.assertRegex(html, r'<a[^>]+href="BOARD\.md"[^>]*target="_blank"',
                         "C7：导出 MD 必须指向 BOARD.md 且 target=_blank")
        self.assertIn("__boardExport", html, "C7：必须保留 window.__boardExport 钩子（既有用例依赖）")
        self.assertTrue(self.md().strip(), "C7：BOARD.md 必须存在且非空")


# ===========================================================================
# C8 概览首屏重排（状态条 + 三卡）
# ===========================================================================

@unittest.skipUnless(NODE, "需要 node 才能生成看板")
class C8OverviewReflowTest(BoardFixture):
    def prepare_overview(self) -> None:
        self.prepare([
            ev_gate(1, "2026-12-10T10:00:00+08:00"),
            ev_ring(1, "2026-12-10T10:01:00+08:00"),
            ev_gate(2, "2026-12-10T10:02:00+08:00"),
            ev_ring(2, "2026-12-10T10:03:00+08:00"),
            ev_decision("D-001", "2026-12-10T10:04:00+08:00"),
            ev_test("2026-12-10T10:05:00+08:00"),
        ])

    def test_c8_overview_reflow(self):
        """C8：1280px 状态条 ≤56px、三卡同行等高、首屏容器 ≤300px；320px 单列无横向溢出。"""
        self.prepare_overview()
        self.render()
        if not browser_available():
            self.skipTest("本机没有可用的 Playwright Chromium（C12：真实环境缺失）")

        with open_page(self.html_path(), 1280, 900) as (page, errors):
            metrics = page.evaluate(
                "(() => {"
                " const st = document.getElementById('ov-status');"
                " const top = document.getElementById('ov-top');"
                " const cards = [...document.querySelectorAll('#ov-top .ov-cards > .panel')];"
                " return {status: st ? st.getBoundingClientRect().height : -1,"
                "  top: top ? top.getBoundingClientRect().height : -1,"
                "  tops: cards.map((e) => e.getBoundingClientRect().top),"
                "  heights: cards.map((e) => e.getBoundingClientRect().height),"
                "  cols: cards.length};"
                "})()"
            )
            self.assertEqual(metrics["cols"], 3, "C8：首屏必须正好三卡，实际 %r" % metrics["cols"])
            self.assertLessEqual(metrics["status"], 56.0, "C8：状态条高度 %.1f > 56" % metrics["status"])
            self.assertGreater(metrics["status"], 0, "C8：状态条必须有高度")
            self.assertLessEqual(metrics["top"], 300.0, "C8：状态条+三卡容器总高 %.1f > 300" % metrics["top"])
            self.assertEqual(len({round(t, 1) for t in metrics["tops"]}), 1,
                             "C8：1280px 三卡必须同一行，实际 top=%r" % metrics["tops"])
            self.assertLessEqual(max(metrics["heights"]) - min(metrics["heights"]), 1.0,
                                 "C8：三卡必须等高，实际 %r" % metrics["heights"])
            status_text = page.evaluate("document.getElementById('ov-status').textContent")
            self.assertIn("Step", status_text, "C8：状态条要有 Step 文案")
            self.assertIn("门禁", status_text, "C8：状态条要有门禁")
            self.assertIn("下一步", status_text, "C8：状态条要有下一步")
            body_text = page.evaluate("document.body.textContent")
            self.assertIn("当前第", body_text, "C8：必须保留「当前第 N 步 · 名称」文案")
            self.assertIn("%d 步 · %s" % (self.board()["current"]["step"], self.board()["current"]["name"]),
                          body_text, "C8：必须保留「当前第 N 步 · 名称」完整文案")
            self.assertEqual(errors, [], "C8：页面不应有 JS 异常")

        with open_page(self.html_path(), 320, 800) as (page, errors):
            narrow = page.evaluate(
                "(() => {"
                " const top = document.getElementById('ov-top');"
                " const cards = [...document.querySelectorAll('#ov-top .ov-cards > .panel')];"
                " return {tops: cards.map((e) => e.getBoundingClientRect().top),"
                "  overflow: cards.map((e) => e.scrollWidth - e.clientWidth),"
                "  topOverflow: top.scrollWidth - top.clientWidth,"
                "  docOverflow: document.documentElement.scrollWidth - document.documentElement.clientWidth};"
                "})()"
            )
            self.assertEqual(len(narrow["tops"]), 3, "C8：320px 仍应三卡")
            self.assertEqual(narrow["tops"], sorted(narrow["tops"]), "C8：320px 三卡必须单列（top 递增）")
            for i, diff in enumerate(narrow["overflow"]):
                self.assertLessEqual(diff, 1, "C8：320px 第 %d 张卡横向溢出 %dpx" % (i + 1, diff))
            self.assertLessEqual(narrow["topOverflow"], 1, "C8：320px 首屏容器横向溢出 %dpx" % narrow["topOverflow"])
            self.assertLessEqual(narrow["docOverflow"], 1, "C8：320px 页面横向溢出 %dpx" % narrow["docOverflow"])
            self.assertEqual(errors, [], "C8：320px 页面不应有 JS 异常")


# ===========================================================================
# C14 看板脚本注入转义
# ===========================================================================

@unittest.skipUnless(NODE, "需要 node 才能生成看板")
class C14ScriptEscapeTest(BoardFixture):
    def test_c14_script_escape(self):
        """C14：决策备注含 </script> 时脚本块不被截断，页面 JS 异常数为 0。"""
        note = '恶意备注 </script><script>window.__pwned = 1</script> 与 U+2028\u2028U+2029\u2029'
        self.prepare([ev_gate(1, "2026-12-10T10:00:00+08:00"),
                      ev_decision("D-001", "2026-12-10T10:01:00+08:00")])
        data = json.loads(self.board_path().read_text(encoding="utf-8"))
        data["decisions"][0]["note"] = note
        self.board_path().write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

        self.render()
        html = self.html()
        self.assertEqual(html.count("</script>"), 1, "C14：脚本块被 </script> 截断")
        # 转义口径只针对注入的脚本字面量（渲染成文本的备注里出现 U+2028 无害）
        script = html[html.index("<script>"):]
        self.assertIn("\\u003c/script>", script, "C14：注入前必须把 < 转成 \\u003c")
        self.assertIn("\\u2028", script, "C14：U+2028 必须转义")
        self.assertIn("\\u2029", script, "C14：U+2029 必须转义")
        self.assertNotIn("\u2028", script, "C14：脚本字面量里不得留裸 U+2028")
        self.assertNotIn("\u2029", script, "C14：脚本字面量里不得留裸 U+2029")

        if not browser_available():
            self.skipTest("本机没有可用的 Playwright Chromium（C12：真实环境缺失）")
        with open_page(self.html_path(), 1280, 900) as (page, errors):
            self.assertEqual(errors, [], "C14：页面 JS 异常数必须为 0")
            exported = page.evaluate("window.__boardExport().decisions[0].note")
            self.assertEqual(exported, note, "C14：导出钩子必须拿回原始备注（转义只影响字面量，不影响数据）")
            self.assertFalse(page.evaluate("Boolean(window.__pwned)"), "C14：注入的脚本不得执行")


# ===========================================================================
# C15 看板路径 containment
# ===========================================================================

@unittest.skipUnless(NODE, "需要 node 才能生成看板")
class C15PathContainmentTest(BoardFixture):
    def test_c15_path_containment(self):
        """C15：meta.spec / 门禁日志 / 决策依据越界时按「缺失」处理，不读越界文件、不生成 href。"""
        outside = Path(self._tmp.name).parent / ("ship-it-outside-%s" % Path(self._tmp.name).name)
        outside.mkdir(parents=True, exist_ok=True)
        self.addCleanup(lambda: shutil.rmtree(outside, ignore_errors=True))
        (outside / "secret.md").write_text("# OUTSIDE_SECRET 越界文件\n", encoding="utf-8")
        (outside / "evil.log").write_text("OUTSIDE_LOG\n", encoding="utf-8")

        self.prepare([ev_gate(1, "2026-12-10T10:00:00+08:00"),
                      ev_decision("D-001", "2026-12-10T10:01:00+08:00")])
        data = json.loads(self.board_path().read_text(encoding="utf-8"))
        data["meta"]["spec"] = "../%s/secret.md" % outside.name
        data["gates"][-1]["log"] = "../%s/evil.log" % outside.name
        data["decisions"][0]["evidence"] = ["../%s/secret.md" % outside.name, "docs/reviews/gate.log"]
        self.board_path().write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

        html = self.render()
        self.assertNotIn("OUTSIDE_SECRET", html, "C15：越界 spec 不得被读取")
        self.assertNotIn("OUTSIDE_LOG", html, "C15：越界日志不得被读取")

        # 所有 href 必须落在仓库根内（看板产物在 docs/board/，所以合法 href 会以 ../ 开头）
        root_resolved = str(self.root.resolve())
        hrefs = [h for h in re.findall(r'href="([^"]+)"', html)
                 if not h.startswith(("#", "http")) and h != "BOARD.md"]
        self.assertTrue(hrefs, "C15：应有链接")
        for h in hrefs:
            target = (self.root / "docs" / "board" / h).resolve()
            self.assertTrue(str(target).startswith(root_resolved),
                            "C15：href 越界（%s → %s）" % (h, target))
            self.assertNotIn(outside.name, h, "C15：越界路径不得生成 href")

        # 同一条决策里合法的依据仍要正常可点；越界依据显示「还没有」
        self.assertIn('href="%s"' % self.rel_href("docs/reviews/gate.log"), html,
                      "C15：仓库内的依据仍要生成链接")
        card_ev = re.search(r'<p class="card-ev">(.*?)</p>', html, re.S)
        self.assertIsNotNone(card_ev, "C15：决策卡缺依据行")
        self.assertIn("还没有", card_ev.group(1), "C15：越界依据按「缺失」处理")

        # 概览交付物仍恰好六项
        card = re.search(r'<ul class="artlist" id="artlist">(.*?)</ul>', html, re.S)
        self.assertIsNotNone(card, "C15：交付物卡仍要存在")
        self.assertEqual(card.group(1).count('<li class="art">'), 6, "C15：越界后行数仍恒等于 6")


# ===========================================================================
# C16 关闭事件描述为空
# ===========================================================================

@unittest.skipUnless(NODE, "需要 node 才能生成看板")
class C16ClosedDescTest(BoardFixture):
    def test_c16_closed_desc(self):
        """C16：关闭事件缺 desc 时沿用上一条同 id 的描述；看板与 BOARD.md 不出现 null。"""
        desc = "原始描述：关闭事件不带 desc 时也要看得见"
        self.prepare([
            ev_backlog_open("B-1", "2026-12-10T10:00:00+08:00", desc),
            ev_block_open("K-1", "2026-12-10T10:01:00+08:00", desc),
            ev_backlog_close("B-1", "2026-12-10T10:02:00+08:00"),
            ev_block_close("K-1", "2026-12-10T10:03:00+08:00"),
        ])
        board = self.board()
        self.assertEqual([x["desc"] for x in board["backlog_closed"]], [desc],
                         "C16：关闭的待办必须沿用上一条描述")
        self.assertEqual([x["desc"] for x in board["blocks_closed"]], [desc],
                         "C16：解除的阻塞必须沿用上一条描述")
        html = self.render()
        self.assertNotIn("null", html, "C16：BOARD.html 不得出现 null")
        self.assertNotIn("null", self.md(), "C16：BOARD.md 不得出现 null")
        self.assertIn(desc, html, "C16：看板要显示沿用后的描述")
        self.assertIn(desc, self.md(), "C16：BOARD.md 要显示沿用后的描述")


# ===========================================================================
# 以下为后端开发追加：C9–C13 / C17（C1–C8 / C14–C16 见上方前端用例）
# 注：本段由后端开发维护；前端如需再改本文件请勿整文件覆盖。
# ===========================================================================

SCRIPTS = ROOT / "ship-it" / "scripts"
CHECK_SPEC = SCRIPTS / "check_spec.py"
CHECK_ROLES = SCRIPTS / "check_roles.py"
CHECK_DOCS = SCRIPTS / "check_docs.py"

from tests.support import harness  # noqa: E402 - 进程内调用脚本，避免逐用例起 Python 子进程


def run_script(script, args, cwd):
    """进程内运行脚本（与 subprocess.CompletedProcess 兼容），用于后端契约用例提速。"""
    return harness.invoke_script(script, args, cwd)


@contextlib.contextmanager
def _tmp_project():
    with tempfile.TemporaryDirectory(prefix="ship-it-v630-be-") as directory:
        yield Path(directory)


def _write(root: Path, rel: str, text: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def _draft_spec(*, heading: str = "需求分析记录", approval: bool = True) -> str:
    """最小 draft spec：§1 含指定标题 + 一轮问答；approval=False 时不写「立项」。"""
    lines = [
        "---",
        "spec_version: 3",
        "spec_revision: 1",
        "status: draft",
        "---",
        "",
        "# 测试用 spec",
        "",
        "## 1. 背景与目标",
        "",
        "一句话背景。",
        "",
        "### %s" % heading,
        "",
    ]
    if approval:
        lines.append("- **立项记录**：用户 2026-12-10T14:26+08:00 发送「立项」；范围：fixture。")
        lines.append("")
    lines.append("- **R1**（2026-12-10）：查验 docs/specs 与 runbook → 据此提问：本轮范围选哪个？ → 用户答：选 A。")
    lines.append("")
    return "\n".join(lines)


class C9DiscoveryModeTest(unittest.TestCase):
    def test_c9_discovery_mode(self):
        """C9：Discovery 并入 Step 1（Step 1 节含 11 项清单 / 立项闸门 / 记录落点），clarification 有细则。"""
        skill = (ROOT / "ship-it" / "SKILL.md").read_text(encoding="utf-8")
        clarification = (ROOT / "ship-it" / "references" / "clarification.md").read_text(encoding="utf-8")
        self.assertIn("## Step 1：需求分析（含 Discovery", skill,
                      "C9：Discovery 必须并入 Step 1（标题写明含 Discovery）")
        step1 = skill.split("## Step 1：需求分析（含 Discovery", 1)[1].split("## Step 2", 1)[0]
        for phrase in ("Discovery", "11 项内容清单", "立项闸门", "discovery.md"):
            self.assertIn(phrase, step1, "C9：Step 1 节缺「%s」" % phrase)
        for item in ("目标", "现状", "谁受影响", "使用场景", "做什么", "不做什么",
                     "约束", "怎么算完成", "风险与回滚", "依赖与影响面", "优先级时间"):
            self.assertIn(item, step1, "C9：Step 1 的 11 项清单缺「%s」" % item)
        self.assertIn("立项", clarification, "C9：clarification 必须有立项闸门细则")
        self.assertIn("11 项", clarification, "C9：clarification 必须写 11 项内容清单")
        self.assertIn("大白话", clarification, "C9：clarification 必须写大白话要求")


class C10ApprovalGateTest(unittest.TestCase):
    def test_c10_approval_gate(self):
        """C10：新 spec §1 缺「立项」关键词 → check_spec --stage draft 退出码 1；有则放行；历史 spec 不重判。"""
        with _tmp_project() as root:
            rel = "docs/specs/2026-12-10-fixture.md"
            _write(root, rel, _draft_spec(approval=False))
            result = run_script(CHECK_SPEC, [rel, "--stage", "draft"], root)
            self.assertNotEqual(result.returncode, 0, "C10：缺立项关键词必须退出码 1\n" + result.stdout)
            self.assertIn("C10：§1 缺立项记录", result.stdout, "C10：错误文案必须写清缺立项记录")
            _write(root, rel, _draft_spec(approval=True))
            result = run_script(CHECK_SPEC, [rel, "--stage", "draft"], root)
            self.assertNotIn("C10：§1 缺立项记录", result.stdout, "C10：有立项记录时不得报 C10\n" + result.stdout)

        with _tmp_project() as root:
            rel = "docs/specs/2026-11-19-legacy.md"
            _write(root, rel, _draft_spec(approval=False))
            result = run_script(CHECK_SPEC, [rel, "--stage", "draft"], root)
            self.assertNotIn("C10：", result.stdout, "C10：历史 spec（< 2026-12-10）不得重判\n" + result.stdout)


class C11TermUnifyTest(unittest.TestCase):
    def test_c11_term_unify(self):
        """C11：看板环 1 = 需求分析；活文档无旧短语；role-glossary 保留旧角色名；check_spec 兼容新旧标题。

        v7.0.0 C11：去掉对项目 runbook（docs 过程记录）的依赖，
        活文档断言保留在 ship-it/SKILL.md 与 ship-it/references/*.md（产品文件）。
        """
        ledger_text = LEDGER.read_text(encoding="utf-8")
        self.assertIn('(1, "需求分析")', ledger_text, "C11：看板环 1 必须叫「需求分析」")
        active_docs = [ROOT / "ship-it" / "SKILL.md"]
        active_docs += sorted((ROOT / "ship-it" / "references").glob("*.md"))
        for path in active_docs:
            text = path.read_text(encoding="utf-8")
            self.assertNotIn("需求澄清记录", text, "C11：%s 不得出现「需求澄清记录」" % path.name)
            self.assertNotIn("Step 1 需求澄清", text, "C11：%s 不得出现「Step 1 需求澄清」" % path.name)
        role_glossary = (ROOT / "ship-it" / "references" / "role-glossary.md").read_text(encoding="utf-8")
        self.assertIn("需求澄清员", role_glossary, "C11：旧角色名「需求澄清员」必须按 allowlist 保留")

        with _tmp_project() as root:
            rel = "docs/specs/2026-12-10-heading.md"
            for heading in ("需求分析记录", "需求澄清记录"):
                _write(root, rel, _draft_spec(heading=heading))
                result = run_script(CHECK_SPEC, [rel, "--stage", "draft"], root)
                self.assertNotIn("C7：", result.stdout,
                                 "C11：check_spec 必须兼容标题「%s」并做分轮校验\n%s" % (heading, result.stdout))


class C12TesterEnvTest(unittest.TestCase):
    ENV_OK = "\n".join([
        "# 测试报告",
        "",
        "- run_finished_at: 2026-12-10T15:00:00+08:00",
        "",
        "## 环境",
        "",
        "- Playwright 路径：D:\\project\\ms-playwright",
        "- Playwright 版本：1.49.0",
        "- 浏览器版本：Chromium 131.0.6778.33",
        "- 是否降级：否",
        "",
    ])

    def _fixture(self, root: Path, report: str, *, date: str = "2026-12-10") -> None:
        _write(root, "docs/specs/%s-fixture.md" % date, "\n".join([
            "---", "spec_version: 3", "spec_revision: 1", "status: signed", "---", "",
            "# fixture", "", "## 1. 背景与目标", "", "fixture", "",
        ]))
        _write(root, "docs/reviews/note.md", "# note\n")
        _write(root, "docs/reviews/%s-test-report.md" % date, report)
        _write(root, "tmp/first-write.json", json.dumps({
            "first_write_at": "%sT09:30:00+08:00" % date, "path": "tests/x.py"}, ensure_ascii=False))

    def test_c12_tester_env(self):
        """C12：测试报告必须有「环境」节（Playwright 路径/版本/浏览器版本/是否降级）；未验证即降级判红。"""
        module = harness.load_script(CHECK_ROLES)
        report_rel = "docs/reviews/2026-12-10-test-report.md"
        spec_rel = "docs/specs/2026-12-10-fixture.md"
        with _tmp_project() as root:
            # 集成：合规报告走完整 verify 流程，不得出现 C12 错误（verify 阶段调用的就是同一函数）
            self._fixture(root, self.ENV_OK)
            result = run_script(CHECK_ROLES, [
                "--date", "2026-12-10", "--stage", "verify",
                "--reviews-dir", "docs/reviews", "--spec", spec_rel,
                "--test-report", report_rel,
            ], root)
            self.assertNotIn("C12", result.stdout, "C12：合规环境声明不得报 C12\n" + result.stdout)

            def check(report: str, spec: dict) -> str:
                _write(root, report_rel, report)
                errors, warnings = [], []
                # 直接调用时 cwd 是仓库根，传绝对路径（CLI 集成用例走 cwd=fixture 的相对路径）
                module.check_tester_environment(root, str(root / report_rel), spec, errors, warnings)
                return "\n".join(errors)

            # 缺「环境」节
            self.assertIn("C12", check("# 测试报告\n\n- run_finished_at: 2026-12-10T15:00:00+08:00\n",
                                       {"rel": spec_rel}), "C12：缺「环境」节必须判红")
            # 环境节缺浏览器版本
            self.assertIn("缺项", check(self.ENV_OK.replace("- 浏览器版本：Chromium 131.0.6778.33\n", ""),
                                        {"rel": spec_rel}), "C12：环境节缺浏览器版本必须判红")
            # 声明降级但无尝试证据
            self.assertIn("未验证即降级", check(self.ENV_OK.replace("- 是否降级：否", "- 是否降级：是"),
                                               {"rel": spec_rel}), "C12：未验证即降级必须判红")
            # 有尝试证据的降级放行
            self.assertNotIn("未验证即降级", check(self.ENV_OK.replace(
                "- 是否降级：否", "- 是否降级：是；尝试命令：python -m playwright install，报错：ETIMEDOUT"),
                {"rel": spec_rel}), "C12：有尝试证据的降级不得判红")
            # 历史 spec 不溯及
            self.assertNotIn("C12", check("# 测试报告\n\n- run_finished_at: 2026-11-19T15:00:00+08:00\n",
                                          {"rel": "docs/specs/2026-11-19-fixture.md"}),
                             "C12：历史 spec 的测试报告不得重判")


class C13SpecRevisionTest(unittest.TestCase):
    def _derive_revision(self, root: Path) -> str:
        result = run_script(LEDGER, ["derive", "--root", root], root)
        self.assertEqual(result.returncode, 0, "C13：derive 必须成功\n%s%s" % (result.stdout, result.stderr))
        board = json.loads((root / "docs" / "board" / "board.json").read_text(encoding="utf-8"))
        return str(board["meta"].get("revision") or "")

    def test_c13_spec_revision(self):
        """C13：read_spec 同时解析 spec_revision 与 revision（前者优先）；旧 revision 仍可读。"""
        with _tmp_project() as root:
            _write(root, "docs/specs/2026-12-10-fixture.md", "\n".join([
                "---", "spec_revision: 7", "status: signed", "---", "", "# fixture", ""]))
            self.assertEqual(self._derive_revision(root), "7", "C13：只写 spec_revision 时看板「修订」必须非空")

        with _tmp_project() as root:
            _write(root, "docs/specs/2026-12-10-fixture.md", "\n".join([
                "---", "spec_revision: 8", "revision: 2", "status: signed", "---", "", "# fixture", ""]))
            self.assertEqual(self._derive_revision(root), "8", "C13：spec_revision 必须优先于 revision")

        with _tmp_project() as root:
            _write(root, "docs/specs/2026-12-10-fixture.md", "\n".join([
                "---", "revision: 3", "status: signed", "---", "", "# fixture", ""]))
            self.assertEqual(self._derive_revision(root), "3", "C13：旧 spec 只写 revision 仍必须可读")


class C17VersionDocsTest(unittest.TestCase):
    def test_c17_version_docs(self):
        """C17：版本三处 + README 两处一致；CHANGELOG 有当前版本块；check_docs 退出码 0。

        v7.0.0 C12/C13 改向：版本号改为动态读当前值（不再硬编码 6.3.0），
        CHANGELOG 历史块断言移除（C13 单条 7.0.0）；manifest 属 docs 过程记录，
        存在时校验「含 generated_at」，发布仓（无 docs）跳过。
        """
        skill = (ROOT / "ship-it" / "SKILL.md").read_text(encoding="utf-8")
        version = re.search(r"(?m)^version:\s*(\d+\.\d+\.\d+)\s*$", skill).group(1)
        ship_changelog = (ROOT / "ship-it" / "CHANGELOG.md").read_text(encoding="utf-8")
        self.assertRegex(ship_changelog, r"(?m)^##\s*" + re.escape(version),
                         "C17：ship-it/CHANGELOG 必须有当前版本块（%s）" % version)
        root_changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        self.assertRegex(root_changelog, r"(?m)^##\s*" + re.escape(version),
                         "C17：根 CHANGELOG 必须有当前版本块（%s）" % version)
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertGreaterEqual(readme.count(version), 2, "C17：README 两处版本必须与当前版本一致")
        result = run_script(CHECK_DOCS, ["--root", "."], ROOT)
        self.assertEqual(result.returncode, 0, "C17：check_docs --root . 必须退出码 0\n" + result.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)
