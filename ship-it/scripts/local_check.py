#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""local_check.py — 本地严格复刻 CI（v6.1.0 / C1，v8.0.1 补全 10 项静态检查）。

让本地一键跑与 CI 完全相同的命令与参数，消除"本地绿 CI 红"的偏差。

用法：
    python ship-it/scripts/local_check.py                    # 默认 --base HEAD（模拟 push）
    python ship-it/scripts/local_check.py --pr-base origin/main  # 模拟 PR，取 merge-base 为基准
    python ship-it/scripts/local_check.py --dry-run           # 只打印将执行的步骤（JSON），不运行
    python ship-it/scripts/local_check.py --json              # JSON 输出

CI 步骤（ship-it-gates.yml，10 项）与本地步骤的对应：
    1.  check_spec <changed specs> --stage spec --git-check --base <BASE>   （本地扩展，CI 不跑）
    2.  check_text --root . --allow-missing-git-push                       （CI 1/10）
    3.  check_quality --root . --only hallucination                        （CI 2/10）
    4.  check_quality --root . --only links                                （CI 3/10）
    5.  check_quality --root . --only encoding                             （CI 4/10）
    6.  语法检查：compileall + git ls-files '*.mjs' 逐个 node --check      （CI 5/10）
    7.  check_quality --root . --only version                              （CI 6/10）
    8.  check_terms --root .                                               （CI 7/10）
    9.  check_quality --root . --only secrets                              （CI 8/10）
    10. check_board --root ship-it/board/example --strict-style            （CI 9/10）
    11. check_board --root . --strict-style                                （本地扩展，CI 不跑）
    12. check_docs --root .                                                （本地扩展，CI 不跑）
    13. scan_docs check --root . --manifest docs/manifest.yaml             （本地扩展，CI 不跑）
    14. check_quality --root . --only eol                                  （CI 10/10）
    15. python -m tests.run_suite                                          （本地扩展，CI 不跑）

退出码：0=全过，2=有 SKIP 但无 failure/error，1=真失败。
不加 check_roles（CI 没跑，加了反而和 CI 不一致）。
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
ROOT_DEFAULT = Path(__file__).resolve().parents[2]  # ship-it/scripts/../.. = repo root


def run_git(args, cwd):
    proc = subprocess.run(
        ["git"] + args, cwd=str(cwd), capture_output=True, text=True, encoding="utf-8"
    )
    return proc.returncode, proc.stdout.strip(), proc.stderr.strip()


def resolve_base(root, base_flag, pr_base_flag):
    """解析 base SHA：--pr-base 取 merge-base(ref, HEAD)；--base 取该 ref 的 SHA。"""
    if pr_base_flag:
        if str(pr_base_flag).startswith("-"):
            return None, "PR base ref 不能以 - 开头：%r" % pr_base_flag
        code, out, err = run_git(["merge-base", pr_base_flag, "HEAD"], root)
        if code != 0 or not out:
            code2, out2, err2 = run_git(["rev-parse", pr_base_flag], root)
            if code2 != 0:
                return None, "git merge-base %s HEAD 失败：%s" % (pr_base_flag, err or err2)
            return out2, None
        return out, None
    # 默认 --base HEAD
    code, out, err = run_git(["rev-parse", base_flag or "HEAD"], root)
    if code != 0:
        return None, "git rev-parse %s 失败：%s" % (base_flag or "HEAD", err)
    return out, None


