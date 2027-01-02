#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""issue_loop.py — issue 队列管理（v8.3.0 / #8）：sync / next / mark / register。

设计文档 §4.3：queue.json 管理 issue 队列、优先级、状态。

用法：
    python ship-it/scripts/issue_loop.py sync --repo owner/name
    python ship-it/scripts/issue_loop.py next
    python ship-it/scripts/issue_loop.py mark --issue 8 --state done --round 3
    python ship-it/scripts/issue_loop.py register --title "[P1] xxx" --body "..." --from 8

设计：
    - sync：gh issue list → docs/issue-loop/queue.json（只读 GitHub，幂等）
    - next：按 score 取最高（只读，不改队列；同分取编号最小）
    - mark：改本地队列状态（不改 GitHub issue 状态）
    - register：唯一允许调 gh issue create 的命令

优先级算法（设计文档 §4.3 + 用户 2026-12-30 决策）：
    priority:top  → 1000（覆盖一切，不再叠加）
    priority:P0   → 500
    priority:P1   → 400
    priority:P2   → 200
    priority:P3   → 100
    无标签        → 100（+ 警告）
    + 被依赖数 × 50
    + min(等待天数, 30) × 2
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

# --- 常量（单点定义，测试与实现共用）---

# 优先级标签 → 基础分。priority:top 是终值，不叠加其他项。
PRIORITY_SCORES = {
    "priority:P0": 500,
    "priority:P1": 400,
    "priority:P2": 200,
    "priority:P3": 100,
}
DEFAULT_SCORE = 100          # 无 priority 标签
TOP_SCORE = 1000             # priority:top：终值，不叠加
DEPENDENT_BONUS = 50         # 每被依赖一次
WAIT_DAYS_CAP = 30           # 等待天数封顶
WAIT_DAYS_BONUS = 2          # 每天加分

VALID_STATES = ("pending", "in_progress", "done", "failed", "blocked")

QUEUE_REL = "docs/issue-loop/queue.json"

DEPENDENCY_HEADING_RE = re.compile(r"^##\s*依赖\s*$", re.M)
ISSUE_REF_RE = re.compile(r"#(\d+)")
PRIORITY_LABEL_RE = re.compile(r"^priority:(P[0-3]|top)$")


# --- 优先级算法（C2：纯函数，now 由调用方传入）---

def parse_priority_labels(labels):
    """从 labels 提取优先级。返回 (base_score, label_name 或 None)。

    priority:top 优先于任何 P0-P3（设计文档：「用户说现在做 → 直接 1000」）。
    """
    names = [l if isinstance(l, str) else l.get("name", "") for l in labels]
    if "priority:top" in names:
        return TOP_SCORE, "priority:top"
    for name in names:
        if name in PRIORITY_SCORES:
            return PRIORITY_SCORES[name], name
    return DEFAULT_SCORE, None


def parse_dependency_refs(body):
    """从 issue 正文的「## 依赖」段解析出被引用的 issue 号集合。

    格式实测：`- #61` / `- #64` / `无。`。
    解析不出数字时忽略该行，不崩。
    """
    if not body:
        return set()
    match = DEPENDENCY_HEADING_RE.search(body)
    if not match:
        return set()
    # 取「## 依赖」之后到下一个 ## 之前
    rest = body[match.end():]
    next_heading = re.search(r"^##\s", rest, re.M)
    section = rest[:next_heading.start()] if next_heading else rest
    return {int(n) for n in ISSUE_REF_RE.findall(section)}


def count_dependents(target_number, all_issues):
    """统计有多少个其他 issue 依赖 target_number。

    all_issues: [{"number": int, "body": str}, ...]
    """
    return sum(
        1 for it in all_issues
        if it.get("number") != target_number
        and target_number in parse_dependency_refs(it.get("body") or "")
    )


