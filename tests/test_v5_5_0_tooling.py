#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v5.5.0 契约派生测试（脚本闸门类条款）。

契约：ship-it/docs/specs/2026-12-04-board-hub-tooling.md
命名带条款号：test_c4_*（版本单一事实源收尾）、test_c6_*（产出物一致性校验，实现后补）。

C4 背景（修正 issue #43 前提）：EXPECTED_VERSION 动态读 SKILL.md frontmatter 已在
v5.2.1 可靠性契约落地（tests/test_v5_2_1_reliability.py C2 三条用例）；本轮收尾 =
删冗余版本字面量（哨兵化）+ 钉住「源码无字面量」与「动态跟随」两个行为。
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
SCRIPTS = ROOT / "ship-it" / "scripts"


def run_py(script: Path, args, cwd=None) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(script), *[str(a) for a in args]],
        cwd=str(cwd or ROOT), text=True, encoding="utf-8", errors="replace",
        capture_output=True, timeout=180,
    )


def make_fixture(root: Path, skill_version: str, changelog_version: str) -> None:
    """最小仓库骨架：check_docs 的 SCAN_FILES 全部就位，版本可分别控制。"""
    (root / "ship-it" / "references").mkdir(parents=True, exist_ok=True)
    (root / "ship-it" / "docs" / "specs").mkdir(parents=True, exist_ok=True)
    (root / "docs").mkdir(parents=True, exist_ok=True)
    (root / "ship-it" / "SKILL.md").write_text(
        "---\nname: ship-it\ndescription: d\nversion: %s\n---\n\n# ship-it\n" % skill_version,
        encoding="utf-8")
    (root / "README.md").write_text("# demo\n", encoding="utf-8")
    (root / "ship-it" / "references" / "spec-template.md").write_text("# t\n", encoding="utf-8")
    (root / "ship-it" / "references" / "team-mode.md").write_text("# t\n", encoding="utf-8")
    (root / "ship-it" / "docs" / "specs" / "2026-12-05-t.md").write_text(
        "---\nstatus: accepted\n---\n\n# t\n", encoding="utf-8")
    (root / "ship-it" / "CHANGELOG.md").write_text(
        "# Changelog\n\n## %s（2026-12-05）\n\n测试版本区块。\n" % changelog_version, encoding="utf-8")
    (root / "CHANGELOG.md").write_text(
        "# 更新记录\n\n## %s（2026-12-05）\n\n测试版本区块。\n" % changelog_version, encoding="utf-8")
    (root / "docs" / "deploy-runbook.md").write_text("# runbook\n", encoding="utf-8")


class C4VersionSingleSourceTest(unittest.TestCase):
    """C4：版本号单一事实源收尾——哨兵化 + 动态跟随 + fail closed 不回归。"""

    def test_c4_no_version_literal_in_check_docs(self) -> None:
        text = (SCRIPTS / "check_docs.py").read_text(encoding="utf-8")
        hits = re.findall(r"EXPECTED_VERSION\s*=\s*[\"']\d", text)
        self.assertEqual(hits, [], "C4：check_docs.py 不得再出现 EXPECTED_VERSION = 引号包版本号 的硬编码")
        self.assertIn("EXPECTED_VERSION = None", text, "C4：常量应为 None 哨兵（动态赋值前使用即 fail closed）")

    def test_c4_dynamic_follows_skill_fixture(self) -> None:
        """三处同为 9.9.9 → 无版本矛盾（证明期望值跟随 SKILL.md 而非写死常量）；
        SKILL 改 8.8.8 → 必须报版本矛盾（证明判定基准真的动态取自 SKILL.md）。"""
        with tempfile.TemporaryDirectory(prefix="shipit-c4-") as d:
            root = Path(d)
            make_fixture(root, skill_version="9.9.9", changelog_version="9.9.9")
            r1 = run_py(SCRIPTS / "check_docs.py", ["--root", "."], cwd=root)
            out1 = r1.stdout + r1.stderr
            self.assertNotIn("版本三处不一致", out1,
                             "C4：fixture 三处一致（9.9.9）不应报不一致；若报，说明期望值仍是写死的旧常量\n%s" % out1[-800:])
            self.assertNotIn("版本三处必须均为", out1, "C4：同上，不应要求等于某个写死版本\n%s" % out1[-800:])
            make_fixture(root, skill_version="8.8.8", changelog_version="9.9.9")
            r2 = run_py(SCRIPTS / "check_docs.py", ["--root", "."], cwd=root)
            out2 = r2.stdout + r2.stderr
            self.assertIn("版本三处", out2,
                          "C4：SKILL.md(8.8.8) 与 CHANGELOG(9.9.9) 不一致时必须判红\n%s" % out2[-800:])

    def test_c4_fail_closed_still_holds(self) -> None:
        """既有 fail-closed 行为不回归：SKILL.md 缺失 → 退出码非 0。"""
        with tempfile.TemporaryDirectory(prefix="shipit-c4-fc-") as d:
            r = run_py(SCRIPTS / "check_docs.py", ["--root", "."], cwd=Path(d))
            self.assertNotEqual(r.returncode, 0, "C4：SKILL.md 缺失必须 fail closed")

    def test_c4_current_repo_green(self) -> None:
        """本仓库当前状态 check_docs 必须绿（动态读 5.4.2 生效）。"""
        r = run_py(SCRIPTS / "check_docs.py", ["--root", "."])
        self.assertEqual(r.returncode, 0,
                         "C4：本仓库 check_docs 应 PASS，实际 exit %d\n%s" % (r.returncode, (r.stdout + r.stderr)[-800:]))


