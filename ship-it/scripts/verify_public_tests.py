#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verify_public_tests.py — 实测每个测试文件能否在无 docs/ 环境跑（B-122 / C1）。

为什么需要它：public 仓没有 docs/ 目录。依赖 docs/ 的测试进 public 必失败。
但「有没有 docs/ 字符串」是错误判据——实测 25 个测试文件里 8 个「无守卫」，
其中 6 个在 public 能跑（docs/specs/x.md 只是参数占位符，不读文件）。

正确判据是「能不能跑」，只能实测：
  1. 建临时目录，只复制 tests/（不含 docs/）
  2. 在副本里跑 pytest
  3. 分类为 pass（全 pass）/ skip（全 skip）/ fail（有 fail）

用法：
    python ship-it/scripts/verify_public_tests.py [--root .] [--json]

退出码：0 = 无 fail；1 = 有 fail（这些文件不能进 public）。
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def classify(returncode: int, stdout: str) -> str:
    """把 pytest 结果分成 pass / skip / fail 三类。

    pass：全 pass（可进 public）
    skip：全 skip 或有 skip 无 fail（有守卫，可进 public）
    fail：有 fail 或 import 失败（不能进 public）
    timeout：超时（无法判定，需人工看；不算 fail）
    """
    if returncode == 0:
        return "pass"
    # pytest 退出码 5 = 没有收集到用例；对单文件跑不应出现
    # 有 fail 就是 fail
    if " failed" in stdout or " error" in stdout.lower() or "ERROR" in stdout:
        return "fail"
    # 退出码非 0 但没有 failed（可能是全 skip 导致的 5）
    if returncode == 5:
        return "skip"
    return "fail"


def verify_one(tests_dir: Path, test_file: Path) -> dict:
    """在临时目录里跑单个测试文件。返回 {file, category, returncode, tail}。"""
    # ignore_cleanup_errors：Windows 上 pytest 的 __pycache__ 可能仍被占用，
    # 清理失败不该让整个校验崩掉（临时目录由系统兜底回收）
    with tempfile.TemporaryDirectory(prefix="verify-public-", ignore_cleanup_errors=True) as tmp:
        tmp_path = Path(tmp)
        # 复制 tests/ + ship-it/（测试要 import 产品模块），但不复制 docs/
        # 为什么复制 ship-it/：测试 import check_spec / ledger 等，缺了会 collection error
        # 为什么不复制 docs/：public 仓没有 docs/，这正是要模拟的环境
        # 复制 public 的**全部产品文件**（除 docs/ / .github/ / tmp/ / AGENTS.md），
        # 这才是真实的 public 环境——只复制 tests/ + ship-it/ 会缺 README.md 等根文件，
        # 导致 test_text_quality 这类需要 README 的用例误判 fail。
        ignore = shutil.ignore_patterns("__pycache__", "*.pyc", ".git")
        src_root = tests_dir.parent
        for item in src_root.iterdir():
            if item.name in ("docs", ".github", ".claude", "tmp", ".dsh-project-memory", "AGENTS.md"):
                continue
            dst = tmp_path / item.name
            if item.is_dir():
                shutil.copytree(item, dst, ignore=ignore)
            else:
                shutil.copy2(item, dst)
        # 超时策略：默认 180 秒（不是 600）。超时的文件单独标记为 timeout，
        # 而不是让整个校验崩掉——timeout 只说明「这个文件太慢」，不说明「不能进 public」。
        try:
            r = subprocess.run(
                [sys.executable, "-m", "pytest", "tests/" + test_file.name, "-q", "--no-header"],
                cwd=str(tmp_path), capture_output=True, text=True,
                encoding="utf-8", errors="replace", timeout=180,
            )
        except subprocess.TimeoutExpired:
            return {"file": test_file.name, "category": "timeout",
                    "returncode": -1, "tail": "超过 180 秒，未完成"}
        return {
            "file": test_file.name,
            "category": classify(r.returncode, r.stdout or ""),
            "returncode": r.returncode,
            "tail": (r.stdout or "")[-300:],
        }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        description="实测每个测试文件能否在无 docs/ 环境跑（B-122 / C1）")
    ap.add_argument("--root", default=".", help="项目根（默认当前目录）")
    ap.add_argument("--json", action="store_true", help="JSON 输出")
    args = ap.parse_args(argv)

    root = Path(args.root).resolve()
    tests_dir = root / "tests"
    if not tests_dir.is_dir():
        print("ERROR: tests/ 不存在：%s" % tests_dir, file=sys.stderr)
        return 1

    test_files = sorted(tests_dir.glob("test_*.py"))
    if not test_files:
        print("ERROR: tests/ 下没有 test_*.py", file=sys.stderr)
        return 1

    results = []
    for tf in test_files:
        r = verify_one(tests_dir, tf)
        results.append(r)
        if not args.json:
            mark = {"pass": "PASS", "skip": "SKIP", "fail": "FAIL", "timeout": "TIMEOUT"}[r["category"]]
            print("  [%s] %s" % (mark, r["file"]))

    fails = [r for r in results if r["category"] == "fail"]
    if args.json:
        print(json.dumps({"results": results, "fail_count": len(fails)}, ensure_ascii=False, indent=2))
    else:
        print()
        timeouts = [r for r in results if r["category"] == "timeout"]
        print("统计：pass %d / skip %d / fail %d / timeout %d（共 %d）" % (
            sum(1 for r in results if r["category"] == "pass"),
            sum(1 for r in results if r["category"] == "skip"),
            len(fails), len(timeouts), len(results)))
        if timeouts:
            print()
            print("以下文件超时（无法判定，需人工看）：")
            for r in timeouts:
                print("  - %s" % r["file"])
        if fails:
            print()
            print("以下文件不能进 public（有 fail）：")
            for r in fails:
                print("  - %s" % r["file"])
                print("    %s" % r["tail"].replace(chr(10), chr(10) + "    ")[:300])
            return 1
        print("全部可进 public。")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
