#!/usr/bin/env python3
"""ship-it 看板闸门一条命令（step_gate，C15 / v8.0.0）

一条命令完成：跑校验 → 记 gate 事件 → 记 ring N done → derive → check_board。

用法:
    python ship-it/board/step_gate.py --step 3 --gate pytest --log docs/reviews/step3.log --root . -- python -m pytest -q

执行顺序（任一步非 0 立即停止，并原样返回该退出码）:
    1. 跑 `--` 之后的校验命令（工作目录 = --root）
    2. 记 gate 事件（by=gate，exit=0，log=--log）
    3. 记 ring N done（by=lead）
    4. ledger.py derive
    5. check_board.py --root <root>

退出码:
    0     全部通过
    非 0  第一个失败环节的退出码（校验命令非 0 时原样返回；被信号终止按 1）
    2     用法错误（--step 越界 / 缺校验命令 / --root 不是目录 / 选项值非法）

不变式:
    gate 事件时间 ≤ ring done 时间（同秒合法，用「≤」语义，不要求严格 <）。
    两个事件共用同一个 at，因此不依赖两次子进程之间的墙钟推进。

安全约定（P1，代码安全员定级）:
    · 不经过 shell：校验命令以列表逐元素交给 subprocess，绝不拼命令字符串，也不启用 shell 执行模式；
    · `--` 之后整体透传：只按第一个独立的 `--` 切分，之后所有 token 原样交给子进程，
      首 token 以 `-` 开头也不会被本脚本的 argparse 误判成选项；
    · `--log` 只是证据路径，写进 ledger 事件的 log 字段；本脚本不创建、不写入该文件；
    · 只依赖标准库。
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

HERE = Path(__file__).resolve().parent
LEDGER = HERE / "ledger.py"
CHECK_BOARD = HERE / "check_board.py"

# 复用 ledger 的时间口径（北京时间）与「≤」比较，不在本脚本里重写一套
sys.path.insert(0, str(HERE))
import ledger as L  # noqa: E402


# ---------------------------------------------------------------- 命令行切分

def split_argv(argv: list[str]) -> tuple[list[str], list[str]]:
    """按第一个独立的 `--` 把命令行切成「本脚本选项」与「校验命令」两段。

    为什么手工切而不用 argparse.REMAINDER：REMAINDER 对 `--` 是否保留、以及
    选项与位置参数的边界在不同 Python 版本里有细微差异；手工切能保证
    `--` 之后的每个 token 原样透传（含以 `-` 开头的首 token），且 `--` 本身
    不会混进子进程命令行。
    """
    if "--" in argv:
        idx = argv.index("--")
        return list(argv[:idx]), list(argv[idx + 1:])
    return list(argv), []


def show_cmd(cmd: list[str]) -> str:
    """只用于打印给人看；执行永远走列表，绝不拼命令字符串。"""
    return subprocess.list2cmdline(cmd)


def run_step(name: str, cmd: list[str], cwd: Path | None = None) -> tuple[int, str]:
    """跑一条子命令，返回 (退出码, 输出)。

    沿用仓库既有范式（scripts/spec_flow.py 的 run_cmd、scripts/local_check.py 的
    run_step）：列表传参、capture_output、UTF-8 解码、不经过 shell。
    """
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            cwd=str(cwd) if cwd is not None else None,
        )
    except OSError as exc:
        return 127, "启动失败（%s）：%s" % (name, exc)
    return proc.returncode, (proc.stdout or "") + (proc.stderr or "")


# ---------------------------------------------------------------- 回读校验

def verify_pair(root: Path, step: int, gate_name: str) -> str | None:
    """回读 ledger 末两条事件，确认 gate 与 ring 都写对了，且 gate 时间 ≤ ring 时间。

    返回 None 表示通过，否则返回错误说明。写后回读与 ledger.py emit 的做法一致：
    「没写进去 / 被截断」当场可见，而不是等 check_board 报红再回头查。
    """
    try:
        events = L.load_ledger(root)
    except SystemExit as exc:
        return "ledger 不可读：%s" % exc
    if len(events) < 2:
        return "ledger 只有 %d 条事件，gate / ring 未写全" % len(events)
    gate_ev, ring_ev = events[-2], events[-1]
    if gate_ev.get("type") != "gate":
        return "倒数第二条不是 gate 事件（实际 %r）" % gate_ev.get("type")
    if gate_ev.get("by") != "gate":
        return "gate 事件的 by 不是 gate（实际 %r）" % gate_ev.get("by")
    if gate_ev.get("name") != gate_name or gate_ev.get("step") != step:
        return "gate 事件字段不符：name=%r step=%r" % (gate_ev.get("name"), gate_ev.get("step"))
    if ring_ev.get("type") != "ring" or ring_ev.get("id") != step or ring_ev.get("state") != "done":
        return "ring 事件字段不符：type=%r id=%r state=%r" % (
            ring_ev.get("type"),
            ring_ev.get("id"),
            ring_ev.get("state"),
        )
    if not L.at_le(gate_ev.get("at"), ring_ev.get("at")):
        return "gate 时间 %s 晚于 ring 时间 %s（要求 gate ≤ ring）" % (gate_ev.get("at"), ring_ev.get("at"))
    return None


# ---------------------------------------------------------------- 主流程

def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(
        prog="step_gate.py",
        description="看板闸门一条命令：跑校验 → 记 gate → 记 ring done → derive → check_board（C15）",
        epilog=(
            "示例:\n"
            "  python ship-it/board/step_gate.py --step 3 --gate pytest "
            "--log docs/reviews/step3.log --root . -- python -m pytest -q\n"
            "注意：`--` 之后整体是校验命令，原样透传；--log 只是证据路径，本脚本不创建、不写入该文件。"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    ap.add_argument("--step", type=int, required=True, choices=list(range(1, 10)), metavar="N",
                    help="环号 1..9（越界报错，退出码 2）")
    ap.add_argument("--gate", required=True, help="门禁名，写入 gate 事件的 name 字段")
    ap.add_argument("--log", default="",
                    help="gate 事件的证据路径（写入 ledger 的 log 字段；本脚本不创建、不写入该文件）")
    ap.add_argument("--root", default=".", help="项目根（默认当前目录；会 resolve 成绝对路径）")
    return ap


def main(argv: list[str] | None = None) -> int:
    raw = list(sys.argv[1:] if argv is None else argv)
    head, check_cmd = split_argv(raw)
    ap = build_parser()
    args = ap.parse_args(head)

    # 用法校验：一律 ap.error()，退出码 2
    if not check_cmd:
        ap.error("缺校验命令：用 `--` 分隔，例如 `... -- python -m pytest -q`")
    gate_name = str(args.gate or "").strip()
    log_path = str(args.log or "").strip()
    if not gate_name:
        ap.error("--gate 不能为空")
    if gate_name.startswith("-") or log_path.startswith("-"):
        ap.error("--gate / --log 的值不能以 '-' 开头（否则会被下游 argparse 当成选项）")
    root = Path(args.root).resolve()
    if not root.is_dir():
        ap.error("--root 不是目录：%s" % root)
    step = int(args.step)

    print("ship-it 看板闸门（step_gate，C15）")
    print("-" * 60)
    print("root : %s" % root)
    print("step : %d %s" % (step, L.STEP_NAME.get(step, "")))
    print("gate : %s" % gate_name)
    print("log  : %s" % (log_path or "—（未提供，gate 事件 log 留空）"))
    print("-" * 60)

    ledger_p = L.ledger_path(root)
    if not ledger_p.exists():
        print("提示：%s 不存在，本次会新建" % ledger_p)
    if log_path:
        probe = Path(log_path.split("#", 1)[0])
        if not probe.is_absolute():
            probe = root / probe
        if not probe.exists():
            print("WARN：--log 指向的文件不存在（%s）——check_board 会判红；"
                  "本脚本不代写日志文件（证据由调用方产出）" % probe)

    # 1) 跑校验命令（cwd = --root：相对路径的检查目标都落在项目根）
    print("[1/5] 校验命令：%s" % show_cmd(check_cmd))
    code, out = run_step("校验命令", check_cmd, cwd=root)
    if out.strip():
        print(out.rstrip())
    print("[1/5] 退出码：%d" % code)
    if code != 0:
        if code < 0:
            print("（校验命令被信号 %d 终止，按 1 返回）" % -code)
        print("-" * 60)
        print("结果：FAIL（校验命令退出码 %d）——不记 gate、不记 ring done，看板保持原样" % code)
        return code if code > 0 else 1

    # gate 与 ring 共用同一个 at：结构上保证「gate 时间 ≤ ring done」（同秒合法）
    at = L.now_iso()

    # 2) 记 gate 事件（by=gate 是 check_board 第 106-108 行的硬要求）
    gate_cmd = [
        sys.executable, str(LEDGER), "emit", "gate",
        "--name", gate_name, "--step", str(step), "--exit", "0",
        "--by", "gate", "--root", str(root), "--at", at,
    ]
    if log_path:
        gate_cmd.extend(["--log", log_path])
    print("[2/5] 记 gate 事件：name=%s exit=0 at=%s" % (gate_name, at))
    code, out = run_step("gate 事件", gate_cmd)
    if out.strip():
        print(out.rstrip())
    if code != 0:
        print("-" * 60)
        print("结果：FAIL（记 gate 事件失败，退出码 %d）——ring 未记，看板保持原样" % code)
        return code if code > 0 else 1

    # 3) 记 ring N done
    ring_cmd = [
        sys.executable, str(LEDGER), "emit", "ring",
        "--id", str(step), "--state", "done", "--gate", gate_name,
        "--by", "lead", "--root", str(root), "--at", at,
    ]
    print("[3/5] 记 ring %d done：at=%s" % (step, at))
    code, out = run_step("ring 事件", ring_cmd)
    if out.strip():
        print(out.rstrip())
    if code != 0:
        print("-" * 60)
        print("结果：FAIL（记 ring 事件失败，退出码 %d）——gate 已记、ring 未记，需人工补记或回滚" % code)
        return code if code > 0 else 1

    err = verify_pair(root, step, gate_name)
    if err:
        print("-" * 60)
        print("结果：FAIL（回读校验不通过：%s）" % err)
        return 1
    print("      回读校验：gate 与 ring 已写入，gate 时间 ≤ ring 时间（%s）" % at)

    # 4) derive board.json
    print("[4/5] 派生看板：ledger.py derive")
    code, out = run_step("derive", [sys.executable, str(LEDGER), "derive", "--root", str(root)])
    if out.strip():
        print(out.rstrip())
    if code != 0:
        print("-" * 60)
        print("结果：FAIL（derive 失败，退出码 %d）" % code)
        return code if code > 0 else 1

    # 5) check_board
    print("[5/5] 校验看板：check_board.py --root %s" % root)
    code, out = run_step("check_board", [sys.executable, str(CHECK_BOARD), "--root", str(root)])
    if out.strip():
        print(out.rstrip())
    if code != 0:
        print("-" * 60)
        print("结果：FAIL（check_board 退出码 %d）——按上面的红项修正后重跑" % code)
        return code if code > 0 else 1

    print("-" * 60)
    print("结果：PASS（gate 与 ring %d 已记，derive 与 check_board 均为 0）" % step)
    return 0


if __name__ == "__main__":
    sys.exit(main())
