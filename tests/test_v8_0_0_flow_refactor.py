#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v8.0.0 流程结构重构契约测试（C1–C17）。

契约：docs/specs/2026-12-15-flow-structure-refactor.md（status: signed）
覆盖：
  C1  9 步固定：6 个 md 无 mini-spec / 免流程
  C2  轨道 6 条：spec-template 变更类型表 6 行；term-glossary「6 轨道」；无「5 轨道」「特殊态」
  C3  形态两档：6 个 md 无旧四档；README 写「单干 / 团队」
  C4  Discovery 并入 Step 1：6 个 md 无「Step 0」；SKILL 的 Step 1 节含 Discovery 内容
  C5  spike 走完整 9 步：spec-template 含 spike 行与验证假设/验证标准/scratch/Step 9 删除/结论文档
  C6  纯文档改动走完整 9 步：clarification §8 含完整 9 步 + check_text + check_docs
  C7  docs-architect 定位为工具层：README 含工具层定位 + 产出改动仍走 9 步
  C8  旧口径清零：五类旧口径在 6 个 md 计数为 0
  C9  机器闸门文本同步：check_spec.py / ledger.py 无「0 单干 / 1 小改」
  C10 测试断言同步：5 个既有测试文件已同步（只做 grep 断言，不跑全量套件）
  C11 版本 8.0.0 四处一致（+ 两份 CHANGELOG 的 8.0.0 条目带破坏性变更标记）
  C12 全文一致性闸门全绿：五个闸门子进程退出码均为 0
  C13 决策包三项改两项：check_spec.py 只校验 形态 / issue；模板写两项
  C14 SKILL.md 行数预算 ≤380
  C15 看板闸门一条命令：step_gate 成功记 gate + ring done；校验命令失败不记 ring
  C16 9 步表加「看板记录」列
  C17 §9 核销表加「看板」行

