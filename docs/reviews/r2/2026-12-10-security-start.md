# 2026-12-10 v6.2.1 流程护栏（#75 / #76）代码安全员开工记录（start artifact · r2）

角色：security
审查者：security
会话标识：security / 2026-12-10-r2
启动时间：2026-12-10T12:01:35+08:00（`Get-Date` 实测；批次日期按 lead 指定为北京时间 2026-12-10，同日多轮用 r2 子目录）
spec：docs/specs/2026-12-10-v6.2.1-process-guardrails.md
spec_revision：1
spec_hash：8a89cda49ab68bff22b4d55303e506c6bf5dc74c3d34a343fdbf501ac1d8d48b
未参与编码声明：是
未参与 spec 编写声明：是
汇总来源：无子代理报告（叶子会话）

> 本文件为**开工记录**（start artifact），落在 `docs/reviews/r2/` 子目录（同日多轮，spec:65），**不覆盖** `docs/reviews/2026-12-11-*` 与 `docs/reviews/2026-12-10-*` 既有证据；v6.2.0 暂停令相关文件原样保留（spec:149「不删 v6.2.0 证据」）。
> spec 状态（开工时点实测）：`status: draft`（spec:6）、`spec_revision: 1`（spec:4）、签约块 spec:7-21 全空 —— 尚未签约，符合 start 阶段。

## 1. 本轮范围与启动时点

- **范围**（spec:24、spec:41、spec:93）：#75 主脑职责边界 ｜ #76 时间口径统一；轨道 bug；版本 6.2.1（patch）。
- **实现面**（spec:59-61）：新脚本 `ship-it/scripts/check_team_writes.py`；改 `check_roles.py` / `check_docs.py` / `check_spec.py` / `ledger.py`；测试 `tests/test_v6_2_1_process.py` + `run_suite.py`；文档 6 份 + 版本 6.2.1。
- **启动时点工作树**：分支 `feature/v6.2.0-discovery-and-board`（HEAD `47d401d`），**v6.2.0 未提交改动仍在工作树**（21 个 M + 未跟踪证据文件，按监察员暂停令冻结为违规证据）；新脚本 `check_team_writes.py` **尚不存在**（`Test-Path` → False）→ 本记录早于任何 v6.2.1 实现提交。
- **目标分支**：spec:14 决策为 `fix/v6.2.1-process-guardrails`（当前尚未创建；属主脑编排面，非安全面）。
- **复用盘点实测**：`check_roles.py:1322` 现为固定 `pause_name = "%s-pause.md" % args.date`（C5 将扩展后缀）；`check_roles.py:1192` 已有 `--reviews-dir`（spec 文字写 `--reviews`，以实际参数名为准）；`check_roles.py:1246` 已用 `resolve_in_root(..., want_dir=True)` 校验 reviews 目录在仓库根内。

## 2. 职责与只读边界

- **职责**：代码审查 + 安全检查（团队模式必执行）；按 `ship-it/references/security-kb.md` 与 `ship-it/references/security-review.md` §1.5 做增量检查；本轮重点：**新脚本 `check_team_writes.py` 的读取面（git/ledger）是否只读、是否引入网络/新输入面**，以及日期/后缀校验是否引入路径或注入面。
- **只读边界**：本会话只写本文件；不改代码 / spec / 测试 / 看板 / ledger / CI / 任务树；不执行 git 写操作；不执行测试套件；只跑只读命令（读文件、Select-String、`check_spec --print-sign-hash` / `--stage draft`）。

## 3. 增量安全审查（本轮实测）

### 3.1 依赖面：无新增依赖（E3）

- 8 类依赖清单（`package.json` / `requirements*.txt` / `pyproject.toml` / `setup.py` / `Pipfile` / `poetry.lock` / `environment.yml`）全仓 **0**；`node_modules` **0**。
- 新脚本按 spec:84 只用 Python 3.11 标准库；本轮不改 `gen-board.mjs`（无 Node 依赖面变化）。

### 3.2 网络面：无新增（E4）

- 仓库受跟踪 34 个 `*.py` 的网络导入（`requests` / `urllib` / `http` / `socket` / `ssl` / `ftplib` / `httpx` / `aiohttp`）**0**；`check_roles.py` 同类导入 **0**。
- 新脚本设计为读本地 `docs/board/ledger.jsonl` 与 git 工作区（spec:82、spec:175），**无网络调用**；既有唯一网络面 `ship-it/board/sync-hub.mjs:34`（不在本轮改动面）。

### 3.3 凭据面：0 命中（E5）

- 本轮新文件（spec + `docs/reviews/2026-12-10-r2-*.{md,html}`）按值形态模式（`sk-` 前缀密钥串 / `ghp_` / `github_pat_` / `AKIA` + 16 位 / PEM 私钥头 / `xox[baprs]-`）扫描 → **0 命中**。
- 新脚本尚未落盘；实现时需保持「凭据只从环境变量读取、不入库」的既有约定（security-kb §3）。

### 3.4 写面：不新增写操作（E6）

- `check_roles.py` 写操作（`write_text` / `write_bytes` / `os.remove` / `shutil.*` / `mkdir`）**0 命中**；`check_docs.py` / `check_spec.py` 基线亦为 0 写操作（v6.2.0 已实测）。
- 新脚本 spec:113 明确「只读；不改 git」；C2 只输出判定与退出码 → 写面不扩大。

### 3.5 新脚本读取面（重点）：只读 git/ledger，无网络、无新外部输入（E7）

