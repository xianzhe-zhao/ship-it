#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""pre_commit_check.py — v4.7.2 C10 spec-first pre-commit gate.

check 默认 --base HEAD（临时提交的父提交）；不需要 origin/main 或 root commit。

用法：
    python ship-it/scripts/pre_commit_check.py check [--root .] [--base REF] [--json]
    python ship-it/scripts/pre_commit_check.py install-hooks [--root .] [--force]

check：
    1. git write-tree 取暂存区；git commit-tree -p HEAD 造临时提交（不移动 HEAD、不建 ref）。
    2. 对 base..临时提交 中变更的 spec 逐个跑 check_spec --stage spec --git-check --base <base> --head <temp>。
    3. 无 spec 变更时，对当前所有新规则 signed/accepted spec 跑同一检查（保证实现晚于最新 signed spec）。
    spec 与实现同提交、spec 未签、实现先于 spec 均由 check_spec 判 FAIL。

install-hooks：
    写 $(git rev-parse --git-path hooks)/pre-commit；已有非本工具 hook 时需 --force。
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from datetime import date
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

sys.path.insert(0, str(Path(__file__).resolve().parent))

SCRIPT_DIR = Path(__file__).resolve().parent
CHECK_SPEC = SCRIPT_DIR / "check_spec.py"
TEAM_WRITES = SCRIPT_DIR / "check_team_writes.py"
# C4（2026-12-28）：HOOK_MARKER 改为「前缀」语义——只认 ship-it 的 pre-commit hook，
# 不认具体版本号。原实现是精确字符串，源码 v4.7.2 与已装 v4.7.1 不一致时
# install-hooks 会误判「已存在非 ship-it pre-commit hook」并拒绝覆盖。
HOOK_MARKER = "ship-it v4.7.2 pre-commit"
HOOK_MARKER_PREFIX = "ship-it v"
HOOK_BODY = """#!/bin/sh
# ship-it v4.7.2 pre-commit gate (spec-first + hash_scope)
# runs check_spec.py --stage spec --git-check --base <base> --head <simulated commit>
set -e
ROOT="$(git rev-parse --show-toplevel)"
exec python "$ROOT/ship-it/scripts/pre_commit_check.py" check
"""
NEW_RULES_FROM = date(2026, 11, 19)

# C1（2026-12-28，C7 rev2 双仓本地适配）：基线候选，按顺序取第一个 merge-base 成功的。
# dev/main 在前——本项目 origin 是 public 发布仓的 orphan 单 commit，与 dev 仓无共同祖先。
BASE_CANDIDATES = ("dev/main", "origin/main")

_TEAM_WRITES_MODULE = None


def team_writes_gate(root: Path):
    """v6.2.1 C2：团队模式下实现写入必须有开发角色派发（非团队/无实现变更自动 SKIP）。"""
    global _TEAM_WRITES_MODULE
    if _TEAM_WRITES_MODULE is None:
        if not TEAM_WRITES.is_file():
            return False, ["缺少 ship-it/scripts/check_team_writes.py（C2 机器校验）"]
        import importlib.util

        spec = importlib.util.spec_from_file_location("shipit_check_team_writes_precommit", str(TEAM_WRITES))
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        _TEAM_WRITES_MODULE = module
    return _TEAM_WRITES_MODULE.run_check(root)


def run_git(root: Path, args, env=None):
    proc = subprocess.run(
        ["git", "-C", str(root)] + list(args),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        encoding="utf-8",
        errors="replace",
        env=env,
    )
    return proc.returncode, (proc.stdout or "").strip(), (proc.stderr or "").strip()


def is_inside(path, root):
    try:
        child = os.path.normcase(os.path.realpath(str(path)))
        parent = os.path.normcase(os.path.realpath(str(root)))
        return os.path.commonpath([child, parent]) == parent
    except (ValueError, OSError):
        return False


def detect_root(start: Path) -> Path:
    code, out, err = run_git(start, ["rev-parse", "--show-toplevel"])
    if code != 0:
        raise SystemExit("不是 git 仓库：%s" % (err or start))
    return Path(out).resolve()


