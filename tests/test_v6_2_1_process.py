#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v6.2.1 流程护栏（#75 / #76）契约用例：C1–C6。

C1 主脑职责边界：SKILL 硬规则 + 实现文件禁用清单 + references 派发协议。
C2 check_team_writes：团队模式「有实现变更但无开发派发/派发晚于首写」判红，无实现变更放行。
C3 开发角色派发：ledger 新增 role_dispatch 事件（role ∈ 前端开发/后端开发，字段齐全）。
C4 日期口径：新 spec（未入库）文件名日期必须 = 北京时间今天；CI 固定 TZ=Asia/Shanghai。
C5 同日多轮兼容：check_roles 能读到 <date>-<suffix>-pause.md 与 --reviews-dir 子目录。
C6 本轮整改与版本：v6.2.0 主脑实现作废（patch + 回滚）、failure-log、版本 6.2.1 三处 + README 两处、manifest。
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from contextlib import contextmanager
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = sys.executable
SCRIPTS = ROOT / "ship-it" / "scripts"
CHECK_SPEC = SCRIPTS / "check_spec.py"
CHECK_DOCS = SCRIPTS / "check_docs.py"
CHECK_ROLES = SCRIPTS / "check_roles.py"
CHECK_TEAM_WRITES = SCRIPTS / "check_team_writes.py"
PRE_COMMIT = SCRIPTS / "pre_commit_check.py"
LEDGER = ROOT / "ship-it" / "board" / "ledger.py"
WORKFLOW = ROOT / ".github" / "workflows" / "ship-it-gates.yml"
PATCH = ROOT / "docs" / "reviews" / "r2" / "2026-12-10-v620-lead-writes.patch"
FAILURE_LOG = ROOT / "docs" / "reviews" / "2026-12-10-failure-log.md"

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tests.support import harness  # noqa: E402

BEIJING = timezone(timedelta(hours=8))
DATE = "2026-11-19"
SPEC_REL = "docs/specs/%s-fixture.md" % DATE
GIT = harness.GIT


# ---------------------------------------------------------------------------
# 小工具
# ---------------------------------------------------------------------------

def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def run_script(script: Path, args, cwd: Path):
    return harness.invoke_script(script, args, cwd)


def bj_today() -> date:
    return datetime.now(BEIJING).date()


def bj_day(offset: int = 0) -> date:
    return bj_today() + timedelta(days=offset)


def bj_iso(offset: int = 0, hour: int = 9, minute: int = 0) -> str:
    day = bj_day(offset)
    return datetime(day.year, day.month, day.day, hour, minute, tzinfo=BEIJING).isoformat()


def git_run(cwd: Path, *args: str) -> subprocess.CompletedProcess:
    if not GIT:
        raise unittest.SkipTest("需要 git 命令")
    return subprocess.run([GIT] + list(args), cwd=str(cwd), capture_output=True,
                          text=True, encoding="utf-8", errors="replace", timeout=120)


@contextmanager
def temp_repo():
    with tempfile.TemporaryDirectory(prefix="shipit-v621-") as directory:
        yield Path(directory)


def init_git(root: Path) -> None:
    harness.ensure_git(root)


def commit_all(root: Path, message: str, when: str) -> str:
    """提交当前工作区，并把索引同步到 HEAD（fast-import 不更新索引，不同步会把所有文件当未跟踪）。"""
    sha = harness.commit_worktree(root, message, when)
    git_run(root, "reset", "--mixed", "HEAD")
    return sha


def set_mtime(path: Path, iso: str) -> None:
    stamp = datetime.fromisoformat(iso).timestamp()
    os.utime(str(path), (stamp, stamp))