def describe_steps(root):
    """--dry-run：返回将执行的 15 步（命令占位符保留）。"""
    py = sys.executable
    repo = Path(SCRIPT_DIR).resolve().parents[1]
    board = Path(SCRIPT_DIR).resolve().parent / "board"
    return [
        {"name": "1. check_spec --git-check", "cmd": [py, str(SCRIPT_DIR / "check_spec.py"), "<changed specs>",
                                                      "--stage", "spec", "--git-check", "--base", "<base>"]},
        {"name": "2. check_text", "cmd": [py, str(SCRIPT_DIR / "check_text.py"), "--root", ".", "--allow-missing-git-push"]},
        {"name": "3. check_quality --only hallucination", "cmd": [py, str(SCRIPT_DIR / "check_quality.py"),
                                                                  "--root", ".", "--only", "hallucination"]},
        {"name": "4. check_quality --only links", "cmd": [py, str(SCRIPT_DIR / "check_quality.py"),
                                                          "--root", ".", "--only", "links"]},
        {"name": "5. check_quality --only encoding", "cmd": [py, str(SCRIPT_DIR / "check_quality.py"),
                                                             "--root", ".", "--only", "encoding"]},
        {"name": "6. 语法检查（compileall + node --check）",
         "cmd": [py, "-m", "compileall", "-q", "ship-it", "docs-architect", "tests"],
         "then": ["git ls-files -z -- '*.mjs'", "node --check -- <file>"]},
        {"name": "7. check_quality --only version", "cmd": [py, str(SCRIPT_DIR / "check_quality.py"),
                                                            "--root", ".", "--only", "version"]},
        {"name": "8. check_terms", "cmd": [py, str(SCRIPT_DIR / "check_terms.py"), "--root", "."]},
        {"name": "9. check_quality --only secrets", "cmd": [py, str(SCRIPT_DIR / "check_quality.py"),
                                                            "--root", ".", "--only", "secrets"]},
        {"name": "10. check_board --strict-style", "cmd": [py, str(board / "check_board.py"), "--root",
                                                           "ship-it/board/example", "--strict-style"]},
        {"name": "11. check_board --root . --strict-style", "cmd": [py, str(board / "check_board.py"), "--root", ".",
                                                                    "--strict-style"]},
        {"name": "12. check_docs", "cmd": [py, str(SCRIPT_DIR / "check_docs.py"), "--root", "."]},
        {"name": "13. scan_docs check", "cmd": [py, str(repo / "docs-architect" / "scripts" / "scan_docs.py"),
                                                "check", "--root", ".", "--manifest", "docs/manifest.yaml"]},
        {"name": "14. check_quality --only eol", "cmd": [py, str(SCRIPT_DIR / "check_quality.py"),
                                                         "--root", ".", "--only", "eol"]},
        {"name": "15. tests.run_suite", "cmd": [py, "-m", "tests.run_suite"]},
    ]


def changed_specs(root, base):
    """git diff --name-only base..HEAD -- ship-it/docs/specs/*.md，返回改动 spec 列表。"""
    code, out, _err = run_git(["diff", "--name-only", "%s..HEAD" % base, "--", "docs/specs/*.md", "ship-it/docs/specs/*.md"], root)  # legacy-layout
    if code != 0:
        return []
    return [line.strip() for line in out.splitlines() if line.strip()]


def run_step(name, cmd, root):
    """跑一步，返回 (exit_code, stdout+stderr)。"""
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=str(root))
    output = proc.stdout + proc.stderr
    return proc.returncode, output


