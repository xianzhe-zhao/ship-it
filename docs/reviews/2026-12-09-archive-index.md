# 2026-12-09 归档索引（v6.0.1 批次 A 工具链小修，供下次查阅与删除决策）

> PR #58 已合并（merge commit `bd9ac63`）入 main；收尾提交 `4b2fc3d`；版本 ship-it 6.0.1。
> 本索引用于「下次在 Git 上看到记录后，决定哪些可以删」。

## 一、先看这三个（了解这轮做了什么）

| 入口 | 路径 | 说明 |
|---|---|---|
| 看板 | `docs/board/BOARD.html` | 9/9 步、299 事件、95 门禁、42 决策 |
| 契约 | `docs/specs/2026-12-09-v6.0.1-batch-a-tooling.md` | C1–C9 + A1–A9 + 核销 9/9 + 验收块 |
| 复盘 | `docs/reviews/2026-12-09-retrospective.md` | 问题分类、清理实查、未解决项 |

## 二、全部记录清单（按可删性分组）

### A 交付物（建议长期保留）

| 文件 | 内容 |
|---|---|
| `ship-it/scripts/{check_spec,pre_commit_check}.py`、`ship-it/board/{check_board.py,sync-hub.mjs,gen-board.mjs}`、`tests/run_suite.py` | 8 项修复的实现 |
| `tests/test_v6_0_1_tooling.py`、`tests/test_docs_architect.py`、`tests/test_process_gates.py` | 15 条新用例 + 回归断言同步 |
| `ship-it/SKILL.md`、`ship-it/CHANGELOG.md`、`CHANGELOG.md` | 6.0.1 版本与变更记录 |
| `docs/security-review-log.md`、`ship-it/references/clarification.md`、`ship-it/board/README.md` | 安全日志两条、盘点口径、sync-hub 口径 |

### B 本轮证据（**不建议删**，删了闸门会红）

| 文件 | 内容 |
|---|---|
| `docs/reviews/2026-12-09-gate-step*.log` | Step 1/3/5/6/7/8/9 闸门实跑，被 ledger 引用 |
| `docs/reviews/2026-12-09-test-report.md` | 测试报告（15 用例 + 248 全量 + 哈希证据块） |
| `docs/reviews/2026-12-09-{requirements-review,referee-J1,J2,J3,J4,security,auditor}.md` | 需求/裁判/安全/监察员审查 |
| `docs/reviews/2026-12-09-auditor-{start,patrol}.md`、`failure-log.md`、`issues.md` | 开工、7 轮巡视、失败日志、issue 范围证据 |
| `docs/reviews/2026-12-08-v601-analysis.html` | 方案分析决策树（D1–D5 + 危险假设） |

### C 看板数据（可重生成，建议保留追溯）

| 文件 | 说明 |
|---|---|
| `docs/board/ledger.jsonl` | 唯一数据源（299 事件，只追加，删了历史就没了） |
| `docs/board/board.json` | 派生结果（`ledger.py derive` 可重算） |
| `docs/board/BOARD.html` / `BOARD.md` | 生成物（`gen-board.mjs` 可重算） |
| `docs/board/config.json` | 本轮 pin：spec / track / mode / issue |

### D 可删（下次可自行决定）

| 文件 | 为什么可删 |
|---|---|
| `docs/reviews/2026-12-09-retrospective.md` | 复盘含对主脑自己的批评，若不想长期公开可删（历史仍可查） |
| 本索引 `2026-12-09-archive-index.md` | 归档后可删 |
| `docs/reviews/2026-12-09-gate-step6-accept.log` 等验收日志 | 收尾后可删（但会触发 protect-evidence，需先确认 ledger 引用） |

### E 已清空（不在库里）

`tmp/`（API 推送脚本、CI 日志、PR 草稿）、`__pycache__`、worktree、`ci-art/` 全部删除；分支 `feature/v6.0.1-batch-a-tooling` 本地与远程已删；`git status` 干净。

## 三、本轮结束时的状态

| 项 | 值 |
|---|---|
| 版本 | ship-it `6.0.1`（三处同步 + CHANGELOG 条目） |
| 契约 | `accepted`，核销 9/9，`sign_hash=d9329066…` |
| 看板 | 9/9 步，299 事件 / 95 门禁 / 42 决策 |
| GitHub | PR #58 已合并（`bd9ac63`）；main CI 两次 success；#51–#55 关闭；新开 #59/#60 |
| 测试 | 15 条新用例；全量 248/0/0/1（315.3 秒 / 360 秒预算） |

## 四、下次接手的三个入口

1. **看板**：`docs/board/BOARD.html` → 一眼看到 9/9 步与全部决策/门禁；
2. **未做清单**：`docs/backlog.md`（B-33～B-43）+ 开着的 4 条 issue（#23/#35/#59/#60）；
3. **最该先做的**：#59（PR 前统一门禁，直接减少 CI 返工）与 #60（看板自动同步）。
