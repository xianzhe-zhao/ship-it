#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""local_check.py — 本地严格复刻 CI（v6.1.0 / C1）：1:1 复刻 ship-it-gates.yml 六步七跑。

让本地一键跑与 CI 完全相同的命令与参数，消除"本地绿 CI 红"的偏差。

用法：
    python ship-it/scripts/local_check.py                    # 默认 --base HEAD（模拟 push）
    python ship-it/scripts/local_check.py --pr-base origin/main  # 模拟 PR，取 merge-base 为基准
    python ship-it/scripts/local_check.py --dry-run           # 只打印将执行的步骤（JSON），不运行
    python ship-it/scripts/local_check.py --json              # JSON 输出

CI 步骤（ship-it-gates.yml）：
    1. check_spec <changed specs> --stage spec --git-check --base <BASE>
    2. check_text --root . --allow-missing-git-push
    3. check_board --root ship-it/board/example --strict-style
    3b. check_board --root . --strict-style（本仓库自己的看板）
    4. check_docs --root .
    5. scan_docs check --root . --manifest docs/manifest.yaml
    6. python -m tests.run_suite

退出码：0=全过，2=有 SKIP 但无 failure/error，1=真失败。
不加 check_roles（CI 没跑，加了反而和 CI 不一致）。
"""

from __future__ import annotations

import argparse
import json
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
    """--dry-run：返回将执行的 7 次检查（命令占位符保留）。"""
    py = sys.executable
    repo = Path(SCRIPT_DIR).resolve().parents[1]
    board = Path(SCRIPT_DIR).resolve().parent / "board"
    return [
        {"name": "1. check_spec --git-check", "cmd": [py, str(SCRIPT_DIR / "check_spec.py"), "<changed specs>",
                                                      "--stage", "spec", "--git-check", "--base", "<base>"]},
        {"name": "2. check_text", "cmd": [py, str(SCRIPT_DIR / "check_text.py"), "--root", ".", "--allow-missing-git-push"]},
        {"name": "3. check_board --strict-style", "cmd": [py, str(board / "check_board.py"), "--root",
                                                          "ship-it/board/example", "--strict-style"]},
        {"name": "3b. check_board --root . --strict-style", "cmd": [py, str(board / "check_board.py"), "--root", ".",
                                                                    "--strict-style"]},
        {"name": "4. check_docs", "cmd": [py, str(SCRIPT_DIR / "check_docs.py"), "--root", "."]},
        {"name": "5. scan_docs check", "cmd": [py, str(repo / "docs-architect" / "scripts" / "scan_docs.py"),
                                               "check", "--root", ".", "--manifest", "docs/manifest.yaml"]},
        {"name": "6. tests.run_suite", "cmd": [py, "-m", "tests.run_suite"]},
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


def main(argv=None):
    parser = argparse.ArgumentParser(description="本地严格复刻 CI（v6.1.0 / C1）")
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

    # Step 2: check_text --root . --allow-missing-git-push
    cmd2 = [sys.executable, str(SCRIPT_DIR / "check_text.py"), "--root", ".", "--allow-missing-git-push"]
    code2, out2 = run_step("check_text", cmd2, root)
    steps.append({"name": "2. check_text --allow-missing-git-push", "exit": code2, "output": out2})
    if code2 != 0 and code2 != 2:
        failed = True
        print("第 2 步失败（check_text）", file=sys.stderr)
        print(out2, file=sys.stderr)
        return emit(failed, overall_skip, steps, args.json)
    if code2 == 2:
        overall_skip = True

    # Step 3: check_board --root ship-it/board/example --strict-style
    cmd3 = [sys.executable, str(SCRIPT_DIR.parent / "board" / "check_board.py"),
            "--root", "ship-it/board/example", "--strict-style"]
    code3, out3 = run_step("check_board", cmd3, root)
    steps.append({"name": "3. check_board --strict-style", "exit": code3, "output": out3})
    if code3 != 0 and code3 != 2:
        failed = True
        print("第 3 步失败（check_board）", file=sys.stderr)
        print(out3, file=sys.stderr)
        return emit(failed, overall_skip, steps, args.json)
    if code3 == 2:
        overall_skip = True

    # Step 3b: 本仓库自己的看板（CI 同一行命令）
    cmd3b = [sys.executable, str(SCRIPT_DIR.parent / "board" / "check_board.py"),
             "--root", ".", "--strict-style"]
    code3b, out3b = run_step("check_board(self)", cmd3b, root)
    steps.append({"name": "3b. check_board --root . --strict-style", "exit": code3b, "output": out3b})
    if code3b != 0 and code3b != 2:
        failed = True
        print("第 3b 步失败（check_board --root .）", file=sys.stderr)
        print(out3b, file=sys.stderr)
        return emit(failed, overall_skip, steps, args.json)
    if code3b == 2:
        overall_skip = True

    # Step 4: check_docs --root .
    cmd4 = [sys.executable, str(SCRIPT_DIR / "check_docs.py"), "--root", "."]
    code4, out4 = run_step("check_docs", cmd4, root)
    steps.append({"name": "4. check_docs --root .", "exit": code4, "output": out4})
    if code4 != 0 and code4 != 2:
        failed = True
        print("第 4 步失败（check_docs）", file=sys.stderr)
        print(out4, file=sys.stderr)
        return emit(failed, overall_skip, steps, args.json)
    if code4 == 2:
        overall_skip = True

    # Step 5: scan_docs check --root . --manifest docs/manifest.yaml（与 CI 逐字一致）
    repo = Path(SCRIPT_DIR).resolve().parents[1]
    cmd5 = [sys.executable, str(repo / "docs-architect" / "scripts" / "scan_docs.py"),
            "check", "--root", ".", "--manifest", "docs/manifest.yaml"]
    code5, out5 = run_step("scan_docs", cmd5, root)
    steps.append({"name": "5. scan_docs check --manifest docs/manifest.yaml", "exit": code5, "output": out5})
    if code5 != 0 and code5 != 2:
        failed = True
        print("第 5 步失败（scan_docs）", file=sys.stderr)
        print(out5, file=sys.stderr)
        return emit(failed, overall_skip, steps, args.json)
    if code5 == 2:
        overall_skip = True

    # Step 6: python -m tests.run_suite
    cmd6 = [sys.executable, "-m", "tests.run_suite"]
    code6, out6 = run_step("tests.run_suite", cmd6, root)
    steps.append({"name": "6. tests.run_suite", "exit": code6, "output": out6})
    if code6 != 0 and code6 != 2:
        failed = True
        print("第 6 步失败（tests.run_suite）", file=sys.stderr)
        print(out6, file=sys.stderr)
        return emit(failed, overall_skip, steps, args.json)
    if code6 == 2:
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