def spec_text(status: str = "signed", decisions: str = "轨道=bug; 形态=团队+前端/后端开发") -> str:
    return "\n".join([
        "---",
        "spec_version: 3",
        "spec_revision: 1",
        "status: %s" % status,
        'decisions: "%s"' % decisions,
        "---",
        "",
        "# 2026-11-19 fixture spec",
        "",
        "## 1. 背景与目标",
        "",
        "fixture 契约。",
        "",
        "### 需求分析记录",
        "",
        "- **原始需求**：fixture。",
        "",
    ])


def write_ledger(root: Path, events) -> None:
    write_text(root / "docs" / "board" / "ledger.jsonl",
               "\n".join(json.dumps(item, ensure_ascii=False) for item in events) + "\n")


# 缓存基线（只建一次，逐用例复制；避免每个用例重跑 git fast-import）

def _build_git_base(root: Path) -> dict:
    init_git(root)
    write_text(root / "README.md", "# fixture\n")
    commit_all(root, "init", bj_iso(-2))
    return {}


def _build_docs_base(root: Path) -> dict:
    init_git(root)
    write_text(root / "README.md", "# fixture\n")
    write_text(root / "ship-it" / "SKILL.md", "---\nname: ship-it\nversion: 6.2.1\n---\n\n# skill\n")
    commit_all(root, "init", bj_iso(-2))
    return {}


def _build_tracked_spec_base(root: Path, spec_date: str) -> dict:
    init_git(root)
    write_text(root / "README.md", "# fixture\n")
    write_text(root / "docs" / "specs" / ("%s-fixture.md" % spec_date), spec_text())
    commit_all(root, "init", bj_iso(-2))
    return {}


def _build_dev_role_base(root: Path) -> dict:
    init_git(root)
    write_text(root / "README.md", "# fixture\n")
    write_text(root / SPEC_REL, spec_text())
    write_ledger(root, [{"at": bj_iso(-1), "type": "round", "by": "lead", "spec": SPEC_REL}])
    commit_all(root, "init", bj_iso(-2))
    return {}


def _build_pause_base(root: Path) -> dict:
    init_git(root)
    write_text(root / "README.md", "# fixture\n")
    write_text(root / SPEC_REL, spec_text(status="paused"))
    commit_all(root, "init", bj_iso(-2))
    return {}


# ---------------------------------------------------------------------------
# C1 主脑职责边界
# ---------------------------------------------------------------------------

class C1LeadBoundaryTest(unittest.TestCase):
    """C1/A1：SKILL 新增「主脑职责边界」硬规则 + 实现文件禁用清单；references 补派发协议。"""

    def setUp(self):
        self.skill = read_text(ROOT / "ship-it" / "SKILL.md")
        self.team = read_text(ROOT / "ship-it" / "references" / "team-mode.md")
        self.clarification = read_text(ROOT / "ship-it" / "references" / "clarification.md")

    def test_c1_lead_boundary(self):
        """C1：SKILL 有「主脑职责边界」硬规则与实现文件禁用清单；团队模式实现必须由开发角色写。"""
        self.assertIn("主脑职责边界", self.skill, "C1：SKILL.md 必须新增「主脑职责边界」硬规则")
        for forbidden in ("ship-it/scripts/", "ship-it/board/", "tests/", "src/", "lib/", "app/"):
            self.assertIn(forbidden, self.skill, "C1：SKILL.md 禁用清单缺实现目录 " + forbidden)
        self.assertRegex(self.skill, r"主脑[^\n]{0,60}(不得|禁止)[^\n]{0,40}(edit|编辑|写|改)[^\n]{0,40}实现",
                         "C1：SKILL.md 必须写明主脑不得编辑实现文件")
        self.assertIn("只读", self.skill, "C1：SKILL.md 必须写明主脑只读 review")
        self.assertRegex(self.skill, r"(前端开发|后端开发)", "C1：SKILL.md 必须写明实现由开发角色写")
        self.assertIn("派发协议", self.team, "C1：team-mode.md 必须补派发协议")
        self.assertIn("禁止", self.team, "C1：team-mode.md 派发协议必须写明主脑禁止写实现")
        self.assertRegex(self.clarification, r"主脑[^\n]{0,40}(禁止|不得)[^\n]{0,40}实现",
                         "C1：clarification.md 必须补一条主脑禁止写实现的规则")


