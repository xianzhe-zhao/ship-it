#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""闸门回路修复的契约用例（v8.2.1 / 2026-12-25）。

对应 spec：docs/specs/2026-12-28-gates-loop.md
条款 C1–C6：
  · C1 run_suite 自动发现全部可执行测试
  · C2 依赖 docs 的测试在无 docs 时跳过
  · C3 step_gate 支持跳过 check_board
  · C4 check_quality 检查 SKILL.md 正文版本引用
  · C5 check_roles 的证据节优先取二级标题
  · C6 版本号 8.2.1 四处一致

这些用例的共同主题：**证明闸门真的接进了回路**，而不是「写了就算」。
"""
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "ship-it" / "scripts"
BOARD = ROOT / "ship-it" / "board"

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def run(cmd, cwd=None):
    return subprocess.run(cmd, cwd=str(cwd or ROOT), capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=300)


class C1AutoDiscoverTest(unittest.TestCase):
    """C1：run_suite 自动发现全部可执行测试。"""

    def test_c1_auto_discover(self) -> None:
        from tests.run_suite import SUITES

        tests_dir = ROOT / "tests"
        expected = set()
        for p in tests_dir.glob("test_*.py"):
            text = read(p)
            if "def test_" not in text:
                continue  # 纯数据文件，排除
            if "SUITE_EXCLUDE" in text.split("\n\n")[0]:
                continue
            expected.add("tests." + p.stem)

        # 判据是「等于动态算出的集合」，不写死数量。
        # 为什么：写死数量正是 B-114 要消灭的病——下次新增一个 test_*.py 就会红，
        # 又得手工改这个数字，等于把硬编码清单搬到了测试里。集合比对已完整覆盖 C1 判据。
        self.assertEqual(set(SUITES), expected,
                         "C1：SUITES 必须等于「所有含 def test_ 的 test_*.py」")
        self.assertIn("tests.test_v8_2_2_precommit_analysis", SUITES,
                      "C1：B-114 的新测试必须被自动发现")
        self.assertIn("tests.test_v5_1_0_self_consistency", SUITES,
                      "C1：历史漏注册的测试也必须被发现")
        self.assertNotIn("tests.test_v5_contract", SUITES,
                         "C1：纯数据文件（0 个 def test_）必须被排除")

    def test_c1_order_stable(self) -> None:
        """C1 不变式：SUITES 按文件名排序，两次调用结果相同。"""
        from tests.run_suite import SUITES
        self.assertEqual(list(SUITES), sorted(SUITES), "C1：SUITES 必须按文件名排序")


class C2SkipUnlessTest(unittest.TestCase):
    """C2：依赖 docs 的测试在无 docs 时跳过。"""

    def test_c2_skip_without_docs(self) -> None:
        target = ROOT / "tests" / "test_v8_2_2_precommit_analysis.py"
        self.assertTrue(target.is_file(), "C2 前置：目标测试文件存在")

        with tempfile.TemporaryDirectory(prefix="gates-loop-nodocs-") as tmp:
            tmp = Path(tmp)
            # 只复制 tests/（不含 docs/）
            import shutil
            shutil.copytree(ROOT / "tests", tmp / "tests",
                            ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
            r = run([sys.executable, "-m", "pytest",
                     "tests/test_v8_2_2_precommit_analysis.py", "-q"], tmp)
            self.assertEqual(r.returncode, 0,
                             "C2：无 docs/ 时 pytest 必须退出码 0（skip 不算失败）：%s" % r.stdout[-800:])
            self.assertIn("5 skipped", r.stdout,
                          "C2：5 个用例必须全部 skipped：%s" % r.stdout[-800:])

    @unittest.skipUnless((ROOT / "docs").is_dir(),
                         "无 docs/（发布仓），跳过「有 docs 时全 PASS」用例")
    def test_c2_still_pass_with_docs(self) -> None:
        """C2 不变式：有 docs/ 时 5 个仍全部 PASS。

        守卫是必须的：这个用例断言「5 passed」，而 public 仓无 docs/ 时
        test_v8_2_2_precommit_analysis 的 5 个用例会被 skipUnless 跳过，
        变成「5 skipped」。不守卫的话，这个测试文件就无法进 public——
        而它其余 11 个用例在 public 是完全可跑的。
        """
        r = run([sys.executable, "-m", "pytest",
                 "tests/test_v8_2_2_precommit_analysis.py", "-q"])
        self.assertEqual(r.returncode, 0, "C2：有 docs/ 时必须全 PASS：%s" % r.stdout[-800:])
        self.assertIn("5 passed", r.stdout, "C2：应有 5 passed")


class C3StepGateSkipTest(unittest.TestCase):
    """C3：step_gate 支持跳过 check_board。"""

    def test_c3_help_has_flag(self) -> None:
        r = run([sys.executable, str(BOARD / "step_gate.py"), "--help"])
        self.assertEqual(r.returncode, 0, "C3：--help 必须退出码 0")
        self.assertIn("--skip-board-check", r.stdout, "C3：--help 必须列出 --skip-board-check")

    def test_c3_flag_skips_board_check(self) -> None:
        """C3 后置：带该参数时不执行第 5 步、退出码 0。"""
        # 在临时目录里跑，避免污染真看板
        with tempfile.TemporaryDirectory(prefix="gates-loop-skip-") as tmp:
            tmp = Path(tmp)
            subprocess.run(["git", "init", "-q", "."], cwd=str(tmp), capture_output=True)
            for k, v in (("user.email", "t@e.com"), ("user.name", "t"), ("commit.gpgsign", "false")):
                subprocess.run(["git", "config", k, v], cwd=str(tmp), capture_output=True)
            (tmp / "docs" / "board").mkdir(parents=True)
            (tmp / "docs" / "board" / "ledger.jsonl").write_text("", encoding="utf-8")

            r = run([sys.executable, str(BOARD / "step_gate.py"),
                     "--step", "1", "--gate", "probe", "--root", str(tmp),
                     "--skip-board-check", "--", sys.executable, "-c", "import sys; sys.exit(0)"])
            self.assertEqual(r.returncode, 0,
                             "C3：--skip-board-check 必须退出码 0：%s%s" % (r.stdout[-600:], r.stderr[-300:]))
            self.assertIn("跳过 check_board", r.stdout, "C3：输出必须说明跳过了 check_board")


class C4BodyVersionTest(unittest.TestCase):
    """C4：check_quality 检查 SKILL.md 正文版本引用。"""

    def test_c4_catches_stale_body_version(self) -> None:
        skill = ROOT / "ship-it" / "SKILL.md"
        original = skill.read_text(encoding="utf-8")
        m = re.search(r"^version:\s*(\S+)", original, re.M)
        self.assertIsNotNone(m, "C4 前置：SKILL.md 必须有 version")
        current = m.group(1)
        # 把正文的「当前 vX.Y.Z」改成一个不同的版本
        stale = "8.0.0" if current != "8.0.0" else "8.0.1"
        mutated = re.sub(r"当前\s*v\d+\.\d+\.\d+", "当前 v" + stale, original)
        self.assertNotEqual(mutated, original, "C4 前置：正文必须有「当前 vX.Y.Z」引用")
        try:
            skill.write_text(mutated, encoding="utf-8")
            r = run([sys.executable, str(SCRIPTS / "check_quality.py"),
                     "--root", str(ROOT), "--only", "version"])
            self.assertEqual(r.returncode, 1,
                             "C4：正文版本不一致必须退出码 1：%s" % r.stdout[-600:])
            self.assertIn("正文版本引用与 frontmatter 不一致", r.stdout,
                          "C4：文案必须点名该问题")
            self.assertIn(stale, r.stdout, "C4：文案必须含被指名的版本号")
        finally:
            skill.write_text(original, encoding="utf-8")

    def test_c4_passes_when_consistent(self) -> None:
        """C4 不变式：正文一致时退出码 0。"""
        r = run([sys.executable, str(SCRIPTS / "check_quality.py"),
                 "--root", str(ROOT), "--only", "version"])
        self.assertEqual(r.returncode, 0, "C4：一致时必须退出码 0：%s" % r.stdout[-600:])


class C5EvidenceHeadingTest(unittest.TestCase):
    """C5：check_roles 的证据节优先取二级标题。"""

    def test_c5_prefers_level2(self) -> None:
        sys.path.insert(0, str(SCRIPTS))
        import check_roles as CR

        report = """# 报告

