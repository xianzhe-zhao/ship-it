#!/usr/bin/env python3
"""ship-it 看板机器校验（check_board v3）

三层：
    A 事件层（ledger.jsonl）：时间单调、时间格式、gate 来源、done 有证据、依据限域、幂等
    B 看板层（board.json）：结构、步号、假绿、日志、决策
    C 样式层（board.css / gen-board.mjs）：裸颜色、间距刻度、亮暗成对、字重、Tabs、
      .path 用法、内联样式、可访问性、设计锁；默认只告警，--strict-style 才判红

用法:
    python ship-it/board/check_board.py
    python ship-it/board/check_board.py --root . --spec docs/specs/2026-12-04-x.md
    python ship-it/board/check_board.py --json
    python ship-it/board/check_board.py --strict-style

退出码: 0 通过 / 1 不通过 / 2 找不到 ledger 与 board（视为跳过）
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ledger as L  # noqa: E402

# v6.1.0 C3：状态/签名不一致时的可操作修复命令（不自动改 board.json）
SYNC_HINT = "python ship-it/board/ledger.py derive && node ship-it/board/gen-board.mjs"


def normalize_css_text(text: str) -> str:
    """S10 与 sync-hub 同一规则：去 BOM、CRLF/CR 归一为 LF 后再算 sha。"""
    return text.lstrip("\ufeff").replace("\r\n", "\n").replace("\r", "\n")


EVIDENCE_PREFIX = L.EVIDENCE_PREFIX


def norm(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, indent=2)


def L_json_copy(obj):
    """深拷贝一个 JSON 结构（只用标准库，避免 import copy 带来的写时共享坑）。"""
    return json.loads(json.dumps(obj, ensure_ascii=False))


def event_path(root: Path, ev: dict, rel: str) -> tuple[Path | None, str]:
    """把一条事件里的相对路径解析成绝对路径（C1/C4 #24 + C5 v8.1.0）。

    共享 ledger 后，事件可能来自别的工作区：它的 `log` / `evidence` 是**相对那个工作区根**的。
    分三种情况：
      · 事件带 `workspace_path` —— 存活判定以 `git worktree list --porcelain` 为准（C5）：
        登记在册则按该工作区根解析；已从登记里移除（worktree 被删 / 空壳残留）则回退
        主仓库根，存在就 ok，否则 ("no-ws") 跳过判定；git 不可用时按「存活未知」，
        先试工作区根再回退主仓库根；
      · 事件无 `workspace_path`（旧格式 / 并行会话仍在跑旧代码）—— 它归入
        `legacy_workspace`（缺省 dev-main = 主仓库），按主仓库根解析；
      · 非 git 环境（board_root == root）—— 就是当前 root，行为与改动前一致。

    具体实现与 `emit` 侧的 `validate_waive_files` 共用 `L.event_rel_path`，避免两处口径漂移。
    返回 (绝对路径, 状态)：("ok") 可判定 / ("no-ws") 跳过判定。
    """
    return L.event_rel_path(root, ev, rel)


def check_ledger(root: Path, events: list[dict], spec: dict, spec_path, board_obj: dict | None):
    """A 层：事件流自己的规矩。"""
    errors: list[str] = []
    warnings: list[str] = []
    passes: list[str] = []

    if not events:
        return passes, ["ledger 为空，看板还没有任何事件"], errors

    # A1 每行可解析（load_ledger 已保证，这里只看是否有 type）
    bad = [e for e in events if not e.get("type")]
    if bad:
        errors.append("有 %d 条事件缺 type 字段" % len(bad))
    else:
        passes.append("事件格式：%d 条全部有 type" % len(events))

    # A2 时间单调（追加序 = 时间序；混时区按真实时刻比，不按字符串比）
    # C5（#24）：多工作区共享同一份 ledger 时，两个工作区并行推进必然交错——
    # 全局单调不再成立，改成**按工作区内单调**：同一工作区的事件序列必须递增，
    # 跨工作区之间不比较。单工作区 / 旧 ledger 下与改动前完全等价（只有一个分组）。
    inversions = []
    by_ws: dict[str, list[tuple[int, str]]] = {}
    # 必须用 `_line`（文件真实行号），不能用 enumerate 的序号：load_ledger 默认按 at 排序过，
    # 用排序后的序号检查「是否单调」等于同义反复，校验会彻底失效。
    for e in events:
        ws = L.workspace_of(e, L.legacy_workspace(root))
        by_ws.setdefault(ws, []).append((int(e.get("_line") or 0), str(e.get("at") or "")))
    for rows in by_ws.values():
        rows.sort()  # 按真实行号排，才是文件里的实际顺序
    for ws, rows in by_ws.items():
        for j in range(len(rows) - 1):
            line_a, a = rows[j]
            line_b, b = rows[j + 1]
            if a and b and not L.at_le(a, b):
                inversions.append((ws, line_a, a, line_b, b))
    if inversions:
        for ws, line_a, a, line_b, b in inversions[:3]:
            errors.append("时间倒序（工作区 %s）：第 %d 行 %s 晚于第 %d 行 %s" % (ws, line_a, a, line_b, b))
    else:
        passes.append("时间单调：%d 条事件在工作区内按追加序递增（%d 个工作区）" % (len(events), len(by_ws)))

    # A2b 时区口径：全库必须是 +08:00（北京时间）；别的偏移只可能来自手改或绕过 emit
    bad_tz = []
    for e in events:
        at = str(e.get("at") or "")
        if not at:
            continue
        dt = L.parse_at(at)
        if dt is None:
            bad_tz.append((e.get("_line", "-"), at, "不是合法 ISO 8601"))
        elif not L.has_explicit_offset(at):
            bad_tz.append((e.get("_line", "-"), at, "缺时区后缀（要写 +08:00）"))
        elif dt.utcoffset() != L.BEIJING.utcoffset(None):
            bad_tz.append((e.get("_line", "-"), at, "偏移不是 +08:00"))
    if bad_tz:
        for line, at, why in bad_tz[:3]:
            errors.append("第 %s 行的 at 不合规：%s（%s）" % (line, at, why))
    else:
        passes.append("时区口径：%d 条事件全部 +08:00（北京时间）" % len(events))

    # A3 gate 来源
    forged = [e for e in events if e.get("type") == "gate" and e.get("by") != "gate"]
    if forged:
        errors.append("有 %d 条 gate 事件不是闸门写的（by≠gate）：%s" % (len(forged), forged[0].get("name")))
    else:
        gates_n = sum(1 for e in events if e.get("type") == "gate")
        if gates_n:
            passes.append("门禁来源：%d 条 gate 全部 by=gate" % gates_n)

    # A4 ring done/concerns 必须有 exit=0 且 step 匹配的门禁先于它（C1：只追最新轮界之后的门禁）
    # C5（#24）：轮界必须**按工作区各自算**。共享 ledger 下全局下标会把别的工作区的 round 当成
    # 自己的轮界——实测 103 个 done ring 里 101 个被排除在 A4 之外（等于整条校验失效）。
    by_ws_events: dict[str, list[dict]] = {}
    for e in events:
        by_ws_events.setdefault(L.workspace_of(e, L.legacy_workspace(root)), []).append(e)
    missing = []
    done_total = 0
    for ws, group in by_ws_events.items():
        boundary = L.round_boundary(group)
        done_rings = [e for i, e in enumerate(group)
                      if i > boundary and e.get("type") == "ring" and e.get("state") in ("done", "concerns")]
        gate_evs = [e for i, e in enumerate(group)
                    if i > boundary and e.get("type") == "gate" and e.get("exit") == 0]
        done_total += len(done_rings)
        for r in done_rings:
            rid, at = r.get("id"), str(r.get("at") or "")
            ok = any(g.get("step") == rid and (not at or L.at_le(g.get("at") or "", at)) for g in gate_evs)
            if not ok:
                missing.append((ws, rid))
    if missing:
        # 单工作区（旧 ledger）时沿用旧文案「环 N」，保持既有用例与使用者习惯不变；
        # 多工作区才带工作区名区分。
        multi = len(by_ws_events) > 1
        items = sorted(set(missing))
        detail = "、".join(("环 %s（%s）" % (rid, ws)) if multi else ("环 %s" % rid) for ws, rid in items[:6])
        errors.append("以下环标了完成，但之前没有 exit=0 且 --step 指向该环的门禁事件：%s" % detail)
    elif done_total:
        passes.append("完成有据：%d 个完成环都能追到 exit=0 的门禁（按工作区各算轮界）" % done_total)

    # A5 决策依据限域（只认 docs/specs/ 与 docs/reviews/）
    # C1/C4（#24）：依据路径相对「事件所属工作区根」解析，不是相对当前工作区
    bad_ev = []
    skipped_ws = 0
    for e in events:
        if e.get("type") != "decision":
            continue
        for item in e.get("evidence") or []:
            p = str(item).split("#", 1)[0].strip()
            if not L.evidence_in_scope(p):
                bad_ev.append((e.get("id"), p, "不在 docs/specs 或 docs/reviews"))
                continue
            target, state = event_path(root, e, p)
            if state == "no-ws":
                skipped_ws += 1
                continue
            if not target.exists():
                bad_ev.append((e.get("id"), p, "路径不存在"))
    if bad_ev:
        for did, p, why in bad_ev[:3]:
            errors.append("决策 %s 的依据不合规：%s（%s）" % (did, p, why))
    else:
        dec_n = sum(1 for e in events if e.get("type") == "decision")
        if dec_n:
            passes.append("决策依据：%d 条全部可追且在允许目录%s" % (
                dec_n, "（跳过 %d 条来自已不存在工作区的依据）" % skipped_ws if skipped_ws else ""))

    # A7（C9，v8.1.0）：waive 的 target 必须命中一条既有事件；waive 自身的 evidence 必须可追。
    # 命中判定基于全量 events（不是 board.json 的 gates 视图）。
    pairs = waive_matches(events, L.legacy_workspace(root))
    if pairs:
        orphans = []
        for w, hit in pairs:
            if hit is None:
                orphans.append("%s / %s（工作区 %s）" % (
                    w.get("target_name"), w.get("target_at"), w.get("target_workspace")))
        if orphans:
            for item in orphans[:3]:
                errors.append("豁免指向的事件不存在：%s——waive 的四键（target_at / target_type / "
                              "target_name / target_workspace）必须能唯一命中一条既有事件" % item)
        else:
            passes.append("豁免可追：%d 条 waive 全部命中既有事件" % len(pairs))
        # waive 自身的 evidence 纳入证据清单并校验存在性（不参与被豁免判定，避免循环）
        bad_w = []
        for w, _hit in pairs:
            for item in w.get("evidence") or []:
                p = str(item).split("#", 1)[0].strip()
                if not L.evidence_in_scope(p):
                    bad_w.append((w.get("target_name"), p, "不在 docs/specs 或 docs/reviews"))
                    continue
                target, state = event_path(root, w, p)
                if state == "no-ws":
                    continue
                if not target.exists():
                    bad_w.append((w.get("target_name"), p, "路径不存在"))
        if bad_w:
            for name, p, why in bad_w[:3]:
                errors.append("豁免 %s 的依据不合规：%s（%s）" % (name, p, why))
        elif pairs:
            passes.append("豁免依据：%d 条 waive 的 evidence 全部可追" % len(pairs))

    # A6 幂等：重算 == 磁盘
    if board_obj is not None:
        recomputed = L.derive(events, spec, spec_path, None, root)
        # C3（v8.1.0）：**不再排除任何字段**。meta.project 已换源为主仓库根目录名，
        # meta.root / current_workspace 已不再产出——排除它们只会让旧产物静默通过。
        left = L_json_copy(recomputed)
        right = L_json_copy(board_obj)
        if norm(left) != norm(right):
            # C7（v8.2.0）：差异键按「两侧顶层键的并集」动态列出，不再写死十元组——
            # 写死清单在 schema 3 下会漏掉 schema / waives 之类的新键，让错误文案误导。
            diffs = sorted(
                k for k in (set(left) | set(right))
                if norm(left.get(k)) != norm(right.get(k))
            )
            hint = "（如果刚新增/删除过 docs/specs 下的 spec，是自动选取变了：跑 `ledger.py config --spec <路径>` 锁住当前契约）"
            errors.append(
                "看板不是 ledger 的派生结果（不一致字段：%s）——有人手改了 board.json？跑 ledger.py derive 重算%s"
                % ("、".join(diffs) or "未知", hint)
            )
        else:
            passes.append("幂等：board.json 与重算结果一致")

    return passes, warnings, errors


def check_board_obj(board: dict, root: Path, spec: dict | None, spec_path,
                    waive_pairs: list[tuple[dict, dict | None]] | None = None):
    """B 层：派生文件自己的规矩。

    `waive_pairs` 是 `waive_matches()` 的结果（C9）：被成功豁免的 gate 事件，其 `log`
    不再要求文件存在。
    """
    errors: list[str] = []
    warnings: list[str] = []
    passes: list[str] = []

    # C6（v8.2.0）：两种形状——schema 3（顶层去视角）与 legacy（顶层即当前工作区视角）。
    # 判据是「workspaces[] 是否为非空数组」，与 derive 的两条分支一一对应。
    ws_list = board.get("workspaces")
    is_multi = isinstance(ws_list, list) and len(ws_list) > 0

    missing = [k for k in ("meta", "current", "rings") if k not in board]
    if is_multi:
        # 新形状：顶层不再要求 current / rings（它们只在 workspaces[] 里）
        missing = [k for k in ("meta", "workspaces") if k not in board]
        if not missing:
            passes.append("结构：meta / workspaces 齐全（schema 3）")
    if missing:
        errors.append("结构缺字段：%s" % "、".join(missing))
    elif not is_multi:
        passes.append("结构：meta / current / rings 齐全")

    # B10（C3，v8.1.0）：产物不得含 checkout 运行态字段——它们随派生位置变化，
    # 入库后会把主仓视角覆盖成某个 worktree 的视角（B-83 的根因）。
    # C6（v8.2.0）扩展：新形状下顶层出现 current / rings / conflicts 同样判红。
    runtime = []
    if "current_workspace" in board:
        runtime.append("current_workspace")
    if "root" in (board.get("meta") or {}):
        runtime.append("meta.root")
    if is_multi:
        for key in ("current", "rings", "conflicts"):
            if key in board:
                runtime.append(key)
        for key in ("spec", "revision", "sign_hash", "status", "rounds"):
            if key in (board.get("meta") or {}):
                runtime.append("meta." + key)
    if runtime:
        errors.append(
            "产物含 checkout 运行态字段：%s——这些字段随派生位置变化，请重跑 derive"
            "（`python ship-it/board/ledger.py derive --root .`），不要手改 board.json"
            % "、".join(runtime)
        )
    # 干净时不打 PASS 行：C9 不变式要求「无 waive 事件时输出与 v8.0.4 逐字节一致」，
    # 而 C3 的验收方式只判退出码（干净 → 该组不报错即 PASS）。

    cur = board.get("current") or {}
    rings = board.get("rings") or []
    meta = board.get("meta") or {}
    step = cur.get("step")

    # C6：新形状下跳过顶层 current / rings 的结构校验，改为逐项校验 workspaces[]（下方 B8 段）
    if not is_multi:
        if not isinstance(step, int) or not (1 <= step <= 9):
            errors.append("current.step 非法：%r（应为 1..9）" % (step,))
        else:
            passes.append("current.step = %d" % step)

        if rings:
            ids = [r.get("id") for r in rings]
            if ids != list(range(1, len(ids) + 1)):
                errors.append("rings 的 id 必须从 1 连续：实际 %r" % (ids,))
            else:
                passes.append("rings 步号连续：1..%d" % len(ids))
        else:
            errors.append("rings 为空")

    gates = board.get("gates") or []
    waived_keys = waived_event_keys(waive_pairs or [])
    bad = 0
    waived_hits = 0
    for g in gates:
        if g.get("result") == "PASS" and g.get("exit") != 0:
            errors.append("门禁 %s 标 PASS 但 exit=%r" % (g.get("name"), g.get("exit")))
            bad += 1
        log = g.get("log")
        if log:
            if _gate_waived(g, waived_keys):
                # C9：被豁免事件的 log 不再要求存在（豁免本身就是「这条历史证据找不回来了」）
                waived_hits += 1
                continue
            lp = Path(str(log).split("#", 1)[0])
            if not lp.is_absolute():
                lp = root / lp
            if not lp.exists():
                errors.append("门禁 %s 的日志不存在：%s" % (g.get("name"), log))
                bad += 1
    if gates and bad == 0:
        extra = "（跳过 %d 条被豁免的门禁日志）" % waived_hits if waived_hits else ""
        passes.append("门禁留痕：%d 条可追%s" % (len(gates), extra))

    decisions = board.get("decisions") or []
    seen = set()
    bad_d = 0
    for d in decisions:
        did = d.get("id")
        if did in seen:
            errors.append("决策编号重复：%s" % did)
            bad_d += 1
        seen.add(did)
        if d.get("decided_by") not in ("user", "agent"):
            errors.append("决策 %s 的 decided_by 非法：%r" % (did, d.get("decided_by")))
            bad_d += 1
        if not (d.get("evidence") or []):
            errors.append("决策 %s 缺依据" % did)
            bad_d += 1
    if decisions and bad_d == 0:
        passes.append("决策台账：%d 条合格" % len(decisions))

    # B7 已关闭的待办/阻塞必须能追到依据（防「一键假装完成」）
    closed_total = 0
    bad_closed = 0
    for label, key in (("待办", "backlog_closed"), ("阻塞", "blocks_closed")):
        for item in board.get(key) or []:
            closed_total += 1
            evidence = item.get("evidence") or []
            if not evidence:
                errors.append("%s %s 已关闭但缺依据（关闭要带 evidence）" % (label, item.get("id")))
                bad_closed += 1
                continue
            for path in evidence:
                p = str(path).split("#", 1)[0].strip()
                if not L.evidence_in_scope(p):
                    errors.append("%s %s 的依据不在 docs/specs 或 docs/reviews：%s" % (label, item.get("id"), p))
                    bad_closed += 1
                elif not (root / p).exists():
                    errors.append("%s %s 的依据路径不存在：%s" % (label, item.get("id"), p))
                    bad_closed += 1
    if closed_total and bad_closed == 0:
        passes.append("关闭留痕：%d 条已关闭项都有依据" % closed_total)

    # B8（C5 #24）：workspaces[] 结构 —— 每个工作区自带 rings 与 current，必须独立合法
    workspaces = board.get("workspaces")
    if workspaces is not None:
        if not isinstance(workspaces, list) or not workspaces:
            errors.append("workspaces 必须是非空数组（实际 %r）" % (type(workspaces).__name__,))
        else:
            names = []
            bad_ws = 0
            for item in workspaces:
                name = str((item or {}).get("name") or "")
                names.append(name)
                if not name:
                    errors.append("workspaces 有一项缺 name")
                    bad_ws += 1
                    continue
                w_rings = (item or {}).get("rings")
                w_cur = (item or {}).get("current") or {}
                w_step = w_cur.get("step")
                if not isinstance(w_rings, list) or not w_rings:
                    errors.append("工作区 %s 的 rings 为空或不是数组" % name)
                    bad_ws += 1
                    continue
                ids = [r.get("id") for r in w_rings]
                if ids != list(range(1, len(ids) + 1)):
                    errors.append("工作区 %s 的 rings 步号必须从 1 连续：实际 %r" % (name, ids))
                    bad_ws += 1
                if not isinstance(w_step, int) or not (1 <= w_step <= 9):
                    errors.append("工作区 %s 的 current.step 非法：%r（应为 1..9）" % (name, w_step))
                    bad_ws += 1
                # C4（v8.2.0）：rounds 必须 >= 1 的整数（新形状每项都有该键）
                if is_multi:
                    w_rounds = (item or {}).get("rounds")
                    if not isinstance(w_rounds, int) or w_rounds < 1:
                        errors.append("工作区 %s 的 rounds 非法：%r（应为 >=1 的整数）" % (name, w_rounds))
                        bad_ws += 1
            if len(set(names)) != len(names):
                errors.append("workspaces 的工作区名重复：%s" % "、".join(names))
                bad_ws += 1
            count = (meta or {}).get("workspace_count")
            if count is not None and count != len(workspaces):
                errors.append("meta.workspace_count=%r ≠ workspaces 长度 %d" % (count, len(workspaces)))
                bad_ws += 1
            if board.get("current_workspace") and board.get("current_workspace") not in names:
                errors.append("current_workspace=%r 不在 workspaces 名单里（%s）"
                              % (board.get("current_workspace"), "、".join(names)))
                bad_ws += 1
            if bad_ws == 0:
                passes.append("工作区分组：%d 个，环与步号全部合法" % len(workspaces))

    # C6（v8.2.0）：状态区间改为逐工作区校验——每个工作区用它自己 spec 的 status
    # 判自己的 current.step。新形状下顶层没有 current / meta.status，故这条只走 workspaces[]；
    # legacy 形状沿用 v8.1.0 的顶层判法（逐字节不变）。
    if is_multi:
        bad_range = 0
        for item in ws_list:
            name = str((item or {}).get("name") or "")
            w_step = ((item or {}).get("current") or {}).get("step")
            w_spec_rel = str((item or {}).get("spec") or "").strip()
            if not w_spec_rel:
                continue  # 该项无 spec：跳过状态区间校验（spec 不可读 → 不判红）
            # C4：workspaces[].spec 是相对**主仓库根**的 POSIX 路径，不是相对当前 root。
            # 在 worktree 里跑 check_board 时 root 是 worktree，必须换基准才找得到。
            w_spec_path = (L.board_root(root) / w_spec_rel)
            if not w_spec_path.is_file():
                warnings.append("工作区 %s 的 spec 不存在：%s（跳过该项状态区间校验）" % (name, w_spec_rel))
                continue
            try:
                w_spec = L.read_spec(w_spec_path)
            except (OSError, UnicodeDecodeError, ValueError) as exc:  # noqa: BLE001
                warnings.append("工作区 %s 的 spec 读取失败：%s（%s）" % (name, w_spec_rel, exc))
                continue
            w_status = str(w_spec.get("status") or "").strip()
            if w_status in L.STATUS_RANGE and isinstance(w_step, int):
                lo, hi = L.STATUS_RANGE[w_status]
                if not (lo <= w_step <= hi):
                    errors.append(
                        "状态冲突：工作区 %s 的 spec.status=%s 允许 Step %d..%d，看板在 Step %d"
                        % (name, w_status, lo, hi, w_step))
                    bad_range += 1
        if bad_range == 0 and ws_list:
            passes.append("状态一致：%d 个工作区的 spec 状态与 Step 相容" % len(ws_list))
    elif spec is not None:
        status = str(spec.get("status") or "").strip()
        if status in L.STATUS_RANGE:
            lo, hi = L.STATUS_RANGE[status]
            if isinstance(step, int) and not (lo <= step <= hi):
                errors.append("状态冲突：spec.status=%s 允许 Step %d..%d，看板在 Step %d" % (status, lo, hi, step))
            else:
                passes.append("状态一致：%s ↔ Step %s" % (status, step))
        elif status == "paused":
            warnings.append("spec 处于 paused，看板停在 Step %r 属正常" % (step,))

    if spec is not None:
        # C6（v8.2.0）：新形状下 meta 不含 status / sign_hash，这两个字段恒为空 →
        # 「状态同步」「签名一致」两条自然跳过（`b_status` / `b_hash` 为空即不判红）。
        # legacy 形状照旧（v8.1.0 行为不变）。
        b_status = str(meta.get("status") or "").strip()
        if b_status and status and b_status != status:
            errors.append(
                "状态不同步：看板 meta.status=%s ≠ spec.status=%s；修复：%s，再跑 check_board.py --root .（不要手改 board.json）"
                % (b_status, status, SYNC_HINT)
            )
        elif b_status and status:
            passes.append("状态同步：看板 meta.status=%s ↔ spec.status=%s" % (b_status, status))
        b_hash = str(meta.get("sign_hash") or "").strip()
        s_hash = str(spec.get("sign_hash") or "").strip()
        if b_hash and s_hash and b_hash != s_hash:
            errors.append(
                "签名不一致：看板 %s… ≠ spec %s…；修复：%s，再跑 check_board.py --root .（不要手改 board.json）"
                % (b_hash[:12], s_hash[:12], SYNC_HINT)
            )

    # B9（v8.0.4）：Step 9 done 的工作区必须有本轮复盘（SKILL.md Step 9 第 7 条）
    # 判据：docs/reviews/ 下存在 *-retrospective*.md，且其 spec: 字段指向本轮 spec 的路径。
    # 为什么不用 review 事件：review 的 by 白名单只有 referee/security，主脑写复盘不属于这两个角色。
    _check_step9_retro(root, board, spec_path, passes, errors)

    return passes, warnings, errors


def _retro_spec_ref(path: Path) -> str:
    """从复盘文件头读 `spec:` 字段；读不到返回空串。"""
    try:
        text = L.read_text(path)
    except (OSError, UnicodeDecodeError, ValueError):
        return ""
    for line in text.splitlines()[:30]:
        item = line.strip()
        if item.startswith("spec:"):
            return item.split(":", 1)[1].strip().strip("`").strip()
        if item.startswith("## "):
            break
    return ""


def _check_step9_retro(root: Path, board: dict, spec_path, passes, errors):
    """Step 9 为 done 的工作区，必须能追到一条覆盖本轮 spec 的复盘文件。"""
    if spec_path is None:
        return
    reviews_dir = root / "docs" / "reviews"
    if not reviews_dir.is_dir():
        return  # 发布仓无 docs/，本校验不适用

    try:
        spec_rel = spec_path.resolve().relative_to(root.resolve()).as_posix()
    except (OSError, ValueError):
        spec_rel = spec_path.name

    # 收集所有复盘文件及其 spec 引用
    retros = []
    for p in sorted(reviews_dir.rglob("*retrospective*.md")):
        retros.append((p, _retro_spec_ref(p)))

    def covered_by(rel_spec):
        """spec 路径可能指向 worktree 内的副本（`.claude/worktrees/<名>/docs/specs/x.md`），
        主仓同文件在 `docs/specs/x.md`。按**文件名**比对：spec 文件名在仓库内唯一。"""
        want = rel_spec.replace("\\", "/").rsplit("/", 1)[-1]
        if not want:
            return None
        for p, ref in retros:
            if ref and ref.replace("\\", "/").rsplit("/", 1)[-1] == want:
                return p
        return None

    # 需要检查的工作区：current.step == 9 且 ring 9 为 done
    pending = []
    groups = board.get("workspaces")
    if isinstance(groups, list) and groups:
        for item in groups:
            rings = (item or {}).get("rings") or []
            r9 = [r for r in rings if r.get("id") == 9]
            if r9 and r9[0].get("state") == "done":
                name = str((item or {}).get("name") or "")
                ws_spec = str((item or {}).get("spec") or "").strip()
                pending.append((name, ws_spec or spec_rel))
    else:
        rings = board.get("rings") or []
        r9 = [r for r in rings if r.get("id") == 9]
        if r9 and r9[0].get("state") == "done":
            pending.append(("", spec_rel))

    if not pending:
        return

    missing = []
    for name, ws_spec in pending:
        if not ws_spec:
            continue
        if covered_by(ws_spec) is None:
            missing.append((name or "当前工作区", ws_spec))

    if missing:
        detail = "、".join("%s（spec=%s）" % (n, s) for n, s in missing[:3])
        errors.append(
            "Step 9 复盘缺失：%s 已走完 Step 9，但 docs/reviews/ 下没有引用其 spec 的 *-retrospective*.md"
            "（SKILL.md Step 9 第 7 条要求每轮必写）" % detail
        )
    else:
        passes.append("Step 9 复盘：%d 个走完 Step 9 的工作区都有本轮复盘" % len(pending))


def check_style(strict: bool = False):
    """C 层：样式规范（board.css + gen-board.mjs）+ 设计锁。

    这一层存在的理由：样式漂移不会让数据错，只会让看板「每次长得不一样」。
    把规则写成可失败的检查，才能真正锁住。

    注意三处刻意放宽：
      · token 定义行（--x: ...）允许写颜色，颜色只许定义不许就地使用；
      · Ant 组件内边距（0 15px / 0 11px / 0 7px）不是 4 的倍数，属规范原文，白名单放行；
      · td.path 允许存在（用于断行），但不许带背景。
    """
    import hashlib
    import re as _re

    here = Path(__file__).resolve().parent
    css_path = here / "board.css"
    tpl_path = here / "gen-board.mjs"
    lock_path = here / "design.lock.json"

    passes: list[str] = []
    warnings: list[str] = []
    errors: list[str] = []

    if not css_path.exists() or not tpl_path.exists():
        return passes, ["找不到 board.css / gen-board.mjs，跳过样式校验"], errors

    css = css_path.read_text(encoding="utf-8")
    tpl = tpl_path.read_text(encoding="utf-8")

    # ---- S1 裸颜色：token 定义行允许，其它行不允许 ----
    bare = []
    for line in css.splitlines():
        s = line.strip()
        if not s or s.startswith("/*") or s.startswith("*"):
            continue
        if _re.match(r"--[a-z0-9-]+\s*:", s):  # token 定义
            continue
        if _re.search(r"#[0-9a-fA-F]{3,8}\b|rgba?\(|hsla?\(", s):
            bare.append(s[:40])
    if bare:
        errors.append("样式里有 %d 处裸颜色（只允许定义在 token 里）：%s" % (len(bare), bare[:3]))
    else:
        passes.append("样式无裸颜色：颜色只在 token 定义行出现")

    # ---- S2 间距刻度（Ant 组件内边距白名单） ----
    allowed = {"0", "4", "8", "12", "16", "24", "32", "48"}
    ant_exceptions = {"0 15px", "0 11px", "0 7px"}  # Ant 原文：按钮/输入框/标签
    bad_space = []
    for m in _re.finditer(r"(?:padding|margin|gap)\s*:\s*([^;{}]+);", css):
        raw = m.group(1).strip()
        if raw in ant_exceptions:
            continue
        for v in _re.findall(r"(\d+)px", raw):
            if v not in allowed:
                bad_space.append(raw)
                break
    if bad_space:
        errors.append("间距有 %d 处不在 4px 刻度上：%s" % (len(bad_space), sorted(set(bad_space))))
    else:
        passes.append("间距全部在 4px 刻度上（Ant 组件内边距已白名单）")

    # ---- S3 亮/暗变量成对 ----
    dark = _re.search(r"prefers-color-scheme\s*:\s*dark\s*\)\s*\{([\s\S]*?)\n\s*\}\s*\n\}", css)
    if not dark:
        errors.append("找不到暗色块（prefers-color-scheme:dark）")
    else:
        light_root = _re.search(r":root\s*\{([\s\S]*?)\n\}", css)
        pat = r"(--[a-z0-9-]+)\s*:"
        light_vars = set(_re.findall(pat, light_root.group(1))) if light_root else set()
        dark_vars = set(_re.findall(pat, dark.group(1)))
        # 只比对「必须成对」的调色板/表面/文字类变量
        must_pair = {v for v in light_vars if _re.match(r"--(color|bg|fill|text|border|blue|green|gold|red|shadow|on)", v)}
        missing = sorted(must_pair - dark_vars)
        if missing:
            errors.append("暗色缺 %d 个变量：%s" % (len(missing), missing[:5]))
        else:
            passes.append("亮/暗变量成对（须成对 %d 个）" % len(must_pair))

    # ---- S4 字重 ----
    weights = set(_re.findall(r"font-weight\s*:\s*(\d+)", css))
    bad_w = weights - {"400", "600"}
    if bad_w:
        errors.append("出现规定外的字重：%s（只允许 400 / 600）" % sorted(bad_w))
    else:
        passes.append("字重只用 400 / 600")

    # ---- S5 Tabs 激活态不得有背景 ----
    tab_active = _re.search(r"\.tabs button\.is-active\{([^}]*)\}", css)
    if not tab_active:
        errors.append("找不到 .tabs button.is-active 规则")
    elif _re.search(r"(?<!-)background\s*:\s*(?!transparent|none)", tab_active.group(1)):
        errors.append("Tabs 激活态带了背景填充（Ant 规范禁止）")
    else:
        passes.append("Tabs 激活态无背景填充")

    # ---- S6 .path 只能给行内元素上底色，td 不许带背景 ----
    code_path = _re.search(r"code\.path\{([^}]*)\}", css)
    td_path = _re.search(r"td\.path\{([^}]*)\}", css)
    if not code_path or "background" not in code_path.group(1):
        errors.append("code.path 缺少浅底样式（行内路径应有底色）")
    elif td_path and _re.search(r"(?<!-)background\s*:", td_path.group(1)):
        errors.append("td.path 带了背景——会导致整格变灰底（曾出现过）")
    else:
        passes.append(".path 用法正确：行内代码有底、单元格无底")

    # ---- S7 内联样式不得写死颜色或像素 ----
    inline = _re.findall(r'style="([^"]*)"', tpl)
    bad_inline = [s for s in inline if _re.search(r"#[0-9a-fA-F]{3,8}\b|\d+px", s)]
    if bad_inline:
        errors.append("内联样式里有 %d 处写死颜色/像素：%s" % (len(bad_inline), bad_inline[:2]))
    else:
        passes.append("内联样式只用变量或百分比（%d 处）" % len(inline))

    # ---- S8 可访问性基线 ----
    a11y_missing = []
    if 'role="tab"' not in tpl:
        a11y_missing.append("tab 缺 role")
    if 'aria-selected' not in tpl:
        a11y_missing.append("tab 缺 aria-selected")
    if 'role="tabpanel"' not in tpl:
        a11y_missing.append("面板缺 role=tabpanel")
    if 'scope="col"' not in tpl:
        a11y_missing.append("表头缺 scope=col")
    if a11y_missing:
        errors.append("可访问性缺失：%s" % "、".join(a11y_missing))
    else:
        passes.append("可访问性基线齐：tab/tabpanel/aria-selected/scope")

    # ---- S9 设计锁 ----
    if not lock_path.exists():
        errors.append("缺 design.lock.json（样式一改就会漂移，先建锁文件）")
    else:
        lock = json.loads(L.read_text(lock_path))
        cur = hashlib.sha256(css.encode("utf-8")).hexdigest()
        want = str(lock.get("board_css_sha256", ""))
        if cur != want:
            errors.append(
                "样式变了但设计锁没更新（当前 %s vs 锁定 %s）——确认是有意改样式后更新 design.lock.json 并 +1 版本"
                % (cur[:12], want[:12] or "空")
            )
        else:
            passes.append("设计锁一致：board.css 未被意外改动（设计 v%s）" % lock.get("design_version"))

    # ---- S10 hub 快照锁（v5.5.0 C10 / issue #25 H2）----
    # hub.json 存在才校验（消费 hub 的项目才有）；指纹三方一致：hub.json == 本地 board.css == design.lock
    hub_path = css_path.parent / "hub.json"
    if hub_path.exists():
        try:
            hub = json.loads(L.read_text(hub_path))
        except Exception as exc:  # noqa: BLE001
            errors.append("hub.json 解析失败：%s" % exc)
            hub = None
        if hub is not None:
            norm_css = normalize_css_text(css)
            cur_sha = hashlib.sha256(norm_css.encode("utf-8")).hexdigest()
            hub_sha = str(hub.get("css_sha256") or "")
            if not hub_sha:
                errors.append("hub.json 缺 css_sha256 字段")
            elif hub_sha != cur_sha:
                errors.append(
                    "hub 锁不一致：hub.json css_sha256=%s ≠ 本地 board.css %s——跑 sync-hub.mjs 同步，或按设计评审更新 hub.json"
                    % (hub_sha[:12], cur_sha[:12])
                )
            else:
                passes.append("hub 锁一致：board.css 与 hub.json 指纹相同（%s@%s）"
                              % (hub.get("repo", "?"), hub.get("ref", "?")))

    # 规范化优先：默认只提示，不拦闸门；--strict-style 才判红
    if not strict:
        warnings += errors
        errors = []

    return passes, warnings, errors


def _ev_refs(e: dict) -> list[str]:
    """一条事件引用的证据文件路径（未去重、未归一）。collect_evidence 与豁免判定共用。"""
    t = e.get("type")
    if t == "gate":
        return [e.get("log")]
    if t in ("decision", "backlog", "block", "waive"):
        return list(e.get("evidence") or [])
    if t in ("review", "test"):
        return [e.get("report")]
    return []


def _norm_ref(p) -> str:
    return str(p or "").split("#", 1)[0].strip().replace("\\", "/")


def collect_evidence(events: list[dict]) -> list[str]:
    """C7（v5.5.0）：收集 ledger 引用的全部证据文件路径（去重、保持出现序）。

    收集范围（各层校验要求「必须存在」的引用）：
      gate.log / decision.evidence / review.report / test.report / backlog.evidence /
      block.evidence / waive.evidence（C9 v8.1.0：豁免自身的依据也要真实存在）。
    pause.snapshot 不收集：那是 tmp/ 下的临时快照，Step 9 本来就该删。
    """
    out: list[str] = []
    seen = set()

    def add(p) -> None:
        p = _norm_ref(p)
        if p and p not in seen:
            seen.add(p)
            out.append(p)

    for e in events:
        for item in _ev_refs(e):
            add(item)
    return out


def waive_matches(events: list[dict], legacy: str) -> list[tuple[dict, dict | None]]:
    """C9（v8.1.0）：把每条 `waive` 事件与它指向的既有事件配对。

    判据是四键 `target_at` + `target_type` + `target_name` + `target_workspace`
    （时间按北京时刻比，避免同一时刻的不同写法漏匹配）。匹配**必须基于全量事件**，
    不能按 `board.json` 的 gates 视图——那是当前工作区的投影，别的工作区的历史事件不在里面。

    返回 [(waive 事件, 命中的事件或 None)]；None 表示命中不到（A 层判红）。
    """
    out: list[tuple[dict, dict | None]] = []
    for w in events:
        if w.get("type") != "waive":
            continue
        want_at = L.to_beijing(w.get("target_at")) or str(w.get("target_at") or "").strip()
        want_type = str(w.get("target_type") or "").strip()
        want_name = str(w.get("target_name") or "").strip()
        want_ws = str(w.get("target_workspace") or "").strip()
        hit = None
        for ev in events:
            if ev is w or ev.get("type") != want_type:
                continue
            if str(ev.get("name") or "").strip() != want_name:
                continue
            ev_at = L.to_beijing(ev.get("at")) or str(ev.get("at") or "").strip()
            if ev_at != want_at:
                continue
            if L.workspace_of(ev, legacy) != want_ws:
                continue
            hit = ev
            break
        out.append((w, hit))
    return out


def waived_event_keys(pairs: list[tuple[dict, dict | None]]) -> set:
    """被成功命中的豁免事件的**证据路径**集合（用于 B 层跳过 gate 日志校验）。

    v8.1.0 F-1（安全复审 BLOCK）：键必须是 `log` 路径，不能是 `(at, type, name)`。
    真实历史里有同刻同名的两条 gate（`2026-12-04T14:42:06+08:00` / `check_spec`，
    log 分别为 `…-gate-express-draft.log` 与 `…-gate-express-spec.log`）——
    按三元键豁免其中一条，另一条的真缺失会被静默跳过，与 A 层（带 workspace 的四键）
    口径不一致，违背 C9 失败行为。

    board 的 gates[] 条目没有 workspace 字段，但**有 log**；用归一后的 log 路径
    做键既与 A 层判定的「那条事件」一一对应，也不需要改 board.json 结构。
    """
    keys = set()
    for _w, hit in pairs:
        if hit is None:
            continue
        ref = _norm_ref(hit.get("log"))
        if ref:
            keys.add(ref)
    return keys


def _gate_waived(g: dict, keys: set) -> bool:
    return _norm_ref(g.get("log")) in keys


def protect_evidence(root: Path, ledger_path: Path, as_json: bool) -> int:
    """C7（v5.5.0）：清理动作的事前白名单——被 ledger 引用的文件不是垃圾，不得删。

    真实翻车（issue #46）：Step 9 清理把闸门日志当临时文件删了，check_board 事后才红。
    本模式把「事后判红」前移成「删之前先对照」。

    C9（v8.1.0）：被 `waive` 事件豁免的引用标 `WAIVED` 而不是 `MISSING`。退出码：
    有真 MISSING → 1（优先，不得被豁免掩盖）；只有豁免 → 2（SKIP）；两者都没有 → 0。
    """
    try:
        events = L.load_ledger(root) if ledger_path == L.ledger_path(root) else _load(ledger_path)
    except SystemExit as e:
        print(str(e))
        return 1
    files = collect_evidence(events)
    pairs = waive_matches(events, L.legacy_workspace(root))
    # 被豁免的引用：按「事件四键命中」反查它引用过的文件路径
    waived_refs: set = set()
    for _w, hit in pairs:
        if hit is None:
            continue
        for item in _ev_refs(hit):
            p = _norm_ref(item)
            if p:
                waived_refs.add(p)
    # 只把「确实不存在」的被豁免引用标 WAIVED；文件还在就仍是 OK
    waived = [p for p in files if p in waived_refs and not (root / p).exists()]
    missing = [p for p in files if p not in waived and not (root / p).exists()]
    if as_json:
        # C9 不变式：无豁免时 JSON 形状与 v8.0.4 一致（不凭空多出 waived 键）
        payload = {"files": files, "missing": missing}
        if waived:
            payload["waived"] = waived
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 1 if missing else (2 if waived else 0)
    print("证据保护清单（--protect-evidence）：ledger 引用 %d 个文件" % len(files))
    print("-" * 60)
    for p in files:
        mark = "WAIVED" if p in waived else ("MISSING" if p in missing else "OK")
        print("%-8s %s" % (mark, p))
    print("-" * 60)
    if waived:
        print("豁免   : %d 条被 waive 事件豁免（%s）" % (len(waived), "、".join(waived)))
    if missing:
        print("结果 : FAIL（%d 个被引用文件缺失）——先从 git 恢复，或修正 ledger 引用" % len(missing))
        return 1
    if waived:
        print("结果 : SKIP（无真缺失；%d 个引用已被豁免，退出码 2）" % len(waived))
        return 2
    print("结果 : PASS（证据齐全；Step 9 清理时这些文件不得删）")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="ship-it 看板校验（check_board v3）")
    ap.add_argument("--root", default=".")
    ap.add_argument("--board", default=None, help="默认 <root>/docs/board/board.json")
    ap.add_argument("--ledger", default=None, help="默认 <root>/docs/board/ledger.jsonl")
    ap.add_argument("--spec", default=None)
    ap.add_argument("--json", action="store_true", dest="as_json")
    ap.add_argument("--no-style", action="store_true", help="跳过 C 层样式校验")
    ap.add_argument("--strict-style", action="store_true", help="样式问题也判红（默认只提示）")
    ap.add_argument("--protect-evidence", action="store_true",
                    help="C7（v5.5.0）：输出 ledger 引用的证据文件清单（清理前白名单）；缺失 → 退出码 1")
    args = ap.parse_args()

    root = Path(args.root).resolve()
    board_path = Path(args.board) if args.board else L.board_path(root)
    if args.board and not board_path.is_absolute():
        board_path = board_path.resolve() if board_path.exists() else (root / board_path)
    ledger_path = Path(args.ledger) if args.ledger else L.ledger_path(root)
    if args.ledger and not ledger_path.is_absolute():
        ledger_path = ledger_path.resolve() if ledger_path.exists() else (root / ledger_path)

    has_ledger = ledger_path.exists()
    has_board = board_path.exists()
    if args.protect_evidence:
        if not has_ledger:
            msg = "找不到 ledger：%s" % ledger_path
            if args.as_json:
                print(json.dumps({"ok": False, "skipped": True, "errors": [msg]}, ensure_ascii=False))
            else:
                print("[SKIP] %s（退出码 2）" % msg)
            return 2
        return protect_evidence(root, ledger_path, args.as_json)
    if not has_ledger and not has_board:
        msg = "找不到 ledger 与 board：%s / %s" % (ledger_path, board_path)
        if args.as_json:
            print(json.dumps({"ok": False, "skipped": True, "errors": [msg]}, ensure_ascii=False))
        else:
            print("ship-it 看板校验（check_board v3）")
            print("[SKIP] %s" % msg)
            print("结果 : SKIP（退出码 2）")
        return 2

    spec_path = L.find_spec(root, args.spec)
    spec = L.read_spec(spec_path) if spec_path else {}
    spec_notes = L.drain_notes()

    events = []
    if has_ledger:
        try:
            events = L.load_ledger(root) if ledger_path == L.ledger_path(root) else _load(ledger_path)
        except SystemExit as e:
            print(str(e))
            return 1

    board_obj = None
    if has_board:
        try:
            board_obj = json.loads(L.read_text(board_path))
        except Exception as e:  # noqa: BLE001
            print("board.json 解析失败：%s" % e)
            return 1

    passes: list[str] = []
    warnings: list[str] = []
    errors: list[str] = []

    warnings += ["spec：" + n for n in spec_notes]

    if has_ledger:
        p, w, e = check_ledger(root, events, spec, spec_path, board_obj)
        passes += ["A " + x for x in p]
        warnings += w
        errors += ["A " + x for x in e]
    # C9（v8.1.0）：豁免配对只在有 ledger 时才算；两种模式都打印被豁免条数
    waive_pairs = waive_matches(events, L.legacy_workspace(root)) if has_ledger else []
    waived_n = len([1 for _w, hit in waive_pairs if hit is not None])
    if has_board:
        p, w, e = check_board_obj(board_obj, root, spec if spec else None, spec_path, waive_pairs)
        passes += ["B " + x for x in p]
        warnings += w
        errors += ["B " + x for x in e]
    if waived_n:
        # 普通模式（含 --strict-style）有豁免仍返回 0：豁免不是错误，只留痕
        passes.append("豁免：%d 条 waive 已生效（对应门禁日志不再要求存在）" % waived_n)

    if not args.no_style:
        p, w, e = check_style(strict=args.strict_style)
        passes += ["C " + x for x in p]
        warnings += ["C " + x for x in w]
        errors += ["C " + x for x in e]

    ok = not errors
    if args.as_json:
        print(
            json.dumps(
                {
                    "ok": ok,
                    "root": str(root),
                    "ledger": str(ledger_path) if has_ledger else None,
                    "board": str(board_path) if has_board else None,
                    "spec": str(spec_path) if spec_path else None,
                    "passes": passes,
                    "warnings": warnings,
                    "errors": errors,
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0 if ok else 1

    print("ship-it 看板校验（check_board v3）")
    print("-" * 60)
    print("root  : %s" % root)
    print("ledger: %s" % (ledger_path if has_ledger else "—"))
    print("board : %s" % (board_path if has_board else "—"))
    print("spec  : %s" % (spec_path if spec_path else "未找到"))
    print("-" * 60)
    for x in passes:
        print("[PASS] %s" % x)
    for x in warnings:
        print("[WARN] %s" % x)
    for x in errors:
        print("[FAIL] %s" % x)
    print("-" * 60)
    print("结果 : %s（%d 错误 / %d 警告）" % ("PASS" if ok else "FAIL", len(errors), len(warnings)))
    print("结论：%s" % ("看板与 ledger / spec 一致" if ok else "按上面的红项修正后再跑"))
    return 0 if ok else 1


def _load(path: Path) -> list[dict]:
    """读非默认路径的 ledger（`--ledger` 参数）。

    C9（#24）：必须与 `L.load_ledger` 同口径——写 `_line` 并按 `at` 稳定排序。
    否则 `--ledger <非默认路径>` 时 A2 会退化成「按文件顺序比字符串」：
    同一份乱序文件，默认路径判红、`--ledger` 路径判绿（J1 第 5 轮 F3 实测）。
    """
    out = []
    for i, line in enumerate(L.read_text(path).splitlines(), 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        try:
            ev = json.loads(line)
        except Exception as e:  # noqa: BLE001
            raise SystemExit("ledger 第 %d 行不是合法 JSON：%s" % (i, e))
        ev["_line"] = i
        out.append(ev)
    out.sort(key=lambda ev: (L.parse_at(ev.get("at")) is None, L.parse_at(ev.get("at")) or 0,
                             ev.get("_line", 0)))
    return out


if __name__ == "__main__":
    sys.exit(main())