def run_syntax_step(root):
    """CI 5/10：compileall（Python）+ git ls-files '*.mjs' 逐个 node --check（Node）。

    node 缺失时 WARN 跳过（与 CI 一致，不阻塞）。node --check 一律带 `--` 分隔符，
    防止被 git 跟踪的恶意文件名（如 `--require=payload.mjs`）被 node 当成选项执行。
    """
    lines = []
    code, out = run_step("compileall", [sys.executable, "-m", "compileall", "-q",
                                        "ship-it", "docs-architect", "tests"], root)
    lines.append(out)
    if code != 0:
        return code, "".join(lines)

    node = shutil.which("node")
    if not node:
        lines.append("WARN: node 不可用，跳过 node --check（不阻塞）\n")
        return 0, "".join(lines)

    # -z：NUL 分隔，避免非 ASCII / 含空格文件名被 git 转义；`--`：`*.mjs` 作为 pathspec 而非选项
    listed = subprocess.run(["git", "ls-files", "-z", "--", "*.mjs"], cwd=str(root), capture_output=True)
    if listed.returncode != 0:
        lines.append(listed.stderr.decode("utf-8", "replace"))
        return listed.returncode, "".join(lines)
    names = [name for name in listed.stdout.decode("utf-8", "replace").split("\0") if name]
    for name in names:
        checked = subprocess.run([node, "--check", "--", name], cwd=str(root), capture_output=True,
                                 text=True, encoding="utf-8", errors="replace")
        if checked.returncode != 0:
            lines.append("FAIL: node --check %s\n%s%s" % (name, checked.stdout, checked.stderr))
            return checked.returncode, "".join(lines)
    lines.append("OK   : node --check %d 个 .mjs\n" % len(names))
    return 0, "".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description="本地严格复刻 CI（v6.1.0 / C1，10 项静态检查全含）")
    parser.add_argument("--root", default=str(ROOT_DEFAULT), help="仓库根（默认脚本上级两级）")
    parser.add_argument("--base", default="HEAD", help="base 模式：HEAD（默认，模拟 push）")
    parser.add_argument("--pr-base", dest="pr_base", default=None, help="PR 模式：取 merge-base(ref, HEAD)（模拟 PR）")
    parser.add_argument("--dry-run", dest="dry_run", action="store_true", help="只打印将执行的步骤（JSON），不运行")
    parser.add_argument("--json", action="store_true", help="JSON 输出")
    args = parser.parse_args(argv)

    root = Path(args.root).resolve()
    if args.dry_run:
        print(json.dumps({"steps": describe_steps(root)}, ensure_ascii=False, indent=2))
        return 0
    base, base_err = resolve_base(root, args.base, args.pr_base)
    if base_err:
        print("ERROR: %s" % base_err, file=sys.stderr)
        return 1

    repo = Path(SCRIPT_DIR).resolve().parents[1]
    steps = []
    overall_skip = False
    failed = False

    # Step 1: check_spec <changed specs> --stage spec --git-check --base <base>
    specs = changed_specs(root, base)
    step1_outputs = []
    if not specs:
        step1_outputs.append("no changed spec; skip check_spec")
        step1_exit = 0
    else:
        step1_exit = 0
        for spec in specs:
            cmd = [sys.executable, str(SCRIPT_DIR / "check_spec.py"), spec,
                   "--stage", "spec", "--git-check", "--base", base]
            code, out = run_step("check_spec/%s" % spec, cmd, root)
            step1_outputs.append("== %s (base=%s)\n%s" % (spec, base, out))
            if code != 0:
                step1_exit = code
                break
    steps.append({"name": "1. check_spec --git-check", "exit": step1_exit, "output": "\n".join(step1_outputs)})
    if step1_exit != 0:
        failed = True
        print("第 1 步失败（check_spec）", file=sys.stderr)
        for o in step1_outputs:
            print(o, file=sys.stderr)
        return emit(failed, overall_skip, steps, args.json)

    # 步骤表：名称 / 命令 / 失败提示。顺序与 CI 1/10 → 10/10 一致，本地扩展项插在其后。
    board = str(SCRIPT_DIR.parent / "board" / "check_board.py")

    def quality(only):
        return [sys.executable, str(SCRIPT_DIR / "check_quality.py"), "--root", ".", "--only", only]

    plan = [
        ("2. check_text --allow-missing-git-push",
         [sys.executable, str(SCRIPT_DIR / "check_text.py"), "--root", ".", "--allow-missing-git-push"],
         "第 2 步失败（check_text）"),
        ("3. check_quality --only hallucination", quality("hallucination"), "第 3 步失败（check_quality hallucination）"),
        ("4. check_quality --only links", quality("links"), "第 4 步失败（check_quality links）"),
        ("5. check_quality --only encoding", quality("encoding"), "第 5 步失败（check_quality encoding）"),
        # 语法检查（CI 5/10）走专用函数：compileall + node --check，非单条命令
        ("6. 语法检查（compileall + node --check）", None, "第 6 步失败（语法检查）"),
        ("7. check_quality --only version", quality("version"), "第 7 步失败（check_quality version）"),
        ("8. check_terms --root .",
         [sys.executable, str(SCRIPT_DIR / "check_terms.py"), "--root", "."], "第 8 步失败（check_terms）"),
        ("9. check_quality --only secrets", quality("secrets"), "第 9 步失败（check_quality secrets）"),
        ("10. check_board --strict-style",
         [sys.executable, board, "--root", "ship-it/board/example", "--strict-style"], "第 10 步失败（check_board）"),
        ("11. check_board --root . --strict-style",
         [sys.executable, board, "--root", ".", "--strict-style"], "第 11 步失败（check_board --root .）"),
        ("12. check_docs --root .",
         [sys.executable, str(SCRIPT_DIR / "check_docs.py"), "--root", "."], "第 12 步失败（check_docs）"),
        ("13. scan_docs check --manifest docs/manifest.yaml",
         [sys.executable, str(repo / "docs-architect" / "scripts" / "scan_docs.py"),
          "check", "--root", ".", "--manifest", "docs/manifest.yaml"], "第 13 步失败（scan_docs）"),
        ("14. check_quality --only eol", quality("eol"), "第 14 步失败（check_quality eol）"),
        ("15. tests.run_suite", [sys.executable, "-m", "tests.run_suite"], "第 15 步失败（tests.run_suite）"),
    ]
    for name, cmd, fail_label in plan:
        if cmd is None:
            code, out = run_syntax_step(root)
        else:
            code, out = run_step(name, cmd, root)
        steps.append({"name": name, "exit": code, "output": out})
        if code != 0 and code != 2:
            failed = True
            print(fail_label, file=sys.stderr)
            print(out, file=sys.stderr)
            return emit(failed, overall_skip, steps, args.json)
        if code == 2:
            overall_skip = True

    return emit(failed, overall_skip, steps, args.json)


def emit(failed, overall_skip, steps, as_json):
    if as_json:
        print(json.dumps({"failed": failed, "skip": overall_skip, "steps": steps}, ensure_ascii=False, indent=2))
    else:
        for s in steps:
            status = "PASS" if s["exit"] == 0 else ("SKIP" if s["exit"] == 2 else "FAIL(%d)" % s["exit"])
            print("[%s] %s" % (status, s["name"]))
    if failed:
        return 1
    return 2 if overall_skip else 0


if __name__ == "__main__":
    sys.exit(main())