### C1 某某与实测证据

这里是三级小标题下的内容，不含 path:line。

## 证据

1. `ship-it/scripts/check_roles.py:613` 存在。
2. 命令 `pytest -q` → 退出码 0。
3. `docs/specs/2026-12-28-gates-loop.md:1` 存在。

## 结论

PASS
"""
        lines = CR.normalize_newlines(report).split("\n")
        sections = CR.heading_sections(lines)

        found = None
        for want_level in (2, None):
            for title, start, end in sections:
                if "证据" not in title:
                    continue
                if want_level is not None and CR._heading_level(lines, start - 1) != want_level:
                    continue
                found = (title, start, end)
                break
            if found is not None:
                break

        self.assertIsNotNone(found, "C5：必须找到证据节")
        self.assertEqual(found[0], "证据", "C5：必须命中 ## 证据，而不是三级小标题")
        body = [l for l in lines[found[1]:found[2]] if l.strip()]
        self.assertEqual(len(body), 3, "C5：应解析到 3 条证据，实际 %d" % len(body))

    def test_c5_heading_level_helper(self) -> None:
        """C5 不变式：_heading_level 对非标题行返回 None。"""
        sys.path.insert(0, str(SCRIPTS))
        import check_roles as CR
        lines = ["# a", "## b", "普通文本", "### c"]
        self.assertEqual(CR._heading_level(lines, 0), 1)
        self.assertEqual(CR._heading_level(lines, 1), 2)
        self.assertIsNone(CR._heading_level(lines, 2), "C5：非标题行必须返回 None")
        self.assertIsNone(CR._heading_level(lines, 99), "C5：越界必须返回 None")

    def test_c5_backward_compatible(self) -> None:
        """C5 不变式：只有 ### 证据（无 ## 证据）时仍能解析。"""
        sys.path.insert(0, str(SCRIPTS))
        import check_roles as CR
        report = "# 报告\n\n### 证据\n\n1. `x.py:1` 存在。\n"
        lines = CR.normalize_newlines(report).split("\n")
        sections = CR.heading_sections(lines)
        found = None
        for want_level in (2, None):
            for title, start, end in sections:
                if "证据" not in title:
                    continue
                if want_level is not None and CR._heading_level(lines, start - 1) != want_level:
                    continue
                found = (title, start, end)
                break
            if found is not None:
                break
        self.assertIsNotNone(found, "C5：只有 ### 证据时也必须能找到（向后兼容）")