@unittest.skipUnless((ROOT / "docs").is_dir(), "发布仓无 docs/，跳过真实 spec 用例（v7.0.0 C11）")
class C6AnalysisScopeTest(unittest.TestCase):
    """C6：方案分析产出物的 issue 编号集合必须与 §1 范围清单一致（issue #45）。

    fixture 方式：把本轮真实 spec + 分析产出物拷进临时根（spec 改回 draft），
    正向 = 原样必须绿（自举）；负向 = 产出物多写/漏写编号必须红。
    """

    SPEC_REL = "docs/specs/2026-12-04-board-hub-tooling.md"
    ART_REL = "docs/reviews/2026-12-04-v550-analysis.html"

    def make_fixture(self, mutate_art=None, mutate_spec=None):
        tmp = tempfile.TemporaryDirectory(prefix="shipit-c6-")
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        (root / "ship-it" / "docs" / "specs").mkdir(parents=True)
        (root / "docs" / "specs").mkdir(parents=True, exist_ok=True)
        (root / "docs" / "reviews").mkdir(parents=True)
        spec_text = (ROOT / self.SPEC_REL).read_text(encoding="utf-8").replace(
            "status: signed", "status: draft", 1)
        if mutate_spec:
            spec_text = mutate_spec(spec_text)
        (root / self.SPEC_REL).write_text(spec_text, encoding="utf-8")
        art_text = (ROOT / self.ART_REL).read_text(encoding="utf-8")
        if mutate_art:
            art_text = mutate_art(art_text)
        (root / self.ART_REL).write_text(art_text, encoding="utf-8")
        return root

    def run_draft(self, root):
        return run_py(SCRIPTS / "check_spec.py", [self.SPEC_REL, "--stage", "draft"], cwd=root)

    def test_c6_real_pair_bootstraps_green(self) -> None:
        root = self.make_fixture()
        r = self.run_draft(root)
        self.assertEqual(r.returncode, 0,
                         "C6 自举：本轮契约与产出物应全绿\n%s" % (r.stdout + r.stderr)[-800:])

    def test_c6_extra_issue_in_artifact_is_red(self) -> None:
        root = self.make_fixture(
            mutate_art=lambda t: t.replace("需求清单（10 条，一条不漏）",
                                           "需求清单（10 条 + 范围外 #777）"))
        r = self.run_draft(root)
        self.assertEqual(r.returncode, 1, "C6：产出物多出范围外编号必须判红")
        out = r.stdout + r.stderr
        self.assertIn("多出", out)
        self.assertIn("#777", out)

    def test_c6_missing_issue_in_artifact_is_red(self) -> None:
        root = self.make_fixture(
            mutate_art=lambda t: t.replace("#25", "issue 25"))   # 全局替换：树/卡片/表格里都有
        r = self.run_draft(root)
        self.assertEqual(r.returncode, 1, "C6：产出物漏写范围内编号必须判红")
        out = r.stdout + r.stderr
        self.assertIn("缺", out)
        self.assertIn("#25", out)

    def test_c6_style_block_not_scanned(self) -> None:
        """CSS 十六进制色值在 <style> 里不得被当成 issue 编号（剥离后再比对）。"""
        root = self.make_fixture(
            mutate_art=lambda t: t.replace("</style>", "  .probe { color: #123456; }\n</style>", 1))
        r = self.run_draft(root)
        out = r.stdout + r.stderr
        self.assertNotIn("#123456", out, "C6：<style> 内的色值不得进入编号比对")
        self.assertEqual(r.returncode, 0, "C6：仅 style 内出现数字串时应保持绿\n%s" % out[-800:])


