"""v6.0.1 批次 A 工具链小修：C1–C8 契约用例。"""

from __future__ import annotations

import hashlib
import importlib.util
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = sys.executable


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


CHECK_SPEC = load_module("check_spec_v601", ROOT / "ship-it" / "scripts" / "check_spec.py")
CHECK_BOARD = load_module("check_board_v601", ROOT / "ship-it" / "board" / "check_board.py")


class BatchAToolingTest(unittest.TestCase):
    # C1 标题-范围选行
    def test_c1_title_scope_picks_numbered_line(self):
        text = "# 2026-12-09 示例（#51）\n"
        sections = {1: ("1. 背景", "叙述：范围清单见下（无编号）\n- 范围清单：#51、#52\n")}
        errors = []
        warnings = []
        CHECK_SPEC.check_title_scope(text, sections, "draft", errors, warnings)
        self.assertTrue(errors, "应选中带编号的范围清单行并判标题缺 #52")

    def test_c1_title_scope_warns_when_no_numbered_line(self):
        text = "# 2026-12-09 示例（#51）\n"
        sections = {1: ("1. 背景", "范围清单：见附件（无编号）\n")}
        errors = []
        warnings = []
        CHECK_SPEC.check_title_scope(text, sections, "draft", errors, warnings)
        self.assertEqual(errors, [])
        self.assertTrue(any("未找到同时含" in w for w in warnings))

    # C2 归一化 / 105% 判红
    def test_c2_normalize_css_text(self):
        raw = "\ufeffa\r\nb\rc\n"
        self.assertEqual(CHECK_BOARD.normalize_css_text(raw), "a\nb\nc\n")
        self.assertEqual(
            hashlib.sha256(CHECK_BOARD.normalize_css_text(raw).encode("utf-8")).hexdigest(),
            hashlib.sha256(b"a\nb\nc\n").hexdigest(),
        )

    def test_c2_gen_board_hard_fail_on_105(self):
        src = (ROOT / "ship-it" / "board" / "gen-board.mjs").read_text(encoding="utf-8")
        self.assertIn("×105%", src)
        idx = src.index("×105%")
        self.assertIn("process.exit(1)", src[idx:idx + 400])

    # C3 sync-hub 退出码口径
    def test_c3_sync_hub_exit_code_wording(self):
        skill = (ROOT / "ship-it" / "SKILL.md").read_text(encoding="utf-8")
        readme = (ROOT / "ship-it" / "board" / "README.md").read_text(encoding="utf-8")
        self.assertIn("同步模式网络失败", readme)
        self.assertIn("本地 PASS ≠ 远程一致", readme)
        self.assertIn("跨仓库写白名单", skill)

    # C4 跨仓库白名单
    def test_c4_cross_repo_whitelist(self):
        skill = (ROOT / "ship-it" / "SKILL.md").read_text(encoding="utf-8")
        for token in ("dist/**", "projects/ship-it-board/**", "CHANGELOG.md", "仅追加一行"):
            self.assertIn(token, skill)

    # C5 analysis 盘点口径
    def test_c5_analysis_inventory_rule(self):
        text = (ROOT / "ship-it" / "references" / "clarification.md").read_text(encoding="utf-8")
        self.assertIn("按文件列全断言清单", text)

    # C6 安全日志两条目
    @unittest.skipUnless((ROOT / "docs").is_dir(), "发布仓无 docs/，跳过安全审查日志用例（v7.0.0 C11）")
    def test_c6_security_log_entries(self):
        text = (ROOT / "docs" / "security-review-log.md").read_text(encoding="utf-8")
        self.assertIn("2026-12-05", text)
        self.assertIn("2026-12-08", text)
        self.assertIn("P0 = 0", text)

    # C7 pre-commit base 与 spec 选择
    def _git(self, repo: Path, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run(["git", *args], cwd=str(repo), capture_output=True, text=True, encoding="utf-8")

    def _run_hook(self, repo: Path) -> subprocess.CompletedProcess:
        return subprocess.run([PY, str(ROOT / "ship-it" / "scripts" / "pre_commit_check.py"), "check",
                               "--root", str(repo)], capture_output=True, text=True, encoding="utf-8")

    def _init_repo(self) -> Path:
        tmp = Path(tempfile.mkdtemp(prefix="v601-hook-"))
        self._git(tmp, "init", "-q")
        self._git(tmp, "config", "user.email", "t@example.com")
        self._git(tmp, "config", "user.name", "t")
        (tmp / "README.md").write_text("# t\n", encoding="utf-8")
        self._git(tmp, "add", ".")
        self._git(tmp, "commit", "-q", "-m", "init")
        return tmp

    def test_c7_impl_without_spec_fails(self):
        repo = self._init_repo()
        self._git(repo, "update-ref", "refs/remotes/origin/main", "HEAD")
        (repo / "x.py").write_text("print(1)\n", encoding="utf-8")
        self._git(repo, "add", "x.py")
        proc = self._run_hook(repo)
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("未提交契约就写实现", proc.stdout + proc.stderr)

    def test_c7_docs_only_skips(self):
        repo = self._init_repo()
        self._git(repo, "update-ref", "refs/remotes/origin/main", "HEAD")
        (repo / "docs" / "reviews").mkdir(parents=True)
        (repo / "docs" / "reviews" / "x.md").write_text("# x\n", encoding="utf-8")
        self._git(repo, "add", "docs/reviews/x.md")
        proc = self._run_hook(repo)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("跳过 pre-commit 闸门", proc.stdout)

    def test_c7_missing_origin_main_fail_closed(self):
        repo = self._init_repo()
        (repo / "x.py").write_text("print(1)\n", encoding="utf-8")
        self._git(repo, "add", "x.py")
        proc = self._run_hook(repo)
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("origin/main", proc.stdout + proc.stderr)

    def test_c7_committed_impl_then_docs_staged_fails(self):
        repo = self._init_repo()
        self._git(repo, "update-ref", "refs/remotes/origin/main", "HEAD")
        (repo / "x.py").write_text("print(1)\n", encoding="utf-8")
        self._git(repo, "add", "x.py")
        self._git(repo, "commit", "-q", "-m", "impl")
        (repo / "docs" / "reviews").mkdir(parents=True)
        (repo / "docs" / "reviews" / "note.md").write_text("# n\n", encoding="utf-8")
        self._git(repo, "add", "docs/reviews/note.md")
        proc = self._run_hook(repo)
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("未提交契约就写实现", proc.stdout + proc.stderr)

    def test_c7_non_doc_extension_under_reviews_fails(self):
        repo = self._init_repo()
        self._git(repo, "update-ref", "refs/remotes/origin/main", "HEAD")
        (repo / "docs" / "reviews").mkdir(parents=True)
        (repo / "docs" / "reviews" / "evil.py").write_text("print(1)\n", encoding="utf-8")
        self._git(repo, "add", "docs/reviews/evil.py")
        proc = self._run_hook(repo)
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("未提交契约就写实现", proc.stdout + proc.stderr)

    # C9 issue 范围证据
    @unittest.skipUnless((ROOT / "docs").is_dir(), "发布仓无 docs/，跳过 issue 记录用例（v7.0.0 C11）")
    def test_c9_issue_scope(self):
        text = (ROOT / "docs" / "reviews" / "2026-12-09-issues.md").read_text(encoding="utf-8")
        for n in (51, 52, 53, 54, 55):
            self.assertIn("#%d" % n, text)

    # C8 预算与注册
    def test_c8_budget_and_registration(self):
        suite = load_module("run_suite_v601", ROOT / "tests" / "run_suite.py")
        self.assertEqual(suite.DEFAULT_MAX_SECONDS, 360)
        self.assertIn("tests.test_v6_0_1_tooling", suite.SUITES)


if __name__ == "__main__":
    unittest.main()