运行：python -m pytest tests/test_v8_0_0_flow_refactor.py -q
"""

from __future__ import annotations

import contextlib
import io
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BOARD_DIR = ROOT / "ship-it" / "board"

# C1/C2/C3/C4/C8/C13 的「6 个 md」：本轮流程文档的全部对外表述
MD_FILES = (
    "README.md",
    "ship-it/SKILL.md",
    "ship-it/references/clarification.md",
    "ship-it/references/spec-template.md",
    "ship-it/references/team-mode.md",
    "ship-it/references/term-glossary.md",
)


def read(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


def run_script(script: str, *args: str) -> subprocess.CompletedProcess[str]:
    """子进程跑仓库脚本（UTF-8 解码，退出码交给用例断言）。"""
    return subprocess.run(
        [sys.executable, str(ROOT / script), *args],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )


class V8FlowRefactorContractTest(unittest.TestCase):
    """C1–C17：9 步固定 / 6 轨道 / 两形态 / Discovery 并入 Step 1。"""

    # ---------------------------------------------------------------- C1
    def test_c1_no_legacy_flow_words(self) -> None:
        """C1：6 个 md 无 mini-spec / 免流程 字样；README 与 SKILL 都写「9 步」。"""
        for rel in MD_FILES:
            text = read(rel)
            for word in ("mini-spec", "免流程"):
                self.assertNotIn(word, text, "C1：%s 不得再出现旧口径「%s」（9 步固定，无快速通道）" % (rel, word))
        for rel in ("README.md", "ship-it/SKILL.md"):
            self.assertIn("9 步", read(rel), "C1：%s 必须写「9 步」" % rel)

    # ---------------------------------------------------------------- C2
    def test_c2_six_tracks(self) -> None:
        """C2：spec-template 变更类型表 6 行；term-glossary 含「6 轨道」；6 个 md 无「5 轨道」「特殊态」。"""
        template = read("ship-it/references/spec-template.md")
        tracks = re.findall(r"(?m)^\|\s*\*\*(feature|bug|refactor|perf|framework|spike)\*\*", template)
        self.assertEqual(tracks, ["feature", "bug", "refactor", "perf", "framework", "spike"],
                         "C2：变更类型表必须是 6 行 feature/bug/refactor/perf/framework/spike，实际 %r" % tracks)
        self.assertIn("6 轨道", read("ship-it/references/term-glossary.md"),
                      "C2：term-glossary.md 必须写「6 轨道」")
        for rel in MD_FILES:
            text = read(rel)
            for word in ("5 轨道", "特殊态"):
                self.assertNotIn(word, text, "C2：%s 不得出现旧口径「%s」" % (rel, word))

    # ---------------------------------------------------------------- C3
    def test_c3_two_forms(self) -> None:
        """C3：6 个 md 无旧四档；README 写「单干 / 团队」两档。"""
        for rel in MD_FILES:
            text = read(rel)
            for word in ("形态 0", "1 小改", "2 中改", "3 大改"):
                self.assertNotIn(word, text, "C3：%s 不得出现旧形态「%s」" % (rel, word))
        readme = read("README.md")
        self.assertIn("单干 / 团队", readme, "C3：README 必须写「单干 / 团队」两档")
        for form in ("单干", "团队"):
            self.assertIn(form, readme, "C3：README 必须写执行形态「%s」" % form)

    # ---------------------------------------------------------------- C4
    def test_c4_no_step_zero(self) -> None:
        """C4：6 个 md 无「Step 0」；SKILL 的 Step 1 节含 Discovery（11 项清单 / 立项闸门）。"""
        for rel in MD_FILES:
            self.assertNotIn("Step 0", read(rel), "C4：%s 不得出现「Step 0」" % rel)
        skill = read("ship-it/SKILL.md")
        self.assertIn("## Step 1：需求分析（含 Discovery", skill,
                      "C4：SKILL 的 Step 1 标题必须写明含 Discovery")
        step1 = skill.split("## Step 1：需求分析（含 Discovery", 1)[1].split("## Step 2", 1)[0]
        for phrase in ("Discovery", "11 项内容清单", "立项闸门"):
            self.assertIn(phrase, step1, "C4：SKILL 的 Step 1 节缺「%s」" % phrase)

    # ---------------------------------------------------------------- C5
    def test_c5_spike_full_nine(self) -> None:
        """C5：spec-template 含 spike 行与五项细则（验证假设 / 验证标准 / scratch / Step 9 删除 / 结论文档）。"""
        template = read("ship-it/references/spec-template.md")
        self.assertRegex(template, r"(?m)^\|\s*\*\*spike\*\*", "C5：变更类型表必须有 spike 行")
        for phrase in ("验证假设", "验证标准", "scratch", "Step 9 删除", "结论文档"):
            self.assertIn(phrase, template, "C5：spec-template 的 spike 细则缺「%s」" % phrase)

    # ---------------------------------------------------------------- C6
    def test_c6_doc_only_full_flow(self) -> None:
        """C6：clarification §8 写明纯文档改动走完整 9 步，Step 4 只跑 check_text + check_docs。"""
        text = read("ship-it/references/clarification.md")
        self.assertIn("## 8. 纯文档改动的检查项", text, "C6：clarification 必须有 §8 纯文档改动的检查项")
        section8 = text.split("## 8. 纯文档改动的检查项", 1)[1]
        for phrase in ("完整 9 步", "check_text", "check_docs"):
            self.assertIn(phrase, section8, "C6：§8 缺「%s」" % phrase)

    # ---------------------------------------------------------------- C7
    def test_c7_docs_architect_tool_layer(self) -> None:
        """C7：README 写明 docs-architect 是工具层（本身不改文件），产出的改动仍走 9 步。"""
        readme = read("README.md")
        self.assertIn("docs-architect", readme, "C7：README 必须写 docs-architect")
        self.assertIn("工具层", readme, "C7：README 必须写「工具层」定位")
        self.assertIn("本身不改文件", readme, "C7：README 必须写 docs-architect 本身不改文件")
        self.assertIn("仍走完整 9 步", readme, "C7：README 必须写其产出的改动仍走完整 9 步")

    # ---------------------------------------------------------------- C8
    def test_c8_legacy_terms_zero(self) -> None:
        """C8：五类旧口径（mini-spec / 免流程 / 5 轨道 / 形态 0 / Step 0）在 6 个 md 计数为 0。"""
        legacy = ("mini-spec", "免流程", "5 轨道", "形态 0", "Step 0")
        for rel in MD_FILES:
            text = read(rel)
            for word in legacy:
                count = text.count(word)
                self.assertEqual(count, 0, "C8：%s 的旧口径「%s」计数必须为 0，实际 %d" % (rel, word, count))

    # ---------------------------------------------------------------- C9
    def test_c9_gate_text_sync(self) -> None:
        """C9：check_spec.py / ledger.py 无「0 单干 / 1 小改」；报错与帮助文本为「单干 / 团队」。"""
        for rel in ("ship-it/scripts/check_spec.py", "ship-it/board/ledger.py"):
            self.assertNotIn("0 单干 / 1 小改", read(rel), "C9：%s 不得再出现「0 单干 / 1 小改」" % rel)
        self.assertIn("本轮执行形态：单干 / 团队", read("ship-it/board/ledger.py"),
                      "C9：ledger.py 的 --mode 帮助文本必须为「本轮执行形态：单干 / 团队」")
        self.assertIn("（单干 / 团队）", read("ship-it/scripts/check_spec.py"),
                      "C9：check_spec.py 的形态报错文本必须为「单干 / 团队」")

    # ---------------------------------------------------------------- C10
    def test_c10_test_assertions_sync(self) -> None:
        """C10：5 个既有测试文件断言已同步（6 轨道 / 两形态 / Step 1 含 Discovery / 版本动态读），旧断言不残留。

        C5（2026-12-18 P1 闸门判据修复）：版本断言从硬编码 `8.0.0` 改为从
        `ship-it/SKILL.md` frontmatter 动态读，故此处同步为断言「动态读写法存在」。
        """
        expected = {
            "tests/test_v5_2_1_reliability.py": ('"6 轨道"',),
            "tests/test_v5_5_0_tooling.py": ("纯文档改动的检查项", "执行形态"),
            "tests/test_reviewer_judge_contract.py": ('("单干", "团队")', "| **团队**"),
            "tests/test_v6_3_0_board_discovery.py": ("## Step 1：需求分析（含 Discovery", "11 项内容清单"),
            "tests/test_v7_0_0_consolidation.py": ("def skill_version(", "当前 v" + '" + version'),
        }
        for rel, phrases in expected.items():
            text = read(rel)
            for phrase in phrases:
                self.assertIn(phrase, text, "C10：%s 的断言未同步（缺「%s」）" % (rel, phrase))
        stale = (
            ("tests/test_v5_2_1_reliability.py", '"5 轨道"'),
            ("tests/test_v5_5_0_tooling.py", '"mini-spec"'),
            ("tests/test_v5_5_0_tooling.py", '"纯文档/流程改动"'),
            ("tests/test_reviewer_judge_contract.py", '"0 单干"'),
            ("tests/test_reviewer_judge_contract.py", '"1 小改"'),
            ("tests/test_v7_0_0_consolidation.py", "当前 v7.0.0"),
        )
        for rel, phrase in stale:
            self.assertNotIn(phrase, read(rel), "C10：%s 仍残留旧断言「%s」" % (rel, phrase))

    # ---------------------------------------------------------------- C11
    # 必须带破坏性变更标记 ⚠️ 的版本条目（显式清单，不随当前版本变化而失效）。
    # P2-5（安全审查）：原写法 `if version == "8.0.0"` 在当前版本为 8.0.1 时
    # 使 assertIn 永不执行，违反 C5 不变式「断言强度不降」；改为无条件校验。
    BREAKING_HEADINGS = ("8.0.0",)

    def test_c11_version_four_places(self) -> None:
        """C11：SKILL frontmatter / 两份 CHANGELOG / README 两处均等于 frontmatter version。

        C5（2026-12-18 P1 闸门判据修复）：期望版本从 `ship-it/SKILL.md` frontmatter
        动态读，不再硬编码 `8.0.0`——否则每次升版本都要改测试。断言强度不降：
        两份 CHANGELOG 顶部仍须等于 frontmatter，README 仍须 ≥2 处等于该版本；
        破坏性变更标记对 BREAKING_HEADINGS 里的每个版本条目无条件校验（历史条目永远在文件里）。
        """
        skill = read("ship-it/SKILL.md")
        match = re.search(r"(?m)^version:\s*(\d+\.\d+\.\d+)\s*$", skill)
        self.assertIsNotNone(match, "C11：SKILL frontmatter 缺 version 字段")
        version = match.group(1)
        self.assertRegex(skill, r"(?m)^version:\s*" + re.escape(version) + r"\s*$",
                         "C11：SKILL frontmatter 必须 %s" % version)
        for rel in ("ship-it/CHANGELOG.md", "CHANGELOG.md"):
            text = read(rel)
            self.assertRegex(text, r"(?m)^##\s*" + re.escape(version),
                             "C11：%s 顶部必须 %s" % (rel, version))
            for breaking in self.BREAKING_HEADINGS:
                self.assertIn("## " + breaking, text,
                              "C11：%s 必须保留 %s 历史条目（破坏性版本）" % (rel, breaking))
                entry = text.split("## " + breaking, 1)[1].split("## ", 1)[0]
                self.assertIn("⚠️", entry,
                              "C11：%s 的 %s 条目必须标破坏性变更符号" % (rel, breaking))
        readme = read("README.md")
        self.assertGreaterEqual(readme.count(version), 2,
                                "C11：README 两处版本引用必须 %s" % version)
        proc = run_script("ship-it/scripts/check_quality.py", "--root", ".", "--only", "version")
        self.assertEqual(proc.returncode, 0,
                         "C11：check_quality --only version 必须退出码 0，实际 %d\n%s"
                         % (proc.returncode, (proc.stdout + proc.stderr)[-800:]))

    # ---------------------------------------------------------------- C12
    def test_c2_public_pytest_no_failure(self) -> None:
        """C2（v8.0.1）：无 docs/ 与无 .github/ 时依赖它们的用例 skip 而非 fail。

        dev 仓两者都在，本用例验证「skip 判据用的是目录存在性」——
        `.github` 缺失时 6 个用例应 skip，`docs` 缺失时 C12 的 check_board 子闸门应跳过。
        public 快照上的实测（0 fail / 0 error）见测试报告。
        """
        for name in ("test_docs_architect", "test_process_gates", "test_v6_2_1_process",
                     "test_v7_0_0_consolidation"):
            path = ROOT / "tests" / (name + ".py")
            if not path.is_file():
                continue
            text = path.read_text(encoding="utf-8")
            self.assertIn('(ROOT / ".github").is_dir()', text,
                          "C2：%s 应有 .github 目录存在性守卫" % name)
        c12 = (ROOT / "tests" / "test_v8_0_0_flow_refactor.py").read_text(encoding="utf-8")
        self.assertIn('(ROOT / "docs").is_dir()', c12, "C2：C12 应有 docs 目录存在性守卫")

    def test_c12_doc_gates_green(self) -> None:
        """C12：check_docs / check_text / check_terms / check_board / check_quality 五个闸门退出码均为 0。

        v8.0.1 C2：check_board 校验 `docs/board/` 看板，发布仓（无 docs/）无看板可校验
        （退出码 2 = SKIP），该子闸门在无 docs/ 时跳过；其余四个闸门在产品文件上照跑。
        """
        gates = (
            ("check_docs", "ship-it/scripts/check_docs.py"),
            ("check_text", "ship-it/scripts/check_text.py"),
            ("check_terms", "ship-it/scripts/check_terms.py"),
            ("check_quality", "ship-it/scripts/check_quality.py"),
        )
        if (ROOT / "docs").is_dir():
            gates = gates + (("check_board", "ship-it/board/check_board.py"),)
        for name, script in gates:
            proc = run_script(script, "--root", ".")
            self.assertEqual(proc.returncode, 0,
                             "C12：%s 必须退出码 0，实际 %d\n%s"
                             % (name, proc.returncode, (proc.stdout + proc.stderr)[-800:]))

    # ---------------------------------------------------------------- C13
    def test_c13_decision_pack_two_items(self) -> None:
        """C13：决策包两项（执行形态 + issue），轨道由 AI 判断；check_spec.py 与模板均无三项残留。"""
        check_spec = read("ship-it/scripts/check_spec.py")
        self.assertIn("决策包」两项", check_spec, "C13：check_spec.py 决策包 docstring 必须写两项")
        self.assertIn('("形态", "issue")', check_spec,
                      "C13：check_spec.py 决策包必答键必须只有 形态 / issue")
        self.assertNotIn('("轨道", "形态", "issue")', check_spec,
                         "C13：check_spec.py 决策包不得再要求三项")
        for line in check_spec.splitlines():
            if "决策包" in line:
                self.assertNotIn("三项", line, "C13：check_spec.py 决策包相关行仍写三项：%r" % line.strip())
        template = read("ship-it/references/spec-template.md")
        self.assertIn("决策包（每轮开始前与用户确认，两项", template,
                      "C13：spec-template 的决策包必须写两项")
        self.assertIn("轨道由 AI 判断", template, "C13：spec-template 必须写轨道由 AI 判断")
        for rel in MD_FILES:
            text = read(rel)
            for word in ("决策包三项", "三个固定问题"):
                self.assertNotIn(word, text, "C13：%s 不得出现旧口径「%s」" % (rel, word))

    # ---------------------------------------------------------------- C14
    def test_c14_skill_line_budget(self) -> None:
        """C14：ship-it/SKILL.md 行数 ≤380。"""
        lines = read("ship-it/SKILL.md").splitlines()
        self.assertLessEqual(len(lines), 380, "C14：SKILL.md 必须 ≤380 行，实际 %d" % len(lines))

    # ---------------------------------------------------------------- C15
    def _ledger_events(self, root: Path) -> list[dict]:
        path = root / "docs" / "board" / "ledger.jsonl"
        return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]

    def test_c15_step_gate_one_command(self) -> None:
        """C15：step_gate 成功路径记 gate + ring done（gate 时间 ≤ ring）、退出码 0；校验命令失败不记 ring。"""
        if str(BOARD_DIR) not in sys.path:
            sys.path.insert(0, str(BOARD_DIR))
        import step_gate  # noqa: E402 - 同目录脚本，按需导入

        tmp = Path(tempfile.mkdtemp(prefix="ship-it-stepgate-"))
        try:
            board = tmp / "docs" / "board"
            board.mkdir(parents=True)
            (board / "config.json").write_text(
                json.dumps({"track": "feature", "mode": "团队", "issue": "只记录"}, ensure_ascii=False),
                encoding="utf-8",
            )
            (board / "ledger.jsonl").write_text("", encoding="utf-8")
            # C7（v8.1.0）：--log 只允许落在 docs/reviews/ 或 docs/specs/ 下，
            # 夹具必须先把目录建出来（父目录不存在时 step_gate 也会 mkdir，但白名单判定先于创建）
            (tmp / "docs" / "reviews").mkdir(parents=True, exist_ok=True)
            log_rel = "docs/reviews/gate.log"
            log_path = tmp / "docs" / "reviews" / "gate.log"
            self.assertFalse(log_path.exists(), "C7 前置：日志必须**不预创建**，由脚本自己写")

            # --help 可用（argparse 以 SystemExit(0) 结束）
            with contextlib.redirect_stdout(io.StringIO()):
                with self.assertRaises(SystemExit) as ctx:
                    step_gate.main(["--help"])
            self.assertEqual(ctx.exception.code, 0, "C15：--help 必须正常退出（退出码 0）")

            # 成功路径：校验命令退出码 0 → 记 gate + ring done
            ok_argv = ["--step", "1", "--gate", "selfcheck", "--log", log_rel,
                       "--root", str(tmp), "--", sys.executable, "-c", "print('ok')"]
            ok_out = io.StringIO()
            with contextlib.redirect_stdout(ok_out):
                ok_code = step_gate.main(ok_argv)
            self.assertEqual(ok_code, 0, "C15：成功路径退出码必须 0，实际 %d\n%s" % (ok_code, ok_out.getvalue()))
            # C7（v8.1.0）：docs/reviews/ 下目标不存在时由脚本创建并写入
            self.assertTrue(log_path.exists(), "C7：step_gate 必须自己创建 docs/reviews/ 下的日志")
            body = log_path.read_text(encoding="utf-8")
            self.assertIn("selfcheck", body, "C7：日志内容必须含 gate 名")
            self.assertIn("exit: 0", body, "C7：日志内容必须含校验命令退出码")
            events = self._ledger_events(tmp)
            gates = [e for e in events if e.get("type") == "gate"]
            rings = [e for e in events if e.get("type") == "ring"]
            self.assertEqual(len(gates), 1, "C15：成功路径必须新增 1 条 gate 事件，实际 %d" % len(gates))
            self.assertEqual(len(rings), 1, "C15：成功路径必须新增 1 条 ring 事件，实际 %d" % len(rings))
            gate_ev, ring_ev = gates[0], rings[0]
            self.assertEqual(gate_ev.get("by"), "gate", "C15：gate 事件必须 by=gate")
            self.assertEqual(gate_ev.get("step"), 1, "C15：gate 事件 step 必须为 1")
            self.assertEqual(gate_ev.get("exit"), 0, "C15：gate 事件 exit 必须为 0")
            self.assertEqual(gate_ev.get("log"), log_rel, "C15：gate 事件 log 必须为 --log 证据路径")
            self.assertEqual(ring_ev.get("id"), 1, "C15：ring 事件 id 必须为 1")
            self.assertEqual(ring_ev.get("state"), "done", "C15：ring 事件 state 必须 done")
            self.assertTrue(step_gate.L.at_le(gate_ev.get("at"), ring_ev.get("at")),
                            "C15：gate 时间必须早于或等于 ring done 时间（%r / %r）"
                            % (gate_ev.get("at"), ring_ev.get("at")))

            # 失败路径：校验命令非 0 → 不记 gate、不记 ring done，原样返回退出码
            # 用一个新的 log 名（C7 不变式④：同一 step 重跑须换新的 --log 文件名）
            before = len(events)
            fail_argv = ["--step", "2", "--gate", "selfcheck", "--log", "docs/reviews/gate-fail.log",
                         "--root", str(tmp), "--", sys.executable, "-c", "import sys; sys.exit(3)"]
            fail_out = io.StringIO()
            with contextlib.redirect_stdout(fail_out):
                fail_code = step_gate.main(fail_argv)
            self.assertEqual(fail_code, 3, "C15：校验命令失败必须原样返回退出码 3，实际 %d\n%s"
                             % (fail_code, fail_out.getvalue()))
            events_after = self._ledger_events(tmp)
            self.assertEqual(len(events_after), before,
                             "C15：校验命令失败时不得新增任何事件（前 %d 条，后 %d 条）" % (before, len(events_after)))
            self.assertEqual([e for e in events_after if e.get("type") == "ring" and e.get("id") == 2], [],
                             "C15：校验命令失败时不得记 ring 2 done")
            # C7 失败行为：校验命令非 0 时不创建日志文件（不记录未通过的 gate）
            self.assertFalse((tmp / "docs" / "reviews" / "gate-fail.log").exists(),
                             "C7：校验命令失败时不得创建日志文件")
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    # ---------------------------------------------------------------- C16
    def test_c16_board_column_in_nine_steps(self) -> None:
        """C16：SKILL 流程总览表为 5 列且含「看板记录」列，9 步每步一行。"""
        skill = read("ship-it/SKILL.md")
        self.assertIn("| 阶段 | 步骤 | 产出物 | 看板记录 | 闸门 |", skill,
                      "C16：流程总览表必须为 5 列且含「看板记录」列")
        overview = skill.split("## 流程总览", 1)[1].split("## 看板", 1)[0]
        rows = [line for line in overview.splitlines() if re.match(r"^\|\s*[①-⑨]", line)]
        self.assertEqual(len(rows), 9, "C16：流程总览表必须有 9 行（每步一行），实际 %d" % len(rows))

    # ---------------------------------------------------------------- C17
    def test_c17_recon_board_row(self) -> None:
        """C17：spec-template §9 核销表末尾含「看板：9 环全 done」行与 check_board 退出码 0。"""
        template = read("ship-it/references/spec-template.md")
        self.assertIn("看板：9 环全 done", template, "C17：spec-template §9 必须含「看板：9 环全 done」行")
        self.assertIn("check_board 退出码 0", template, "C17：§9 看板行必须写 check_board 退出码 0")


if __name__ == "__main__":
    unittest.main(verbosity=2)
