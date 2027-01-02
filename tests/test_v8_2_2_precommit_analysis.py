#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""B-100 分析轮的契约用例（v8.2.2 / 2026-12-25）。

对应 spec：docs/specs/2026-12-25-precommit-adaptation.md
条款 C1–C4：
  · C1 分析页记录三条候选与实测数据
  · C2 决策文档给出可执行的下轮实施清单
  · C3 backlog 更新且不虚报已修
  · C4 本轮不改任何产品代码

本轮不改代码（P5），所以这些用例校验的是**文档的结构与内容**，不是运行时行为。
"""
import re
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REVIEWS = ROOT / "docs" / "reviews"
SPECS = ROOT / "docs" / "specs"

# B-114（2026-12-25）：public 仓没有 docs/，本文件的用例全部读 docs/ 下的文件。
# 没有守卫时，在 public 里跑 pytest 会 5 个全红——按 AGENTS.md §四
# 「依赖 docs/ 的测试不入 public」，这里加 skipUnless 让它在 public 自动跳过。
DOCS_AVAILABLE = (ROOT / "docs").is_dir()

ANALYSIS = REVIEWS / "2026-12-25-precommit-adaptation-analysis.html"
DECISION = REVIEWS / "2026-12-25-precommit-adaptation-decision.md"
BACKLOG = ROOT / "docs" / "backlog.md"


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


@unittest.skipUnless(DOCS_AVAILABLE, "发布仓无 docs/，跳过文档结构用例（B-114）")
class C1AnalysisPageTest(unittest.TestCase):
    """C1：分析页含三条候选对照表、≥6 条实测证据、≥4 条未决项。"""

    def test_c1_analysis_page_structure(self) -> None:
        self.assertTrue(ANALYSIS.is_file(), "C1：分析页必须存在：%s" % ANALYSIS)
        text = read(ANALYSIS)

        # 三条候选：① 基线改 dev/main、② 恢复 active_specs、③ ①+② 组合
        for marker in ("①", "②", "③"):
            self.assertIn(marker, text, "C1：缺候选 %s" % marker)
        # 对照表的三列判据
        for col in ("能解「恒 FAIL」", "能解「两段式仍红」", "是否削弱闸门"):
            self.assertIn(col, text, "C1：候选对照表缺列「%s」" % col)

        # 实测证据：表格里至少 6 行 <tr><td>N</td>
        rows = re.findall(r"<tr><td>\d+</td>", text)
        self.assertGreaterEqual(len(rows), 6, "C1：实测证据表至少 6 行，实际 %d" % len(rows))

        # 未决项：U1–U4 或「未决」节里至少 4 条
        for u in ("U1", "U2", "U3", "U4"):
            self.assertIn(u, text, "C1：缺未决项 %s" % u)


@unittest.skipUnless(DOCS_AVAILABLE, "发布仓无 docs/，跳过文档结构用例（B-114）")
class C2DecisionDocTest(unittest.TestCase):
    """C2：决策文档含五节结构，实施清单每项带 path:line。"""

    def test_c2_decision_doc_structure(self) -> None:
        self.assertTrue(DECISION.is_file(), "C2：决策文档必须存在：%s" % DECISION)
        text = read(DECISION)

        # 五节结构
        for section in ("结论先行", "三条候选与推荐", "实施清单", "未决项", "下一轮入口"):
            self.assertIn(section, text, "C2：缺节「%s」" % section)

        # 实施清单里的 path:line：至少 5 处，且每处指向真实文件
        refs = re.findall(r"`([A-Za-z0-9_./-]+\.(?:py|md|html|mjs)):(\d+)(?:-\d+)?`", text)
        self.assertGreaterEqual(len(refs), 5, "C2：实施清单至少 5 处 path:line，实际 %d" % len(refs))
        missing = []
        for rel, line in refs:
            p = ROOT / rel
            if not p.is_file():
                missing.append(rel)
                continue
            total = len(read(p).split("\n"))
            if int(line) > total:
                missing.append("%s:%s（文件仅 %d 行）" % (rel, line, total))
        self.assertEqual(missing, [], "C2：以下 path:line 指向不存在的文件或越界行：%r" % missing)

    def test_c2_no_overclaim(self) -> None:
        """C2 不变式：决策文档不出现「已修」字样（本轮未改代码）。"""
        text = read(DECISION)
        # 允许出现在「不产出」表里，但不得在「本轮产出」表里声称已修
        produced = text.split("## 五、本轮（2026-12-25）的产出")[1].split("## 六")[0] if "## 五、本轮（2026-12-25）的产出" in text else ""
        self.assertNotIn("已修", produced, "C2：本轮产出表不得声称「已修」")


@unittest.skipUnless(DOCS_AVAILABLE, "发布仓无 docs/，跳过文档结构用例（B-114）")
class C3BacklogTest(unittest.TestCase):
    """C3：backlog 更新且不虚报已修。"""

    def test_c3_backlog_not_overclaimed(self) -> None:
        """C3：backlog 条目存在且状态与实现一致（不虚报）。

        原断言写死「B-100 状态必须是『已分析，待实施』」——那是 2026-12-25 分析轮的
        时点快照。v8.2.2 真的修了 B-100，该断言随之过期。**判据改为「状态与代码事实一致」**：
        若 backlog 说「已修」，代码里就必须真有修复（resolve_base 存在）；若说「待实施」，
        代码里就不该有。这样它不会因轮次推进而过期，只会在「虚报」时判红。
        """
        text = read(BACKLOG)

        m = re.search(r"^### B-100 .*?$(.*?)^### ", text, re.M | re.S)
        self.assertIsNotNone(m, "C3：backlog 里必须有 B-100 条目")
        block = m.group(1)

        claimed_fixed = "**已修" in block
        pre_commit = read(ROOT / "ship-it" / "scripts" / "pre_commit_check.py")
        has_fix = "def resolve_base" in pre_commit

        self.assertEqual(claimed_fixed, has_fix,
                         "C3：B-100 的 backlog 状态必须与代码事实一致"
                         "（claimed_fixed=%s, has_fix=%s）" % (claimed_fixed, has_fix))

        # B-111 / B-112 条目必须存在（不判状态，只判存在）
        for n in ("B-111", "B-112"):
            self.assertIn("### %s " % n, text, "C3：缺新增条目 %s" % n)


@unittest.skipUnless(DOCS_AVAILABLE, "发布仓无 docs/，跳过文档结构用例（B-114）")
class C4NoCodeChangeTest(unittest.TestCase):
    """C4：分析轮 spec 仍完整且已签约。

    原断言是「本轮（2026-12-25）不改任何产品代码」——那**天然是时点性的**，
    后续任何一轮改代码都会让它红，不可能长期成立。改为断言「那一轮的 spec
    仍完整存在且已签约」，这才是它真正守护的东西：分析轮留下了可审计的契约。
    """

    def test_c4_spec_still_intact(self) -> None:
        # 版本号存在且格式合法（不写死具体数字——每次升版本都红是同型病）
        skill = read(ROOT / "ship-it" / "SKILL.md")
        m = re.search(r"^version:\s*(\S+)", skill, re.M)
        self.assertIsNotNone(m, "C4：SKILL.md 必须有 version")
        self.assertRegex(m.group(1), r"^\d+\.\d+\.\d+$", "C4：版本号必须是 x.y.z 格式")

        # 分析轮 spec 存在且已签约（签约后是 signed，验收后是 accepted）
        spec = SPECS / "2026-12-25-precommit-adaptation.md"
        self.assertTrue(spec.is_file(), "C4：分析轮 spec 必须存在")
        body = read(spec)
        self.assertTrue('status: "signed"' in body or 'status: "accepted"' in body,
                        "C4：spec 必须已签约（signed 或 accepted）")


if __name__ == "__main__":
    unittest.main(verbosity=2)
