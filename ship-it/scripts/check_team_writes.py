#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_team_writes.py — v6.2.1 C2（#75）：团队模式实现写入必须由开发角色派发。

问题（issue #75）：团队模式下主脑直接写实现文件，没有任何开发角色派发记录，事后无法机器判定。
本脚本只做一件事：把「实现文件变更」与「开发角色派发时间」对上账。

判定（只读 git / ledger，不写任何文件）：
    1. 团队模式 = spec frontmatter 的 decisions 含「团队」或看板 docs/board/config.json 的 mode 含「团队」；
       非团队模式直接 SKIP（退出码 0）。
    2. 实现文件变更 = git 工作区（含未跟踪）在 IMPL_DIRS 下的变更：
       ship-it/scripts/、ship-it/board/、tests/、src/、lib/、app/。
       无实现变更 → PASS（退出码 0）。
    3. 开发角色派发 = docs/board/ledger.jsonl 里 type=role_dispatch 且 role ∈ 前端开发/后端开发 的事件；
       取最早一条的 at。
    4. 首次实现写入 = tmp/first-write.json 的 first_write_at（每轮开始时重置，由首个 dev 写任务落盘）；
       标记缺失时回退为「变更实现文件的最早 mtime」。
    5. 有实现变更但无开发派发，或派发晚于首次实现写入 → FAIL（退出码 1）。

用法：
    python ship-it/scripts/check_team_writes.py --root . --spec docs/specs/2026-12-10-v6.2.1-process-guardrails.md
    python ship-it/scripts/check_team_writes.py --root .          # 自动取看板锁定的 spec / 最新 spec

退出码：0 = PASS 或 SKIP；1 = FAIL。
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

IMPL_DIRS = ("ship-it/scripts/", "ship-it/board/", "tests/", "src/", "lib/", "app/")
DEV_ROLES = ("前端开发", "后端开发")
BEIJING = timezone(timedelta(hours=8))
FIRST_WRITE = "tmp/first-write.json"
LEDGER = "docs/board/ledger.jsonl"
BOARD_CONFIG = "docs/board/config.json"
SPEC_DIRS = ("docs/specs", "ship-it/docs/specs")
DATE_NAME_RE = re.compile(r"^\d{4}-\d{2}-\d{2}-")
SPEC_VERSION_RE = re.compile(r"v(\d+)\.(\d+)\.(\d+)")


def now_iso() -> str:
    return datetime.now(BEIJING).isoformat(timespec="seconds")


def parse_at(value) -> datetime | None:
    """解析 ISO 8601；无时区按北京时间理解；解析不了返回 None。"""
    text = str(value or "").strip()
    if not text:
        return None
    text = text.replace("Z", "+00:00")
    try:
        stamp = datetime.fromisoformat(text)
    except ValueError:
        return None
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=BEIJING)
    return stamp


def is_impl_path(rel: str) -> bool:
    path = str(rel or "").replace("\\", "/").lstrip("./")
    return any(path.startswith(prefix) for prefix in IMPL_DIRS)