# ---------------------------------------------------------------------------
# C2 check_team_writes 机器校验
# ---------------------------------------------------------------------------

def make_team_writes_fixture(root: Path, *, team: bool = True) -> None:
    """团队模式 fixture：缓存基线只建一次，后续用例在同一 fixture 上改文件（check_team_writes 只读）。"""
    harness.cached_repo("v621-team-writes-%s-%s" % ("team" if team else "solo", bj_today().isoformat()),
                        lambda path: _build_team_writes_base(path, team), root)
    set_impl(root, changed=True, mtime=bj_iso(0, 10, 0))
    set_dispatch(root, None)
    set_marker(root, bj_iso(0, 10, 0))


def set_impl(root: Path, changed: bool, mtime: str | None = None) -> None:
    target = root / "ship-it" / "scripts" / "impl.py"
    write_text(target, "VALUE = 1\n" if changed else "VALUE = 0\n")
    if mtime:
        set_mtime(target, mtime)


def set_dispatch(root: Path, dispatch_at: str | None) -> None:
    events = [{"at": bj_iso(-1), "type": "round", "by": "lead", "spec": SPEC_REL}]
    if dispatch_at:
        events.append({"at": dispatch_at, "type": "role_dispatch", "by": "lead",
                       "role": "后端开发", "scope": "C1–C6 实现",
                       "source": "new_missing", "reason": "团队模式主脑禁止编码"})
    write_ledger(root, events)


def set_marker(root: Path, first_write_at: str | None, path: str = "ship-it/scripts/impl.py") -> None:
    marker = root / "tmp" / "first-write.json"
    if first_write_at is None:
        if marker.is_file():
            marker.unlink()
        return
    write_text(marker, json.dumps({"first_write_at": first_write_at, "path": path}, ensure_ascii=False))


def _build_team_writes_base(root: Path, team: bool) -> dict:
    init_git(root)
    write_text(root / "README.md", "# fixture\n")
    write_text(root / SPEC_REL, spec_text(decisions="轨道=bug; 形态=团队+前端/后端开发" if team
                                          else "轨道=bug; 形态=单干"))
    write_text(root / "docs" / "board" / "config.json", json.dumps({
        "spec": SPEC_REL,
        "track": "bug",
        "mode": "团队（3 大改）" if team else "单干",
        "issue": "记录并跟进",
    }, ensure_ascii=False))
    write_text(root / "ship-it" / "scripts" / "impl.py", "VALUE = 0\n")
    write_ledger(root, [{"at": bj_iso(-1), "type": "round", "by": "lead", "spec": SPEC_REL}])
    commit_all(root, "init", bj_iso(-2))
    return {}


