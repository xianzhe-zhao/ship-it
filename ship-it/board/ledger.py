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

事件类型（12 类 = 9 核心 + 3 辅助）:
    ring / gate / decision / patrol / pause / review / test / block / backlog / round / role_dispatch / waive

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
    waive     → 主脑或用户（v8.1.0 C8：豁免历史证据缺失；by 是留痕约定，不是访问控制）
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

_GIT_CACHE: dict[str, dict] = {}


def _git_run(root: Path, args: list[str]) -> tuple[int, str]:
    """跑一条 git 子命令（列表传参、不经过 shell、不写盘）；失败返回 (非 0, "")。"""
    try:
        proc = subprocess.run(
            ["git"] + list(args),
            cwd=str(root),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            encoding="utf-8",
            errors="replace",
            timeout=15,
        )
    except (OSError, subprocess.SubprocessError):
        return 1, ""
    return proc.returncode, (proc.stdout or "")


def _has_dot_git(root: Path) -> bool:
    """向上找 `.git`（目录或 worktree 的 gitfile）；找不到就不必启动 git 进程。

    为什么先做这一步：Windows 上启动一次 `git` 约 1.2s，而测试 fixture 全在临时目录
    （不在任何仓库里）。没有 `.git` 时直接判定「非 git 环境」，每次 emit 省掉一次进程启动。
    """
    try:
        p = Path(root).resolve()
    except OSError:
        return False
    for _ in range(64):
        if (p / ".git").exists():
            return True
        parent = p.parent
        if parent == p:
            return False
        p = parent
    return False


def git_info(root: Path) -> dict:
    """当前工作区信息（C1）：主仓库根 / 工作区根 / 分支名 / 相对主仓库路径。

    返回 {"base": 主仓库根, "top": 当前工作区根, "branch": 分支名, "path": 相对主仓库路径}；
    非 git 目录、git 不可执行、或识别不出主仓库根时返回 {}（调用方退回旧行为）。
    """
    try:
        key = str(Path(root).resolve())
    except OSError:
        return {}
    if key in _GIT_CACHE:
        return _GIT_CACHE[key]
    info: dict = {}
    if not _has_dot_git(Path(root)):
        _GIT_CACHE[key] = info
        return info
    code, out = _git_run(
        Path(root),
        ["rev-parse", "--path-format=absolute", "--git-common-dir", "--show-toplevel", "--abbrev-ref", "HEAD"],
    )
    lines = [ln.strip() for ln in out.splitlines() if ln.strip()]
    if code == 0 and len(lines) >= 3:
        common = Path(lines[0])
        if not common.is_absolute():
            common = Path(root) / common
        try:
            common = Path(os.path.realpath(str(common)))
        except OSError:
            common = common.resolve()
        top = Path(lines[1])
        if not top.is_absolute():
            top = Path(root) / top
        try:
            top = Path(os.path.realpath(str(top)))
        except OSError:
            top = top.resolve()
        # 主仓库根 = git 公共目录的父目录，且该目录下确实有 .git（排除裸库 / --separate-git-dir）
        base = common.parent if common.name == ".git" and (common.parent / ".git").exists() else None
        if base is not None:
            try:
                base = Path(os.path.realpath(str(base)))
            except OSError:
                base = base.resolve()
            branch = lines[2]
            if branch == "HEAD":
                # detached HEAD：取短 SHA，不报错（spec §7）
                code2, sha = _git_run(Path(root), ["rev-parse", "--short", "HEAD"])
                branch = sha.strip() if code2 == 0 and sha.strip() else "HEAD"
            # 工作区可能嵌套在主仓库内（.claude/worktrees/x），也可能与主仓库同级（../wt1）：
            # 用 relpath 统一成 POSIX 相对路径，主仓库本身归一为 "."
            try:
                rel = Path(os.path.relpath(str(top), str(base))).as_posix()
            except (OSError, ValueError):
                rel = "."
            if rel == "":
                rel = "."
            info = {"base": base, "top": top, "branch": branch, "path": rel}
    _GIT_CACHE[key] = info
    return info


def _local_config(root: Path) -> dict:
    """读 `<root>/docs/board/config.json`（**本目录的**配置，不是共享副本）。

    只看一个键：`isolated: true` —— 该目录是自包含夹具（如 `board/example/`），
    不参与跨工作区共享。判定必须在「共享根」之前完成，所以不能走 read_config。
    """
    p = Path(root) / BOARD_DIR / CONFIG_NAME
    if not p.exists():
        return {}
    try:
        data = json.loads(read_text(p))
    except Exception:  # noqa: BLE001
        return {}
    return data if isinstance(data, dict) else {}


def is_isolated(root: Path) -> bool:
    return bool(_local_config(root).get("isolated"))


def board_root(root: Path) -> Path:
    """看板数据根（C1）：所有工作区共享的主仓库根；非 git 环境或 isolated 夹具退回 root 本身。"""
    if is_isolated(root):
        return Path(root)
    info = git_info(root)
    return info["base"] if info else Path(root)


_WORKTREE_CACHE: dict[str, set] = {}


def live_worktrees(root: Path) -> set:
    """git 登记在册的工作区路径集合（C5，v8.1.0）。

    取 `git worktree list --porcelain` 的路径，统一成「相对主仓库根的 POSIX 路径」，
    主仓库本身归一为 `.`。**git 不可用 / 非 git 环境返回空集合**——调用方据此按
    「存活未知」处理，不得把空集合当成「所有工作区都不存在」。

    为什么要看 git 而不是 `is_dir()`：worktree 被 `git worktree remove` 后目录可能残留
    （空壳），`is_dir()` 仍为真，于是 evidence 会被解析到一个已经不属于本仓库的目录。
    """
    base = board_root(root)
    try:
        key = str(Path(base).resolve())
    except OSError:
        key = str(base)
    if key in _WORKTREE_CACHE:
        return _WORKTREE_CACHE[key]
    out_set: set = set()
    code, out = _git_run(base, ["worktree", "list", "--porcelain"])
    if code == 0:
        for line in out.splitlines():
            line = line.strip()
            if not line.startswith("worktree "):
                continue
            raw = line[len("worktree "):].strip()
            if not raw:
                continue
            try:
                p = Path(raw)
                if not p.is_absolute():
                    p = base / p
                rel = Path(os.path.relpath(str(p), str(base))).as_posix()
            except (OSError, ValueError):
                continue
            out_set.add(rel or ".")
    _WORKTREE_CACHE[key] = out_set
    return out_set