def compute_score(labels, created_at, dependents, now):
    """算优先级分数（C2：纯函数）。

    labels     : [str] 或 [{"name": str}]
    created_at : ISO8601 字符串或 aware datetime
    dependents : int，被依赖次数
    now        : aware datetime（由调用方传入，保证可测）

    返回 (score: int, reasons: [str])
    """
    base, label = parse_priority_labels(labels)
    reasons = []

    # priority:top 是终值，不叠加（设计文档「直接 1000」）
    if label == "priority:top":
        return TOP_SCORE, ["priority:top = %d（终值，不叠加）" % TOP_SCORE]

    reasons.append("%s = %d" % (label or "无 priority 标签", base))

    if dependents:
        bonus = dependents * DEPENDENT_BONUS
        reasons.append("被依赖 %d 次 × %d = +%d" % (dependents, DEPENDENT_BONUS, bonus))
    else:
        bonus = 0

    wait_days = _wait_days(created_at, now)
    capped = min(wait_days, WAIT_DAYS_CAP)
    wait_bonus = capped * WAIT_DAYS_BONUS
    reasons.append("等待 %d 天（封顶 %d）× %d = +%d" % (
        wait_days, WAIT_DAYS_CAP, WAIT_DAYS_BONUS, wait_bonus))

    return base + bonus + wait_bonus, reasons


def _wait_days(created_at, now):
    """算等待天数（非负整数）。created_at 支持 str 或 datetime。"""
    if isinstance(created_at, str):
        try:
            created = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
        except ValueError:
            return 0
    else:
        created = created_at
    if created.tzinfo is None:
        created = created.replace(tzinfo=timezone.utc)
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    delta = (now - created).days
    return max(0, delta)


# --- gh CLI 封装 ---

def run_gh(args, cwd=None):
    """调 gh CLI。返回 (returncode, stdout, stderr)。"""
    try:
        proc = subprocess.run(
            ["gh"] + list(args),
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            cwd=str(cwd) if cwd else None,
        )
        return proc.returncode, proc.stdout or "", proc.stderr or ""
    except FileNotFoundError:
        return 127, "", "gh CLI 未安装（https://cli.github.com/）"
    except OSError as exc:
        return 1, "", str(exc)


def fetch_issues(repo):
    """拉取 open issue。返回 (issues, error)。

    issues: [{"number", "title", "labels", "createdAt", "body"}]
    """
    code, out, err = run_gh([
        "issue", "list", "--repo", repo, "--state", "open", "--limit", "1000",
        "--json", "number,title,labels,createdAt,body",
    ])
    if code == 127:
        return None, "gh CLI 未安装（https://cli.github.com/）"
    if code != 0:
        return None, "gh issue list 失败（退出码 %d）：%s" % (code, err.strip()[:300])
    try:
        data = json.loads(out)
    except json.JSONDecodeError as exc:
        return None, "gh 输出不是合法 JSON：%s" % exc
    if not isinstance(data, list):
        return None, "gh 输出不是数组"
    return data, None


# --- C1: sync ---

def build_queue(issues, repo, now):
    """把 gh 的 issue 列表转成 queue 结构（纯函数，可测）。

    返回 (queue_dict, warnings, skipped)
    """
    warnings = []
    skipped = 0
    no_label_numbers = []
    items = []

    for it in issues:
        number = it.get("number")
        title = it.get("title")
        if not isinstance(number, int) or not isinstance(title, str) or not title.strip():
            skipped += 1
            continue
        labels = it.get("labels") or []
        base, label = parse_priority_labels(labels)
        if label is None:
            no_label_numbers.append(number)
        dependents = count_dependents(number, issues)
        score, reasons = compute_score(labels, it.get("createdAt") or "", dependents, now)
        items.append({
            "number": number,
            "title": title.strip(),
            "priority": base,
            "score": score,
            "reasons": reasons,
            "state": "pending",
            "dependents": dependents,
        })

    if no_label_numbers:
        warnings.append(
            "以下 %d 个 issue 没打 priority 标签，按 %d 分处理（建议补标签）：%s" % (
                len(no_label_numbers), DEFAULT_SCORE,
                "、".join("#%d" % n for n in sorted(no_label_numbers))))

    queue = {
        "repo": repo,
        "synced_at": now.isoformat(timespec="seconds"),
        "total": len(items),
        "skipped": skipped,
        "items": items,
    }
    return queue, warnings, skipped