def resolve_base(root: Path, allow_missing: bool):
    """C1（C7 rev2）：按 BASE_CANDIDATES 顺序解析 spec-first 基线。

    返回 (base, chosen_candidate)。base 为 None 表示所有候选都不可用且未开 allow_missing。
    allow_missing=True 时回退 "HEAD"（与 v8.2.1 的 --allow-missing-origin-main 语义一致）。

    为什么是多候选而不是硬编码 dev/main：C7 是通用规则，单仓项目里 origin/main 才是主干；
    本项目双仓结构下 origin 是 public 发布仓的 orphan 单 commit。多候选让两种结构都能用，
    且都失败时仍 fail-closed（C7 意图不变）。
    """
    for candidate in BASE_CANDIDATES:
        code, mb, _err = run_git(root, ["merge-base", candidate, "HEAD"])
        if code == 0 and mb.strip():
            return mb.strip(), candidate
    if allow_missing:
        print("WARN: 所有基线候选都不可用（%s），按 --allow-missing-origin-main 回退 HEAD"
              % "、".join(BASE_CANDIDATES))
        return "HEAD", None
    return None, None


def find_staged_spec_anchor(root: Path, staged):
    """C2（C7 rev2）：从**暂存区**找「本次提交涉及的 spec」作 spec-first 锚点。

    返回仓库相对路径或 None。

    **必须读暂存区，不能读工作区**（U2 绕过面）：若读工作区，工作区放一个未提交的
    `status: signed` 假 spec 就能绕过 spec-first 闸门。这里用 `git show :<path>`
    读暂存区对象，与 board_runtime_fields 同口径。

    判据（按优先级）：
    1. 暂存区里状态为 signed/accepted 的 spec，取文件名日期最新的一个；
    2. 都不满足 → None（调用方判红「未提交契约就写实现」）。
    """
    candidates = []
    for rel in staged:
        rel = rel.strip().replace("\\", "/")
        if not (rel.startswith("docs/specs/") or rel.startswith("ship-it/docs/specs/")):  # legacy-layout
            continue
        if not rel.endswith(".md"):
            continue
        parsed = spec_date(rel)
        if parsed is None or parsed < NEW_RULES_FROM:
            continue
        # 先读暂存区（:path），暂存区没有则读 HEAD（HEAD:path）。
        # 为什么要有第二级：AGENTS.md §七.1 要求 spec 单独提交（两段式），
        # 第二段提交实现时 spec 已进 HEAD 但不在暂存区——它仍是本次工作的契约锚点。
        # **两级都不读工作区**（U2 绕过面：工作区放个未提交的假 signed spec 就能过）。
        code, text, _err = run_git(root, ["show", ":" + rel])
        if code != 0:
            code, text, _err = run_git(root, ["show", "HEAD:" + rel])
        if code != 0:
            continue
        head = text.split("---", 2)
        front = head[1] if len(head) >= 3 else ""
        status = ""
        for line in front.splitlines():
            if line.strip().startswith("status:"):
                status = line.split(":", 1)[1].strip().strip('"').strip("'")
                break
        if status in ("signed", "accepted"):
            candidates.append((parsed, rel))
    if not candidates:
        return None
    candidates.sort()
    return candidates[-1][1]


def staged_tree(root: Path):
    code, out, err = run_git(root, ["write-tree"])
    if code != 0:
        raise SystemExit("git write-tree 失败：%s" % err)
    return out


def temp_commit(root: Path, tree: str, parent: str):
    args = ["commit-tree", tree]
    if parent:
        args += ["-p", parent]
    args += ["-m", "ship-it pre-commit check"]
    env = os.environ.copy()
    env.setdefault("GIT_AUTHOR_NAME", "ship-it pre-commit")
    env.setdefault("GIT_AUTHOR_EMAIL", "ship-it-pre-commit@localhost")
    env.setdefault("GIT_COMMITTER_NAME", "ship-it pre-commit")
    env.setdefault("GIT_COMMITTER_EMAIL", "ship-it-pre-commit@localhost")
    code, out, err = run_git(root, args, env=env)
    if code != 0:
        raise SystemExit("git commit-tree 失败：%s" % err)
    return out


def spec_date(name: str):
    import re
    match = re.match(r"^(\d{4})-(\d{2})-(\d{2})-", Path(name).name)
    if not match:
        return None
    try:
        return date(int(match.group(1)), int(match.group(2)), int(match.group(3)))
    except ValueError:
        return None


def _spec_status(path: Path):
    """读取 spec front matter 的 status 字段（C8[A4] 用于过滤 paused spec）。"""
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return ""
    head = text.split("---", 2)
    front = head[1] if len(head) >= 3 else ""
    for line in front.splitlines():
        if line.strip().startswith("status:"):
            return line.split(":", 1)[1].strip().strip('"').strip("'")
    return ""