- 数据源仅两类：`docs/board/ledger.jsonl`（`role_dispatch` 的 dev 记录）与 git 工作区实现文件变更（spec:82、spec:175）；均为仓库内受控数据，**不来自用户输入、不来自网络**。
- 命令面：git 调用应为固定 argv（与既有 `check_roles.py` / `check_spec.py` 的 `["git", ...]` 模式一致）；实现后需复核**无 `shell=True`、无字符串拼接进 shell**（当前全仓 `shell=True` 0 命中）。
- 实现前置（功能，非安全）：当前 `docs/board/ledger.jsonl` 中 `role_dispatch` **0 行**（E7），C3 需先新增该字段/事件；新脚本需对缺失字段 fail-closed（无 dev 派发 + 有实现变更 → 退出码 1，spec:112）。

### 3.6 日期/后缀校验面：无注入面（E8）

- 日期校验读 spec 文件名（`\d{4}-\d{2}-\d{2}`，spec:173），后缀 `[a-z0-9-]+`；仅用于字符串比较与路径定位，不拼接 shell。
- `check_roles` 的 reviews 目录仍走既有 `resolve_in_root`（`check_roles.py:1246`，拒绝 `..` / 绝对路径 / 符号链接逃逸）；后缀扩展（`<date>-<suffix>-pause.md`）只改变文件名匹配，不改变目录 containment。
- 风险点（实现后复核）：后缀匹配应使用白名单正则并继续 `resolve_in_root` 校验，避免 `..` 或路径分隔符进入文件名。

### 3.7 上轮暂停与证据保全

- v6.2.0 暂停令相关产物（`docs/reviews/2026-12-10-pause-v620.md`、`docs/reviews/2026-12-11-*` 等）原样保留；本轮不修改、不覆盖（spec:149）。
- v6.2.0 未提交实现仍在工作树（21 个 M）：本轮若在其上继续编码，需由主脑/dev 明确隔离；安全侧只声明「该工作树状态即本轮 start 时点事实」，不代为清理。

## 4. 增量结论（开工时点）

| 级别 | 数量 | 说明 |
|---|---|---|
| P0 | 0 | 无凭据泄露、无认证/RCE、无 KEV 命中 |
| P1 | 0 | 无新增注入可达路径；新脚本只读本地 git/ledger；无网络、无 shell |
| P2 | 0 | 无新增依赖/网络/凭据/写面/外部输入面 |

**判定：零新增攻击面成立（相对 2026-12-10 v6.2.0 审查基线）** —— 本轮只加本地只读校验与文档规则；新脚本读取面为仓库内 git/ledger，无网络、无新外部输入。**最终 PASS 以实现完成后的 diff 复核为准**（重点：新脚本 argv 是否固定、是否 fail-closed、后缀匹配是否含路径分隔符）。

## 5. 证据（命令 + 结果 + 退出码）

- **E1 spec 正文哈希**：`python ship-it/scripts/check_spec.py docs/specs/2026-12-10-v6.2.1-process-guardrails.md --print-sign-hash` → `07db98cb3952a8e0e7ca7bd9d54000c93106e0fe240a2bf8b5607b7b0f4f8d01`，**退出码 0**（与 lead 给定值一致）。
- **E2 spec 结构**：同文件 `--stage draft` → `PASS（0 错误 / 0 警告）`，条款 C1–C6 / 验收 A1–A6，**退出码 0**。
- **E3 依赖面**：8 类清单 + `node_modules` 递归扫描 → 全部 `0`；**退出码 0**。
- **E4 网络面**：`git ls-files '*.py'` 34 个受跟踪文件网络导入 `0`；`check_roles.py` 同类导入 `0`；**退出码 0**。
- **E5 凭据面**：spec + `docs/reviews/2026-12-10-r2-*` 值形态扫描 `0` 命中；**退出码 0**。
- **E6 写面**：`ship-it/scripts/check_roles.py` 写操作 `0` 命中；**退出码 0**。
- **E7 新脚本读取面**：`Test-Path ship-it/scripts/check_team_writes.py` → `False`（尚未实现）；`docs/board/ledger.jsonl` 的 `role_dispatch` 行数 `0`；设计面见 spec:82、spec:113、spec:175。
- **E8 日期/后缀面**：`ship-it/scripts/check_roles.py:1322` 现为固定 `pause.md` 名；`:1192` `--reviews-dir`；`:1246` `resolve_in_root(..., want_dir=True)`。
- **E9 启动时点状态**：`git rev-parse --abbrev-ref HEAD` → `feature/v6.2.0-discovery-and-board`；`git rev-parse HEAD` → `47d401d`；工作树含 v6.2.0 未提交改动（冻结证据）。
- **E10 目录与暂停证据**：`docs/reviews/r2/` 存在（本轮产物目录）；`docs/reviews/2026-12-10-pause-v620.md` 存在（暂停令记录，未改）。
- **spec 引用**：`spec:6`（draft）、`spec:41`（范围）、`spec:59-61`（文件清单）、`spec:82`（后端设计）、`spec:112-113`（C2 判定与只读）、`spec:129`（C4 日期）、`spec:138`（C5 后缀/子目录）、`spec:149`（不删 v6.2.0 证据）、`spec:173`（取值范围）。

## 6. 只读声明

- 本会话只写 `docs/reviews/r2/2026-12-10-security-start.md` 一个文件；未覆盖既有 `docs/reviews/2026-12-11-*`、`docs/reviews/2026-12-10-*` 与 `docs/reviews/r2/` 其他角色产物。
- 未改代码 / spec / 测试 / 看板 / ledger / CI / 任务树；未执行 git 写操作；未执行测试套件。
- 只运行只读命令：文件读取、`Select-String`、`git rev-parse` / `git ls-files` / `git status`、`check_spec.py --print-sign-hash` 与 `--stage draft`。
- 报告不含凭据、token 值或生产数据；凭据面只写模式名、计数与 `path:line`。
- 结论只代表代码安全员审查意见，不替代用户验收、裁判员契约审计与 `check_spec.py` 机器校验。