def event_rel_path(root: Path, ev: dict, rel: str) -> tuple:
    """把事件里的相对路径解析成绝对路径（C1/C4 #24 + C5 v8.1.0）。

    事件里的 `log` / `evidence` 是**相对事件所属工作区根**的。分支：

      · 事件带 `workspace_path` 且非 `.`：
          - 该路径不在 `live_worktrees` 里（登记失效 / 空壳残留）→ 回退 `base / rel`，
            存在则 ok，否则 `no-ws`（spec §7：跳过判定，不判红）；
          - 在登记里（存活）或存活未知（git 不可用，空集合）→ 依次尝试
            `ws_root / rel`（命中即 ok）→ `base / rel`（spec §7：文件只在主仓库时回退命中）；
          - 两侧都不存在 → `no-ws`，跳过判定（spec C5 后置条件原文）。
      · 事件无 `workspace_path`（旧格式）→ 归主仓库根；主仓库根没有该文件时退回当前 root。
      · 非 git 环境（board_root == root）→ 就是当前 root，行为与改动前一致。

    返回 (绝对路径, 状态)：状态 ∈ ("ok", "no-ws")；"no-ws" 时路径为 None（跳过判定）。

    **已知契约缺口**（不在本实现内修，记 Step 9 复盘 + backlog）：`no-ws` 不区分
    「工作区登记失效」与「工作区存活但文件缺失」，后者本应判红。spec C5 已签约，
    实现按字面执行；要改须另开契约。
    """
    base = board_root(root)
    wp = str(ev.get("workspace_path") or "").strip()
    if wp and wp != ".":
        ws_root = base / wp
        live = live_worktrees(root)
        candidate = ws_root / rel
        fallback = base / rel
        if live and wp not in live:
            # 已从 git 登记里移除：目录即使还在也只是空壳，不信任它，回退主仓库根；
            # 主仓库根也没有该文件时返回 no-ws（跳过判定，不判红）
            return (fallback, "ok") if fallback.exists() else (None, "no-ws")
        if candidate.exists():
            return candidate, "ok"
        if fallback.exists():
            # spec §7「目录仍在但文件只存在于主仓库」：回退主仓库根后命中，标 ok
            return fallback, "ok"
        # spec C5 后置条件：ws_root / rel 与 base / rel 都不存在 → no-ws，跳过判定。
        # 注意：存活工作区的证据缺失也走这里（契约缺口，见 docstring）。
        return None, "no-ws"
    # 无 workspace_path：旧事件归主仓库根；主仓库根不存在该文件时退回当前 root
    if base != root:
        candidate = base / rel
        if candidate.exists() or not (root / rel).exists():
            return candidate, "ok"
    return root / rel, "ok"


def workspace_name(root: Path) -> str:
    """当前工作区名（分支名）；非 git 环境返回空串。"""
    info = git_info(root)
    return info["branch"] if info else ""


def workspace_path(root: Path) -> str:
    """当前工作区相对主仓库根的 POSIX 路径；主仓库本身为 "."，非 git 环境为空串。"""
    info = git_info(root)
    return info["path"] if info else ""


def board_dir(root: Path) -> Path:
    """共享数据目录（ledger / config）：C1 要求所有工作区写同一份 ledger。"""
    return board_root(root) / BOARD_DIR


def view_dir(root: Path) -> Path:
    """本工作区的派生视图目录（board.json / BOARD.html）：派生结果不跨工作区共享。

    共享 ledger 是事实源，board.json 只是某个工作区的投影；若也共享，两个工作区
    的 derive 会互相覆盖，A6 幂等校验必然误报。
    """
    return Path(root) / BOARD_DIR


def ledger_path(root: Path) -> Path:
    return board_dir(root) / LEDGER_NAME


def board_path(root: Path) -> Path:
    return view_dir(root) / BOARD_NAME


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


# ---------------------------------------------------------------- --log 路径校验（C6）

LOG_ALLOWED_DIRS = ("docs/reviews", "docs/specs")
# 盘符相对（`C:x`、`C:tmp/x`）：有盘符但盘符后不是分隔符。必须先于 resolve() 拒掉。
_DRIVE_REL = re.compile(r"^[A-Za-z]:(?![\\/])")


def _log_resolve(root_abs: Path, p: str) -> tuple:
    """C6 第 ①② 步：形态 + containment。返回 (resolved, rel_posix, err)。

    **先于 `resolve()`** 拒 UNC 与盘符相对：UNC 一旦落到 `resolve()` / `exists()` 就会触发
    SMB 连接（可能挂几十秒，且把「用户给的路径」变成一次网络探测）。
    """
    if p.startswith("\\\\") or p.startswith("//"):
        return None, "", "UNC 路径不被接受（会触发网络访问）：%s" % p
    if _DRIVE_REL.match(p):
        return None, "", "盘符相对路径不被接受（缺根目录，会落到进程 cwd）：%s" % p
    cand = Path(p)
    if not cand.is_absolute():
        cand = root_abs / cand
    try:
        resolved = cand.resolve()
    except OSError as exc:
        return None, "", "路径无法解析：%s（%s）" % (p, exc)
    # containment 用 relative_to，不用字符串 startswith：
    # `startswith("<root>")` 会把 `<root>-evil/x` 误判为在根内。
    try:
        rel = resolved.relative_to(root_abs)
    except ValueError:
        return None, "", "路径越出 --root（%s）：%s" % (root_abs, p)
    return resolved, rel.as_posix(), ""


def log_path_info(root: Path, log: str) -> tuple:
    """把 `--log` 解析成 (绝对路径, 目录类别)。类别 ∈ "reviews" / "specs" / ""。

    与 `validate_log_path` 的 ①②③ 同口径（step_gate 判「该创建还是只读」时要用）。
    路径不合法（形态 / 越界 / 不在白名单）时返回 (None, "")。
    """
    raw = str(log or "").strip()
    p = raw.split("#", 1)[0].strip()
    if not p:
        return None, ""
    try:
        root_abs = Path(root).resolve()
    except OSError:
        return None, ""
    resolved, rel_posix, err = _log_resolve(root_abs, p)
    if err or resolved is None:
        return None, ""
    if rel_posix == "docs/reviews" or rel_posix.startswith("docs/reviews/"):
        return resolved, "reviews"
    if rel_posix == "docs/specs" or rel_posix.startswith("docs/specs/"):
        return resolved, "specs"
    return None, ""