class C2TeamWritesTest(unittest.TestCase):
    """C2/A2：团队模式有实现变更但无开发派发（或派发晚于首写）→ 退出码 1；无实现变更 → 0。"""

    def run_gate(self, root: Path):
        return run_script(CHECK_TEAM_WRITES, ["--root", ".", "--spec", SPEC_REL], root)

    def test_c2_team_writes(self):
        """C2：缺开发派发/派发晚于首次实现写入判红；无实现变更放行；非团队模式跳过；marker 需与 mtime 交叉核对。"""
        self.assertTrue(CHECK_TEAM_WRITES.is_file(), "C2：缺少 ship-it/scripts/check_team_writes.py")
        with temp_repo() as root:
            make_team_writes_fixture(root)
            result = self.run_gate(root)
            self.assertEqual(result.returncode, 1, "C2：团队模式无开发派发 + 实现变更应 FAIL\n" + result.stdout)
            self.assertIn("开发", result.stdout, "C2：失败信息必须点名缺开发角色派发")

            set_dispatch(root, bj_iso(0, 9, 0))
            result = self.run_gate(root)
            self.assertEqual(result.returncode, 0, "C2：派发早于首次实现写入应 PASS\n" + result.stdout)

            set_impl(root, changed=False)
            set_dispatch(root, None)
            result = self.run_gate(root)
            self.assertEqual(result.returncode, 0, "C2：无实现文件变更应 PASS\n" + result.stdout)
            set_impl(root, changed=True, mtime=bj_iso(0, 10, 0))

            set_dispatch(root, bj_iso(0, 11, 0))
            result = self.run_gate(root)
            self.assertEqual(result.returncode, 1, "C2：开发派发晚于首次实现写入应 FAIL\n" + result.stdout)

            set_dispatch(root, bj_iso(0, 9, 0))
            before = read_text(root / "docs" / "board" / "ledger.jsonl")
            self.run_gate(root)
            after = read_text(root / "docs" / "board" / "ledger.jsonl")
            self.assertEqual(before, after, "C2：check_team_writes 必须只读（不得改 ledger）")

            write_text(root / SPEC_REL, spec_text(decisions="轨道=bug; 形态=单干"))
            result = self.run_gate(root)
            self.assertEqual(result.returncode, 0, "C2：非团队模式应跳过（PASS）\n" + result.stdout)
            write_text(root / SPEC_REL, spec_text())

            set_marker(root, None)
            set_dispatch(root, bj_iso(1, 9, 0))
            result = self.run_gate(root)
            self.assertEqual(result.returncode, 1,
                             "C2：首写标记缺失时回退最早 mtime，派发晚于 mtime 应 FAIL\n" + result.stdout)

            # P2-1：marker 可能被提前落盘（lead 流程错误），必须与文件 mtime / 闸门日志交叉核对
            set_marker(root, bj_iso(0, 9, 0))
            set_impl(root, changed=True, mtime=bj_iso(0, 10, 0))
            set_dispatch(root, bj_iso(0, 9, 30))
            result = self.run_gate(root)
            self.assertEqual(result.returncode, 0,
                             "C2：marker 早于其记录文件 mtime 时按 mtime 复核，派发 9:30 早于实际首写 10:00 应 PASS\n"
                             + result.stdout)
            self.assertIn("mtime", result.stdout, "C2：提前落标记必须在输出说明按 mtime 复核")

            set_dispatch(root, bj_iso(0, 10, 30))
            result = self.run_gate(root)
            self.assertEqual(result.returncode, 1,
                             "C2：派发 10:30 晚于实际首写 10:00（按 mtime 复核）应 FAIL\n" + result.stdout)
            self.assertIn("mtime", result.stdout, "C2：FAIL 信息必须给出实际首写来源（mtime）")

            set_marker(root, bj_iso(0, 9, 0), path="ship-it/scripts/not-written.py")
            set_dispatch(root, bj_iso(0, 9, 30))
            result = self.run_gate(root)
            self.assertEqual(result.returncode, 0,
                             "C2：marker 记录的 path 不存在时按 mtime 复核，派发早于实际首写应 PASS\n" + result.stdout)
            self.assertIn("mtime", result.stdout, "C2：marker path 不存在必须说明按 mtime 复核")

            write_text(root / "docs" / "reviews" / "r2" / ("%s-gate-step3-start.log" % DATE),
                       "WARN   : first-write 标记：path=ship-it/scripts/impl.py first_write_at=%s\n" % bj_iso(0, 9, 0))
            result = self.run_gate(root)
            self.assertEqual(result.returncode, 0, "C2：带闸门日志时仍应按实际证据判定\n" + result.stdout)
            self.assertIn("gate 日志", result.stdout, "C2：必须交叉核对 start 闸门日志里的首写声明")

            # 集成：check_roles --stage verify 与 pre-commit 都必须调用 check_team_writes
            set_marker(root, bj_iso(0, 10, 0))
            set_dispatch(root, None)
            write_text(root / "docs" / "reviews" / "note.md", "# note\n")
            result = run_script(CHECK_ROLES, ["--date", DATE, "--stage", "verify", "--spec", SPEC_REL], root)
            self.assertNotEqual(result.returncode, 0, "C2：verify 阶段有实现变更且无开发派发应 FAIL")
            self.assertIn("C2：", result.stdout, "C2：check_roles --stage verify 必须调用 check_team_writes\n" + result.stdout)
            git_run(root, "add", "-A")
            result = run_script(PRE_COMMIT, ["check", "--root", ".", "--base", "HEAD"], root)
            self.assertNotEqual(result.returncode, 0, "C2：pre-commit 团队模式无开发派发应 FAIL")
            self.assertIn("C2：", result.stdout, "C2：pre-commit 必须调用 check_team_writes\n" + result.stdout)