def active_specs(root: Path):
    code, out, _err = run_git(root, ["ls-files", "docs/specs/*.md", "ship-it/docs/specs/*.md"])  # legacy-layout
    if code != 0:
        return []
    result = []
    for rel in out.splitlines():
        rel = rel.strip().replace("\\", "/")
        if not rel:
            continue
        parsed_date = spec_date(rel)
        if parsed_date is None or parsed_date < NEW_RULES_FROM:
            continue
        path = root / rel
        try:
            text = path.read_text(encoding="utf-8")
        except OSError:
            continue
        head = text.split("---", 2)
        front = head[1] if len(head) >= 3 else ""
        status = ""
        for line in front.splitlines():
            if line.strip().startswith("status:"):
                status = line.split(":", 1)[1].strip().strip('"').strip("'")
                break
        if status in ("signed", "accepted"):
            result.append(rel)
    return result


def run_check(root: Path, base: str, head: str, specs):
    failures = []
    outputs = []
    for spec in specs:
        proc = subprocess.run(
            [sys.executable, str(CHECK_SPEC), spec, "--stage", "spec", "--git-check", "--base", base, "--head", head],
            cwd=str(root),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            encoding="utf-8",
            errors="replace",
        )
        output = (proc.stdout or "") + (proc.stderr or "")
        outputs.append({"spec": spec, "exit": proc.returncode, "output": output})
        if proc.returncode != 0:
            failures.append(spec)
    return failures, outputs


# C3（2026-12-28）：加 .log——docs/reviews/*.log 是过程证据，不是实现文件。
# 此前 DOC_EXTS 不含 .log，导致含 gate 日志的提交被误判「未提交契约就写实现」。
DOC_EXTS = (".md", ".html", ".yaml", ".yml", ".json", ".jsonl", ".txt", ".log")


def _is_doc_path(path: str) -> bool:
    """与 check_spec 的 is_doc_path 同口径：docs/ 下的文档类扩展名算过程记录。

    注意不能只判前缀：docs/ 下放 .py/.sh 等可执行文件仍是实现（v6.0.1 C7 契约，
    由 test_c7_non_doc_extension_under_reviews_fails 守护）。
    """
    p = path.replace("\\", "/")
    if p.rsplit("/", 1)[-1].upper() == "CHANGELOG.MD":
        return True
    if not p.startswith(("docs/", "ship-it/docs/")):  # legacy-layout
        return False
    return p.lower().endswith(DOC_EXTS)


BOARD_JSON_REL = "docs/board/board.json"


def board_runtime_fields(root: Path, staged: list[str]) -> list[str]:
    """C4（v8.1.0）：暂存区里的 `board.json` 是否含 checkout 运行态字段。

    判据必须是**解析 JSON 后按键路径检查**（`"current_workspace" in data`、
    `"root" in data["meta"]`）。**不得用子串匹配**：实测 board.json 里有 4 处 `"root":`
    （`workspaces[].artifacts.root`），子串匹配会把正常的派生产物全部误判。

    读的是**暂存区内容**（`git show :<path>`），不是工作区文件——pre-commit 时两者可能不同。
    返回违规描述列表（空 = 放行）。
    """
    hits: list[str] = []
    for rel in staged:
        if rel != BOARD_JSON_REL:
            continue
        code, out, err = run_git(root, ["show", ":%s" % BOARD_JSON_REL])
        if code != 0:
            hits.append("无法读取暂存的 %s：%s" % (BOARD_JSON_REL, err or "git show 失败"))
            continue
        try:
            data = json.loads(out)
        except ValueError as exc:
            hits.append("暂存的 %s 不是合法 JSON：%s" % (BOARD_JSON_REL, exc))
            continue
        if not isinstance(data, dict):
            hits.append("暂存的 %s 顶层不是对象" % BOARD_JSON_REL)
            continue
        if "current_workspace" in data:
            hits.append("%s 含运行态字段 current_workspace" % BOARD_JSON_REL)
        meta = data.get("meta")
        if isinstance(meta, dict) and "root" in meta:
            hits.append("%s 含运行态字段 meta.root" % BOARD_JSON_REL)
        # C8（v8.2.0）：schema 3 形状下，顶层出现 current / rings / conflicts，
        # 或 meta 下出现 spec / revision / sign_hash / status / rounds，都说明
        # 「入库了某个 checkout 的视角」——这些字段已下沉到 workspaces[] 每项。
        # 只在 workspaces 为非空数组时判（legacy 形状这些键是合法的）。
        workspaces = data.get("workspaces")
        if isinstance(workspaces, list) and workspaces:
            for key in ("current", "rings", "conflicts"):
                if key in data:
                    hits.append("%s 含运行态字段 %s（schema 3 已移出顶层，应在 workspaces[] 每项里）"
                                % (BOARD_JSON_REL, key))
            if isinstance(meta, dict):
                for key in ("spec", "revision", "sign_hash", "status", "rounds"):
                    if key in meta:
                        hits.append("%s 含运行态字段 meta.%s（schema 3 已下沉到 workspaces[]）"
                                    % (BOARD_JSON_REL, key))
    return hits