def validate_log_path(root: Path, log: str, require_exists: bool = False) -> str | None:
    """C6（v8.1.0）：`--log` 路径五步校验，`step_gate` 与 `emit gate` 共用同一函数。

    按序执行，任一不通过即返回拒绝原因（None = 通过）：

      ① 形态：拒 UNC（`\\\\`）与盘符相对（`C:x`）——**先于** `resolve()`，
         未过 containment 前不得调 `exists()` / `realpath()`；
      ② containment：`resolve()` 后必须落在 `--root` 内，判据用 `relative_to()`，
         禁字符串 `startswith`；
      ③ 白名单：必须落在 `<root>/docs/reviews/` 或 `<root>/docs/specs/` 之下；
      ④ gitignore：`git -C <root> check-ignore -q -- <path>` 返回 0 则拒，1 / 128 放行
         （非 git 目录返回 128，只跳过本步；显式 `-C <root>`，不依赖进程 cwd）；
      ⑤ 存在性：**仅 `emit gate`**（`require_exists=True`）。`step_gate` 不传该参数——
         它的「不存在则创建 / 已存在则拒绝」由 C7 决定，若也走本步则创建分支不可达。

    `#` 后缀：校验与文件操作都取 `split("#", 1)[0]`，事件 `log` 字段存原样。
    """
    raw = str(log or "").strip()
    if not raw:
        return None  # 不变式①：log 为空时行为不变
    p = raw.split("#", 1)[0].strip()
    if not p:
        return None
    try:
        root_abs = Path(root).resolve()
    except OSError as exc:
        return "--root 无法解析：%s（%s）" % (root, exc)

    resolved, rel_posix, err = _log_resolve(root_abs, p)
    if err:
        return err
    # ③ 白名单
    if not any(rel_posix == d or rel_posix.startswith(d + "/") for d in LOG_ALLOWED_DIRS):
        return ("证据路径必须在 docs/reviews/ 或 docs/specs/ 下（临时目录会被 gitignore 清掉）：%s"
                % raw)
    # ④ gitignore（非 git 目录直接跳过：check-ignore 会返回 128）
    if _has_dot_git(root_abs):
        code, _out = _git_run(root_abs, ["-C", str(root_abs), "check-ignore", "-q", "--", rel_posix])
        if code == 0:
            return "证据路径被 .gitignore 忽略（清理 / 换机后会消失）：%s" % raw
    # ⑤ 存在性（仅 emit gate）
    if require_exists and not resolved.exists():
        return ("日志文件不存在：%s（`emit gate` 不创建文件，须先由调用方产出日志；"
                "要自动创建请用 step_gate）" % raw)
    return None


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

    C8（#24）：锁定值按工作区分键（`workspaces.<分支名>.spec`），当前工作区没锁时
    退回顶层 `spec`（legacy 缺省）。这样两个工作区各锁各的契约、互不覆盖。
    """
    if explicit:
        p = Path(explicit)
        if not p.is_absolute():
            p = p.resolve() if p.exists() else (root / p)
        return p if p.exists() else None
    cfg = read_config(root)
    ws = workspace_name(root)
    per_ws = (cfg.get("workspaces") or {}) if isinstance(cfg.get("workspaces"), dict) else {}
    pinned = str(((per_ws.get(ws) or {}) if ws else {}).get("spec") or "").strip()
    if not pinned:
        pinned = str(cfg.get("spec") or "").strip()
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


def update_config(root: Path, fn) -> tuple[Path, dict]:
    """对 config.json 做「读 → 改 → 写」整段事务（C8 / R-12）。

    为什么要有这个函数：`write_config(root, updates)` 只保证「写」这一步在锁内，
    调用方若在锁外先 `read_config` 再算 updates，就是经典 TOCTOU——两个工作区同时
    锁 spec 会各读旧值、各算合并结果、后写者覆盖先写者（安全评审实测 5/5 复现）。

    所以凡是要基于现有内容合并的调用方，一律走这里：`fn(data)` 在锁内收到当前值、
    返回要合并的 updates。纯覆盖式的写入仍可用 `write_config`。

    返回 (config 路径, 合并后的完整内容)。
    """
    p = config_path(root)
    p.parent.mkdir(parents=True, exist_ok=True)
    with _AppendLock(_lock_path(root)):
        data = read_config(root)
        updates = fn(dict(data)) or {}
        data.update({k: v for k, v in updates.items() if v is not None})
        p.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    return p, data


def write_config(root: Path, updates: dict) -> Path:
    """写 config.json（C8）：整段加锁。仅用于**不依赖现有内容**的覆盖式写入。

    要基于现有 config 合并（例如按工作区锁 spec），用 `update_config`——否则读在锁外，
    就是 TOCTOU。
    """
    p, _ = update_config(root, lambda _data: updates)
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

def load_ledger(root: Path, sort: bool = True) -> list[dict]:
    """读 ledger。

    C1（#24）：`.gitattributes` 声明了 `ledger.jsonl merge=union`，多分支合并时两边的
    追加都会被保留，但**文件顺序不保证按时间**（实测：后合并的分支整段排在后面）。
    所以默认按 `at` 稳定排序（同时间戳按原行号），让 derive / 校验看到时间序。
    需要按「文件原始顺序」判断时（如 append-only 审计）传 sort=False。
    """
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
    if sort:
        # 稳定排序：at 相同的事件保持文件里的相对顺序（emit 保证同一批的顺序有意义）。
        # 用解析后的时刻排序（混时区也准）；解析不了的排在最后（`dt is None` 为 True 排后），不丢事件。
        def _key(ev: dict):
            dt = parse_at(ev.get("at"))
            return (dt is None, dt or 0, ev.get("_line", 0))

        events.sort(key=_key)
    return events


LOCK_NAME = "ship-it-board.lock"


def _lock_path(root: Path) -> Path:
    """跨进程互斥用的锁文件。

    优先放主仓库的 `.git/` 里：跨工作区共享同一把锁、不进工作区、不产生未跟踪文件。
    `.git` 不可写（只读挂载、裸库等）时退回 `<共享数据目录>/.lock`。
    """
    info = git_info(root)
    if info:
        git_dir = info["base"] / ".git"
        if git_dir.is_dir() and os.access(str(git_dir), os.W_OK):
            return git_dir / LOCK_NAME
    return board_dir(root) / ".lock"


class _AppendLock:
    """跨进程互斥锁（C7）：Windows 用 msvcrt.locking，POSIX 用 fcntl.flock。

    为什么光靠单次 write 不够：Windows 上 `os.write` 对以 O_APPEND 打开的文件是
    「先 seek 到末尾再写」，两步之间别的进程可以插进来——实测 2 进程 × 100 次会丢 2–6 行，
    而且 `os.write` 的返回值仍然报成功，写后校验抓不到。锁把「定位末尾 + 写入」变成原子段，
    单次 write 再保证读者不会看到半行。

    锁的是独立的 `.lock` 文件而不是 ledger 本身：config.json 用整文件覆盖写，
    若锁在被覆盖的文件上，Windows 会因共享冲突写失败。
    """

    def __init__(self, path: Path):
        self.path = path
        self.fd = None

    def __enter__(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.fd = os.open(str(self.path), os.O_RDWR | os.O_CREAT | getattr(os, "O_BINARY", 0), 0o644)
        os.lseek(self.fd, 0, os.SEEK_SET)
        if os.name == "nt":
            import msvcrt

            while True:
                try:
                    msvcrt.locking(self.fd, msvcrt.LK_LOCK, 1)
                    break
                except OSError:
                    # LK_LOCK 自身重试 10 次（约 10 秒）后抛错；仍失败就再来一轮，不无限自旋
                    continue
        else:
            import fcntl

            fcntl.flock(self.fd, fcntl.LOCK_EX)
        return self

    def __exit__(self, exc_type, exc, tb):
        try:
            if os.name == "nt":
                import msvcrt

                try:
                    os.lseek(self.fd, 0, os.SEEK_SET)
                    msvcrt.locking(self.fd, msvcrt.LK_UNLCK, 1)
                except OSError:
                    pass
            else:
                import fcntl

                fcntl.flock(self.fd, fcntl.LOCK_UN)
        finally:
            os.close(self.fd)
            self.fd = None
        return False


def append_event(root: Path, ev: dict) -> None:
    """追加一行事件（C7）：加锁后整行一次二进制 write，不经文本缓冲。

    共享单文件后，多个工作区会同时追加同一个 ledger。两层保证：
      1. 锁（ledger 文件第 0 字节）——「定位末尾 + 写入」不被别的进程插入；
      2. 单次 os.write —— 行内不会出现「写了一半被别人读到」的中间态。
    """
    p = ledger_path(root)
    p.parent.mkdir(parents=True, exist_ok=True)
    line = (json.dumps(ev, ensure_ascii=False) + "\n").encode("utf-8")
    with _AppendLock(_lock_path(root)):
        fd = os.open(str(p), os.O_WRONLY | os.O_CREAT | os.O_APPEND | getattr(os, "O_BINARY", 0), 0o644)
        try:
            written = os.write(fd, line)
            if written != len(line):
                raise OSError("ledger 追加不完整：写入 %d / %d 字节" % (written, len(line)))
        finally:
            os.close(fd)


def locate_event(root: Path, ev: dict, window: int = 20) -> tuple[int, dict | None]:
    """写后回读（C7）：在末 window 条内定位刚写入的事件，不假设「最后一行一定是我的」。

    多工作区共享 ledger 时，两次追加之间可能插进别的事件；只认「末 N 条里字段全等」
    的那一条。返回 (退出码, 命中的事件)；退出码 1 = 写入未确认。
    """
    try:
        lines = [x for x in ledger_path(root).read_text(encoding="utf-8").splitlines() if x.strip()]
    except OSError as exc:
        print("回读失败（ledger 不可读）：%s" % exc)
        return 1, None
    tail = lines[-window:]
    for raw in reversed(tail):
        try:
            got = json.loads(raw)
        except ValueError:
            continue
        if all(got.get(k) == v for k, v in ev.items() if k != "_line"):
            return 0, got
    print("回读失败：末 %d 条内找不到刚写入的事件（写入未确认）" % len(tail))
    return 1, None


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


def split_rounds(events: list[dict]) -> list[dict]:
    """C1（#3）：按 round 事件切段，每段独立算九环。

    无 round 事件时返回**单段**（整本算第 1 轮）——这是 C6 逐字节兼容的基础：
    单段且不传 overrides 时，derive() 的调用路径与改动前完全相同。
    """
    segments: list[dict] = []
    current: dict = {"round": 1, "events": []}
    for ev in events:
        if ev.get("type") == "round":
            # 空段（第一个 round 事件之前没有任何事件）不计入——否则 N 个 round 会切出 N+1 段
            if current["events"]:
                segments.append(current)
            current = {"round": len(segments) + 1, "events": [ev]}
        else:
            current["events"].append(ev)
    segments.append(current)
    return segments


def _segment_workspace(segment: dict) -> str:
    """C2（#3）：取该段第一个带 workspace 字段的事件的 workspace 名。"""
    for ev in segment.get("events", []):
        ws = ev.get("workspace")
        if ws:
            return str(ws)
    return ""


