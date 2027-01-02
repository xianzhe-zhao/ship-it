# -*- coding: utf-8 -*-
"""docs-architect skill 契约测试（C1–C13）。

契约：docs/specs/2026-12-08-docs-architect-skill.md
"""

from __future__ import annotations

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
SKILL = ROOT / "docs-architect" / "SKILL.md"
SCAN = ROOT / "docs-architect" / "scripts" / "scan_docs.py"
FIXTURE = ROOT / "tests" / "support" / "fixture_docs"
TMP_ROOT = ROOT / "tmp" / "test-docs-architect"


def run_scan(*args, cwd=None):
    env = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"}
    return subprocess.run(
        [sys.executable, str(SCAN)] + list(args),
        cwd=str(cwd or ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
    )


class DocsArchitectTest(unittest.TestCase):
    def setUp(self):
        TMP_ROOT.mkdir(parents=True, exist_ok=True)
        self.work = Path(tempfile.mkdtemp(prefix="case-", dir=str(TMP_ROOT)))
        self.copy = self.work / "proj"
        shutil.copytree(FIXTURE, self.copy)

    def tearDown(self):
        shutil.rmtree(self.work, ignore_errors=True)

    def inventory(self):
        return run_scan("inventory", "--root", str(self.copy), "--out", "docs/manifest.yaml")

    # C1 骨架与内容
    def test_c1_skill_structure(self):
        self.assertTrue(SKILL.is_file())
        text = SKILL.read_text(encoding="utf-8")
        self.assertIn("name: docs-architect", text)
        self.assertIn("version: 1.0.0", text)
        for step in ("采集盘点", "现状 IA", "问题清单", "归属与规范性", "agent 友好度",
                     "接口化与 token 预算", "可移植性", "六件套交付"):
            self.assertIn(step, text)
        for phrase in ("只读诊断", "不改代码", "不写 spec", "不碰看板", "凭据不入文档"):
            self.assertIn(phrase, text)
        self.assertEqual(len(list((ROOT / "docs-architect" / "references").glob("*.md"))), 3)
        self.assertEqual(len(list((ROOT / "docs-architect" / "templates").glob("*"))), 6)

    # C2 inventory 字段与重复
    def test_c2_inventory_fields(self):
        proc = self.inventory()
        self.assertEqual(proc.returncode, 0, proc.stderr)
        data = json.loads((self.copy / "docs" / "manifest.yaml").read_text(encoding="utf-8"))
        self.assertEqual(data["version"], 1)
        fields = {"id", "path", "bytes", "lines", "headings", "frontmatter", "links",
                  "inbound", "orphan", "sha256", "mtime"}
        for doc in data["docs"]:
            self.assertTrue(fields <= set(doc), doc["path"])
        self.assertTrue(any(group["paths"] == ["docs/dup1.md", "docs/dup2.md"] for group in data["duplicates"]))

    # C2 check 正负向
    @unittest.skipUnless(os.name == "nt", "junction 用例仅 Windows")
    def test_c2_junction_not_followed(self):
        outside = Path(tempfile.mkdtemp(prefix="outside-link-"))
        (outside / "secret.md").write_text("# secret\n", encoding="utf-8")
        link = self.copy / "docs" / "link"
        try:
            subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(outside)],
                           check=True, capture_output=True, text=True)
            self.assertEqual(self.inventory().returncode, 0)
            data = json.loads((self.copy / "docs" / "manifest.yaml").read_text(encoding="utf-8"))
            paths = [doc["path"] for doc in data["docs"]]
            self.assertNotIn("docs/link/secret.md", paths, "不得跟随 junction 读取 root 外文件")
            self.assertTrue(any("跳过链接" in item for item in data["warnings"]), data["warnings"])
        finally:
            if link.exists():
                os.rmdir(link)
            shutil.rmtree(outside, ignore_errors=True)

    @unittest.skipUnless(os.name == "nt", "junction 用例仅 Windows")
    def test_c2_docs_root_junction_not_followed(self):
        outside = Path(tempfile.mkdtemp(prefix="outside-docs-"))
        shutil.copytree(self.copy / "docs", outside / "docs")
        shutil.rmtree(self.copy / "docs")
        link = self.copy / "docs"
        try:
            subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(outside / "docs")],
                           check=True, capture_output=True, text=True)
            proc = run_scan("inventory", "--root", str(self.copy), "--out", "manifest.json")
            self.assertEqual(proc.returncode, 0, proc.stderr)
            data = json.loads((self.copy / "manifest.json").read_text(encoding="utf-8"))
            paths = [doc["path"] for doc in data.get("docs", [])]
            self.assertNotIn("docs/a.md", paths, "docs 根为 junction 时不得跟随")
            self.assertTrue(any("跳过链接目录：docs" in item for item in data.get("warnings", [])), data.get("warnings"))
        finally:
            if link.exists():
                os.rmdir(link)
            shutil.rmtree(outside, ignore_errors=True)

    def test_c2_check_negative_paths(self):
        (self.copy / "docs" / "dup2.md").unlink()
        (self.copy / "docs" / "dup1.md").unlink()
        (self.copy / "docs" / "orphan.md").unlink()
        self.assertEqual(self.inventory().returncode, 0)
        self.assertEqual(run_scan("check", "--root", str(self.copy), "--manifest", "docs/manifest.yaml").returncode, 0)
        (self.copy / "docs" / "orphan2.md").write_text("# 孤儿\n\n无入链。\n", encoding="utf-8")
        self.inventory()
        orphan_proc = run_scan("check", "--root", str(self.copy), "--manifest", "docs/manifest.yaml")
        self.assertEqual(orphan_proc.returncode, 1)
        self.assertIn("孤儿（无入链）", orphan_proc.stdout)
        (self.copy / "docs" / "orphan2.md").unlink()
        self.inventory()
        (self.copy / "docs" / "c.md").write_text("# C\n\n[坏链](missing.md)\n", encoding="utf-8")
        self.assertEqual(run_scan("check", "--root", str(self.copy), "--manifest", "docs/manifest.yaml").returncode, 1)
        (self.copy / "docs" / "c.md").unlink()
        (self.copy / "docs" / "extra.md").write_text("# Extra\n", encoding="utf-8")
        self.assertEqual(run_scan("check", "--root", str(self.copy), "--manifest", "docs/manifest.yaml").returncode, 1)
        (self.copy / "docs" / "manifest.yaml").write_text("{bad json", encoding="utf-8")
        self.assertEqual(run_scan("check", "--root", str(self.copy), "--manifest", "docs/manifest.yaml").returncode, 1)
        outside = Path(tempfile.mkdtemp(prefix="outside-"))
        try:
            self.assertEqual(run_scan("check", "--root", str(outside)).returncode, 2)
        finally:
            shutil.rmtree(outside, ignore_errors=True)

    # C3 多 skill 分发
    def test_c3_multi_skill_distribution(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("docs-architect", readme)
        self.assertIn("ship-it", readme)
        self.assertIn("Skills 清单", readme)
        self.assertIn("Get-ChildItem", (ROOT / "build.ps1").read_text(encoding="utf-8"))
        self.assertIn("SKILL.md", (ROOT / "build.sh").read_text(encoding="utf-8"))
        self.assertIn("version", (ROOT / "update.ps1").read_text(encoding="utf-8"))
        self.assertIn("version", (ROOT / "update.sh").read_text(encoding="utf-8"))

    # C4 版本
    def test_c4_version_mismatch_negative(self):
        root = self.work / "verproj"
        (root / "ship-it").mkdir(parents=True)
        (root / "docs-architect").mkdir(parents=True)
        (root / "ship-it" / "SKILL.md").write_text("---\nname: ship-it\nversion: 9.9.9\n---\n", encoding="utf-8")
        (root / "ship-it" / "CHANGELOG.md").write_text("## 6.0.0（2026-12-08）\n", encoding="utf-8")
        (root / "CHANGELOG.md").write_text("## 6.0.0（2026-12-08）\n", encoding="utf-8")
        (root / "docs-architect" / "SKILL.md").write_text("---\nname: docs-architect\nversion: 1.0.0\n---\n", encoding="utf-8")
        (root / "docs-architect" / "CHANGELOG.md").write_text("## 2.0.0（2026-12-08）\n", encoding="utf-8")
        proc = subprocess.run([sys.executable, str(ROOT / "ship-it" / "scripts" / "check_docs.py"), "--root", str(root)],
                              capture_output=True, text=True, encoding="utf-8", errors="replace")
        self.assertNotEqual(proc.returncode, 0)
        output = proc.stdout + proc.stderr
        self.assertIn("ship-it 版本三处不一致", output)
        self.assertIn("docs-architect 版本不一致", output)

    def test_c4_versions(self):
        ship_skill = (ROOT / "ship-it" / "SKILL.md").read_text(encoding="utf-8")
        version = re.search(r"^version:\s*(\d+\.\d+\.\d+)", ship_skill, re.M).group(1)
        self.assertIn("## " + version, (ROOT / "CHANGELOG.md").read_text(encoding="utf-8"))
        self.assertIn("## " + version, (ROOT / "ship-it" / "CHANGELOG.md").read_text(encoding="utf-8"))
        self.assertIn("version: 1.0.0", SKILL.read_text(encoding="utf-8"))
        self.assertIn("## 1.0.0", (ROOT / "docs-architect" / "CHANGELOG.md").read_text(encoding="utf-8"))
        proc = subprocess.run([sys.executable, str(ROOT / "ship-it" / "scripts" / "check_docs.py"), "--root", "."],
                              cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8", errors="replace")
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)

    # C5 门禁注册与迁移点
    @unittest.skipUnless((ROOT / ".github").is_dir(), "发布仓无 .github/，跳过 CI 文件校验（v8.0.1 C2）")
    def test_c5_gates_and_migration_points(self):
        """C5：docs-architect 注册在门禁与迁移点。

        v7.0.0 C8/C16 改向：dev CI 只跑 10 项静态检查（不含 scan_docs），
        scan_docs 保留在本地 `local_check.py` 完整闸门里。
        """
        self.assertIn("docs-architect/SKILL.md", (ROOT / "ship-it" / "scripts" / "check_text.py").read_text(encoding="utf-8"))
        docs_py = (ROOT / "ship-it" / "scripts" / "check_docs.py").read_text(encoding="utf-8")
        self.assertIn("docs-architect/SKILL.md", docs_py)
        self.assertIn("docs-architect/CHANGELOG.md", docs_py)
        # B-114（2026-12-25）：run_suite 的 SUITES 改为自动发现，源码里不再有字面量。
        # 断言改成「行为」——该模块是否真的被收录，而不是「源码里有没有这个字符串」。
        from tests.run_suite import SUITES
        self.assertIn("tests.test_docs_architect", SUITES,
                      "C5：docs-architect 用例必须被 run_suite 收录")
        local_check = (ROOT / "ship-it" / "scripts" / "local_check.py").read_text(encoding="utf-8")
        self.assertIn("scan_docs", local_check, "C5：scan_docs 必须注册在 local_check.py（C16 完整闸门）")
        workflow = (ROOT / ".github" / "workflows" / "ship-it-gates.yml").read_text(encoding="utf-8")
        self.assertNotIn("scan_docs", workflow, "C8：dev CI 不跑 scan_docs（只 10 项静态检查）")
        for rel in ("check_roles.py", "check_docs.py", "local_check.py", "pre_commit_check.py"):
            self.assertIn("docs/specs", (ROOT / "ship-it" / "scripts" / rel).read_text(encoding="utf-8"))

    # C5 残留检查：兼容点必须带 # legacy-layout 标记
    @unittest.skipUnless((ROOT / ".github").is_dir(), "发布仓无 .github/，跳过 CI 文件校验（v8.0.1 C2）")
    def test_c5_legacy_allowlist_marked(self):
        files = [ROOT / "ship-it" / "scripts" / name for name in
                 ("check_roles.py", "check_spec.py", "check_terms.py", "check_writes_before_sign.py",
                  "local_check.py", "pre_commit_check.py")]
        files.append(ROOT / ".github" / "workflows" / "ship-it-gates.yml")
        marked = 0
        for path in files:
            for line in path.read_text(encoding="utf-8").splitlines():
                if "ship-it/docs" not in line:
                    continue
                if "# legacy-layout" in line:
                    marked += 1
                elif line.strip().startswith(("#", "python ")) or "help=" in line or '"""' in line:
                    continue
                else:
                    self.fail("未标记的兼容路径：%s：%s" % (path.name, line.strip()))
        self.assertGreaterEqual(marked, 8, "兼容点应带 # legacy-layout 标记")

    # C6 目录迁移与文档重构
    def test_c6_migration_and_docs(self):
        """C6：新布局为独立 docs-architect/ 目录（旧 ship-it/docs/ 不得回退），产品资产齐全。

        v7.0.0 C11：去掉对真实 docs/ 过程记录的依赖（specs 数量 / 某报告存在 / manifest 收录），
        改断言产品资产：SKILL / CHANGELOG / 扫描脚本 / references / templates。
        """
        self.assertFalse((ROOT / "ship-it" / "docs").exists(), "旧 ship-it/docs/ 布局不得回退")
        for rel in ("docs-architect/SKILL.md", "docs-architect/CHANGELOG.md",
                    "docs-architect/scripts/scan_docs.py"):
            self.assertTrue((ROOT / rel).is_file(), "产品资产缺失：%s" % rel)
        self.assertGreaterEqual(len(list((ROOT / "docs-architect" / "references").glob("*.md"))), 3)
        self.assertGreaterEqual(len(list((ROOT / "docs-architect" / "templates").glob("*"))), 6)

    # C7 自审报告
    def test_c7_self_audit(self):
        """C7：六件套交付结构写进 SKILL，且模板资产可用（v7.0.0 C11：不再依赖当轮自审报告）。"""
        text = SKILL.read_text(encoding="utf-8")
        for token in ("采集盘点", "现状 IA", "问题清单", "归属与规范性", "agent 友好度",
                      "接口化与 token 预算", "可移植性", "六件套交付"):
            self.assertIn(token, text, "C7：SKILL 缺六件套结构：%s" % token)
        self.assertTrue(list((ROOT / "docs-architect" / "templates").glob("*")), "C7：templates 不得为空")

    # C8 链接
    def test_c8_links(self):
        """C8：inventory 后 check 通过（在 fixture 项目内跑，不依赖真实 docs/）。"""
        for name in ("dup1.md", "dup2.md", "orphan.md"):
            path = self.copy / "docs" / name
            if path.exists():
                path.unlink()
        self.assertEqual(self.inventory().returncode, 0, "C8：inventory 应成功")
        proc = run_scan("check", "--root", str(self.copy), "--manifest", "docs/manifest.yaml")
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)

    # C9 边界与安全
    def test_c9_boundary(self):
        text = SKILL.read_text(encoding="utf-8")
        for phrase in ("只读诊断", "不改代码", "不写 spec", "不碰看板", "凭据不入文档"):
            self.assertIn(phrase, text)
        for banned in ("gh pr merge", "代合并"):
            self.assertNotIn(banned, text)
        scan = SCAN.read_text(encoding="utf-8")
        for net in ("requests", "urllib.request", "http.client", "socket"):
            self.assertNotIn(net, scan)

    # C10 issue 记录
    def test_c10_issue_record(self):
        """C10：docs-architect 版本单一事实源（SKILL frontmatter ↔ CHANGELOG 顶部一致）。"""
        skill_text = SKILL.read_text(encoding="utf-8")
        version = re.search(r"^version:\s*(\d+\.\d+\.\d+)", skill_text, re.M).group(1)
        changelog = (ROOT / "docs-architect" / "CHANGELOG.md").read_text(encoding="utf-8")
        self.assertIn("## " + version, changelog, "C10：CHANGELOG 顶部必须与 SKILL 版本一致")

    # C11 测试报告
    def test_c11_test_report(self):
        """C11：docs-architect 契约用例已注册进套件（测试文件存在且 run_suite 收录）。"""
        self.assertTrue((ROOT / "tests" / "test_docs_architect.py").is_file())
        # B-114（2026-12-25）：断言行为而非源码字面量（SUITES 已改自动发现）
        from tests.run_suite import SUITES
        self.assertIn("tests.test_docs_architect", SUITES,
                      "C11：docs-architect 用例必须被 run_suite 收录")

    # C12 只保留 AGENTS.md
    def test_c12_agents_md_only(self):
        live = ["ship-it/SKILL.md", "ship-it/references/project-adaptation.md",
                "ship-it/references/self-check.md", "ship-it/references/team-mode.md",
                "README.md", "ship-it/scripts/check_writes_before_sign.py"]
        for rel in live:
            text = (ROOT / rel).read_text(encoding="utf-8")
            self.assertNotIn("CLAUDE.md", text, rel)
        self.assertNotIn("CLAUDE.md", SKILL.read_text(encoding="utf-8"))
        for path in ROOT.rglob("CLAUDE.md"):
            self.fail("不应存在 CLAUDE.md：%s" % path)

    # C13 token 预算
    def test_c13_token_budget(self):
        lines = SKILL.read_text(encoding="utf-8").splitlines()
        self.assertLessEqual(len(lines), 320)
        for ref in (ROOT / "docs-architect" / "references").glob("*.md"):
            self.assertLessEqual(len(ref.read_text(encoding="utf-8").splitlines()), 200, ref.name)
        text = SKILL.read_text(encoding="utf-8")
        self.assertNotIn("# 根入口模板", text)


if __name__ == "__main__":
    unittest.main()