def check(root: Path, base_override=None, as_json=False, allow_missing_origin_main=False):
    code, _out, _err = run_git(root, ["diff", "--cached", "--name-only"])
    if code != 0:
        print("FAIL: git diff --cached 失败")
        return 1
    staged = [line.strip().replace("\\", "/") for line in _out.splitlines() if line.strip()]
    if not staged:
        print("PASS: 无暂存变更，跳过 pre-commit 闸门")
        return 0

    # C4（v8.1.0）：含运行态字段的 board.json 不得入库——这些字段随派生位置变化，
    # 一旦提交就把主仓视角覆盖成某个 worktree 的视角（B-83）。暂存区没有 board.json 时不产生输出。
    runtime_hits = board_runtime_fields(root, staged)
    if runtime_hits:
        for hit in runtime_hits:
            print("FAIL: %s——这些字段随派生位置变化，请重跑 "
                  "`python ship-it/board/ledger.py derive --root .` 后再提交" % hit)
        return 1

    # v6.2.1 C2（#75）：团队模式下实现写入必须有开发角色派发；非团队模式 / 无实现变更自动 SKIP
    gate_ok, gate_messages = team_writes_gate(root)
    for message in gate_messages[:-1]:
        print("INFO: " + message)
    if gate_messages:
        print(("PASS: " if gate_ok else "FAIL: ") + gate_messages[-1])
    if not gate_ok:
        return 1

    base = base_override
    if not base:
        # C7 rev2（2026-12-28，双仓本地适配）：基线改多候选，dev/main 优先、origin/main 次选。
        # 为什么：本项目 origin 是 public 发布仓的 orphan 单 commit（parents=0，AGENTS.md §二.3），
        # 与 dev 仓无共同祖先，merge-base(origin/main, HEAD) 恒退出码 1。原单候选实现导致
        # dev 仓每次提交必红、只能 --no-verify，连带跳过 board_runtime_fields 与 team_writes_gate。
        # C7 意图完整保留：仍 fail-closed、仍有 --allow-missing-origin-main 显式开关。
        base, chosen = resolve_base(root, allow_missing_origin_main)
        if base is None:
            print("FAIL: 无法确定基线（已尝试 %s）；确需跳过请显式加 --allow-missing-origin-main"
                  % "、".join(BASE_CANDIDATES))
            return 1
        if chosen:
            print("INFO: 基线 = %s（候选 %s）" % (base, chosen))
    code, parent, _err = run_git(root, ["rev-parse", "--verify", "--quiet", "HEAD"])
    parent = parent if code == 0 else ""
    tree = staged_tree(root)
    head = temp_commit(root, tree, parent)

    changed_specs = []
    code, out, _err = run_git(root, ["diff", "--name-only", base, head])
    if code == 0:
        changed_specs = [item.strip() for item in out.splitlines()
                         if (item.strip().startswith("ship-it/docs/specs/") or item.strip().startswith("docs/specs/"))  # legacy-layout
                         and item.strip().endswith(".md")
                         and spec_date(item.strip()) is not None
                         and spec_date(item.strip()) >= NEW_RULES_FROM]
    specs = sorted(set(changed_specs))
    # C8[A4]：过滤掉 paused spec（废弃契约流程中旧 spec 置 paused 是合法状态，不应被 spec-first 闸门拦截）
    specs = [s for s in specs if _spec_status(root / s) not in ("paused",)]
    if not specs:
        code, changed_out, _err = run_git(root, ["diff", "--name-only", base, head])
        impl_changed = [p.strip() for p in (changed_out or "").splitlines()
                        if p.strip() and not _is_doc_path(p.strip())]
        if impl_changed:
            # C2（2026-12-28，C7 rev2）：本次提交没有 spec 变更但有实现变更时，
            # 找「本次提交涉及的 spec」作锚点，而不是直接判红。
            #
            # 为什么需要这一步：AGENTS.md §七.1 要求 spec 单独提交（两段式），
            # 所以「先提 spec、再提实现」是标准做法。第二段提交时 base..head 里
            # 已经看不到 spec 变更，原实现会误判「未提交契约就写实现」。
            #
            # **关键：锚点必须读暂存区，不能读工作区**（U2 绕过面）。
            # 若读工作区，攻击者放一个未提交的 status: signed 假 spec 就能绕过 spec-first；
            # 而 board_runtime_fields 特意读暂存区（同文件 :229），此处同口径。
            anchor = find_staged_spec_anchor(root, staged)
            if anchor is None:
                print("FAIL: 未提交契约就写实现：%s" % "、".join(impl_changed[:5]))
                return 1
            print("INFO: 无 spec 变更，用暂存区里的 %s 作锚点" % anchor)
            specs = [anchor]
        else:
            print("PASS: 无 spec 变更且无实现变更，跳过 pre-commit 闸门（staged=%d）" % len(staged))
            return 0

    failures, outputs = run_check(root, base, head, specs)
    if as_json:
        print(json.dumps({"ok": not failures, "base": base, "head": head, "staged": staged,
                          "specs": outputs}, ensure_ascii=False, indent=2))
    else:
        for item in outputs:
            print("--- %s (exit %d)" % (item["spec"], item["exit"]))
            print(item["output"].rstrip())
        print("PASS: pre-commit spec-first 闸门（%s）" % "、".join(specs) if not failures
              else "FAIL: pre-commit spec-first 闸门失败：%s" % "、".join(failures))
    return 0 if not failures else 1