def _round_issue(segment: dict) -> str:
    """C2（#3）：从该段的 round 事件读 issue，不从 config 读。

    为什么不能读 config：config.json 只保留当前轮，历史轮会全部显示成当前轮
    （issue #3 的「已知坑」第 1 条）。
    """
    for ev in segment.get("events", []):
        if ev.get("type") == "round":
            issue = ev.get("issue")
            if issue is not None:
                return str(issue)
            return ""
    return ""


def derive_rounds(events: list[dict], spec: dict, spec_path: Path | None,
                  project: str | None, root: Path | None) -> list[dict]:
    """C2（#3）：每段单独算一次九环，返回历史轮快照列表。

    复用 derive() 的既有逻辑——不新写一套，避免两套逻辑漂移。
    """
    out: list[dict] = []
    for seg in split_rounds(events):
        # _no_rounds=True：防无限递归——段内不再切分历史轮
        board = derive(seg["events"], spec, spec_path, project, root, _no_rounds=True)
        rounds_meta = board.get("meta", {})
        # C2：rings / current 有两条形状——
        #   legacy（无 workspace 字段）：顶层有 rings / current
        #   多工作区（v8.2.0 B-101 起）：rings / current 下沉到 workspaces[]
        # 取该段的第一个 workspace（round 事件带 workspace 时）或第一个工作区。
        rings = board.get("rings")
        current = board.get("current")
        if rings is None or current is None:
            workspaces = board.get("workspaces") or []
            seg_ws = _segment_workspace(seg)
            target = None
            for ws in workspaces:
                if seg_ws and ws.get("name") == seg_ws:
                    target = ws
                    break
            if target is None and workspaces:
                target = workspaces[0]
            if target:
                rings = rings if rings is not None else (target.get("rings") or [])
                current = current if current is not None else (target.get("current") or {})
        out.append({
            "round": seg["round"],
            "issue": _round_issue(seg),
            "status": str(rounds_meta.get("status") or ""),
            "events": len(seg["events"]),
            "current": current or {},
            "rings": rings or [],
        })
    return out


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


def _project_name(root: Path | None, base: Path | None, spec_path: Path | None) -> str:
    """`meta.project` 的取值（C1，v8.1.0）：主仓库根目录名。

    在任一 worktree 里派生都得到同一个名字；非 git 环境 `board_root(root) == root`，
    与改动前的 `base.name` 完全等价（旧产物逐字节不变）。
    """
    if root is not None:
        try:
            name = board_root(root).name
        except OSError:
            name = ""
        if name:
            return name
    if base is not None:
        return base.name
    return spec_path.parent.parent.parent.name if spec_path else "ship-it"