def load_queue(path):
    """读 queue.json。返回 (queue, error)。"""
    if not path.is_file():
        return None, "队列不存在：%s（先跑 sync）" % path
    try:
        return json.loads(path.read_text(encoding="utf-8")), None
    except (OSError, json.JSONDecodeError) as exc:
        return None, "读队列失败：%s" % exc


def save_queue(path, queue):
    """写 queue.json（强制 LF，UTF-8）。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(queue, ensure_ascii=False, indent=2) + chr(10)
    path.write_bytes(text.replace(chr(13) + chr(10), chr(10)).encode('utf-8'))
def merge_preserved_states(new_queue, old_queue):
    """C1 不变式：sync 不覆盖已有终态（done/failed/blocked/in_progress）。

    只对 number 相同的 item 保留 state 与 rounds。
    """
    if not old_queue:
        return new_queue
    old_by_number = {it.get("number"): it for it in old_queue.get("items", [])
                     if isinstance(it.get("number"), int)}
    for it in new_queue.get("items", []):
        old = old_by_number.get(it.get("number"))
        if old and old.get("state") in VALID_STATES and old.get("state") != "pending":
            it["state"] = old["state"]
            if "rounds" in old:
                it["rounds"] = old["rounds"]
    return new_queue


def cmd_sync(args, root):
    now = datetime.now(timezone.utc).astimezone()
    issues, err = fetch_issues(args.repo)
    if err:
        print("ERROR: " + err, file=sys.stderr)
        return 1

    queue, warnings, skipped = build_queue(issues, args.repo, now)
    path = root / QUEUE_REL

    # 保留已有状态（C1 不变式）
    old, _ = load_queue(path)
    queue = merge_preserved_states(queue, old)

    save_queue(path, queue)

    print("已同步 %d 个 issue → %s" % (queue["total"], path))
    if skipped:
        print("跳过 %d 条（缺 number 或 title）" % skipped)
    for w in warnings:
        print("WARN: " + w)
    return 0


# --- C3: next ---

def pick_next(queue):
    """从队列取 score 最高的 pending item（纯函数）。

    返回 (item, error)。同分取 number 最小（确定性）。
    """
    pending = [it for it in queue.get("items", []) if it.get("state") == "pending"]
    if not pending:
        return None, "无待办（队列里没有 state=pending 的 issue）"
    best = max(pending, key=lambda it: (it.get("score", 0), -it.get("number", 0)))
    return best, None


def cmd_next(args, root):
    path = root / QUEUE_REL
    queue, err = load_queue(path)
    if err:
        print("ERROR: " + err, file=sys.stderr)
        return 1

    item, err = pick_next(queue)
    if err:
        print(err)
        return 2  # 与「出错」区分（设计：无待办不是错误）

    print("#%d  %s" % (item["number"], item["title"]))
    print("  score : %d" % item.get("score", 0))
    print("  state : %s" % item.get("state"))
    for r in item.get("reasons", []):
        print("  + " + r)
    return 0


# --- C4: mark ---

def apply_mark(queue, number, new_state, round_no, now):
    """改队列里某个 issue 的状态（纯函数）。返回 (queue, error)。

    C4 不变式：不改 GitHub issue 状态（只改本地队列）。
    重复 mark 同一 issue 同一 state 幂等（不重复追加 rounds 记录）。
    """
    if new_state not in VALID_STATES:
        return queue, "非法 state：%r（合法值：%s）" % (new_state, " / ".join(VALID_STATES))

    target = None
    for it in queue.get("items", []):
        if it.get("number") == number:
            target = it
            break
    if target is None:
        return queue, "issue #%d 不在队列里（先跑 sync）" % number

    rounds = target.setdefault("rounds", [])
    # 幂等：同 round + 同 state 不重复追加
    if rounds and rounds[-1].get("round") == round_no and rounds[-1].get("state") == new_state:
        target["state"] = new_state
        return queue, None

    target["state"] = new_state
    rounds.append({
        "round": round_no,
        "state": new_state,
        "at": now.isoformat(timespec="seconds"),
    })
    return queue, None


def cmd_mark(args, root):
    path = root / QUEUE_REL
    queue, err = load_queue(path)
    if err:
        print("ERROR: " + err, file=sys.stderr)
        return 1

    now = datetime.now(timezone.utc).astimezone()
    queue, err = apply_mark(queue, args.issue, args.state, args.round, now)
    if err:
        print("ERROR: " + err, file=sys.stderr)
        return 1

    save_queue(path, queue)
    print("已标记 #%d → %s（round %d）" % (args.issue, args.state, args.round))
    return 0


# --- C5: register ---

def cmd_register(args, root):
    """派生新 issue（唯一允许写 GitHub 的命令）。"""
    # 1. 建 issue
    code, out, err = run_gh([
        "issue", "create", "--repo", args.repo,
        "--title", args.title, "--body", args.body,
    ])
    if code == 127:
        print("ERROR: gh CLI 未安装", file=sys.stderr)
        return 1
    if code != 0:
        print("ERROR: gh issue create 失败（退出码 %d）：%s" % (code, err.strip()[:300]),
              file=sys.stderr)
        return 1

    m = re.search(r"/issues/(\d+)", out)
    if not m:
        print("ERROR: 无法从 gh 输出解析新 issue 号：%r" % out.strip()[:200], file=sys.stderr)
        return 1
    new_number = int(m.group(1))

    # 2. 校验 --from（不存在则警告，不阻断）
    if args.from_issue is not None:
        code2, _out2, _err2 = run_gh([
            "issue", "view", str(args.from_issue), "--repo", args.repo, "--json", "number",
        ])
        if code2 != 0:
            print("WARN: --from #%d 不存在或读不到，派生关系仍记录但不校验" % args.from_issue)

    # 3. 进队列
    path = root / QUEUE_REL
    queue, err = load_queue(path)
    if err:
        print("WARN: %s——新 issue #%d 已建，但未进队列（先跑 sync 再 register）" % (err, new_number))
        return 0

    now = datetime.now(timezone.utc).astimezone()
    # 新 issue 的优先级从标题前缀取，取不到则 100
    labels = []
    pm = re.match(r"^\[(P[0-3])\]", args.title)
    if pm:
        labels.append("priority:" + pm.group(1))

    score, reasons = compute_score(labels, now, 0, now)
    item = {
        "number": new_number,
        "title": args.title.strip(),
        "priority": parse_priority_labels(labels)[0],
        "score": score,
        "reasons": reasons,
        "state": "pending",
        "dependents": 0,
    }
    if args.from_issue is not None:
        item["derived_from"] = args.from_issue
    queue.setdefault("items", []).append(item)
    queue["total"] = len(queue["items"])
    save_queue(path, queue)

    print("已创建 issue #%d 并进队列：%s" % (new_number, args.title.strip()))
    return 0


# --- CLI ---

def build_parser():
    ap = argparse.ArgumentParser(
        description="issue 队列管理（v8.3.0 / #8）：sync / next / mark / register")
    ap.add_argument("--root", default=".", help="项目根（默认当前目录）")
    sub = ap.add_subparsers(dest="command", required=True)

    p_sync = sub.add_parser("sync", help="gh issue list → queue.json")
    p_sync.add_argument("--repo", required=True, help="owner/name")
    p_sync.set_defaults(func=cmd_sync)

    p_next = sub.add_parser("next", help="取 score 最高的 pending issue")
    p_next.set_defaults(func=cmd_next)

    p_mark = sub.add_parser("mark", help="改队列状态（不改 GitHub）")
    p_mark.add_argument("--issue", type=int, required=True)
    p_mark.add_argument("--state", required=True, help=" / ".join(VALID_STATES))
    p_mark.add_argument("--round", type=int, default=0)
    p_mark.set_defaults(func=cmd_mark)

    p_reg = sub.add_parser("register", help="派生新 issue 并进队列（唯一写 GitHub 的命令）")
    p_reg.add_argument("--repo", required=True, help="owner/name")
    p_reg.add_argument("--title", required=True)
    p_reg.add_argument("--body", default="")
    p_reg.add_argument("--from", dest="from_issue", type=int, default=None)
    p_reg.set_defaults(func=cmd_register)

    return ap


def main(argv=None):
    ap = build_parser()
    args = ap.parse_args(argv)
    root = Path(args.root).resolve()
    return args.func(args, root)


if __name__ == "__main__":
    sys.exit(main())