# ---------------------------------------------------------------------------
# C3 开发角色派发
# ---------------------------------------------------------------------------

class C3DevRoleTest(unittest.TestCase):
    """C3/A3：ledger 新增 role_dispatch 事件（role ∈ 前端开发/后端开发，字段 role/at/scope/source/reason）。"""

    def run_ledger(self, root: Path, args):
        return run_script(LEDGER, args, root)

    def make_fixture(self, root: Path) -> None:
        harness.cached_repo("v621-dev-role-%s" % bj_today().isoformat(),
                            _build_dev_role_base, root)

    def test_c3_dev_role(self):
        """C3：role_dispatch 事件可写入且校验开发角色；非法角色/缺字段被拒；patrol 记录开发角色。"""
        with temp_repo() as root:
            self.make_fixture(root)
            result = self.run_ledger(root, ["emit", "role_dispatch", "--root", ".", "--by", "lead",
                                            "--role", "后端开发", "--scope", "C1–C6 实现",
                                            "--source", "new_missing", "--reason", "团队模式主脑禁止编码"])
            self.assertEqual(result.returncode, 0, "C3：合法 role_dispatch 应写入\n" + result.stdout)
            lines = [json.loads(line) for line in read_text(root / "docs" / "board" / "ledger.jsonl").splitlines() if line.strip()]
            event = [item for item in lines if item.get("type") == "role_dispatch"][-1]
            self.assertEqual(event.get("role"), "后端开发")
            self.assertEqual(event.get("scope"), "C1–C6 实现")
            self.assertEqual(event.get("source"), "new_missing")
            self.assertTrue(event.get("reason"), "C3：role_dispatch 必须记录 reason")
            self.assertTrue(event.get("at"), "C3：role_dispatch 必须记录 at")

        with temp_repo() as root:
            self.make_fixture(root)
            result = self.run_ledger(root, ["emit", "role_dispatch", "--root", ".", "--by", "lead",
                                            "--role", "dev", "--scope", "x", "--source", "new_missing",
                                            "--reason", "y"])
            self.assertEqual(result.returncode, 1, "C3：role 非前端开发/后端开发应拒绝\n" + result.stdout)

        with temp_repo() as root:
            self.make_fixture(root)
            result = self.run_ledger(root, ["emit", "role_dispatch", "--root", ".", "--by", "lead",
                                            "--role", "前端开发", "--source", "new_missing", "--reason", "y"])
            self.assertEqual(result.returncode, 1, "C3：缺 scope 应拒绝\n" + result.stdout)

        with temp_repo() as root:
            self.make_fixture(root)
            result = self.run_ledger(root, ["emit", "role_dispatch", "--root", ".", "--by", "lead",
                                            "--role", "前端开发", "--scope", "x", "--source", "new_missing"])
            self.assertEqual(result.returncode, 1, "C3：source=new_missing 缺 reason 应拒绝\n" + result.stdout)

        roles_text = read_text(ROOT / "ship-it" / "references" / "role-glossary.md")
        for role in ("前端开发", "后端开发"):
            self.assertIn(role, roles_text, "C3：必须复用现有开发角色卡：" + role)
        roles_py = read_text(CHECK_ROLES)
        self.assertIn("前端开发", roles_py, "C3：check_roles 的 patrol 解析必须支持前端开发角色")
        self.assertIn("后端开发", roles_py, "C3：check_roles 的 patrol 解析必须支持后端开发角色")


