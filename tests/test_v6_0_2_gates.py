"""v6.1.0 C1–C7：门禁统一与文档收口契约用例。"""

from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = sys.executable
SKILL = ROOT / "ship-it" / "SKILL.md"
SPEC = ROOT / "docs" / "specs" / "2026-12-10-v6.1.0-gates-board-fusion.md"


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


CHECK_BOARD = load_module("check_board_v610", ROOT / "ship-it" / "board" / "check_board.py")
CHECK_SPEC = load_module("check_spec_v610", ROOT / "ship-it" / "scripts" / "check_spec.py")
CHECK_ROLES = load_module("check_roles_v610", ROOT / "ship-it" / "scripts" / "check_roles.py")


def run(args, timeout=60):
    return subprocess.run(
        args, cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout
    )


class C1LocalCheckTenChecks(unittest.TestCase):
    def test_c1_local_check_ten_checks(self):
        """C1：--dry-run 覆盖 CI 全部 10 项静态检查，scan_docs 参数逐字一致。"""
        proc = run([PY, "ship-it/scripts/local_check.py", "--dry-run"])
        self.assertEqual(proc.returncode, 0, proc.stderr)
        data = json.loads(proc.stdout)
        steps = data["steps"]
        names = " ".join(s["name"] for s in steps)
        for token in ("check_spec", "check_text", "check_board", "check_docs", "scan_docs", "tests.run_suite"):
            self.assertIn(token, names, "C1：缺步骤 %s" % token)
        # v8.0.1 C3：CI 10 项全覆盖（check_quality 六次 --only + check_terms + 语法检查）
        quality = [s for s in steps if "check_quality" in s["name"]]
        self.assertEqual(len(quality), 6, "C1：check_quality 必须调用 6 次，实际 %d" % len(quality))
        for only in ("hallucination", "links", "encoding", "version", "secrets", "eol"):
            self.assertIn("--only %s" % only, names, "C1：缺 check_quality --only %s" % only)
        self.assertEqual(len([s for s in steps if "check_terms" in s["name"]]), 1,
                         "C1：check_terms 必须调用 1 次")
        syntax = [s for s in steps if "语法检查" in s["name"]]
        self.assertEqual(len(syntax), 1, "C1：语法检查必须是独立步骤")
        self.assertIn("compileall", syntax[0]["cmd"], "C1：语法检查必须含 compileall")
        self.assertIn("node --check -- <file>", syntax[0]["then"], "C1：node --check 必须带 -- 分隔符")
        scan = [s for s in steps if "scan_docs" in s["name"]][0]
        self.assertIn("--manifest", scan["cmd"])
        self.assertIn("docs/manifest.yaml", scan["cmd"])

    def test_c1_source_merge_base_and_docstring(self):
        """C1：--pr-base 用 merge-base；docstring 列全 10 项 CI 检查。"""
        src = (ROOT / "ship-it" / "scripts" / "local_check.py").read_text(encoding="utf-8")
        self.assertIn("merge-base", src)
        self.assertNotIn("六步七跑", src, "C1：步骤口径已改，不得再写「六步七跑」")
        for token in ("--only hallucination", "--only links", "--only encoding",
                      "--only version", "--only secrets", "--only eol", "node --check"):
            self.assertIn(token, src, "C1：local_check 缺 CI 项 %s" % token)


class C2SkillGate(unittest.TestCase):
    def test_c2_skill_gate_lists_local_check(self):
        """C2：Step 7 闸门含 local_check 与两条 accept 校验。"""
        text = SKILL.read_text(encoding="utf-8")
        for token in ("local_check.py --pr-base dev/main", "check_spec.py --stage accept",
                      "check_roles.py --stage accept"):
            self.assertIn(token, text, "C2：Step 7 缺 %s" % token)
        self.assertIn("十项静态检查", text, "C2：文件地图应写「十项静态检查」")


class C3BoardSyncHint(unittest.TestCase):
    def _board(self, status="signed", sign_hash="a" * 64):
        return {
            "meta": {"status": status, "sign_hash": sign_hash},
            "current": {"step": 3},
            "rings": [{"id": i} for i in range(1, 10)],
        }

    def test_c3_check_board_status_hash_hint(self):
        """C3：status/hash 不一致时报错并给出 derive + gen-board 命令。"""
        board = self._board(status="draft", sign_hash="a" * 64)
        spec = {"status": "signed", "sign_hash": "b" * 64}
        _p, _w, errors = CHECK_BOARD.check_board_obj(board, ROOT, spec, None)
        text = "\n".join(errors)
        self.assertIn("状态不同步", text)
        self.assertIn("签名不一致", text)
        self.assertIn("ledger.py derive", text)
        self.assertIn("gen-board.mjs", text)

    def test_c3_check_board_synced_pass(self):
        """C3：一致时输出状态同步 PASS 项。"""
        board = self._board()
        spec = {"status": "signed", "sign_hash": "a" * 64}
        passes, _w, errors = CHECK_BOARD.check_board_obj(board, ROOT, spec, None)
        self.assertEqual(errors, [])
        self.assertTrue(any("状态同步" in p for p in passes))