class C5SkillBudgetTest(unittest.TestCase):
    """C5：SKILL.md 行数预算治理（拆分下沉，issue #44）。"""

    SKILL = ROOT / "ship-it" / "SKILL.md"
    CLARIFICATION = ROOT / "ship-it" / "references" / "clarification.md"

    def test_c5_line_budget(self) -> None:
        lines = self.SKILL.read_text(encoding="utf-8").splitlines()
        self.assertLessEqual(len(lines), 380,
                             "C5：SKILL.md 应 ≤380 行（上限 400 − 20 预算），实际 %d" % len(lines))

    def test_c5_limit_constants_unchanged(self) -> None:
        text = (SCRIPTS / "check_text.py").read_text(encoding="utf-8")
        self.assertIn('"ship-it/SKILL.md": 400', text, "C5：check_text 行数上限保持 400 不动")

    def test_c5_sunk_sections_greppable(self) -> None:
        """语义零丢失：下沉的每个小节标题与关键句可在 clarification.md grep 到。"""
        self.assertTrue(self.CLARIFICATION.is_file(), "C5：references/clarification.md 必须存在")
        text = self.CLARIFICATION.read_text(encoding="utf-8")
        for phrase in ("五问门槛", "范围锁定", "草稿复核", "追问纪律", "决策包",
                       "四零件检查单", "现有能力盘点", "三选一决策", "入口清单",
                       "hash_scope", "docs-only", "中途变更三分流", "冻结已通过",
                       "作废判定", "重新立项", "mini-spec", "纯文档/流程改动", "目标管理"):
            self.assertIn(phrase, text, "C5：下沉细则缺「%s」（语义零丢失）" % phrase)

    def test_c5_core_sections_stay_in_skill(self) -> None:
        """铁律 / 9 步总览表 / 两条红线 / 签约提醒原文不下沉。"""
        skill = self.SKILL.read_text(encoding="utf-8")
        for phrase in ("## 0. 铁律（违反即停）", "## 流程总览", "## 反偷懒红线（不可自判）",
                       "## 反越权红线（不可自判）", "签约提醒（原样发送", "严格等于“签约”才写签约块"):
            self.assertIn(phrase, skill, "C5：%s 必须留在 SKILL.md 正文" % phrase)


@unittest.skipUnless(shutil.which("git"), "需要 git 命令")
class C3MemoryGovernanceTest(unittest.TestCase):
    """C3：记忆库治理——解除跟踪 + gitignore + runbook 注明（issue #42/#48）。

    归档侧（knowledge-base 40-Archive/ship-it/dsh-project-memory/2026-12-04/）由用户
    human 验收核对（A3）；本用例只钉仓库侧可机器查的部分。
    """

    def test_c3_untracked_and_ignored(self) -> None:
        r = subprocess.run(["git", "ls-files", ".dsh-project-memory"], cwd=str(ROOT),
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
        self.assertEqual(r.returncode, 0)
        self.assertEqual(r.stdout.strip(), "", "C3：.dsh-project-memory 不得再被 git 跟踪")
        gitignore = (ROOT / ".gitignore").read_text(encoding="utf-8")
        self.assertIn(".dsh-project-memory/", gitignore, "C3：根 .gitignore 必须含 .dsh-project-memory/")

    @unittest.skipUnless((ROOT / "docs").is_dir(), "发布仓无 docs/，跳过 runbook 用例（v7.0.0 C11）")
    def test_c3_runbook_documents_memory_dir(self) -> None:
        runbook = (ROOT / "docs" / "deploy-runbook.md").read_text(encoding="utf-8")
        self.assertIn("DSH 运行时记忆库", runbook, "C3：runbook 必须注明记忆库不入库")
        self.assertIn("40-Archive/ship-it/dsh-project-memory/2026-12-04", runbook,
                      "C3：runbook 必须写明归档位置")

    def test_c3_local_files_kept(self) -> None:
        mem = ROOT / ".dsh-project-memory"
        if not mem.exists():
            self.skipTest("全新 clone 环境无本地记忆目录（正是解除跟踪的预期效果）")
        files = [p for p in mem.rglob("*") if p.is_file()]
        self.assertTrue(files, "C3：解除跟踪不得删除本地文件（DSH 运行时继续使用）")


class C9HubDistTest(unittest.TestCase):
    """C9：hub dist 资产与 ship-it 快照锁一致（离线可验部分）。

    在线部分（hub 仓库文件可见性、API 推送留痕）见 docs/reviews/2026-12-05-v550-crossrepo-log.md，
    A9 验收时由用户在 hub 仓库网页核对。
    """

    BOARD = ROOT / "ship-it" / "board"

    def test_c9_hub_snapshot_consistency(self) -> None:
        hub_path = self.BOARD / "hub.json"
        self.assertTrue(hub_path.is_file(), "C9/C10：ship-it/board/hub.json 必须存在")
        hub = json.loads(hub_path.read_text(encoding="utf-8"))
        self.assertEqual(hub.get("repo"), "xianzhe-zhao/living-styleguide")
        self.assertEqual(hub.get("path"), "dist/board.css")
        self.assertRegex(hub.get("ref") or "", r"^\w[\w./-]*$", "C9：hub.json 缺合法 ref")
        css_sha = hashlib.sha256((self.BOARD / "board.css").read_bytes()).hexdigest()
        self.assertEqual(hub.get("css_sha256"), css_sha,
                         "C9：hub.json css_sha256 必须等于本地 board.css 实际 sha256")
        self.assertRegex(hub.get("synced_at") or "", r"^\d{4}-\d{2}-\d{2}T", "C9：缺 synced_at")

    def test_c9_manifest_schema_documented(self) -> None:
        """manifest 结构在同步脚本中按 files[].path/sha256 消费（结构契约钉住）。"""
        src = (self.BOARD / "sync-hub.mjs").read_text(encoding="utf-8")
        for token in ("manifest.files", "entry.sha256", "renameSync", "零文件改动"):
            self.assertIn(token, src, "C9：sync-hub.mjs 缺 %s" % token)


if __name__ == "__main__":
    unittest.main(verbosity=2)