# ---------------------------------------------------------------------------
# C4 日期口径
# ---------------------------------------------------------------------------

class C4DateDisciplineTest(unittest.TestCase):
    """C4/A4：新 spec 日期 = 北京时间今天；同日多轮允许后缀；CI 固定 TZ=Asia/Shanghai。"""

    def make_docs_fixture(self, root: Path) -> None:
        harness.cached_repo("v621-docs-base-%s" % bj_today().isoformat(), _build_docs_base, root)

    @unittest.skipUnless((ROOT / ".github").is_dir(), "发布仓无 .github/，跳过 CI 文件校验（v8.0.1 C2）")
    def test_c4_date_discipline(self):
        """C4：未入库新 spec 文件名日期必须 = 北京今天；超前判红；已入库历史 spec 不改判。"""
        today = bj_today().isoformat()
        future = bj_day(1).isoformat()
        with temp_repo() as root:
            harness.cached_repo("v621-git-base-%s" % today, _build_git_base, root)
            spec_path = root / "docs" / "specs" / ("%s-fixture.md" % future)
            write_text(spec_path, spec_text())
            result = run_script(CHECK_SPEC, ["docs/specs/%s-fixture.md" % future, "--stage", "spec"], root)
            self.assertNotEqual(result.returncode, 0, "C4：新 spec 日期超前应 FAIL")
            self.assertIn("北京时间今天", result.stdout, "C4：日期 FAIL 必须给出北京今天口径")
            spec_path.unlink()
            write_text(root / "docs" / "specs" / ("%s-fixture.md" % today), spec_text())
            result = run_script(CHECK_SPEC, ["docs/specs/%s-fixture.md" % today, "--stage", "spec"], root)
            self.assertNotIn("北京时间今天", result.stdout, "C4：新 spec 日期=今天不得报日期错")
            (root / "docs" / "specs" / ("%s-fixture.md" % today)).unlink()
            write_text(spec_path, spec_text())
            git_run(root, "add", "docs/specs/%s-fixture.md" % future)
            result = run_script(CHECK_SPEC, ["docs/specs/%s-fixture.md" % future, "--stage", "spec"], root)
            self.assertNotIn("北京时间今天", result.stdout,
                             "C4：已入库历史 spec 不得被日期口径改判（不变式：历史文件不改）")

        with temp_repo() as root:
            self.make_docs_fixture(root)
            write_text(root / "docs" / "specs" / ("%s-fixture.md" % future), spec_text())
            result = run_script(CHECK_DOCS, ["--root", "."], root)
            self.assertNotEqual(result.returncode, 0, "C4：check_docs 对超前日期新 spec 应 FAIL\n" + result.stdout)
            self.assertIn("北京时间今天", result.stdout, "C4：check_docs 日期 FAIL 必须给出北京今天口径")
            (root / "docs" / "specs" / ("%s-fixture.md" % future)).unlink()
            write_text(root / "docs" / "specs" / ("%s-fixture.md" % today), spec_text())
            result = run_script(CHECK_DOCS, ["--root", "."], root)
            self.assertEqual(result.returncode, 0, "C4：check_docs 对今天日期新 spec 应 PASS\n" + result.stdout)

        for script in (CHECK_SPEC, CHECK_DOCS):
            text = read_text(script)
            self.assertIn('ZoneInfo("Asia/Shanghai")', text, "C4：%s 必须用 Asia/Shanghai 取今天" % script.name)
        workflow = read_text(WORKFLOW)
        self.assertIn("TZ: Asia/Shanghai", workflow, "C4：CI 必须固定 TZ=Asia/Shanghai")
        skill = read_text(ROOT / "ship-it" / "SKILL.md")
        self.assertIn("Asia/Shanghai", skill, "C4：SKILL 必须规定日期口径为 Asia/Shanghai 当天")
        self.assertIn("后缀", skill, "C4：SKILL 必须写明同日多轮用后缀")