class C4AcceptHint(unittest.TestCase):
    def _spec_result(self):
        return {
            "spec": "x.md", "stage": "accept", "mode": "new", "sign_hash": "a" * 64,
            "hash_scope": "sections_1_8_a_normalized", "clauses": [1], "acceptance": [1],
            "warnings": [], "errors": [], "ok": True,
        }

    def _roles_result(self):
        return {
            "date": "2026-12-10", "stage": "accept", "reviews_dir": "docs/reviews", "spec": "x.md",
            "required": ["2026-12-10-referee-J4.md"], "reports": [{"file": "2026-12-10-referee-J4.md", "ok": True, "evidence_count": 1}],
            "warnings": [], "errors": [], "ok": True,
        }

    def test_c4_accept_hint(self):
        """C4：两条 accept 成功输出含 derive + gen-board + check_board。"""
        for module, result in ((CHECK_SPEC, self._spec_result()), (CHECK_ROLES, self._roles_result())):
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                code = module.emit(result, False)
            self.assertEqual(code, 0)
            out = buf.getvalue()
            for token in ("ledger.py derive", "gen-board.mjs", "check_board.py"):
                self.assertIn(token, out, "C4：%s 输出缺 %s" % (module.__name__, token))


@unittest.skipUnless((ROOT / "docs").is_dir(), "发布仓无 docs/，跳过收口记录用例（v7.0.0 C11）")
class C5DocsCloseout(unittest.TestCase):
    def _skill_version(self):
        text = SKILL.read_text(encoding="utf-8")
        m = re.search(r"^version:\s*([0-9.]+)\s*$", text, re.M)
        self.assertIsNotNone(m)
        return m.group(1)

    def test_c5_readme_versions(self):
        """C5：README 版本表与文件结构注释等于 frontmatter version。"""
        ver = self._skill_version()
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("| [ship-it](ship-it/SKILL.md) | %s |" % ver, readme)
        self.assertIn("# 入口 skill：9 步流程与闸门（%s）" % ver, readme)

    def test_c5_backlog_definitions(self):
        """C5：backlog 无重复 B 编号、无损坏行、无孤立 Issue 行、状态收口。"""
        current = (ROOT / "docs" / "backlog.md").read_text(encoding="utf-8")
        # v8.0.0：历史条目（B-8~B-53）已归档到 backlog-archive.md；
        # 完成标记与改号检查跨两文件，重复编号检查只看当前待办（archive 保留历史重复）
        archive = ROOT / "docs" / "backlog-archive.md"
        archived = archive.read_text(encoding="utf-8") if archive.is_file() else ""
        text = current + "\n" + archived
        self.assertNotIn("ecent 固定", text)
        first_section = text.find("\n## ")
        head = text[:first_section] if first_section > 0 else text
        self.assertNotRegex(head, r"(?m)^- \*\*Issue\*\*")
        defs = []
        for line in current.splitlines():
            s = line.strip()
            m = re.match(r"^##\s.*（B-(\d+)）", s)
            if m:
                defs.append(int(m.group(1)))
                continue
            m = re.match(r"^[-*]\s+\*{0,2}B-(\d+)\*{0,2}\b", s)
            if m:
                defs.append(int(m.group(1)))
        self.assertEqual(len(defs), len(set(defs)), "C5：backlog B 编号定义重复")
        lines = text.splitlines()
        for done in ("B-26", "B-28", "B-29", "B-30", "B-31", "B-32"):
            hit = False
            for i, line in enumerate(lines):
                if done in line:
                    window = "\n".join(lines[i:i + 8])
                    if "已完成" in window:
                        hit = True
                        break
            self.assertTrue(hit, "C5：%s 应标已完成" % done)
        for new in ("B-45", "B-46", "B-47", "B-48", "B-49"):
            self.assertIn(new, text, "C5：缺改号后的 %s" % new)