def _derive_one(events: list[dict], spec: dict, spec_path: Path | None, project: str | None,
                root: Path | None = None, base: Path | None = None) -> dict:
    """单组事件的派生（原 v8.0.1 行为）：输入只含同一工作区的事件。

    `base` 是这组事件所属工作区的根（用于把 spec 写成相对路径、取项目名）；
    省略时等于 `root`（旧行为，输出逐字节不变）。
    """
    base = base or root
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
        # C1（v8.1.0）：项目名取**主仓库根目录名**，不是当前 checkout 的目录名——
        # 否则在 worktree 里派生会写出 worktree 的目录名，同一份 ledger 产出两份不同 board.json。
        # 非 git 环境 board_root(root) == root，输出与 v8.0.4 逐字节一致。
        "project": project or _project_name(root, base, spec_path),
        # spec 存相对项目根的路径：换机器、换目录都不会让幂等校验误报
        "spec": _rel(spec_path, base),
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


def legacy_workspace(root: Path | None) -> str:
    """无 workspace 字段的旧事件归入哪个工作区（C2 失败行为）。

    取值：config.json 的 `legacy_workspace` > "main"。**不回退到当前分支名**——
    那样同一份 ledger 在主仓库与 worktree 派生出的分组会不同，违反 C2 不变式
    （workspaces[] 在任一工作区 derive 必须一致）。
    """
    cfg = read_config(root) if root else {}
    pinned = str(cfg.get("legacy_workspace") or "").strip()
    return pinned or "main"


def workspace_of(ev: dict, legacy: str) -> str:
    return str(ev.get("workspace") or legacy)


def derive(events: list[dict], spec: dict, spec_path: Path | None, project: str | None, root: Path | None = None,
           _no_rounds: bool = False) -> dict:
    """从 ledger 事件派生 board.json。

    C1–C5（v8.2.0）：多工作区分支的顶层**不取任何工作区视角**——`current` / `rings` /
    `conflicts` 移出顶层，`stats` / `gates` / `recent` 改全量口径，`meta` 只留位置无关
    六键，spec 四件套与 `rounds` 下沉到 `workspaces[]`（九键）。这样一份 ledger 在任一
    checkout 派生出的 board.json 逐字节相同（B-101 / #59 的根治）。

    `spec` / `spec_path` 两个入参在新形状下**不参与任何顶层字段**——每项的 spec 由
    `_workspace_spec` 独立算出。保留参数是为了 legacy 分支与 `_derive_one` 的既有签名。

    没有任何 `workspace` 字段时走 legacy 分支，输出与 v8.1.0 逐字节一致（C11）。
    """
    if not any("workspace" in ev for ev in events):
        board = _derive_one(events, spec, spec_path, project, root)
        # C8（v8.1.0）：无 workspace 字段（非 git 环境 / 旧 ledger）时也要输出 waives[]——
        # 条件是「有 waive 事件」，不是「有多工作区」。旧 ledger 没有 waive 事件，
        # 所以 C11 不变式（旧 ledger 输出逐字节一致）不受影响。
        waives = collect_waives(events)
        if waives:
            board["waives"] = waives
        # C3（#3）：历史轮快照——同样只在有 round 事件时写（C6 逐字节兼容）
        # _no_rounds=True 是 derive_rounds() 内部调用时传的，防无限递归。
        if not _no_rounds and any(ev.get("type") == "round" for ev in events):
            board["rounds"] = derive_rounds(events, spec, spec_path, project, root)
        return board

    legacy = legacy_workspace(root)
    order: list[str] = []
    groups: dict[str, list[dict]] = {}
    paths: dict[str, str] = {}
    for ev in events:
        name = workspace_of(ev, legacy)
        if name not in groups:
            groups[name] = []
            order.append(name)
        groups[name].append(ev)
        wp = str(ev.get("workspace_path") or "").strip()
        if wp:
            paths[name] = wp

    # 全量派生一次：记录类字段（决策 / 审查 / 测试 / 待办 / 阻塞 / 暂停）与
    # gates / recent 都取它——顶层不代言任何工作区，全量是唯一位置无关的口径。
    full = _derive_one(events, spec, spec_path, project, root)

    cfg = read_config(root) if root else {}
    per_ws = (cfg.get("workspaces") or {}) if isinstance(cfg.get("workspaces"), dict) else {}

    summaries = []
    for name in order:
        group = groups[name]
        ws_path = paths.get(name) or "."
        one = _derive_one(group, spec, spec_path, project, root)
        # 每个工作区的 spec 只由「它自己的」数据决定（不变式：换到别的工区 derive 结果不变）：
        # 本工区锁定值 > 本工区最后一条 round 事件 > 空。绝不借用当前工区的 spec——
        # 那样同一份 ledger 在主仓库与 worktree 派生出的 workspaces[] 会不一致。
        spec_in_ws = _workspace_spec(per_ws, name, group)
        # C4：rounds = 本组 round 事件数 + 1（无 round 事件时为 1）。它替代了原先顶层
        # meta.rounds 的位置，按工作区各算——顶层不再有轮次概念。
        rounds_in_ws = sum(1 for e in group if e.get("type") == "round") + 1
        summaries.append({
            "name": name,
            "path": ws_path,
            # spec 统一写成「相对主仓库根」：看板产物在主仓库，链接与判定都用这个基准
            "spec": _ws_rel(ws_path, spec_in_ws) if spec_in_ws else "",
            "rounds": rounds_in_ws,
            "current": one["current"],
            "rings": one["rings"],
            "stats": one["stats"],
            "updated": one["meta"].get("updated", ""),
            "artifacts": _group_artifacts(ws_path, spec_in_ws, group),
        })

    # C2：stats 只留位置无关的三个计数；done / total 是工作区视角的，已在 workspaces[] 里
    board = {
        "schema": 3,
        "meta": {
            # C1（v8.1.0）沿用：项目名取主仓库根目录名，不是当前 checkout 的目录名
            "project": project or _project_name(root, None, None),
            # C3：只留位置无关的六键。spec / revision / sign_hash / status / rounds 全部下沉
            "workspace_count": len(summaries),
            "track": str(cfg.get("track") or ""),
            "mode": str(cfg.get("mode") or ""),
            "issue": str(cfg.get("issue") or ""),
            # C3：全量事件的最大 at，不随 checkout 变
            "updated": full["meta"].get("updated", ""),
        },
        "stats": {
            "events": len(events),
            "gates": len(full["gates"]),
            "decisions": len(full["decisions"]),
        },
        # C2：全量口径——gates 与 recent 不再按工作区过滤
        "gates": full["gates"],
        "recent": full["recent"],
        "workspaces": summaries,
    }
    # 记录类字段仍取全量（跨工作区共享的历史，不该因为换了工作区就消失）
    for key in ("decisions", "patrol", "pauses", "reviews", "tests",
                "blocks", "blocks_closed", "backlog", "backlog_closed"):
        board[key] = full[key]

    # C8（v8.1.0）：豁免记录是跨工作区的全量历史；没有 waive 事件时不写该键（旧 ledger 输出不变）
    waives = collect_waives(events)
    if waives:
        board["waives"] = waives

    # C3（#3）：历史轮快照——只在**有 round 事件**时写该键。
    # 无 round 事件的旧 ledger 不写 rounds[]，保证输出与改动前逐字节一致（C6）。
    # _no_rounds=True 是 derive_rounds() 内部调用时传的，防无限递归。
    if not _no_rounds and any(ev.get("type") == "round" for ev in events):
        board["rounds"] = derive_rounds(events, spec, spec_path, project, root)

    return board