# ---------------------------------------------------------------------------
# C5 同日多轮工具兼容
# ---------------------------------------------------------------------------

class C5PauseSuffixTest(unittest.TestCase):
    """C5/A5：check_roles 接受 <date>-<suffix>-pause.md 与 --reviews-dir 子目录；旧 <date>-pause.md 不破。"""

    def make_pause_fixture(self, root: Path) -> None:
        harness.cached_repo("v621-pause-base-%s" % bj_today().isoformat(), _build_pause_base, root)

    def run_pause(self, root: Path, reviews: str):
        return run_script(CHECK_ROLES, ["--date", DATE, "--stage", "pause", "--reviews-dir", reviews,
                                        "--spec", SPEC_REL], root)

    def test_c5_pause_suffix(self):
        """C5：带后缀 pause 记录可读；--reviews-dir 子目录可用；旧精确文件名兼容。"""
        module = harness.load_script(CHECK_ROLES)
        with temp_repo() as root:
            reviews = root / "docs" / "reviews"
            reviews.mkdir(parents=True)
            write_text(reviews / ("%s-r2-pause.md" % DATE), "# r2 pause\n")
            self.assertEqual(module.resolve_pause_filename(reviews, DATE), "%s-r2-pause.md" % DATE,
                             "C5：应识别 <date>-<suffix>-pause.md")
            write_text(reviews / ("%s-pause.md" % DATE), "# legacy pause\n")
            self.assertEqual(module.resolve_pause_filename(reviews, DATE), "%s-pause.md" % DATE,
                             "C5：旧 <date>-pause.md 必须优先兼容")
            write_text(reviews / ("%s-pause-v620.md" % DATE), "# v620 pause\n")
            self.assertEqual(module.resolve_pause_filename(reviews, DATE), "%s-pause.md" % DATE,
                             "C5：同日多文件时仍优先旧精确文件名")

        with temp_repo() as root:
            self.make_pause_fixture(root)
            (root / "docs" / "reviews").mkdir(parents=True, exist_ok=True)
            result = self.run_pause(root, "docs/reviews")
            self.assertIn("缺文件", result.stdout, "C5：无 pause 记录必须报缺文件")
            write_text(root / "docs" / "reviews" / "r2" / ("%s-pause.md" % DATE), "# pause\n")
            result = self.run_pause(root, "docs/reviews/r2")
            self.assertNotIn("缺文件", result.stdout, "C5：--reviews-dir 子目录中的 pause 必须可读\n" + result.stdout)
            write_text(root / "docs" / "reviews" / ("%s-r2-pause.md" % DATE), "# pause\n")
            result = self.run_pause(root, "docs/reviews")
            self.assertNotIn("缺文件", result.stdout, "C5：带后缀 pause 必须可读\n" + result.stdout)
            write_text(root / "docs" / "reviews" / ("%s-pause.md" % DATE), "# pause\n")
            result = self.run_pause(root, "docs/reviews")
            self.assertNotIn("缺文件", result.stdout, "C5：旧精确 pause 必须可读\n" + result.stdout)


# ---------------------------------------------------------------------------
# C6 本轮整改与版本
# ---------------------------------------------------------------------------

