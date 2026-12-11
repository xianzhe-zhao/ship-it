#!/usr/bin/env python3
"""ship-it 看板事件流（ledger）与派生（derive）

设计三句话：
    1. 唯一写入点是 ledger.jsonl（只追加，一行一个事件）。
    2. board.json 不是手写的，是 derive(ledger + spec) 的结果；手改会被覆盖。
    3. BOARD.html 由 gen-board.mjs 从 board.json 生成，同样不手改。

用法:
    # 追加事件（唯一写入口）
    python ship-it/board/ledger.py emit ring --id 3 --state done --elapsed 18m
    python ship-it/board/ledger.py emit gate --name check_spec --stage spec --exit 0 --log docs/reviews/x.log
    python ship-it/board/ledger.py emit decision --id D-003 --step 2 --question "..." --chosen A --by user --evidence docs/specs/x.md#a
    python ship-it/board/ledger.py emit patrol --round 3 --members lead,builder --abnormal 0
    python ship-it/board/ledger.py emit pause --spec-before-revision 2 --snapshot tmp/spec-before-2.md
    python ship-it/board/ledger.py emit review --role referee --stage J3 --verdict PASS --report docs/reviews/x.md
    python ship-it/board/ledger.py emit test --clauses C1,C2 --cases 12 --pass 11 --fail 1 --skip 0 --report docs/reviews/x.md
    python ship-it/board/ledger.py emit block --id K-1 --desc "..."
    python ship-it/board/ledger.py emit backlog --id B-1 --desc "..." --severity P2
    python ship-it/board/ledger.py emit --args-file event.json   # C8（v5.5.0）：JSON 单对象传参，免疫 shell 引号

    # 开新一轮（C1，v5.5.0）：round 事件 + 锁定新 spec + derive，一条命令替代手工连发 9 条 ring pending
    python ship-it/board/ledger.py new-round --spec docs/specs/2026-12-05-y.md

    # 派生 board.json
    python ship-it/board/ledger.py derive
    python ship-it/board/ledger.py derive --spec docs/specs/2026-12-04-x.md

    # 锁定当前契约（新 spec 进来也不会改变看板选取）
    python ship-it/board/ledger.py config --spec docs/specs/2026-12-04-x.md
    python ship-it/board/ledger.py config

    # 一行自检
    python ship-it/board/ledger.py status

事件类型（11 类 = 9 核心 + 2 辅助）:
    ring / gate / decision / patrol / pause / review / test / block / backlog / round / role_dispatch

写入权限（由 check_board 校验）:
    gate      → 只允许 by=gate（闸门脚本），agent 不得伪造
    patrol/pause → 监察员
    review    → 裁判员 / 代码安全员
    test      → 测试员
    ring      → 主脑
    decision  → 用户（chosen）或主脑（agent 自主）
    block/backlog → 主脑
    round     → 主脑（new-round 命令）或用户
    role_dispatch → 主脑（团队模式派发前端开发/后端开发；v6.2.1 C3）
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

BOARD_DIR = "docs/board"
LEDGER_NAME = "ledger.jsonl"
BOARD_NAME = "board.json"
CONFIG_NAME = "config.json"

# 9 步（与 SKILL.md 流程总览一致）
STEPS = [
    (1, "需求分析"),
    (2, "spec 契约 + 签约"),
    (3, "编码 + 自检"),
    (4, "测试两支柱"),
    (5, "契约核销"),
    (6, "用户验收"),
    (7, "版本 + PR"),
    (8, "发布正式系统"),
    (9, "清理 + 记录"),
]
STEP_NAME = dict(STEPS)

RING_STATES = ("done", "active", "fail", "stale", "pending", "skip", "concerns")
BACKLOG_STATES = ("open", "done")
BLOCK_STATES = ("open", "resolved")
CLOSED_STATES = ("done", "resolved")
RING_BY = ("lead",)
GATE_BY = ("gate",)
PATROL_BY = ("auditor",)
REVIEW_BY = ("referee", "security")
TEST_BY = ("tester",)
# v6.2.1 C3：复用现有开发角色（不新增角色卡）；派发来源与 check_roles 的 DISPATCH_SOURCES 同口径
DEV_ROLES = ("前端开发", "后端开发")
DISPATCH_SOURCES = ("reuse", "new_missing", "new_overflow", "new_independent", "new_replace")
EVIDENCE_PREFIX = ("docs/specs/", "docs/reviews/")


def evidence_in_scope(path: str) -> bool:
    """决策依据必须落在 specs 或 reviews 目录里。

    两种布局都认：
      · 扁平项目：docs/specs/...、docs/reviews/...
      · 仓库内嵌 skill 或 monorepo：ship-it/docs/specs/...、pkg/docs/reviews/...
    只放宽「哪一层 docs」，不放宽「只能放 specs / reviews」。
    """
    p = str(path or "").split("#", 1)[0].strip().replace("\\", "/").lstrip("./")
    if p.startswith(EVIDENCE_PREFIX):
        return True
    probe = "/" + p
    return "/docs/specs/" in probe or "/docs/reviews/" in probe

STATUS_RANGE = {"draft": (1, 2), "signed": (3, 6), "accepted": (7, 9)}

# 全库唯一时区口径：北京时间（+08:00，无夏令时）
BEIJING = timezone(timedelta(hours=8))
TZ_SUFFIX = "+08:00"
_EXPLICIT_TZ = re.compile(r"(?:[+-]\d{2}:?\d{2}|Z)$")


# ---------------------------------------------------------------- 路径与时间

def board_dir(root: Path) -> Path:
    return root / BOARD_DIR


def ledger_path(root: Path) -> Path:
    return board_dir(root) / LEDGER_NAME


def board_path(root: Path) -> Path:
    return board_dir(root) / BOARD_NAME


def config_path(root: Path) -> Path:
    return board_dir(root) / CONFIG_NAME


def now_iso() -> str:
    """事件时间一律北京时间（+08:00）：看板不接受其它时区口径。"""
    return datetime.now(BEIJING).isoformat(timespec="seconds")


# ---------------------------------------------------------------- 时间

def parse_at(value) -> datetime | None:
    """把事件时间解析成带时区的 datetime；解析不了返回 None。

    不写时区的一律按北京时间理解（看板只有这一个口径）。
    """
    s = str(value or "").strip()
    if not s:
        return None
    try:
        dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=BEIJING)
    return dt


def has_explicit_offset(value) -> bool:
    """字符串里有没有写明时区（Z / +08:00 / -05:00）。"""
    return bool(_EXPLICIT_TZ.search(str(value or "").strip()))


def to_beijing(value) -> str | None:
    """归一成北京时间字符串（秒级）；解析不了返回 None。"""
    dt = parse_at(value)
    if dt is None:
        return None
    return dt.astimezone(BEIJING).isoformat(timespec="seconds")


def at_le(a, b) -> bool:
    """a <= b。两头都能解析就比时间（混时区也准），否则退回字符串比较。

    为什么不能直接比字符串：'2026-12-04T10:00:00+08:00' 与
    '2026-12-04T03:00:00+00:00' 字符串前者大，实际时间后者晚一小时。
    """
    da, db = parse_at(a), parse_at(b)
    if da is not None and db is not None:
        return da <= db
    return str(a or "") <= str(b or "")


def read_text(p: Path) -> str:
    # utf-8-sig：容忍 PowerShell 写出的 BOM
    return p.read_text(encoding="utf-8-sig", errors="replace")


def _rel(p: Path | None, root: Path | None) -> str:
    """把路径写成相对项目根的形式，跨机器/跨目录保持稳定。"""
    if not p:
        return ""
    if root:
        try:
            return p.resolve().relative_to(root.resolve()).as_posix()
        except Exception:  # noqa: BLE001
            pass
    return p.as_posix()


# ---------------------------------------------------------------- spec 读取

def read_spec(path: Path) -> dict:
    """只读 front matter 的 status / sign_hash / revision / name。

    v6.3.0 C13：同时解析 `spec_revision` 与 `revision`，前者优先（旧 spec 只写
    `revision:` 仍可读）；看板头部「修订」取 out["revision"]。
    """
    if not path or not path.exists():
        return {}
    lines = read_text(path).splitlines()
    if not lines or lines[0].strip() != "---":
        return {}
    out: dict[str, str] = {}
    pat = re.compile(r"^(status|sign_hash|spec_revision|revision|name|accepted_at|signed_at)\s*:\s*(.+?)\s*$")
    for line in lines[1:]:
        if line.strip() == "---":
            break
        m = pat.match(line)
        if m:
            out[m.group(1)] = m.group(2).strip().strip("\"'")
    if out.get("spec_revision"):
        out["revision"] = out["spec_revision"]
    return out


def find_spec(root: Path, explicit: str | None) -> Path | None:
    """选当前契约：--spec 显式 > docs/board/config.json 锁定 > 文件名最新。

    为什么要锁：不锁的话，项目里新加一份 spec，derive 就会改选新 spec，
    看板幂等校验（A6）立刻误报「有人手改了 board.json」。锁定后选取稳定。
    """
    if explicit:
        p = Path(explicit)
        if not p.is_absolute():
            p = p.resolve() if p.exists() else (root / p)
        return p if p.exists() else None
    pinned = str(read_config(root).get("spec") or "").strip()
    if pinned:
        p = root / pinned
        if p.exists():
            return p
        note("config.json 锁定的 spec 不存在：%s（本次退回自动选取，跑 `ledger.py config --spec <路径>` 重锁）" % pinned)
    specs = sorted((root / "docs" / "specs").glob("*.md"))
    specs = [s for s in specs if s.name != "_TEMPLATE.md"]
    return specs[-1] if specs else None


# ---------------------------------------------------------------- 配置（锁 spec / 项目名）

def read_config(root: Path) -> dict:
    p = config_path(root)
    if not p.exists():
        return {}
    try:
        data = json.loads(read_text(p))
    except Exception as e:  # noqa: BLE001
        note("%s 解析失败（%s），本次忽略" % (CONFIG_NAME, e))
        return {}
    return data if isinstance(data, dict) else {}


def write_config(root: Path, updates: dict) -> Path:
    p = config_path(root)
    p.parent.mkdir(parents=True, exist_ok=True)
    data = read_config(root)
    data.update({k: v for k, v in updates.items() if v is not None})
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return p


_NOTES: list[str] = []


def note(msg: str) -> None:
    """记一条提示。不直接 print：--json 输出里混 print 会把 JSON 冲坏。"""
    _NOTES.append(str(msg))


def drain_notes() -> list[str]:
    global _NOTES
    out, _NOTES = _NOTES, []
    return out


# ---------------------------------------------------------------- 读写 ledger

def load_ledger(root: Path) -> list[dict]:
    p = ledger_path(root)
    if not p.exists():
        return []
    events = []
    for i, line in enumerate(read_text(p).splitlines(), 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        try:
            ev = json.loads(line)
        except Exception as e:  # noqa: BLE001
            raise SystemExit(f"ledger.jsonl 第 {i} 行不是合法 JSON：{e}")
        ev["_line"] = i
        events.append(ev)
    return events


def append_event(root: Path, ev: dict) -> None:
    p = ledger_path(root)
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(ev, ensure_ascii=False) + "\n")


# ---------------------------------------------------------------- 派生

def round_boundary(events: list[dict]) -> int:
    """C1（v5.5.0）：返回最后一个 round 事件的下标；无 round 事件返回 -1（整本 ledger 视为第 1 轮）。

    环状态与门禁追溯只认轮界之后的事件；轮界之前的事件仍进时间线与各类列表，全量可查。
    """
    idx = -1
    for i, ev in enumerate(events):
        if ev.get("type") == "round":
            idx = i
    return idx


def resolve_spec_arg(spec_arg: str | None, root: Path) -> Path | None:
    """--spec 参数解析：绝对路径 > 当前目录相对 > 项目根相对；不是文件返回 None（C1）。"""
    if not spec_arg:
        return None
    p = Path(spec_arg)
    if p.is_absolute():
        return p if p.is_file() else None
    cwd_rel = Path.cwd() / p
    if cwd_rel.is_file():
        return cwd_rel
    root_rel = root / p
    return root_rel if root_rel.is_file() else None


def derive(events: list[dict], spec: dict, spec_path: Path | None, project: str | None, root: Path | None = None) -> dict:
    rings: dict[int, dict] = {i: {"id": i, "name": n, "state": "pending", "gate": "", "elapsed": "", "note": ""} for i, n in STEPS}
    ring_at: dict[int, str] = {}
    gates: list[dict] = []
    decisions: dict[str, dict] = {}
    patrol: list[dict] = []
    pauses: list[dict] = []
    reviews: list[dict] = []
    tests: list[dict] = []
    blocks: dict[str, dict] = {}
    backlog: dict[str, dict] = {}
    boundary = round_boundary(events)  # C1：最后一个 round 标记；-1 = 无 round 事件（旧 ledger 行为不变）
    round_starts = sum(1 for ev in events if ev.get("type") == "round")
    in_round_gates: list[dict] = []

    for idx, ev in enumerate(events):
        t = ev.get("type")
        if t == "ring":
            if idx < boundary:
                continue  # C1：旧轮的环事件不再改环状态，历史只在时间线展示
            rid = int(ev.get("id", 0))
            if rid in rings:
                st = ev.get("state")
                if st:
                    rings[rid]["state"] = st
                    # 回到 pending = 本轮重开，旧证据（门禁/用时/备注）必须清掉，否则卡片会自相矛盾
                    if st == "pending":
                        for k in ("gate", "elapsed", "note"):
                            rings[rid][k] = ""
                for k in ("gate", "elapsed", "note"):
                    if ev.get(k):
                        rings[rid][k] = ev[k]
                ring_at[rid] = ev.get("at", "")
        elif t == "gate":
            entry = {
                "name": ev.get("name", ""),
                "stage": ev.get("stage", ""),
                "step": ev.get("step"),
                "exit": ev.get("exit"),
                "at": ev.get("at", ""),
                "log": ev.get("log", ""),
                "result": ev.get("result") or ("PASS" if ev.get("exit") == 0 else ("SKIP" if ev.get("exit") == 2 else "FAIL")),
            }
            gates.append(entry)
            if idx > boundary:  # C1：环完成追溯只认本轮门禁
                in_round_gates.append(entry)
        elif t == "decision":
            did = ev.get("id", "")
            if did:
                decisions[did] = {
                    "id": did,
                    "at": ev.get("at", ""),
                    "step": ev.get("step"),
                    "question": ev.get("question", ""),
                    "options": ev.get("options") or [],
                    "chosen": ev.get("chosen", ""),
                    "decided_by": "user" if ev.get("by") == "user" else "agent",
                    "rationale": ev.get("rationale", ""),
                    "evidence": ev.get("evidence") or [],
                    "reversible": ev.get("reversible", True),
                }
        elif t == "patrol":
            patrol.append(ev)
        elif t == "pause":
            pauses.append(ev)
        elif t == "review":
            reviews.append(ev)
        elif t == "test":
            tests.append(ev)
        elif t == "block":
            bid = ev.get("id", "")
            previous = blocks.get(bid) or {}
            blocks[bid] = {
                "id": bid,
                # v6.3.0 C16：关闭事件常不带 desc，沿用上一条同 id 的描述，避免看板出现 null
                "desc": ev.get("desc") or previous.get("desc") or "",
                "since": ev.get("at", ""),
                "rounds": ev.get("rounds", 1),
                "state": ev.get("state") or "open",
                "evidence": ev.get("evidence") or [],
            }
        elif t == "backlog":
            bid = ev.get("id", "")
            previous = backlog.get(bid) or {}
            backlog[bid] = {
                "id": bid,
                # v6.3.0 C16：关闭事件常不带 desc，沿用上一条同 id 的描述，避免看板出现 null
                "desc": ev.get("desc") or previous.get("desc") or "",
                "severity": ev.get("severity", "P2"),
                "source": ev.get("source", ""),
                "state": ev.get("state") or "open",
                "evidence": ev.get("evidence") or [],
            }

    current = _current(rings, in_round_gates)  # C1：当前步与门禁状态只看本轮
    ring_list = [rings[i] for i, _ in STEPS]

    done = sum(1 for r in ring_list if r["state"] in ("done", "skip"))
    updated = max((ev.get("at", "") for ev in events), default="")
    conflicts = compute_conflicts(rings, ring_at, in_round_gates, spec, current)

    def _split(items: dict) -> tuple[list, list]:
        """按 state 分成「未完成」与「已完成」两段；关闭项保留依据便于追溯。"""
        opened, closed = [], []
        for item in items.values():
            (closed if item.get("state") in CLOSED_STATES else opened).append(item)
        return opened, closed

    backlog_open, backlog_closed = _split(backlog)
    blocks_open, blocks_closed = _split(blocks)

    meta = {
        "project": project or (root.name if root else (spec_path.parent.parent.parent.name if spec_path else "ship-it")),
        # spec 存相对项目根的路径：换机器、换目录都不会让幂等校验误报
        "spec": _rel(spec_path, root),
        "revision": spec.get("revision", ""),
        "sign_hash": spec.get("sign_hash", ""),
        "status": spec.get("status", ""),
        # 本轮决策包（轨道 / 形态 / issue 口径）来自 docs/board/config.json，看板顶部据此显示
        "track": str((read_config(root) if root else {}).get("track") or ""),
        "mode": str((read_config(root) if root else {}).get("mode") or ""),
        "issue": str((read_config(root) if root else {}).get("issue") or ""),
        "updated": updated,
    }
    if round_starts:
        # C1：有 round 事件才写轮次号；旧 ledger（无 round）不写该字段，derive 输出保持逐字节兼容
        meta["rounds"] = round_starts + 1

    return {
        "schema": 2,
        "meta": meta,
        "current": current,
        "conflicts": conflicts,
        "rings": ring_list,
        "gates": gates,
        "decisions": list(decisions.values()),
        "patrol": patrol,
        "pauses": pauses,
        "reviews": reviews,
        "tests": tests,
        "blocks": blocks_open,
        "blocks_closed": blocks_closed,
        "backlog": backlog_open,
        "backlog_closed": backlog_closed,
        "stats": {
            "events": len(events),
            "done": done,
            "total": len(ring_list),
            "gates": len(gates),
            "decisions": len(decisions),
        },
        # 全量：看板要能看到任意一条历史事件（C4），折叠由渲染层负责
        "recent": [{k: v for k, v in ev.items() if k != "_line"} for ev in events],
    }


def _current(rings: dict[int, dict], gates: list[dict]) -> dict:
    """当前环：优先取 active；否则取最后一个 done/skip 的下一步。"""
    active = [i for i, _ in STEPS if rings[i]["state"] == "active"]
    if active:
        step = active[0]
    else:
        finished = [i for i, _ in STEPS if rings[i]["state"] in ("done", "skip")]
        step = (max(finished) + 1) if finished else 1
        step = min(step, 9)
    ring = rings[step]
    last_gate = gates[-1] if gates else {}
    g_step = last_gate.get("step")
    gate_state = "PENDING"
    if g_step == step:
        gate_state = last_gate.get("result", "PENDING")
    return {
        "step": step,
        "name": STEP_NAME.get(step, ""),
        "gate": ring.get("gate", ""),
        "gate_state": gate_state,
        "elapsed": ring.get("elapsed", ""),
        "next": (STEP_NAME.get(step + 1, "") if step < 9 else "交付完成"),
    }


# ---------------------------------------------------------------- 冲突检测（派生时算）

def compute_conflicts(rings: dict[int, dict], ring_at: dict[int, str], gates: list[dict], spec: dict, current: dict) -> list[dict]:
    """把「看板与契约对不上」的三种情况算出来，供看板画红色横幅。

    1. spec.status 与 current.step 不在允许区间
    2. spec 已 signed/accepted 但没有 sign_hash
    3. 某环标了 done/concerns，但在此之前没有 exit=0 且 --step 指向该环的门禁事件
    """
    out: list[dict] = []
    status = str(spec.get("status") or "").strip()
    step = int(current.get("step") or 0)

    if status in STATUS_RANGE:
        lo, hi = STATUS_RANGE[status]
        if not (lo <= step <= hi):
            out.append({"kind": "status_step", "msg": f"spec 状态是 {status}（允许 Step {lo}–{hi}），看板停在 Step {step}"})
    if status in ("signed", "accepted") and not str(spec.get("sign_hash") or "").strip():
        out.append({"kind": "sign_missing", "msg": f"spec 已经是 {status}，但没有 sign_hash"})

    ok_gates = [g for g in gates if g.get("exit") == 0]
    for rid, r in rings.items():
        if r["state"] not in ("done", "concerns"):
            continue
        at = ring_at.get(rid, "")
        evidence = [
            g for g in ok_gates if g.get("step") == rid and (not at or at_le(g.get("at", ""), at))
        ]
        if not evidence:
            out.append(
                {
                    "kind": "ring_without_gate",
                    "msg": f"环 {rid}「{r['name']}」标了 {r['state']}，但之前没有 exit=0 的门禁事件（gate 要带 --step {rid}）",
                }
            )
    return out


# ---------------------------------------------------------------- 校验（emit 时用）

def validate_event(ev: dict) -> list[str]:
    errs: list[str] = []
    t = ev.get("type")
    by = ev.get("by")
    if t not in ("ring", "gate", "decision", "patrol", "pause", "review", "test", "block", "backlog",
                 "round", "role_dispatch"):
        return [f"未知事件类型：{t!r}"]
    if t == "gate" and by != "gate":
        errs.append("gate 事件只允许 by=gate（闸门脚本），agent 不得伪造")
    if t == "ring":
        if by not in RING_BY:
            errs.append(f"ring 事件只允许 by ∈ {RING_BY}")
        if not (isinstance(ev.get("id"), int) and 1 <= ev["id"] <= 9):
            errs.append("ring 的 id 必须是 1..9")
        if ev.get("state") not in RING_STATES:
            errs.append(f"ring 的 state 必须是 {RING_STATES}")
    if t == "decision":
        if by not in ("user", "lead"):
            errs.append("decision 只允许 by ∈ (user, lead)")
        if not str(ev.get("id", "")).startswith("D-"):
            errs.append("decision 的 id 必须是 D-<数字>")
        if not ev.get("evidence"):
            errs.append("decision 必须带 evidence（依据路径）")
    if t == "patrol" and by not in PATROL_BY:
        errs.append(f"patrol 只允许 by ∈ {PATROL_BY}")
    if t == "pause" and by not in PATROL_BY:
        errs.append(f"pause 只允许 by ∈ {PATROL_BY}")
    if t == "review" and by not in REVIEW_BY:
        errs.append(f"review 只允许 by ∈ {REVIEW_BY}")
    if t == "test" and by not in TEST_BY:
        errs.append(f"test 只允许 by ∈ {TEST_BY}")
    if t == "backlog":
        if not str(ev.get("id", "")).startswith("B-"):
            errs.append("backlog 的 id 必须是 B-<数字>")
        state = ev.get("state") or "open"
        if state not in BACKLOG_STATES:
            errs.append(f"backlog 的 state 必须是 {BACKLOG_STATES}")
        if state == "done" and not ev.get("evidence"):
            errs.append("关闭待办（state=done）必须带 evidence（依据路径），否则等于一键假装完成")
    if t == "block":
        if not str(ev.get("id", "")).startswith("K-"):
            errs.append("block 的 id 必须是 K-<数字>")
        state = ev.get("state") or "open"
        if state not in BLOCK_STATES:
            errs.append(f"block 的 state 必须是 {BLOCK_STATES}")
        if state == "resolved" and not ev.get("evidence"):
            errs.append("解除阻塞（state=resolved）必须带 evidence（依据路径）")
    if t == "round":
        if by not in ("lead", "user"):
            errs.append("round 只允许 by ∈ (lead, user)")
        if not str(ev.get("spec") or "").strip():
            errs.append("round 事件必须带 spec（新轮锁定的契约路径）")
    if t == "role_dispatch":
        # v6.2.1 C3：开发角色派发留痕（角色名 + 时间 + 范围 + 来源 + 理由），check_team_writes 据此判时序
        if by not in ("lead", "user"):
            errs.append("role_dispatch 只允许 by ∈ (lead, user)")
        if ev.get("role") not in DEV_ROLES:
            errs.append(f"role_dispatch 的 role 必须是 {DEV_ROLES}，收到：{ev.get('role')!r}")
        if not str(ev.get("scope") or "").strip():
            errs.append("role_dispatch 必须带 scope（派发范围：改哪些条款/文件）")
        source = str(ev.get("source") or "").strip()
        if source not in DISPATCH_SOURCES:
            errs.append(f"role_dispatch 的 source 必须是 {DISPATCH_SOURCES}，收到：{source!r}")
        if not str(ev.get("reason") or "").strip():
            errs.append("role_dispatch 必须带 reason（为什么派这个开发角色）")
    return errs


# ---------------------------------------------------------------- 子命令

def merge_args_file(args, root: Path) -> str | None:
    """C8（v5.5.0）：--args-file 的 JSON 单对象合并进 args；返回错误消息（None = 成功）。

    动机（issue #47 实测翻车）：PowerShell 会把未加引号的中文引号/括号当语法元素，
    参数被截断或游离，事件静默写不进 ledger。文件传参彻底绕开 shell 引号层。
    JSON 键名与事件字段同名（pass 用 "pass"，options 用 "options"，reversible 布尔均可）；
    与命令行冲突时以文件为准并打 WARN（by/at 的解析器默认值不参与冲突判定，避免噪声）。
    """
    p = Path(args.args_file)
    if not p.is_absolute() and not p.is_file():
        p = root / args.args_file
    try:
        data = json.loads(p.read_text(encoding="utf-8-sig"))
    except OSError as exc:
        return "--args-file 读不到：%s" % exc
    except json.JSONDecodeError as exc:
        return "--args-file 不是合法 JSON：%s" % exc
    if not isinstance(data, dict):
        return "--args-file 必须是 JSON 单对象"
    if not str(data.get("type") or "").strip():
        return "--args-file 缺 type 字段"
    alias = {"options": "option", "pass": "pass_"}
    merged: dict = {}
    for key, val in data.items():
        if key == "type":
            continue
        dest = alias.get(key, key)
        if key == "reversible":
            dest, val = "irreversible", not val
        if key in ("clauses", "members") and isinstance(val, (list, tuple)):
            val = ",".join(str(x) for x in val)
        merged[dest] = val
    conflicts = []
    for key, val in merged.items():
        if key in ("by", "at"):
            continue
        cur = getattr(args, key, None)
        if cur not in (None, [], False) and str(cur) != str(val):
            conflicts.append(key)
    if args.type and args.type != str(data["type"]).strip():
        conflicts.append("type")
    if conflicts:
        print("WARN：%s 以 --args-file 为准（与命令行参数不一致）" % "、".join(conflicts))
    for dest, val in merged.items():
        setattr(args, dest, val)
    args.type = str(data["type"]).strip()
    return None


def cmd_emit(args) -> int:
    root = Path(args.root).resolve()
    if getattr(args, "args_file", None):
        err = merge_args_file(args, root)
        if err:
            print("emit 被拒绝：")
            print("  - " + err)
            return 1
    if not args.type:
        print("emit 被拒绝：")
        print("  - 缺事件类型（位置参数或 --args-file 至少要给一个）")
        return 1
    if args.type == "ring" and args.id is None:
        print("ring 事件必须给 --id")
        return 1
    if args.at:
        # C1：写入口归一为北京时间；解析不了直接拒绝，不落盘
        at = to_beijing(args.at)
        if at is None:
            print("emit 被拒绝：")
            print("  - --at 不是合法 ISO 8601 时间：%r（例：2026-12-04T10:00:00+08:00 或 2026-12-04T02:00:00Z）" % (args.at,))
            return 1
    else:
        at = now_iso()
    ev: dict = {"at": at, "type": args.type, "by": args.by}

    if args.type == "ring":
        try:
            rid = int(str(args.id))
        except (TypeError, ValueError):
            print("ring 的 --id 必须是 1..9 的整数，收到：%r" % (args.id,))
            return 1
        ev.update(id=rid, state=args.state, gate=args.gate or "", elapsed=args.elapsed or "", note=args.note or "")
    elif args.type == "gate":
        ev.update(name=args.name, stage=args.stage or "", step=args.step, exit=args.exit, log=args.log or "")
    elif args.type == "decision":
        ev.update(
            id=args.id,
            step=args.step,
            question=args.question,
            options=args.option or [],
            chosen=args.chosen,
            rationale=args.rationale or "",
            evidence=args.evidence or [],
            reversible=not args.irreversible,
        )
    elif args.type == "patrol":
        ev.update(round=args.round, members=(args.members or "").split(",") if args.members else [], abnormal=args.abnormal or 0)
    elif args.type == "pause":
        ev.update(spec_before_revision=args.spec_before_revision, snapshot=args.snapshot or "")
    elif args.type == "review":
        ev.update(role=args.role or "", stage=args.stage or "", verdict=args.verdict, report=args.report or "")
    elif args.type == "test":
        ev.update(
            clauses=(args.clauses or "").split(",") if args.clauses else [],
            cases=args.cases,
            pass_=args.pass_,
            fail=args.fail,
            skip=args.skip,
            report=args.report or "",
        )
        ev["pass"] = ev.pop("pass_")
    elif args.type == "block":
        ev.update(
            id=args.id,
            desc=args.desc,
            since=ev["at"],
            rounds=args.rounds or 1,
            state=args.state or "open",
            evidence=args.evidence or [],
        )
    elif args.type == "backlog":
        ev.update(
            id=args.id,
            desc=args.desc,
            severity=args.severity or "P2",
            source=args.source or "",
            state=args.state or "open",
            evidence=args.evidence or [],
        )
    elif args.type == "round":
        sp = resolve_spec_arg(args.spec, root)
        if sp is None:
            print("emit 被拒绝：round 事件的 spec 不存在：%r" % (args.spec,))
            return 1
        ev.update(spec=_rel(sp, root), note=args.note or "")
    elif args.type == "role_dispatch":
        ev.update(role=args.role or "", scope=args.scope or "", source=args.source or "",
                  reason=args.reason or "")

    errs = validate_event(ev)
    if errs:
        print("emit 被拒绝：")
        for e in errs:
            print("  - " + e)
        return 1

    append_event(root, ev)
    print(f"已追加 {args.type} 事件 → {ledger_path(root)}")
    # C8（v5.5.0）：写后回读——「没写进去/被截断」当场可见（issue #47 静默失败的根治）
    try:
        tail = [x for x in ledger_path(root).read_text(encoding="utf-8").splitlines() if x.strip()][-1]
        last = json.loads(tail)
        print("回读: at=%s type=%s id=%s" % (last.get("at"), last.get("type"),
                                             last.get("id") or last.get("name") or "—"))
    except Exception as exc:  # noqa: BLE001
        print("回读失败（ledger 末行不可读）：%s" % exc)
        return 1
    if getattr(args, "derive_after", False):
        return cmd_derive(args)
    return 0


def cmd_new_round(args) -> int:
    """C1（v5.5.0）：一条命令开新一轮 = 写 round 事件 + config 锁定新 spec + derive。

    取代「手工连发 9 条 ring pending 模拟复位」的旧做法（issue #40）：
    derive 见到 round 标记后自动把九环归 pending、进度归零，门禁追溯按轮界切分；
    旧轮事件全部保留，时间线仍可查。
    """
    root = Path(args.root).resolve()
    sp = resolve_spec_arg(args.spec, root)
    if sp is None:
        print("new-round 被拒绝：spec 不存在：%r" % (args.spec,))
        return 1
    if args.at:
        at = to_beijing(args.at)
        if at is None:
            print("new-round 被拒绝：--at 不是合法 ISO 8601 时间：%r（例：2026-12-05T10:00:00+08:00）" % (args.at,))
            return 1
    else:
        at = now_iso()
    ev = {"at": at, "type": "round", "by": args.by, "spec": _rel(sp, root), "note": args.note or ""}
    errs = validate_event(ev)
    if errs:
        print("new-round 被拒绝：")
        for e in errs:
            print("  - " + e)
        return 1
    append_event(root, ev)
    round_starts = sum(1 for e in load_ledger(root) if e.get("type") == "round")
    print(f"已记录 round 事件 → {ledger_path(root)}（开第 {round_starts + 1} 轮，spec={ev['spec']}）")
    write_config(root, {"spec": ev["spec"], "pinned_at": at})
    print(f"已锁定 spec：{ev['spec']}")
    return cmd_derive(args)


def cmd_derive(args) -> int:
    root = Path(args.root).resolve()
    events = load_ledger(root)
    spec_path = find_spec(root, getattr(args, "spec", None))
    spec = read_spec(spec_path) if spec_path else {}
    board = derive(events, spec, spec_path, getattr(args, "project", None), root)
    out = board_path(root)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(board, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"已派生 {out}（{len(events)} 条事件）")
    return 0


def cmd_status(args) -> int:
    root = Path(args.root).resolve()
    events = load_ledger(root)
    spec_path = find_spec(root, getattr(args, "spec", None))
    spec = read_spec(spec_path) if spec_path else {}
    board = derive(events, spec, spec_path, getattr(args, "project", None), root)
    cur = board["current"]
    st = board["stats"]
    errs = []
    if not events:
        errs.append("ledger 为空")
    if spec_path is None:
        errs.append("找不到 spec（docs/specs/*.md）")
    print("ship-it 看板状态（ledger status）")
    print("-" * 58)
    print(f"项目    : {board['meta']['project']}")
    print(f"spec    : {board['meta']['spec'] or '未找到'}  status={board['meta']['status'] or '—'}")
    print(f"现在在哪: Step {cur['step']} {cur['name']}  门禁={cur['gate'] or '—'}({cur['gate_state']})")
    print(f"进度    : {st['done']}/{st['total']} 步   事件 {st['events']} 条   决策 {st['decisions']} 条   门禁 {st['gates']} 次")
    print(f"最近事件: {board['meta']['updated'] or '—'}")
    print("-" * 58)
    for n in drain_notes():
        print("提示    : " + n)
    conflicts = board.get("conflicts") or []
    if conflicts:
        # 冲突时不能报「数据可用」：看板自己都说对不上，先修
        print(f"冲突    : {len(conflicts)} 项")
        for c in conflicts:
            print("  - " + str(c.get("msg", "")))
        print("-" * 58)
        print("结论：看板与 spec 有冲突，先修再推进")
        return 1
    if errs:
        print("提示：" + "；".join(errs))
        return 2 if not events else 0
    print("结论：看板数据可用")
    return 0


def cmd_config(args) -> int:
    root = Path(args.root).resolve()
    updates: dict = {}
    if args.spec:
        p = Path(args.spec)
        target = p if p.is_absolute() else (root / p)
        if not target.exists():
            print("config 被拒绝：spec 不存在：%s" % args.spec)
            return 1
        rel = target.resolve().relative_to(root.resolve()).as_posix() if target.resolve().is_relative_to(root.resolve()) else target.as_posix()
        updates["spec"] = rel
        updates["pinned_at"] = args.at or now_iso()
    for key in ("track", "mode", "issue"):
        val = getattr(args, key, None)
        if val:
            updates[key] = val
    if updates:
        path = write_config(root, updates)
        for k, v in updates.items():
            print("%-9s: %s" % (k, v))
        print("已写入 %s" % path)
        return 0
    cfg = read_config(root)
    print("docs/board/%s" % CONFIG_NAME)
    print("-" * 58)
    if not cfg:
        print("（空）未锁定 spec，derive 会取 docs/specs/ 里文件名最新的一个")
        return 0
    print("spec      : %s" % (cfg.get("spec") or "—"))
    print("track     : %s" % (cfg.get("track") or "—"))
    print("mode      : %s" % (cfg.get("mode") or "—"))
    print("issue     : %s" % (cfg.get("issue") or "—"))
    print("pinned_at : %s" % (cfg.get("pinned_at") or "—"))
    return 0


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description="ship-it 看板事件流（ledger）")
    sub = ap.add_subparsers(dest="cmd", required=True)

    def add_common(p):
        p.add_argument("--root", default=".", help="项目根（默认当前目录）")
        p.add_argument("--at", default=None, help="事件时间（默认现在，ISO 8601）")

    e = sub.add_parser("emit", help="追加一个事件（唯一写入口）")
    add_common(e)
    e.add_argument("--derive-after", action="store_true", help="追加后立即派生 board.json")
    e.add_argument("--project", default=None)
    e.add_argument("--spec", default=None)
    e.add_argument("type", nargs="?", default=None,
                   choices=["ring", "gate", "decision", "patrol", "pause", "review", "test", "block", "backlog",
                            "round", "role_dispatch"])
    e.add_argument("--args-file", default=None,
                   help="C8（v5.5.0）：JSON 单对象文件路径，承载全部事件字段；彻底绕开 shell 引号，冲突时以文件为准")
    e.add_argument("--by", default="lead", help="写入者：gate/lead/user/auditor/referee/security/tester")
    e.add_argument("--id", default=None, help="ring 用步号 1..9；decision/block/backlog 用 D-n / K-n / B-n")
    e.add_argument("--state", default=None,
                   choices=list(RING_STATES) + ["open", "resolved"],
                   help="ring 用进度状态；backlog 用 open|done；block 用 open|resolved")
    e.add_argument("--gate", default=None)
    e.add_argument("--elapsed", default=None)
    e.add_argument("--note", default=None)
    e.add_argument("--name", default=None, help="gate 检查名")
    e.add_argument("--stage", default=None)
    e.add_argument("--step", type=int, default=None)
    e.add_argument("--exit", type=int, default=None)
    e.add_argument("--log", default=None)
    e.add_argument("--question", default=None)
    e.add_argument("--option", action="append", help="选项，可重复")
    e.add_argument("--chosen", default=None)
    e.add_argument("--rationale", default=None)
    e.add_argument("--evidence", action="append", help="依据路径，可重复")
    e.add_argument("--irreversible", action="store_true")
    e.add_argument("--round", type=int, default=None)
    e.add_argument("--members", default=None)
    e.add_argument("--abnormal", type=int, default=None)
    e.add_argument("--spec-before-revision", dest="spec_before_revision", default=None)
    e.add_argument("--snapshot", default=None)
    e.add_argument("--role", default=None)
    e.add_argument("--verdict", default=None, choices=["PASS", "DEVIATION", "BLOCK"])
    e.add_argument("--report", default=None)
    e.add_argument("--clauses", default=None)
    e.add_argument("--cases", type=int, default=None)
    e.add_argument("--pass", dest="pass_", type=int, default=None)
    e.add_argument("--fail", type=int, default=None)
    e.add_argument("--skip", type=int, default=None)
    e.add_argument("--desc", default=None)
    e.add_argument("--severity", default=None)
    e.add_argument("--source", default=None)
    e.add_argument("--rounds", type=int, default=None)
    e.add_argument("--scope", default=None, help="role_dispatch 派发范围（v6.2.1 C3）")
    e.add_argument("--reason", default=None, help="role_dispatch 派发理由（v6.2.1 C3）")

    d = sub.add_parser("derive", help="从 ledger + spec 派生 board.json")
    add_common(d)
    d.add_argument("--spec", default=None)
    d.add_argument("--project", default=None)

    s = sub.add_parser("status", help="一行自检")
    add_common(s)
    s.add_argument("--spec", default=None)
    s.add_argument("--project", default=None)

    c = sub.add_parser("config", help="锁定当前 spec / 记录本轮轨道与形态")
    add_common(c)
    c.add_argument("--spec", default=None, help="要锁定的 spec 路径（省略则显示当前配置）")
    c.add_argument("--track", default=None, help="本轮变更轨道：feature/bug/refactor/perf/framework/spike")
    c.add_argument("--mode", default=None, help="本轮执行形态：0 单干 / 1 小改 / 2 中改 / 3 大改")
    c.add_argument("--issue", default=None, help="本轮 issue 口径：不记录 / 只记录 / 记录并跟进")

    nr = sub.add_parser("new-round", help="开新一轮：round 事件 + 锁定新 spec + derive（C1，v5.5.0）")
    add_common(nr)
    nr.add_argument("--spec", required=True, help="新轮契约路径（必须存在；相对当前目录或项目根）")
    nr.add_argument("--note", default=None, help="开轮备注（可空）")
    nr.add_argument("--by", default="lead", choices=["lead", "user"])
    nr.add_argument("--project", default=None)

    return ap


def main() -> int:
    # 允许 --root / --at 写在子命令前后任意位置（argparse 默认只能写子命令后，容易踩）
    argv = sys.argv[1:]
    hoisted: dict[str, str] = {}
    rest: list[str] = []
    i = 0
    while i < len(argv):
        if argv[i] in ("--root", "--at") and i + 1 < len(argv):
            hoisted[argv[i][2:]] = argv[i + 1]
            i += 2
            continue
        rest.append(argv[i])
        i += 1

    args = build_parser().parse_args(rest)
    for k, v in hoisted.items():
        setattr(args, k, v)
    if not getattr(args, "root", None):
        args.root = "."
    if not getattr(args, "at", None):
        args.at = None

    if args.cmd == "emit":
        return cmd_emit(args)
    if args.cmd == "new-round":
        return cmd_new_round(args)
    if args.cmd == "derive":
        return cmd_derive(args)
    if args.cmd == "status":
        return cmd_status(args)
    if args.cmd == "config":
        return cmd_config(args)
    return 2


if __name__ == "__main__":
    sys.exit(main())
