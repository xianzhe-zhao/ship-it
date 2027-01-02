#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v7.0.0 整合重构契约测试（C1–C16）。

契约：docs/specs/2026-12-11-v7.0.0-consolidation.md
覆盖：
  C1  check_quality.py 命令行（--root / --only 6 值 / --json / 退出码）
  C2  幻觉检测（8 个词一律检出；代码块 / 引用块跳过）
  C3  链接有效性（死链 / 跳过 http(s) / 锚点 / 代码块；路径 containment）
  C4  编码（U+FFFD / 非 UTF-8；二进制跳过；>5MB 跳过并 WARN）
  C5  敏感信息（密钥模式；tests/ 下 EXAMPLE/FAKE/dummy 豁免）
  C6  行尾符（CRLF 判红；.ps1 豁免）
  C7  版本一致性（四处一致；README 两处）
  C8  dev CI 恰好 10 项检查（且不含 check_spec/check_docs/scan_docs/tests.run_suite）
  C9  public 仓无 CI（gh api 远端树；网络不可用 SKIP）
  C10 public 仓无 docs/（同上）
  C11 测试去 docs 依赖（4 个测试文件不再引用真实 docs 产物；10 个用例仍在）
  C12 版本 8.0.0 四处一致（+ SKILL 正文当前版本引用）
  C13 两份 CHANGELOG 顶部 8.0.0 并保留 7.0.0 历史段，措辞「整合重构」，无禁用措辞
  C14 README 无 docs 引用 / 无「开发记录」「过程记录」表述；版本两处
  C15 public 仓 orphan 重建（单 root commit；树只含产品）
  C16 local_check.py 保留完整闸门（10 项 CI 静态检查 + 本地扩展，未削减）