class C6RemediationVersionTest(unittest.TestCase):
    """C6/A6：v6.2.0 主脑实现作废入 patch + failure-log；版本 6.2.1 三处 + README 两处；manifest 重生成。"""

    def test_c6_remediation_version(self):
        """C6：v6.2.0 主脑实现已回滚；版本与 README 一致；dev 仓过程证据齐全。

        v7.0.0 C11/C12/C13 改向：patch / failure-log / manifest 属过程记录，只在 dev 仓
        （docs/ 存在）断言；发布仓断言「无 docs/」。版本断言改为动态读当前版本，
        不再要求保留 6.2.1 历史块（C13 单条 7.0.0）。
        """
        self.assertNotIn("allDone", read_text(ROOT / "ship-it" / "board" / "gen-board.mjs"),
                         "C6：v6.2.0 主脑实现必须已回滚（gen-board.mjs 不得留 v6.2.0 改动）")
        # v6.3.0 C11 合法取代：环 1 现为「需求分析」（v6.2.0 回滚证据由上一行 allDone 断言保留）
        self.assertIn('(1, "需求分析")', read_text(ROOT / "ship-it" / "board" / "ledger.py"),
                      "C6：v6.2.0 改名已回滚；环 1 现为 v6.3.0 C11 的「需求分析」")

        docs_dir = ROOT / "docs"
        if docs_dir.is_dir():
            self.assertTrue(PATCH.is_file(), "C6：缺少 docs/reviews/r2/2026-12-10-v620-lead-writes.patch")
            patch = read_text(PATCH)
            for marker in ("diff --git a/ship-it/board/gen-board.mjs", "diff --git a/ship-it/scripts/check_docs.py",
                           "diff --git a/tests/test_v6_2_0_board.py"):
                self.assertIn(marker, patch, "C6：patch 必须包含 v6.2.0 主脑实现 " + marker)
            self.assertTrue(FAILURE_LOG.is_file(), "C6：缺少 docs/reviews/2026-12-10-failure-log.md")
            failure = read_text(FAILURE_LOG)
            for keyword in ("#75", "主脑", "实现", "v6.2.0"):
                self.assertIn(keyword, failure, "C6：failure-log 必须记录 " + keyword)
            round_log = read_text(ROOT / "docs" / "reviews" / "r2" / "2026-12-10-failure-log.md")
            for keyword in ("恢复条件", "v6.2.0", "开发"):
                self.assertIn(keyword, round_log, "C6：恢复条件必须写入复盘（r2 failure-log）")
            for keyword in ("12:13:02", "首写标记", "mtime"):
                self.assertIn(keyword, round_log, "C6：failure-log 必须记录 lead 提前落首写标记的整改")
            manifest = read_text(ROOT / "docs" / "manifest.yaml")
            self.assertIn('"generated_at": "%s' % bj_today().isoformat(), manifest,
                          "C6：manifest 存在时必须按北京时间今天重生成")
            self.assertIn("docs/reviews/r2/2026-12-10-auditor-patrol.md", manifest,
                          "C6：manifest 必须收录 r2 证据")
        else:
            # 发布仓：过程记录不随产品发布（v7.0.0 C10），断言产品态
            self.assertFalse(docs_dir.exists(), "C6：发布仓不得携带 docs/ 过程记录")

        # v7.0.0 C12/C13：当前版本三处一致 + README 两处一致（动态读 SKILL 版本，不绑定历史值）
        skill = read_text(ROOT / "ship-it" / "SKILL.md")
        current = re.search(r"(?m)^version:\s*(\d+\.\d+\.\d+)\s*$", skill)
        self.assertIsNotNone(current, "C6：SKILL frontmatter 缺 version")
        current_version = current.group(1)
        for rel in ("ship-it/CHANGELOG.md", "CHANGELOG.md"):
            self.assertRegex(read_text(ROOT / rel), r"(?m)^##\s*" + re.escape(current_version),
                             "C6：%s 必须有当前版本块（%s）" % (rel, current_version))
        readme = read_text(ROOT / "README.md")
        self.assertGreaterEqual(readme.count(current_version), 2,
                                "C6：README 两处版本必须与当前 SKILL 一致（%s）" % current_version)


if __name__ == "__main__":
    unittest.main()