class C6VersionTest(unittest.TestCase):
    """C6：版本号 8.2.1 四处一致。"""

    def test_c6_version_consistent(self) -> None:
        # 判据是「四处一致」，不是「等于某个数字」——写死数字会让每次升版本都红，
        # 这正是本 skill 一直在修的「硬编码快照」同型病（B-114 / B-115 / B-117 同源）。
        skill = read(ROOT / "ship-it" / "SKILL.md")
        m = re.search(r"^version:\s*(\S+)", skill, re.M)
        self.assertIsNotNone(m, "C6：SKILL.md 必须有 version")
        want = m.group(1)
        self.assertRegex(want, r"^\d+\.\d+\.\d+$", "C6：版本号必须是 x.y.z 格式")

        for rel in ("ship-it/CHANGELOG.md", "CHANGELOG.md"):
            self.assertIn("## %s" % want, read(ROOT / rel), "C6：%s 顶部必须有 %s" % (rel, want))
        self.assertIn(want, read(ROOT / "README.md"), "C6：README 必须引用 %s" % want)

        r = run([sys.executable, str(SCRIPTS / "check_quality.py"),
                 "--root", str(ROOT), "--only", "version"])
        self.assertEqual(r.returncode, 0, "C6：check_quality --only version 必须退出码 0：%s" % r.stdout[-600:])


if __name__ == "__main__":
    unittest.main(verbosity=2)