@unittest.skipUnless((ROOT / "docs").is_dir(), "发布仓无 docs/，跳过真实 spec 用例（v7.0.0 C11）")
class C6IssueScope(unittest.TestCase):
    def test_c6_issue_scope(self):
        """C6：spec 范围清单含 #59/#60，C6/A8 存在。"""
        text = SPEC.read_text(encoding="utf-8")
        scope = [l for l in text.splitlines() if "范围清单" in l and "#59" in l][0]
        self.assertIn("#60", scope)
        self.assertIn("### C6", text)
        self.assertIn("A8", text)


@unittest.skipUnless((ROOT / "docs").is_dir(), "发布仓无 docs/，跳过 dev 仓闸门用例（v7.0.0 C11）")
class C7MachineGates(unittest.TestCase):
    def test_c7_machine_gates(self):
        """C7：check_docs / check_text / scan_docs / check_board 退出码 0。"""
        cmds = [
            [PY, "ship-it/scripts/check_docs.py", "--root", "."],
            [PY, "ship-it/scripts/check_text.py", "--root", ".", "--allow-missing-git-push"],
            [PY, "docs-architect/scripts/scan_docs.py", "check", "--root", ".", "--manifest", "docs/manifest.yaml"],
            [PY, "ship-it/board/check_board.py", "--root", "."],
        ]
        for cmd in cmds:
            proc = run(cmd, timeout=120)
            self.assertEqual(proc.returncode, 0, "C7：%s 退出码 %d\n%s\n%s" % (cmd[1], proc.returncode, proc.stdout[-800:], proc.stderr[-400:]))


class C8P0GateFixes(unittest.TestCase):
    """v8.0.1 C1/C6/C7：P0 闸门修复的行为契约（spec 2026-12-16-p0-gate-fixes）。"""

    def test_c1_missing_module_warns_not_crashes(self):
        """C1：缺失测试模块跳过并 WARN，不抛 ModuleNotFoundError；坏模块仍上抛。"""
        proc = run([PY, "-m", "tests.run_suite", "--suites", "tests.does_not_exist",
                    "--jobs", "1", "--out", "tmp/_c1_probe.json"], timeout=120)
        out = proc.stdout + proc.stderr
        self.assertIn("WARN: 跳过缺失测试模块", out, "C1：缺失模块应打印 WARN")
        self.assertNotIn("ModuleNotFoundError", out, "C1：缺失模块不得抛 ModuleNotFoundError")

    def test_c1_tests_run_zero_is_error(self):
        """C1：tests_run==0 返回 1（不假绿）。"""
        proc = run([PY, "-m", "tests.run_suite", "--suites", "tests.does_not_exist",
                    "--jobs", "1", "--out", "tmp/_c1_zero.json"], timeout=120)
        self.assertEqual(proc.returncode, 1, "C1：未收集到用例应退出码 1")

    def test_c6_two_runs_no_deterministic_failure(self):
        """C6：全量套件连跑两次均无确定性失败（引用最近两次报告 JSON）。"""
        import json as _json
        for name in ("tmp/c6-run1.json", "tmp/c6-run2.json"):
            path = ROOT / name
            if not path.is_file():
                self.skipTest("C6：%s 不存在（需先跑两次全量）" % name)
            data = _json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(data["failures"], 0, "C6：%s failures 应为 0" % name)
            self.assertEqual(data["errors"], 0, "C6：%s errors 应为 0" % name)

    def test_c7_no_deprecated_words(self):
        """C7：ship-it/ 与 AGENTS.md 无「已废除/已移除/已删除/deprecated」。

        C5（2026-12-18 P1 闸门判据修复）：排除 `ship-it/CHANGELOG.md`——CHANGELOG
        是历史记录载体，描述「已移除某能力」属正常发布说明，不是现行文档的废弃口径。
        与上一轮 spec C7 口径一致。

        P3-4（安全审查）：同时断言 returncode == 1——`git grep` 无命中返回 1，
        pathspec 写错时也是 rc=1 + 空 stdout，只看 stdout 会假绿。
        """
        import subprocess as _sp
        proc = _sp.run(["git", "grep", "-nE", "已废除|已移除|已删除|deprecated", "--",
                        "ship-it/", "AGENTS.md", ":!ship-it/CHANGELOG.md"],
                       cwd=str(ROOT), capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
        self.assertEqual(proc.stdout.strip(), "", "C7：不应有「已废除」类说明\n%s" % proc.stdout[:800])
        self.assertEqual(proc.returncode, 1,
                         "C7：git grep 必须「无命中」返回 1（rc=%d 说明 pathspec 非法或命令出错）\n%s"
                         % (proc.returncode, proc.stderr[:400]))


if __name__ == "__main__":
    unittest.main()