def read_utf8(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        return None


def front_matter(text: str) -> dict:
    """极简 front matter 解析：只取 --- 之间的 key: value（足够读 decisions/status）。"""
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = normalized.split("\n")
    if not lines or lines[0].strip() != "---":
        return {}
    result = {}
    for line in lines[1:]:
        if line.strip() == "---":
            break
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or ":" not in stripped:
            continue
        key, value = stripped.split(":", 1)
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
            value = value[1:-1]
        result[key.strip()] = value
    return result


def resolve_spec(root: Path, spec_arg: str | None) -> Path | None:
    """--spec 显式优先；否则取看板锁定的 spec；再否则取 docs/specs 下版本最高/最新者。"""
    if spec_arg:
        path = Path(spec_arg)
        if not path.is_absolute():
            path = root / path
        return path if path.is_file() else None
    config = read_config(root)
    pinned = str(config.get("spec") or "").strip()
    if pinned:
        path = root / pinned
        if path.is_file():
            return path
    candidates = []
    for rel in SPEC_DIRS:
        directory = root / rel
        if directory.is_dir():
            candidates.extend(sorted(directory.glob("*.md")))
    candidates = [item for item in candidates if DATE_NAME_RE.match(item.name)]
    if not candidates:
        return None

    def key(item: Path):
        match = SPEC_VERSION_RE.search(item.name)
        version = tuple(int(part) for part in match.groups()) if match else (0, 0, 0)
        return (version, item.name)

    return max(candidates, key=key)


def read_config(root: Path) -> dict:
    text = read_utf8(root / BOARD_CONFIG)
    if not text:
        return {}
    try:
        data = json.loads(text)
    except ValueError:
        return {}
    return data if isinstance(data, dict) else {}


def team_mode(root: Path, spec_path: Path | None) -> tuple[bool, str]:
    """团队模式判定：spec decisions 含「团队」或看板 meta.mode 含「团队」。"""
    if spec_path is not None:
        text = read_utf8(spec_path) or ""
        decisions = front_matter(text).get("decisions", "")
        if "团队" in decisions:
            return True, "spec decisions 含「团队」（%s）" % spec_path.name
    mode = str(read_config(root).get("mode") or "")
    if "团队" in mode:
        return True, "看板 config.json 的 mode 含「团队」（%s）" % mode
    return False, "非团队模式"


def git_impl_changes(root: Path) -> tuple[list[str], str | None]:
    """git 工作区（含未跟踪）里的实现文件变更；返回 (路径列表, 错误)。"""
    proc = subprocess.run(
        ["git", "-C", str(root), "status", "--porcelain", "-uall"],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        encoding="utf-8", errors="replace",
    )
    if proc.returncode != 0:
        return [], (proc.stderr or proc.stdout or "git status 失败").strip()
    paths = []
    for line in (proc.stdout or "").splitlines():
        if len(line) < 4:
            continue
        raw = line[3:].strip()
        if " -> " in raw:  # 重命名：取新路径
            raw = raw.split(" -> ", 1)[1]
        raw = raw.strip().strip('"').replace("\\", "/")
        if raw and is_impl_path(raw):
            paths.append(raw)
    return sorted(set(paths)), None


def dev_dispatches(root: Path) -> list[dict]:
    """ledger 里的开发角色派发事件（role ∈ 前端开发/后端开发）。"""
    text = read_utf8(root / LEDGER) or ""
    events = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if not isinstance(event, dict) or event.get("type") != "role_dispatch":
            continue
        if str(event.get("role") or "").strip() not in DEV_ROLES:
            continue
        events.append(event)
    return events


GATE_LOG_RE = re.compile(r"first-write 标记：path=(\S+) first_write_at=(\S+)")


def fmt(stamp: datetime | None) -> str:
    return stamp.isoformat(timespec="seconds") if stamp is not None else "—"


def round_start(root: Path) -> datetime | None:
    """ledger 里最后一个 round 事件的 at（本轮起点）；用于筛出本轮的 start 闸门日志。"""
    text = read_utf8(root / LEDGER) or ""
    stamps = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if isinstance(event, dict) and event.get("type") == "round":
            stamp = parse_at(event.get("at"))
            if stamp is not None:
                stamps.append(stamp)
    return max(stamps) if stamps else None


def gate_log_first_write(root: Path, start: datetime | None) -> dict | None:
    """从本轮 start 闸门日志交叉核对首写声明（docs/reviews/**/*-gate-step3-start.log）。

    只认本轮 round 之后的日志（同日多轮靠 mtime 区分）；无 round 事件时取最新一份。
    """
    candidates = []
    reviews = root / "docs" / "reviews"
    if not reviews.is_dir():
        return None
    for log_path in sorted(reviews.rglob("*-gate-step3-start.log")):
        text = read_utf8(log_path) or ""
        for match in GATE_LOG_RE.finditer(text):
            stamp = parse_at(match.group(2))
            if stamp is None:
                continue
            candidates.append({
                "log": log_path.relative_to(root).as_posix(),
                "path": match.group(1),
                "at": stamp,
                "mtime": file_mtime(root, log_path.relative_to(root).as_posix()) or stamp,
            })
    if not candidates:
        return None
    if start is not None:
        current = [item for item in candidates if item["mtime"] >= start]
        if current:
            candidates = current
    candidates.sort(key=lambda item: item["mtime"])
    return candidates[-1]


def file_mtime(root: Path, rel: str) -> datetime | None:
    try:
        return datetime.fromtimestamp((root / rel).stat().st_mtime, tz=BEIJING)
    except OSError:
        return None


def first_write_evidence(root: Path, changed: list[str], start: datetime | None) -> tuple[datetime | None, str, list[str]]:
    """实际最早实现写入证据：marker 只作声明，必须与文件 mtime / 闸门日志交叉核对。

    返回 (time, source, notes)。判定顺序：
      1. marker 记录的 path 不存在 → 标记不可核验，按变更实现文件最早 mtime；
      2. marker 声明时间早于其记录文件的真实 mtime → 判为「提前落标记」，按最早 mtime；
      3. 其余按 marker（C2 契约：首写标记是 dev 写任务落盘的声明）。
    mtime 只说明「该文件最后被改过」，取最早值是对首次写入的保守估计，不会放大 PASS。
    """
    notes = []
    mtime_min = None
    mtime_path = ""
    for rel in changed:
        stamp = file_mtime(root, rel)
        if stamp is not None and (mtime_min is None or stamp < mtime_min):
            mtime_min, mtime_path = stamp, rel
    gate = gate_log_first_write(root, start)
    if gate is not None:
        notes.append("gate 日志 %s 记录首写声明 %s（%s）" % (
            gate["log"], fmt(gate["at"]), gate["path"]))

    record = None
    text = read_utf8(root / FIRST_WRITE)
    if text:
        try:
            data = json.loads(text)
        except ValueError:
            data = None
        if isinstance(data, dict):
            record = data
    if record is not None:
        marker_time = parse_at(record.get("first_write_at"))
        marker_path = str(record.get("path") or "").strip()
        if marker_time is not None:
            path_mtime = file_mtime(root, marker_path) if marker_path else None
            if marker_path and path_mtime is None:
                notes.append("tmp/first-write.json 记录的 path 不存在（%s），标记不可核验，按 mtime 复核" % marker_path)
                if mtime_min is not None:
                    notes.append("实际首写取变更实现文件最早 mtime：%s（%s）" % (fmt(mtime_min), mtime_path))
                    return mtime_min, "变更实现文件最早 mtime（%s）" % mtime_path, notes
            elif path_mtime is not None and marker_time < path_mtime:
                notes.append(
                    "tmp/first-write.json 声明 %s 早于其记录文件 %s 的真实 mtime %s，判为提前落标记，按 mtime 复核" % (
                        fmt(marker_time), marker_path, fmt(path_mtime)))
                if mtime_min is not None:
                    notes.append("实际首写取变更实现文件最早 mtime：%s（%s）" % (fmt(mtime_min), mtime_path))
                    return mtime_min, "变更实现文件最早 mtime（%s）" % mtime_path, notes
            if path_mtime is not None or not marker_path:
                return marker_time, "tmp/first-write.json（path=%s）" % (marker_path or "—"), notes
    if mtime_min is not None:
        return mtime_min, "变更实现文件最早 mtime（%s）" % mtime_path, notes
    return None, "无法确定（无 first-write 标记且实现文件不可读）", notes


def run_check(root: Path, spec_arg: str | None = None) -> tuple[bool, list[str]]:
    """返回 (ok, messages)；ok=False 时 messages 为失败原因。只读，不写任何文件。"""
    root = Path(os.path.realpath(str(root)))
    messages: list[str] = []
    spec_path = resolve_spec(root, spec_arg)
    if spec_arg and spec_path is None:
        return False, ["C2：--spec 指定的 spec 不存在：%s" % spec_arg]
    is_team, why = team_mode(root, spec_path)
    if not is_team:
        return True, ["SKIP：%s，跳过开发角色派发校验（C2）" % why]
    changed, git_error = git_impl_changes(root)
    if git_error is not None:
        return False, ["C2：无法读取 git 工作区变更（%s），团队模式无法判定实现写入" % git_error]
    if not changed:
        return True, ["PASS：团队模式但无实现文件变更，跳过开发角色派发校验（C2）"]
    dispatches = dev_dispatches(root)
    write_at, source, notes = first_write_evidence(root, changed, round_start(root))
    head = "C2：团队模式有 %d 个实现文件变更（%s），" % (len(changed), "、".join(changed[:5]))
    if not dispatches:
        return False, [head + "但 docs/board/ledger.jsonl 没有开发角色（前端开发/后端开发）的 role_dispatch 记录"]
    dispatch = min(dispatches, key=lambda item: parse_at(item.get("at")) or datetime.max.replace(tzinfo=BEIJING))
    dispatch_at = parse_at(dispatch.get("at"))
    if dispatch_at is None:
        return False, [head + "但 role_dispatch 事件时间非法（at=%r）" % (dispatch.get("at"),)]
    if write_at is None:
        return False, [head + "无法确定首次实现写入时间（%s）" % source]
    notes.append("ledger 开发角色派发：%s @ %s" % (dispatch.get("role"), fmt(dispatch_at)))
    if dispatch_at > write_at:
        return False, notes + [
            head + "开发角色派发（%s，%s）晚于首次实现写入（%s，来源：%s）" % (
                dispatch.get("role"), fmt(dispatch_at), fmt(write_at), source),
        ]
    messages.extend(notes)
    messages.append("PASS：团队模式实现写入有开发角色派发（%s @ %s）早于首次实现写入（%s，来源：%s）" % (
        dispatch.get("role"), fmt(dispatch_at), fmt(write_at), source))
    return True, messages


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="v6.2.1 C2：团队模式实现写入必须有开发角色派发")
    parser.add_argument("--root", default=".", help="仓库根（默认当前目录）")
    parser.add_argument("--spec", default=None, help="当前 spec（默认取看板锁定/最新 spec）")
    parser.add_argument("--json", action="store_true", help="JSON 输出")
    return parser


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    root = Path(args.root)
    if not root.is_dir():
        print("ERROR: --root 不是目录：%s" % args.root)
        return 1
    ok, messages = run_check(root, args.spec)
    if args.json:
        print(json.dumps({"ok": ok, "root": str(Path(os.path.realpath(str(root)))),
                          "spec": args.spec or "", "messages": messages}, ensure_ascii=False, indent=2))
        return 0 if ok else 1
    for message in messages[:-1]:
        print("INFO   : " + message)
    print(("PASS   : " if ok else "FAIL   : ") + messages[-1])
    print("结果   : %s（check_team_writes，%s）" % ("PASS" if ok else "FAIL", now_iso()))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