def collect_waives(events: list[dict]) -> list[dict]:
    """收集全部 `waive` 事件（C8/C9，v8.1.0），跨工作区全量、保持时间序。

    只做「字段搬运」，不做命中判定——豁免是否真的指向一条存在的事件由 check_board 判（A 层），
    这里给出的是看板展示与下游校验的共同输入。
    """
    out: list[dict] = []
    for ev in events:
        if ev.get("type") != "waive":
            continue
        out.append({
            "at": ev.get("at", ""),
            "by": ev.get("by", ""),
            "target_at": ev.get("target_at", ""),
            "target_type": ev.get("target_type", ""),
            "target_name": ev.get("target_name", ""),
            "target_workspace": ev.get("target_workspace", ""),
            "reason": ev.get("reason", ""),
            "evidence": ev.get("evidence") or [],
            "workspace": ev.get("workspace", ""),
            "workspace_path": ev.get("workspace_path", ""),
        })
    return out


def _workspace_spec(per_ws: dict, name: str, group: list[dict]) -> str:
    """某个工作区锁定的 spec：config `workspaces.<名>.spec` 优先，其次该组最后一条 round 事件。"""
    pinned = str(((per_ws.get(name) or {}) if isinstance(per_ws.get(name), dict) else {}).get("spec") or "").strip()
    if pinned:
        return pinned
    for ev in reversed(group):
        if ev.get("type") == "round" and str(ev.get("spec") or "").strip():
            return str(ev["spec"]).strip()
    return ""


def _ws_rel(ws_path: str, rel_in_ws: str) -> str:
    """工作区内相对路径 → 相对主仓库根的路径（主仓库本身 `ws_path="."` 时原样返回）。"""
    base = (ws_path or "").strip().strip("/")
    if not base or base == ".":
        return rel_in_ws
    return "%s/%s" % (base, rel_in_ws)


def _group_artifacts(ws_path: str, spec_in_ws: str, events: list[dict]) -> dict:
    """一个工作区的产出物路径（C4）：只做「事件能确定的那几项」，不读文件系统。

    为什么不在 derive 里扫目录：derive 必须是 ledger + spec 的纯函数，扫别的工作区的
    目录会让「别人改了文件」变成「我的 board.json 变了」，A6 幂等立刻误报。
    这里给 `spec` 与 `gate_log`（都相对该工作区根），其余四项由渲染层按工作区根发现。
    """
    gates = [e for e in events if e.get("type") == "gate" and str(e.get("log") or "").strip()]
    gate_log = str(gates[-1].get("log") or "") if gates else ""
    base = (ws_path or "").strip().strip("/")
    if gate_log and base and base != "." and gate_log.startswith(base + "/"):
        gate_log = gate_log[len(base) + 1:]
    return {"root": base or ".", "spec": spec_in_ws, "gate_log": gate_log}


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

WAIVE_BY = ("lead", "user")
# C8：target_type 只允许 gate —— 其余类型的 name 缺失率 100%，四键判据无法唯一命中
WAIVE_TARGET_TYPES = ("gate",)
# 用户原话摘录的机器可识别标记：evidence 里至少一条文件必须含其中之一
USER_QUOTE_MARKERS = ("用户原话", "用户答", "用户回复", "用户说", "sign_quote")
_TARGET_AT_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\+08:00$")


def validate_event(ev: dict) -> list[str]:
    errs: list[str] = []
    t = ev.get("type")
    by = ev.get("by")
    # C4（#3）：新增 change / merge / release / revert 四种事件（ship-it-auto 闭环用）。
    # 只放宽不收紧——既有 12 类的校验规则一字不改。
    if t not in ("ring", "gate", "decision", "patrol", "pause", "review", "test", "block", "backlog",
                 "round", "role_dispatch", "waive",
                 "change", "merge", "release", "revert"):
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
    if t == "waive":
        # C8（v8.1.0）：豁免历史证据缺失。by 是留痕约定（不是访问控制），
        # 真正的把关是「evidence 至少一条含用户原话摘录且文件真实存在」（见 validate_waive_files）。
        if by not in WAIVE_BY:
            errs.append(f"waive 只允许 by ∈ {WAIVE_BY}（留痕约定：标明豁免经谁确认）")
        tt = str(ev.get("target_type") or "").strip()
        if tt not in WAIVE_TARGET_TYPES:
            errs.append(f"waive 的 target_type 只允许 {WAIVE_TARGET_TYPES}，收到：{tt!r}")
        if not str(ev.get("target_name") or "").strip():
            errs.append("waive 必须带 target_name（被豁免事件的 name，去空白后长度 ≥ 1）")
        if not str(ev.get("target_workspace") or "").strip():
            errs.append("waive 必须带 target_workspace（被豁免事件所属工作区）")
        if len(str(ev.get("reason") or "").strip()) < 10:
            errs.append("waive 的 reason 去空白后长度必须 ≥ 10 字符（写清为什么可以豁免）")
        tat = str(ev.get("target_at") or "").strip()
        if not _TARGET_AT_RE.match(tat):
            errs.append("waive 的 target_at 必须是带 +08:00 偏移的 ISO 8601（形如 2026-12-21T13:31:06+08:00），"
                        "收到：%r" % (tat,))
        evd = ev.get("evidence") or []
        if not isinstance(evd, list) or not evd:
            errs.append("waive 至少带 1 条 evidence（依据文件路径）")
        else:
            for item in evd:
                if not evidence_in_scope(str(item)):
                    errs.append("waive 的 evidence 不在 docs/specs 或 docs/reviews：%s" % item)
    return errs