"""

from __future__ import annotations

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
SCRIPTS = ROOT / "ship-it" / "scripts"
QUALITY = SCRIPTS / "check_quality.py"
WORKFLOW = ROOT / ".github" / "workflows" / "ship-it-gates.yml"
PUBLIC_REPO = "xianzhe-zhao/ship-it"

sys.path.insert(0, str(ROOT))
from tests.support import harness  # noqa: E402 - 进程内调用脚本，避免逐用例起子进程


def run_quality(root: Path, *args):
    return harness.invoke_script(QUALITY, ["--root", ".", *args], root)


@contextlib.contextmanager
def temp_project():
    with tempfile.TemporaryDirectory(prefix="ship-it-v700-") as directory:
        yield Path(directory)


def write(root: Path, rel: str, text: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")
    return path


def write_version_fixture(root: Path, version: str = "7.0.0") -> None:
    """最小版本四处来源（C7/C12 用的干净基线）。"""
    write(root, "ship-it/SKILL.md", "---\nname: ship-it\nversion: %s\n---\n\n# skill\n" % version)
    write(root, "ship-it/CHANGELOG.md", "# Changelog\n\n## %s（2026-12-11）\n\n整合重构。\n" % version)
    write(root, "CHANGELOG.md", "# 更新记录\n\n## %s（2026-12-11）\n\n整合重构。\n" % version)
    write(root, "README.md", "# ship-it\n\n| skill | 版本 |\n|---|---|\n| ship-it | %s |\n\n目录（%s）\n"
          % (version, version))


def gh_api(path: str):
    """调用 gh api；gh 缺失 / 网络或凭据不可用时 SKIP（C9/C10/C15 的判定依据）。"""
    gh = shutil.which("gh")
    if not gh:
        raise unittest.SkipTest("gh 命令不可用，跳过 public 仓远端验证")
    try:
        proc = subprocess.run(
            [gh, "api", path], capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=90,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise unittest.SkipTest("gh api 调用失败：%s" % exc)
    if proc.returncode != 0:
        raise unittest.SkipTest("gh api 不可用（网络/凭据）：%s" % (proc.stderr or proc.stdout or "")[:200])
    try:
        return json.loads(proc.stdout)
    except ValueError:
        raise unittest.SkipTest("gh api 输出不是 JSON")


class C1CommandLineTest(unittest.TestCase):
    def test_c1_cli_surface(self):
        """C1：--root / --only（6 值）/ --json 可用；默认全跑；退出码 0/1/2 语义正确。"""
        with temp_project() as root:
            write_version_fixture(root)
            write(root, "ok.md", "# ok\n")
            clean = run_quality(root)
            self.assertEqual(clean.returncode, 0, "C1：干净仓库应退出码 0\n" + clean.stdout)

            for only in ("hallucination", "links", "encoding", "secrets", "eol", "version"):
                with self.subTest(only=only):
                    proc = run_quality(root, "--only", only)
                    self.assertIn(proc.returncode, (0, 1), "C1：--only %s 应可单跑\n%s" % (only, proc.stdout))

            json_proc = run_quality(root, "--json")
            self.assertEqual(json_proc.returncode, 0, json_proc.stdout)
            data = json.loads(json_proc.stdout)
            self.assertTrue(data["ok"], "C1：--json 必须给出 ok")
            # v8.7.0（B-122）：加了第七项 test_version_literal。
            # 原断言锁死「六项」是历史契约，本轮改动影响它——改为「必须含这六项」
            # 而不是「恰好六项」，这样新增检查不会让它红。
            self.assertTrue(
                {"hallucination", "links", "encoding", "secrets", "eol", "version"}.issubset(set(data["checks"])),
                "C1：默认必须跑六项基础检查（实际 %r）" % sorted(data["checks"]))
            self.assertIn("scanned_files", data, "C1：--json 必须带扫描计数")

            bad = harness.invoke_script(QUALITY, ["--root", ".", "--only", "bogus"], root)
            self.assertEqual(bad.returncode, 2, "C1：--only 非法值必须退出码 2")

        with temp_project() as root:
            write(root, "bad.md", "这句话声称是 最新 的。\n")
            failed = run_quality(root, "--only", "hallucination")
            self.assertEqual(failed.returncode, 1, "C1：有失败项必须退出码 1")


class C2HallucinationTest(unittest.TestCase):
    WORDS = ("最新", "已覆盖", "全部支持", "完全支持", "一定", "绝对", "100%", "已验证")

    def test_c2_hallucination(self):
        """C2：8 个未实证表述一律检出；代码块与引用块跳过。"""
        with temp_project() as root:
            for index, word in enumerate(self.WORDS):
                write(root, "doc%d.md" % index, "# 文档\n\n这里写 %s 的结论。\n" % word)
            proc = run_quality(root, "--only", "hallucination")
            self.assertEqual(proc.returncode, 1, "C2：命中未实证表述必须退出码 1\n" + proc.stdout)
            for word in self.WORDS:
                self.assertIn(word, proc.stdout, "C2：必须检出「%s」" % word)
            self.assertIn("未实证表述", proc.stdout, "C2：输出必须写明原因")

        with temp_project() as root:
            write(root, "fence.md", "# 文档\n\n```\n最新\n```\n\n> 最新\n")
            proc = run_quality(root, "--only", "hallucination")
            self.assertEqual(proc.returncode, 0, "C2：代码块与引用块必须跳过\n" + proc.stdout)


class C3LinksTest(unittest.TestCase):
    def test_c3_links(self):
        """C3：死链判红；跳过 http(s)/锚点/代码块；越界按死链处理；docs/reviews 历史不判。"""
        with temp_project() as root:
            write(root, "ok.md", "# ok\n")
            write(root, "README.md", "\n".join([
                "# 文档", "",
                "[好链](ok.md) [外链](https://example.com/x) [锚点](#小节) [邮件](mailto:a@b.c)", "",
                "```", "[代码块](missing-in-code.md)", "```", "",
            ]))
            proc = run_quality(root, "--only", "links")
            self.assertEqual(proc.returncode, 0, "C3：合法链接与跳过项不应判红\n" + proc.stdout)

        with temp_project() as root:
            write(root, "README.md", "# 文档\n\n[坏链](missing.md)\n")
            proc = run_quality(root, "--only", "links")
            self.assertEqual(proc.returncode, 1, "C3：死链必须判红\n" + proc.stdout)
            self.assertIn("死链", proc.stdout)

        with temp_project() as root:
            write(root, "README.md", "# 文档\n\n[越界](../../outside.md)\n")
            proc = run_quality(root, "--only", "links")
            self.assertEqual(proc.returncode, 1, "C3：越界路径必须按死链处理\n" + proc.stdout)

        with temp_project() as root:
            write(root, "docs/reviews/2026-12-11-old.md", "# 旧报告\n\n[坏链](missing.md)\n")
            proc = run_quality(root, "--only", "links")
            self.assertEqual(proc.returncode, 0, "C3：docs/reviews 历史报告不判\n" + proc.stdout)


class C4EncodingTest(unittest.TestCase):
    def test_c4_encoding(self):
        """C4：U+FFFD 与非 UTF-8 判红；二进制跳过；>5MB 跳过并 WARN。"""
        with temp_project() as root:
            write(root, "ok.md", "# ok\n")
            self.assertEqual(run_quality(root, "--only", "encoding").returncode, 0)

        with temp_project() as root:
            write(root, "bad.md", "# 坏字符 \ufffd 在这里\n")
            proc = run_quality(root, "--only", "encoding")
            self.assertEqual(proc.returncode, 1, "C4：U+FFFD 必须判红\n" + proc.stdout)
            self.assertIn("U+FFFD", proc.stdout)

        with temp_project() as root:
            (root / "gbk.md").write_bytes("# 中文\n".encode("gbk"))
            proc = run_quality(root, "--only", "encoding")
            self.assertEqual(proc.returncode, 1, "C4：非 UTF-8 必须判红\n" + proc.stdout)

        with temp_project() as root:
            (root / "image.png").write_bytes(b"\x89PNG\r\n\x1a\n\xff\xfe")
            self.assertEqual(run_quality(root, "--only", "encoding").returncode, 0, "C4：二进制跳过")

        with temp_project() as root:
            write(root, "huge.md", "a" * (5 * 1024 * 1024 + 10))
            proc = run_quality(root, "--only", "encoding")
            self.assertEqual(proc.returncode, 0, "C4：>5MB 跳过不阻塞\n" + proc.stdout)
            self.assertIn("WARN", proc.stdout, "C4：>5MB 必须 WARN")


class C5SecretsTest(unittest.TestCase):
    def test_c5_secrets(self):
        """C5：密钥模式判红；tests/ 下 EXAMPLE/FAKE/dummy 值豁免。"""
        with temp_project() as root:
            # 假密钥值必须带 EXAMPLE/FAKE/dummy：本文件本身被 check_quality 扫描（tests/ allowlist）
            write(root, "leak.md", "token: ghp_FAKE%s\n" % ("a" * 24))
            proc = run_quality(root, "--only", "secrets")
            self.assertEqual(proc.returncode, 1, "C5：GitHub token 必须判红\n" + proc.stdout)
            self.assertIn("疑似密钥", proc.stdout)

        with temp_project() as root:
            write(root, "aws.md", "AWS AKIAFAKEEXAMPLE12345 泄漏\n")
            self.assertEqual(run_quality(root, "--only", "secrets").returncode, 1, "C5：AWS key 必须判红")

        with temp_project() as root:
            write(root, "pw.md", "password = \"EXAMPLEsupersecret123\"\n")
            self.assertEqual(run_quality(root, "--only", "secrets").returncode, 1, "C5：password 赋值必须判红")

        with temp_project() as root:
            write(root, "tests/fixture.py", 'TOKEN = "ghp_FAKE%s"\n' % ("b" * 24))
            proc = run_quality(root, "--only", "secrets")
            self.assertEqual(proc.returncode, 0, "C5：tests/ 下 FAKE 值必须豁免\n" + proc.stdout)


class C6EolTest(unittest.TestCase):
    def test_c6_eol(self):
        """C6：CRLF 判红；.ps1 豁免。"""
        with temp_project() as root:
            (root / "crlf.md").write_bytes(b"# line\r\nsecond\r\n")
            proc = run_quality(root, "--only", "eol")
            self.assertEqual(proc.returncode, 1, "C6：CRLF 必须判红\n" + proc.stdout)
            self.assertIn("CRLF", proc.stdout)

        with temp_project() as root:
            (root / "script.ps1").write_bytes(b"Write-Host hi\r\n")
            self.assertEqual(run_quality(root, "--only", "eol").returncode, 0, "C6：.ps1 允许 CRLF")

        with temp_project() as root:
            (root / "lf.md").write_bytes(b"# line\nsecond\n")
            self.assertEqual(run_quality(root, "--only", "eol").returncode, 0, "C6：LF 应 PASS")


class C7VersionTest(unittest.TestCase):
    def _version_fixture(self, root: Path, *, skill="7.0.0", ship_cl="7.0.0", root_cl="7.0.0",
                         readme_versions=("7.0.0", "7.0.0")):
        write(root, "ship-it/SKILL.md", "---\nname: ship-it\nversion: %s\n---\n\n# skill\n" % skill)
        write(root, "ship-it/CHANGELOG.md", "# Changelog\n\n## %s（2026-12-11）\n\n内容。\n" % ship_cl)
        write(root, "CHANGELOG.md", "# 更新记录\n\n## %s（2026-12-11）\n\n内容。\n" % root_cl)
        table = "| skill | 版本 |\n|---|---|\n| ship-it | %s |\n" % readme_versions[0]
        write(root, "README.md", "# ship-it\n\n" + table + "\n目录（%s）\n" % readme_versions[1])

    def test_c7_version(self):
        """C7：四处一致 PASS；任一处不一致 FAIL；README 缺第二处也 FAIL。"""
        with temp_project() as root:
            self._version_fixture(root)
            self.assertEqual(run_quality(root, "--only", "version").returncode, 0,
                             "C7：四处一致应 PASS")

        for field in ("skill", "ship_cl", "root_cl"):
            with self.subTest(field=field), temp_project() as root:
                kwargs = {field: "9.9.9"}
                self._version_fixture(root, **kwargs)
                proc = run_quality(root, "--only", "version")
                self.assertEqual(proc.returncode, 1, "C7：%s 不一致必须判红" % field)
                self.assertIn("版本不一致", proc.stdout)

        with temp_project() as root:
            self._version_fixture(root, readme_versions=("7.0.0", "7.0.0"))
            write(root, "README.md", "# ship-it\n\n| ship-it | 7.0.0 |\n")
            proc = run_quality(root, "--only", "version")
            self.assertEqual(proc.returncode, 1, "C7：README 只有一处版本必须判红\n" + proc.stdout)
            self.assertIn("不足两处", proc.stdout)


class C8WorkflowTest(unittest.TestCase):
    @unittest.skipUnless((ROOT / ".github").is_dir(), "发布仓无 .github/，跳过 CI 文件校验（v8.0.1 C2）")
    def test_c8_workflow_ten_checks(self):
        """C8：workflow 恰好 10 项检查；不含 check_spec/check_docs/scan_docs/tests.run_suite；SHA pin + TZ + 只读权限。"""
        text = WORKFLOW.read_text(encoding="utf-8")
        checks = re.findall(r"(?m)^\s*-\s*name:\s*(\d+)/10\s", text)
        self.assertEqual(len(checks), 10, "C8：必须恰好 10 项检查，实际 %r" % checks)
        self.assertEqual([int(item) for item in checks], list(range(1, 11)), "C8：检查编号必须 1..10 连续")
        for token in (
            "check_text.py",
            "--only hallucination",
            "--only links",
            "--only encoding",
            "compileall",
            "node --check",
            "--only version",
            "check_terms.py",
            "--only secrets",
            "check_board.py --root ship-it/board/example",
            "--strict-style",
            "--only eol",
        ):
            self.assertIn(token, text, "C8：workflow 缺 %s" % token)
        for forbidden in ("check_spec", "check_docs", "scan_docs", "tests.run_suite"):
            self.assertNotIn(forbidden, text, "C8：workflow 不得包含 %s" % forbidden)
        self.assertIn("permissions:", text)
        self.assertIn("contents: read", text)
        self.assertIn("TZ: Asia/Shanghai", text, "C8：必须保留北京时间")
        uses = re.findall(r"(?m)^\s*uses:\s*(\S+)", text)
        self.assertTrue(uses, "C8：workflow 必须有 uses:")
        for action in uses:
            self.assertRegex(action, r"@[0-9a-f]{40}$", "C8：action 必须按 SHA pin：%s" % action)
        for unsafe in ("pull_request.title", "pull_request.body", "pull_request.head.ref"):
            self.assertNotIn(unsafe, text, "C8：不得把事件字段插入 run:（命令注入）")


class C9PublicNoCiTest(unittest.TestCase):
    @unittest.skipUnless(os.environ.get("PUBLIC_REBUILT") == "1",
                         "public 仓重建（Step 8）后验证：设 PUBLIC_REBUILT=1 重跑")
    def test_c9_public_no_ci(self):
        """C9：public 仓文件树不含 .github/workflows/（网络不可用 SKIP）。"""
        tree = gh_api("repos/%s/git/trees/main?recursive=1" % PUBLIC_REPO)
        paths = [item.get("path", "") for item in tree.get("tree", [])]
        self.assertTrue(paths, "C9：远端树不应为空")
        bad = [path for path in paths if path.startswith(".github/workflows/")]
        self.assertEqual(bad, [], "C9：public 仓不得有 .github/workflows/：%r" % bad[:3])


class C10PublicNoDocsTest(unittest.TestCase):
    @unittest.skipUnless(os.environ.get("PUBLIC_REBUILT") == "1",
                         "public 仓重建（Step 8）后验证：设 PUBLIC_REBUILT=1 重跑")
    def test_c10_public_no_docs(self):
        """C10：public 仓文件树不含 docs/（网络不可用 SKIP）。"""
        tree = gh_api("repos/%s/git/trees/main?recursive=1" % PUBLIC_REPO)
        paths = [item.get("path", "") for item in tree.get("tree", [])]
        bad = [path for path in paths if path.startswith("docs/")]
        self.assertEqual(bad, [], "C10：public 仓不得有 docs/：%r" % bad[:3])


class C11TestsNoDocsTest(unittest.TestCase):
    FILES = (
        "tests/test_a19_accept_hash.py",
        "tests/test_docs_architect.py",
        "tests/test_process_gates.py",
        "tests/test_v6_3_0_board_discovery.py",
    )
    CASES = (
        ("tests/test_a19_accept_hash.py", "test_a19_acceptance_marks_hash_stable"),
        ("tests/test_docs_architect.py", "test_c6_migration_and_docs"),
        ("tests/test_docs_architect.py", "test_c7_self_audit"),
        ("tests/test_docs_architect.py", "test_c10_issue_record"),
        ("tests/test_docs_architect.py", "test_c11_test_report"),
        ("tests/test_docs_architect.py", "test_c4_versions"),
        ("tests/test_docs_architect.py", "test_c8_links"),
        ("tests/test_docs_architect.py", "test_c5_gates_and_migration_points"),
        ("tests/test_process_gates.py", "test_c8_entry_inventory"),
        ("tests/test_process_gates.py", "test_c9_p_c_number_isolation"),
        ("tests/test_process_gates.py", "test_a19_sign_hash_scope"),
        ("tests/test_process_gates.py", "test_c3_analysis_deliverable"),
        ("tests/test_process_gates.py", "test_c4_visual_report"),
        ("tests/test_process_gates.py", "test_c10_commit_order"),
        ("tests/test_process_gates.py", "test_c5_ci_pin"),
        ("tests/test_v6_3_0_board_discovery.py", "test_c11_term_unify"),
        ("tests/test_v6_3_0_board_discovery.py", "test_c17_version_docs"),
        ("tests/test_v6_2_1_process.py", "test_c6_remediation_version"),
        ("tests/test_text_quality.py", "test_c4_check_text"),
    )
    REAL_DOC_MARKERS = (
        "2026-11-19-contract-gates-and-concision",
        "2026-12-08-docs-ia-audit",
        "2026-12-08-test-report",
        "2026-11-27-test-server-branch-strategy",
        "2026-11-25-test-report",
    )

    def test_c11_tests_no_docs(self):
        """C11：4 个测试文件不再读真实 docs/（无 ROOT/docs 依赖、无真实报告/契约路径）；改造用例仍在。"""
        for rel in self.FILES:
            text = (ROOT / rel).read_text(encoding="utf-8")
            for marker in self.REAL_DOC_MARKERS:
                self.assertNotIn(marker, text, "C11：%s 仍引用真实 docs 产物 %r" % (rel, marker))
            self.assertNotRegex(text, r'ROOT\s*/\s*"docs"', "C11：%s 仍以 ROOT/docs 读真实过程记录" % rel)
        for rel, case in self.CASES:
            text = (ROOT / rel).read_text(encoding="utf-8")
            self.assertIn("def %s(" % case, text, "C11：%s 的改造用例 %s 不得被删除" % (rel, case))


def skill_version() -> str:
    """C5（2026-12-18 P1 闸门判据修复）：版本期望值从 SKILL frontmatter 动态读。

    硬编码 `8.0.0` 让每次升版本都要改测试（issue 同源缺陷）；单一事实源是
    `ship-it/SKILL.md` 的 frontmatter，其余三处必须与之相等。
    """
    text = (ROOT / "ship-it" / "SKILL.md").read_text(encoding="utf-8")
    match = re.search(r"(?m)^version:\s*(\d+\.\d+\.\d+)\s*$", text)
    if match is None:
        raise AssertionError("ship-it/SKILL.md frontmatter 缺 version 字段")
    return match.group(1)


class C12Version700Test(unittest.TestCase):
    def test_c12_version_700(self):
        """C12：SKILL / 两份 CHANGELOG / README 两处均等于 frontmatter version；SKILL 正文当前版本引用同步。"""
        version = skill_version()
        skill = (ROOT / "ship-it" / "SKILL.md").read_text(encoding="utf-8")
        self.assertRegex(skill, r"(?m)^version:\s*" + re.escape(version) + r"\s*$",
                         "C12：SKILL frontmatter 必须 %s" % version)
        self.assertIn("当前 v" + version, skill, "C12：SKILL 正文版本引用必须同步为 v%s" % version)
        self.assertRegex((ROOT / "ship-it" / "CHANGELOG.md").read_text(encoding="utf-8"),
                         r"(?m)^##\s*" + re.escape(version), "C12：ship-it/CHANGELOG 顶部必须 %s" % version)
        self.assertRegex((ROOT / "CHANGELOG.md").read_text(encoding="utf-8"),
                         r"(?m)^##\s*" + re.escape(version), "C12：根 CHANGELOG 顶部必须 %s" % version)
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertGreaterEqual(readme.count(version), 2, "C12：README 两处版本必须 %s" % version)


class C13ChangelogSingleTest(unittest.TestCase):
    def test_c13_changelog_single(self):
        """C13：两份 CHANGELOG 顶部 = frontmatter version，且保留 7.0.0 历史段；措辞「整合重构」；无禁用措辞。"""
        version = skill_version()
        for rel in ("ship-it/CHANGELOG.md", "CHANGELOG.md"):
            text = (ROOT / rel).read_text(encoding="utf-8")
            headings = re.findall(r"(?m)^##\s*(\d+\.\d+\.\d+)", text)
            self.assertGreaterEqual(len(headings), 2,
                                    "C13：%s 至少要有顶部条目 + 7.0.0 历史段，实际 %r" % (rel, headings))
            self.assertEqual(headings[0], version,
                             "C13：%s 顶部必须是 frontmatter 版本 %s，实际 %r" % (rel, version, headings))
            self.assertIn("7.0.0", headings,
                          "C13：%s 必须保留 7.0.0 历史段，实际 %r" % (rel, headings))
            self.assertIn("整合重构", text, "C13：%s 必须保留「整合重构」措辞（7.0.0 历史段）" % rel)
            for banned in ("清理", "噪音", "历史记录", "删除记录"):
                self.assertNotIn(banned, text, "C13：%s 不得出现「%s」" % (rel, banned))


class C14ReadmeTest(unittest.TestCase):
    def test_c14_readme_clean(self):
        """C14：README 无 docs/README.md 与 docs/manifest.yaml 引用；无「开发记录」「过程记录」表述；版本两处。"""
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        for banned in ("docs/README.md", "docs/manifest.yaml", "开发记录", "过程记录"):
            self.assertNotIn(banned, readme, "C14：README 不得出现 %r" % banned)
        version = skill_version()
        self.assertGreaterEqual(readme.count(version), 2,
                                "C14：README 两处版本引用必须保留（%s）" % version)


class C15PublicOrphanTest(unittest.TestCase):
    @unittest.skipUnless(os.environ.get("PUBLIC_REBUILT") == "1",
                         "public 仓重建（Step 8）后验证：设 PUBLIC_REBUILT=1 重跑")
    def test_c15_public_orphan(self):
        """C15：public 仓 main 为单个 root commit；文件树只含产品（无 docs/、无 .github/workflows/）。"""
        commits = gh_api("repos/%s/commits?per_page=2" % PUBLIC_REPO)
        self.assertEqual(len(commits), 1, "C15：public 仓 main 必须只有 1 个 commit，实际 %d" % len(commits))
        tree = gh_api("repos/%s/git/trees/main?recursive=1" % PUBLIC_REPO)
        paths = [item.get("path", "") for item in tree.get("tree", [])]
        self.assertIn("ship-it/SKILL.md", paths, "C15：public 仓必须含产品文件")
        for prefix in ("docs/", ".github/workflows/"):
            bad = [path for path in paths if path.startswith(prefix)]
            self.assertEqual(bad, [], "C15：public 仓不得含 %s：%r" % (prefix, bad[:3]))


class C16LocalCheckTest(unittest.TestCase):
    def test_c16_local_check_intact(self):
        """C16：local_check.py 保留完整闸门（10 项 CI 静态检查 + check_spec --git-check / check_docs / scan_docs / 全量套件）。"""
        text = (SCRIPTS / "local_check.py").read_text(encoding="utf-8")
        for token in ("check_spec", "--git-check", "check_text", "check_docs", "scan_docs", "tests.run_suite"):
            self.assertIn(token, text, "C16：local_check.py 缺 %s" % token)
        for token in ("check_quality", "check_terms", "compileall", "node --check"):
            self.assertIn(token, text, "C16：local_check.py 缺 CI 项 %s" % token)
        self.assertGreaterEqual(text.count("check_board"), 2, "C16：local_check.py 必须保留 check_board 两跑")


if __name__ == "__main__":
    unittest.main(verbosity=2)