def install_hooks(root: Path, force=False):
    code, hooks_dir, err = run_git(root, ["rev-parse", "--git-path", "hooks"])
    if code != 0:
        print("FAIL: 无法定位 hooks 目录：%s" % err)
        return 1
    hooks = Path(hooks_dir)
    if not hooks.is_absolute():
        hooks = (root / hooks)
    hooks = Path(os.path.realpath(str(hooks)))
    if not is_inside(hooks, root):
        print("FAIL: hook 目录越出仓库根：%s（C3：core.hooksPath 不得越界）" % hooks)
        return 1
    hooks.mkdir(parents=True, exist_ok=True)
    hook = hooks / "pre-commit"
    if hook.exists():
        try:
            existing = hook.read_text(encoding="utf-8", errors="replace")
        except OSError:
            existing = ""
        # C4（2026-12-28）：按前缀判定「这是不是 ship-it 装的 hook」，不看具体版本号。
        # 原实现要求 HOOK_MARKER 精确匹配，源码升到 v4.7.2 后，已装的 v4.7.1 hook
        # 会被误判成「非 ship-it」，install-hooks 永远拒绝覆盖——hook 内容更新无法生效。
        is_ship_it = HOOK_MARKER in existing or HOOK_MARKER_PREFIX in existing
        if not is_ship_it and not force:
            print("FAIL: 已存在非 ship-it pre-commit hook：%s；确认后用 --force 覆盖" % hook)
            return 1
    with open(str(hook), "w", encoding="utf-8", newline="\n") as handle:
        handle.write(HOOK_BODY)
    try:
        os.chmod(str(hook), 0o755)
    except OSError:
        pass
    print("PASS: 已安装 pre-commit hook：%s" % hook)
    return 0


def build_parser():
    parser = argparse.ArgumentParser(description="v4.7.1 C10 spec-first pre-commit gate")
    parser.add_argument("command", nargs="?", choices=["check", "install-hooks"], default="check",
                        help="check（默认）或 install-hooks")
    parser.add_argument("--root", default=".", help="仓库根（默认当前目录）")
    parser.add_argument("--base", help="git 基准 ref（默认 HEAD；pre-commit 与父提交比较）")
    parser.add_argument("--allow-missing-origin-main", action="store_true",
                        help="origin/main 不可用时回退 HEAD（默认 fail-closed）")
    parser.add_argument("--force", action="store_true", help="install-hooks 覆盖已有 hook")
    parser.add_argument("--json", action="store_true", help="JSON 输出")
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    root = detect_root(Path(args.root).resolve())
    if args.command == "install-hooks":
        return install_hooks(root, force=args.force)
    return check(root, base_override=args.base, as_json=args.json,
                 allow_missing_origin_main=args.allow_missing_origin_main)


if __name__ == "__main__":
    sys.exit(main())
