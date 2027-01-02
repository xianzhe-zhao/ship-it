#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.7.1 C9 测试入口：全量 <5 分钟，报告记录 run window + 文件 hash。

用法：
  python tests/run_suite.py                 # 全量（默认七套）
  python tests/run_suite.py --fast          # 排除 @slow 用例
  python tests/run_suite.py --list          # 只列出将运行的用例（JSON）
  python tests/run_suite.py --out tmp/test-run.json

退出码：0 = 全 PASS 且在预算内；1 = FAIL/超预算/未收集到用例；2 = 有 SKIP（C10 语义）。
"""

from __future__ import annotations

import argparse
import hashlib
import importlib
import io
import json
import subprocess
import sys
import time
import unittest
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


# B-114（2026-12-25）：SUITES 从硬编码改为自动发现。
#
# 为什么改：硬编码清单会漏——实测有 3 个测试文件没注册（test_v5_1_0_self_consistency、
# test_v5_contract、test_v8_2_2_precommit_analysis），其中两个是真能跑的用例集，
# 等于「写了测试但从未进入回归」。这与 B-109（版本号漏改）是同一类问题：
# 机制存在但没接进回路。
#
# 排除规则（只排两种，都必须是客观判据，不靠人记）：
#   · 不是可执行测试套件（文件里没有 test_ 函数，如 test_v5_contract.py 是纯数据清单）
#   · 显式声明为「不参与套件」（文件头含 SUITE_EXCLUDE 标记，留给未来）
def discover_suites() -> list[str]:
    """扫描 tests/test_*.py，返回可执行的测试模块名列表（排序稳定）。"""
    tests_dir = Path(__file__).resolve().parent
    suites = []
    for path in sorted(tests_dir.glob("test_*.py")):
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        # 排除规则 1：没有 test_ 函数（纯数据文件，如 test_v5_contract.py）
        if "def test_" not in text:
            continue
        # 排除规则 2：文件头显式声明不参与套件
        if "SUITE_EXCLUDE" in text.split("\n\n")[0]:
            continue
        suites.append("tests." + path.stem)
    return suites


SUITES = discover_suites()
DEFAULT_MAX_SECONDS = 600
DEFAULT_OUT = "tmp/test-run.json"


def _now() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def iter_tests(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from iter_tests(item)
        else:
            yield item


def is_slow(test) -> bool:
    from tests.support.harness import is_slow as harness_is_slow
    return harness_is_slow(test)


def import_or_none(name):
    """导入测试模块；模块本身不存在返回 None 并 WARN，内部 ImportError 则上抛。

    发布仓（public）只带可独立运行的测试子集，缺失模块跳过并告警。但模块**存在**
    而内部 import 失败（依赖被误删、import 写错）必须上抛——否则坏模块被伪装成
    缺失模块静默跳过，闸门假绿（v8.0.1 security P1-1）。

    WARN 写 stderr 而非 stdout：`--list` 的 JSON 走 stdout，WARN 混入会让
    `json.loads` 在 char 0 处失败（public 上 test_c9_test_speed 即因此红）。
    """
    try:
        return importlib.import_module(name)
    except ImportError as exc:
        if exc.name not in (name, name.split(".")[0]):
            raise
        print("WARN: 跳过缺失测试模块 %s（%s）" % (name, exc), file=sys.stderr)
        return None


def collect(names, fast=False) -> tuple:
    """返回 (suite, metadata)；fast=True 排除 @slow 用例。"""
    suite = unittest.TestSuite()
    metadata = []
    for name in names:
        module = import_or_none(name)
        if module is None:
            continue
        path = Path(module.__file__)
        module_suite = unittest.defaultTestLoader.loadTestsFromModule(module)
        selected = []
        for test in iter_tests(module_suite):
            if fast and is_slow(test):
                continue
            selected.append(test)
        suite.addTests(selected)
        metadata.append({"module": name, "file": str(path.relative_to(ROOT)).replace("\\", "/"),
                         "path": path, "tests": len(selected)})
    return suite, metadata


def execute(suite, metadata, *, fast=False, max_seconds=DEFAULT_MAX_SECONDS, stream=None) -> dict:
    """运行 suite，返回报告（run window / 每文件 hash / 计数 / 耗时）。"""
    started = _now()
    started_clock = time.perf_counter()
    pre = {item["file"]: _sha256(item["path"]) for item in metadata}
    result = unittest.TextTestRunner(stream=stream or io.StringIO(), verbosity=1).run(suite)
    elapsed = time.perf_counter() - started_clock
    finished = _now()
    post = {item["file"]: _sha256(item["path"]) for item in metadata}
    files = []
    for item in metadata:
        files.append({
            "module": item["module"],
            "path": item["file"],
            "pre_sha256": pre[item["file"]],
            "post_sha256": post[item["file"]],
            "tests": item["tests"],
        })
    report = {
        "run_started_at": started,
        "run_finished_at": finished,
        "elapsed_seconds": round(elapsed, 3),
        "max_seconds": max_seconds,
        "fast": fast,
        "tests_run": result.testsRun,
        "failures": len(result.failures),
        "errors": len(result.errors),
        "skipped": len(result.skipped),
        "files": files,
        "ok": result.wasSuccessful() and elapsed <= max_seconds,
        "over_budget": elapsed > max_seconds,
    }
    return report


def write_report(report: dict, out: Path) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _round_robin(items, chunks):
    chunks = max(1, min(chunks, len(items)))
    return [items[index::chunks] for index in range(chunks)]


# C5（2026-12-28，解 B-115 / #53 死锁）：含 WorkspaceCase 的套件必须强制串行。
# 为什么：WorkspaceCase 的每条用例都建真 git worktree，多个进程同时建/删会互相争抢 → 死锁。
# 原实现把套件名硬编码（name == "tests.test_process_gates"），新增一个用 WorkspaceCase 的
# 测试文件就会重新踩坑——这是 B-114 同类问题（硬编码清单 vs 自动发现）。
_WORKSPACE_CASE_CACHE = {}


def has_workspace_case(name):
    """检测测试模块是否使用 WorkspaceCase（按源码扫描，结果缓存）。"""
    if name in _WORKSPACE_CASE_CACHE:
        return _WORKSPACE_CASE_CACHE[name]
    result = False
    try:
        module_path = ROOT / (name.replace(".", "/") + ".py")
        text = module_path.read_text(encoding="utf-8", errors="replace")
        result = "WorkspaceCase" in text
    except OSError:
        result = False
    _WORKSPACE_CASE_CACHE[name] = result
    return result


def run_parallel(names, *, fast, max_seconds, jobs):
    """按用例分块并行（test_process_gates 拆 2–4 块，小套各 1 块）。"""
    import subprocess
    started = _now()
    started_clock = time.perf_counter()
    plan = []
    for name in names:
        suite, _meta = collect([name], fast=fast)
        ids = [test.id() for test in iter_tests(suite)]
        if not ids:
            continue
        # C5：含 WorkspaceCase 的套件强制 1 块（不并行），其余按 --jobs 拆分。
        chunks = 1 if has_workspace_case(name) else max(1, min(4, jobs))
        plan.extend(_round_robin(ids, chunks))
    processes = []
    outs = []
    for index, group in enumerate(plan):
        out = ROOT / "tmp" / (".chunk-%d.json" % index)
        out.parent.mkdir(parents=True, exist_ok=True)
        command = [sys.executable, "-m", "tests.run_suite", "--jobs", "1",
                   "--out", str(out.relative_to(ROOT)), "--quiet",
                   "--max-seconds", str(max_seconds), "--only"] + group
        processes.append(subprocess.Popen(command, cwd=str(ROOT),
                                          stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                          text=True, encoding="utf-8", errors="replace"))
        outs.append(out)
    # B-115（#84）：逐个 communicate() 会死锁——后面的子进程输出写满 PIPE 缓冲区
    # （默认 64KB）后阻塞，而父进程在等前一个 communicate() 完成。
    # 修法：用线程池并发收集，所有子进程同时被读取。
    #
    # #85：并发收集解决了死锁，但偶有 chunk 子进程崩溃（报告 failures=1 且无 files）。
    # 修法：失败的 chunk 串行重跑一次——重跑时没有并发干扰，能跑完。
    reports = []
    import concurrent.futures

    def _collect_one(process, out):
        stdout, stderr = process.communicate()
        if out.is_file():
            try:
                return json.loads(out.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                pass
        return {"tests_run": 0, "failures": 1, "errors": 0, "skipped": 0,
                "files": [], "ok": False, "output": stdout + stderr, "_retry": True}

    with concurrent.futures.ThreadPoolExecutor(max_workers=len(processes)) as pool:
        futures = [pool.submit(_collect_one, proc, out) for proc, out in zip(processes, outs)]
        for future in futures:
            reports.append(future.result())

    # #85：失败的 chunk 串行重跑（最多 1 次）。重跑时无并发干扰。
    for index, report in enumerate(reports):
        if not report.get("_retry"):
            continue
        group = plan[index]
        out = outs[index]
        if out.is_file():
            out.unlink()
        command = [sys.executable, "-m", "tests.run_suite", "--jobs", "1",
                   "--out", str(out.relative_to(ROOT)), "--quiet",
                   "--max-seconds", str(max_seconds), "--only"] + group
        proc = subprocess.run(command, cwd=str(ROOT), capture_output=True, text=True,
                              encoding="utf-8", errors="replace")
        if out.is_file():
            try:
                retried = json.loads(out.read_text(encoding="utf-8"))
                retried.pop("_retry", None)
                reports[index] = retried
                continue
            except (OSError, ValueError):
                pass
        # 重跑仍失败：保留原始失败报告（去掉 _retry 标记）
        report.pop("_retry", None)
        report["output"] = (report.get("output", "") + chr(10)
                            + "[retry failed] " + proc.stdout[-500:] + proc.stderr[-300:])
    elapsed = time.perf_counter() - started_clock
    finished = _now()
    files = []
    files_by_path = {}
    for report in reports:
        for item in report.get("files", []):
            path = item.get("path")
            if path not in files_by_path:
                entry = dict(item)
                files_by_path[path] = entry
                files.append(entry)
            else:
                files_by_path[path]["tests"] = files_by_path[path].get("tests", 0) + item.get("tests", 0)
    for name in names:
        module = import_or_none(name)
        if module is None:
            continue
        path = Path(module.__file__)
        rel = str(path.relative_to(ROOT)).replace("\\", "/")
        if not any(item.get("path") == rel for item in files):
            files.append({"module": name, "path": rel,
                          "pre_sha256": _sha256(path), "post_sha256": _sha256(path),
                          "tests": 0})
    return {
        "run_started_at": started,
        "run_finished_at": finished,
        "elapsed_seconds": round(elapsed, 3),
        "max_seconds": max_seconds,
        "fast": fast,
        "jobs": jobs,
        "tests_run": sum(item.get("tests_run", 0) for item in reports),
        "failures": sum(item.get("failures", 0) for item in reports),
        "errors": sum(item.get("errors", 0) for item in reports),
        "skipped": sum(item.get("skipped", 0) for item in reports),
        "files": files,
        "ok": all(item.get("ok") for item in reports) and elapsed <= max_seconds,
        "over_budget": elapsed > max_seconds,
    }


def _regenerate_manifest(root: Path) -> None:
    """C2（B-122）：调 scan_docs.py inventory 重生成 docs/manifest.yaml。

    失败不抛（调用方捕获后只警告）——manifest 问题不该拦住测试。
    """
    # C2（B-122）修正：只在**有 docs/ 的仓库**里重生成。
    # public 仓没有 docs/（AGENTS.md §四 禁止），无条件生成会凭空造出 docs/manifest.yaml，
    # 污染 public 工作区——v8.7.0 发布时实测踩到。
    if not (root / "docs").is_dir():
        return
    script = root / "docs-architect" / "scripts" / "scan_docs.py"
    if not script.is_file():
        return
    subprocess.run(
        [sys.executable, str(script), "inventory", "--root", str(root),
         "--out", "docs/manifest.yaml"],
        cwd=str(root), capture_output=True, text=True, timeout=120,
        encoding="utf-8", errors="replace",
    )


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="v4.7.1 测试 runner（C9）")
    parser.add_argument("--fast", action="store_true", help="排除 @slow 用例")
    parser.add_argument("--list", action="store_true", help="只列出将运行的用例（JSON）")
    parser.add_argument("--suites", nargs="*", default=SUITES, help="模块名列表")
    parser.add_argument("--out", default=DEFAULT_OUT, help="报告 JSON 路径")
    parser.add_argument("--max-seconds", type=float, default=DEFAULT_MAX_SECONDS)
    parser.add_argument("--jobs", type=int, default=4, help="并行块数（1=串行）")
    parser.add_argument("--only", nargs="+", default=None, help="只跑指定用例 id（内部并行分块用）")
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args(argv)

    # C2（B-122）：跑测试前自动重生成 manifest——manifest 的 generated_at 必须是今天，
    # 否则 test_c6_remediation_version 跨天必红（已踩 5 次）。
    # 失败只警告不阻断：manifest 问题不该拦住测试本身。
    if not args.only:
        try:
            _regenerate_manifest(ROOT)
        except Exception as exc:  # noqa: BLE001 — 任何异常都只警告
            print("WARN: manifest 重生成失败（不阻断）：%s" % exc, file=sys.stderr)

    out_path = Path(args.out)
    if not out_path.is_absolute():
        out_path = ROOT / out_path
    out_path = out_path.resolve()
    if not out_path.is_relative_to(ROOT):
        print("ERROR: --out 越出仓库根：%s（C1：测试产物不得写出仓库根）" % args.out)
        return 1
    if args.only:
        suite = unittest.TestLoader().loadTestsFromNames(args.only)
        modules = {}
        for test_id in args.only:
            name = ".".join(test_id.split(".")[:-2])
            modules[name] = modules.get(name, 0) + 1
        metadata = []
        for name, count in modules.items():
            path = Path(importlib.import_module(name).__file__)
            metadata.append({"module": name,
                             "file": str(path.relative_to(ROOT)).replace("\\", "/"),
                             "path": path, "tests": count})
    else:
        suite, metadata = collect(args.suites, fast=args.fast)
    if args.list:
        ids = [test.id() for test in iter_tests(suite)]
        print(json.dumps({"fast": args.fast, "count": len(ids), "tests": ids},
                         ensure_ascii=False, indent=2))
        return 0
    if args.only:
        stream = io.StringIO() if args.quiet else sys.stdout
        report = execute(suite, metadata, fast=args.fast, max_seconds=args.max_seconds, stream=stream)
    elif args.jobs > 1 and len(args.suites) > 1:
        report = run_parallel(args.suites, fast=args.fast,
                              max_seconds=args.max_seconds, jobs=args.jobs)
    else:
        stream = io.StringIO() if args.quiet else sys.stdout
        report = execute(suite, metadata, fast=args.fast, max_seconds=args.max_seconds, stream=stream)
    write_report(report, out_path)
    if not args.quiet:
        print("run window: %s .. %s（%.1f 秒）" % (
            report["run_started_at"], report["run_finished_at"], report["elapsed_seconds"]))
        print("tests=%d failures=%d errors=%d skipped=%d budget=%s" % (
            report["tests_run"], report["failures"], report["errors"],
            report["skipped"], "PASS" if not report["over_budget"] else "OVER"))
    if report["failures"] > 0 or report["errors"] > 0:
        return 1
    if report["tests_run"] == 0:
        # 未收集到任何用例 = 异常（C1：避免「Ran 0 tests」假绿）
        print("ERROR: 未收集到任何用例", file=sys.stderr)
        return 1
    if report["skipped"] > 0:
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