def validate_waive_files(ev: dict, root: Path) -> list[str]:
    """C8 的文件系统部分：waive 的每条 evidence 必须真实存在，且至少一条含用户原话摘录。

    存在性按 `event_rel_path` 同一口径（与 check_board 的 A5 一致），所以「跨工作区写的
    证据路径」在这里也判得准。这条是豁免机制的唯一实质把关：只看路径不读内容的豁免
    等于一键假装合规。
    """
    errs: list[str] = []
    evd = ev.get("evidence") or []
    if not isinstance(evd, list) or not evd:
        return errs  # 缺 evidence 已由 validate_event 报过，不重复
    quote_found = False
    for item in evd:
        raw = str(item or "").strip()
        p = raw.split("#", 1)[0].strip()
        if not p or not evidence_in_scope(p):
            continue
        # 先按「本次 emit 所在工作区根」解析（waive 尚未写入，ev 里还没有 workspace_path），
        # 不存在再走 event_rel_path 的跨工作区口径回退
        local = Path(p)
        if not local.is_absolute():
            local = Path(root) / local
        if local.exists():
            target = local
        else:
            target, state = event_rel_path(root, ev, p)
            if state == "no-ws" or target is None:
                errs.append("waive 的 evidence 所属工作区已失效且主仓库根也没有该文件：%s" % raw)
                continue
        if not target.exists():
            errs.append("waive 的 evidence 文件不存在：%s（解析为 %s）" % (raw, target))
            continue
        try:
            text = read_text(target)
        except OSError:
            continue
        if any(mark in text for mark in USER_QUOTE_MARKERS):
            quote_found = True
    if not quote_found:
        errs.append("waive 的 evidence 里至少一条必须含用户原话摘录"
                    "（docs/reviews/ 或 docs/specs/ 下记录中出现「用户原话」「用户答」「用户回复」"
                    "「用户说」之一，或 spec 的 sign_quote 字段）")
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
    elif args.type == "waive":
        ev.update(
            target_at=args.target_at or "",
            target_type=args.target_type or "",
            target_name=args.target_name or "",
            target_workspace=args.target_workspace or "",
            reason=args.reason or "",
            evidence=args.evidence or [],
        )

    errs = validate_event(ev)
    if errs:
        print("emit 被拒绝：")
        for e in errs:
            print("  - " + e)
        return 1
    if args.type == "waive":
        # C8 的文件系统部分单独一段：存在性与「用户原话摘录」都要读盘
        ferrs = validate_waive_files(ev, root)
        if ferrs:
            print("emit 被拒绝：")
            for e in ferrs:
                print("  - " + e)
            return 1
    if args.type == "gate":
        # C6（v8.1.0）：`emit gate` 与 `step_gate` 共用同一套五步校验，没有旁路。
        # 校验对象必须是 merge_args_file 合并之后的 args.log（--args-file 走 setattr 注入）。
        log_err = validate_log_path(root, str(ev.get("log") or ""), require_exists=True)
        if log_err:
            print("emit 被拒绝：")
            print("  - " + log_err)
            return 1

    # C1（#24）：在 git 仓库内写入工作区标识；非 git 环境不写这两个字段（输出保持旧行为）
    info = git_info(root)
    if info:
        ev["workspace"] = info["branch"]
        ev["workspace_path"] = info["path"]

    append_event(root, ev)
    print(f"已追加 {args.type} 事件 → {ledger_path(root)}")
    if info:
        print(f"工作区: {ev['workspace']}（{ev['workspace_path']}）")
    # C8（v5.5.0）：写后回读——「没写进去/被截断」当场可见（issue #47 静默失败的根治）
    # C7（#24）：在末 N 条内定位自己的事件，不假设最后一行一定是自己的
    code, got = locate_event(root, ev)
    if code != 0:
        return code
    print("回读: at=%s type=%s id=%s" % (got.get("at"), got.get("type"),
                                        got.get("id") or got.get("name") or "—"))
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
    # C5（#3）：--issue 可选——写入 round 事件，供 derive_rounds() 读历史轮的 issue。
    # 不传时不写该键（旧 ledger 的 round 事件没有它，行为不变）。
    if getattr(args, "issue", None) is not None:
        ev["issue"] = int(args.issue)
    errs = validate_event(ev)
    if errs:
        print("new-round 被拒绝：")
        for e in errs:
            print("  - " + e)
        return 1
    info = git_info(root)
    if info:
        ev["workspace"] = info["branch"]
        ev["workspace_path"] = info["path"]
    append_event(root, ev)
    round_starts = sum(1 for e in load_ledger(root) if e.get("type") == "round")
    print(f"已记录 round 事件 → {ledger_path(root)}（开第 {round_starts + 1} 轮，spec={ev['spec']}）")
    ws = workspace_name(root)
    if ws:
        # C8（#24）：开轮只锁本工作区的 spec，别的工区的锁定不被覆盖
        # R-12：合并走 update_config，读-改-写整段在锁内
        def _pin(cfg: dict) -> dict:
            merged = dict((cfg.get("workspaces") or {}) if isinstance(cfg.get("workspaces"), dict) else {})
            merged[ws] = dict(merged.get(ws) or {}, spec=ev["spec"], pinned_at=at)
            return {"workspaces": merged}

        update_config(root, _pin)
        print(f"已锁定 spec（工作区 {ws}）：{ev['spec']}")
    else:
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
    out.write_text(json.dumps(board, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"已派生 {out}（{len(events)} 条事件）")
    return 0


def cmd_status(args) -> int:
    root = Path(args.root).resolve()
    events = load_ledger(root)
    spec_path = find_spec(root, getattr(args, "spec", None))
    spec = read_spec(spec_path) if spec_path else {}
    board = derive(events, spec, spec_path, getattr(args, "project", None), root)
    errs = []
    if not events:
        errs.append("ledger 为空")
    if spec_path is None:
        errs.append("找不到 spec（docs/specs/*.md）")

    # C10（v8.2.0）：新形状下顶层没有 current / stats / conflicts / meta.spec，
    # 全部改由 workspaces[] 里「当前分支」那一项提供；分支不在名单时回退第一项。
    workspaces = board.get("workspaces") or []
    cur_ws = workspace_name(root)
    selected = None
    if workspaces:
        selected = next((w for w in workspaces if w.get("name") == cur_ws), workspaces[0])
    elif "current" in board:
        # legacy 形状：顶层就是当前工作区的视角（v8.1.0 行为，逐字节不变）
        selected = {
            "name": cur_ws or "—",
            "current": board.get("current") or {},
            "stats": board.get("stats") or {},
            "spec": board.get("meta", {}).get("spec", ""),
            "rounds": board.get("meta", {}).get("rounds", 1),
        }

    cur = (selected or {}).get("current") or {}
    st = (selected or {}).get("stats") or {}
    sel_spec = str((selected or {}).get("spec") or "").strip()
    # C4/C10：workspaces[].spec 是相对**主仓库根**的 POSIX 路径，不是相对当前 root——
    # 在 worktree 里跑 status 时 root 是 worktree，直接用 root 拼会得到双前缀。
    sel_spec_path = (board_root(root) / sel_spec) if sel_spec else None
    sel_spec_status = ""
    if sel_spec_path is not None and sel_spec_path.is_file():
        sel_spec_status = str(read_spec(sel_spec_path).get("status") or "")

    print("ship-it 看板状态（ledger status）")
    print("-" * 58)
    print(f"项目    : {board['meta']['project']}")
    print(f"spec    : {sel_spec or '未找到'}  status={sel_spec_status or '—'}")
    print(f"现在在哪: Step {cur.get('step', '—')} {cur.get('name', '')}  门禁={cur.get('gate') or '—'}({cur.get('gate_state') or 'PENDING'})")
    print(f"进度    : {st.get('done', 0)}/{st.get('total', 9)} 步   事件 {st.get('events', 0)} 条   "
          f"决策 {st.get('decisions', 0)} 条   门禁 {st.get('gates', 0)} 次")
    print(f"最近事件: {board['meta']['updated'] or '—'}")
    if workspaces:
        print(f"工作区  : {cur_ws or '—'}（共 {board.get('meta', {}).get('workspace_count', 0)} 个）")
        for ws in workspaces:
            mark = "*" if ws.get("name") == cur_ws else " "
            one = ws.get("current") or {}
            wst = ws.get("stats") or {}
            print("  %s %-38s Step %s %s  %s/%s 步" % (
                mark, ws.get("name"), one.get("step", "—"), one.get("name", ""),
                wst.get("done", 0), wst.get("total", 9)))
    print("-" * 58)
    for n in drain_notes():
        print("提示    : " + n)

    # C10：冲突改为按「选中工作区」现算（新形状下 conflicts 不在产物里）。
    # 判据与 check_board 的 B 层状态区间校验同源：spec.status 与 current.step 是否相容。
    conflict_msgs: list[str] = []
    if sel_spec_status in STATUS_RANGE and isinstance(cur.get("step"), int):
        lo, hi = STATUS_RANGE[sel_spec_status]
        if not (lo <= cur["step"] <= hi):
            conflict_msgs.append(
                "spec 状态是 %s（允许 Step %d–%d），看板停在 Step %d"
                % (sel_spec_status, lo, hi, cur["step"]))
    if conflict_msgs:
        print(f"冲突    : {len(conflict_msgs)} 项")
        for m in conflict_msgs:
            print("  - " + m)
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
    ws = workspace_name(root)
    updates: dict = {}
    per_ws: dict = {}
    if args.spec:
        p = Path(args.spec)
        target = p if p.is_absolute() else (root / p)
        if not target.exists():
            print("config 被拒绝：spec 不存在：%s" % args.spec)
            return 1
        rel = target.resolve().relative_to(root.resolve()).as_posix() if target.resolve().is_relative_to(root.resolve()) else target.as_posix()
        if ws:
            # C8（#24）：有工作区时锁到本工作区名下，不动顶层 legacy 值，别的工区不受影响
            per_ws[ws] = {"spec": rel, "pinned_at": args.at or now_iso()}
        else:
            updates["spec"] = rel
            updates["pinned_at"] = args.at or now_iso()
    for key in ("track", "mode", "issue"):
        val = getattr(args, key, None)
        if val:
            updates[key] = val
    if per_ws:
        # C8 / R-12：合并必须在锁内做（update_config 的 fn 在锁内执行），
        # 否则两个工作区同时锁 spec 会各读旧值、后写者覆盖先写者
        def _apply(cfg: dict) -> dict:
            merged = dict((cfg.get("workspaces") or {}) if isinstance(cfg.get("workspaces"), dict) else {})
            merged[ws] = dict(merged.get(ws) or {}, **per_ws[ws])
            return dict(updates, workspaces=merged)

        path, _ = update_config(root, _apply)
    elif updates:
        path = write_config(root, updates)
    if updates:
        if ws and per_ws:
            print("%-9s: %s（工作区 %s）" % ("spec", per_ws[ws]["spec"], ws))
        for k, v in updates.items():
            if k == "workspaces":
                continue
            print("%-9s: %s" % (k, v))
        print("已写入 %s" % path)
        return 0
    cfg = read_config(root)
    per = (cfg.get("workspaces") or {}) if isinstance(cfg.get("workspaces"), dict) else {}
    mine = (per.get(ws) or {}) if ws else {}
    print("docs/board/%s" % CONFIG_NAME)
    print("-" * 58)
    if ws:
        print("工作区    : %s（%s）" % (ws, workspace_path(root) or "."))
    if not cfg:
        print("（空）未锁定 spec，derive 会取 docs/specs/ 里文件名最新的一个")
        return 0
    print("spec      : %s" % (mine.get("spec") or cfg.get("spec") or "—"))
    if mine.get("spec"):
        print("spec 来源 : 本工作区锁定（%s）" % ws)
    elif cfg.get("spec"):
        print("spec 来源 : 顶层 legacy 缺省")
    print("track     : %s" % (cfg.get("track") or "—"))
    print("mode      : %s" % (cfg.get("mode") or "—"))
    print("issue     : %s" % (cfg.get("issue") or "—"))
    print("pinned_at : %s" % (mine.get("pinned_at") or cfg.get("pinned_at") or "—"))
    if per:
        print("其它工作区:")
        for name in sorted(per):
            if name == ws:
                continue
            print("  - %-34s spec=%s" % (name, (per.get(name) or {}).get("spec") or "—"))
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
                            "round", "role_dispatch", "waive"])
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
    e.add_argument("--reason", default=None, help="role_dispatch 派发理由 / waive 豁免理由（≥10 字符）")
    e.add_argument("--target-at", dest="target_at", default=None,
                   help="waive：被豁免事件的 at（必须带 +08:00）")
    e.add_argument("--target-type", dest="target_type", default=None,
                   help="waive：被豁免事件的类型（目前只允许 gate）")
    e.add_argument("--target-name", dest="target_name", default=None,
                   help="waive：被豁免事件的 name")
    e.add_argument("--target-workspace", dest="target_workspace", default=None,
                   help="waive：被豁免事件所属工作区（分支名）")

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
    c.add_argument("--mode", default=None, help="本轮执行形态：单干 / 团队")
    c.add_argument("--issue", default=None, help="本轮 issue 口径：不记录 / 只记录 / 记录并跟进")

    nr = sub.add_parser("new-round", help="开新一轮：round 事件 + 锁定新 spec + derive（C1，v5.5.0）")
    add_common(nr)
    nr.add_argument("--spec", required=True, help="新轮契约路径（必须存在；相对当前目录或项目根）")
    nr.add_argument("--note", default=None, help="开轮备注（可空）")
    nr.add_argument("--by", default="lead", choices=["lead", "user"])
    # C5（#3）：--issue 可选——写入 round 事件，供 derive_rounds() 读历史轮的 issue
    nr.add_argument("--issue", type=int, default=None, help="关联的 issue 号（可选；写入 round 事件）")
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
