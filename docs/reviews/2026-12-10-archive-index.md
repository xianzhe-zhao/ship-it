# 2026-12-10 v6.1.0 归档索引（门禁统一 + 看板融合，供下次查阅与删除决策）

> PR #69 合并（merge `45330fa`，head `d56e3d9`）；PR #70 补录验收（merge `9b2944c`，head `a7843d0`）；版本 ship-it **6.1.0**。
> 分支 `feature/v6.1.0-gates-board-fusion` 本地与远端已删；`tmp/` 已清空。

## 一、先看这三个（了解这轮做了什么）

| 入口 | 路径 | 说明 |
|---|---|---|
| 看板 | `docs/board/BOARD.html` | 第 4 轮，Step 9，任务树/四段进度/定时摘要/交付物导航 |
| 契约 | `docs/specs/2026-12-10-v6.1.0-gates-board-fusion.md` | C1–C9 / A1–A14，核销 9/9，验收 `9c4096a` |
| 复盘 | `docs/reviews/2026-12-10-retrospective.md` | 暂停/重签、CI 修复、清理实查 |

## 二、全部记录清单（按可删性分组）

### A 交付物（建议长期保留）

| 文件 | 内容 |
|---|---|
| `ship-it/scripts/local_check.py`、`ship-it/board/check_board.py`、`ship-it/board/gen-board.mjs`、`ship-it/scripts/{check_spec,check_roles}.py` | #59/#60 + 看板融合实现 |
| `tests/test_v6_0_2_gates.py`、`tests/test_v6_1_0_fusion.py`、`tests/test_v5_2_1_reliability.py`、`tests/run_suite.py` | 15 条新用例 + 回归断言 |
| `ship-it/SKILL.md`、`ship-it/CHANGELOG.md`、`CHANGELOG.md`、`README.md` | 6.1.0 版本与变更记录 |
| `ship-it/board/{DESIGN.md,README.md}`、`docs/backlog.md`、`docs/ARCHIVE.md` | 看板规范、待办、归档重定向 |

### B 本轮证据（**不建议删**，删了闸门会红）

| 文件 | 内容 |
|---|---|
| `docs/reviews/2026-12-10-gate-step*.log` | Step 1–7 闸门实跑，被 ledger 引用 |
| `docs/reviews/2026-12-10-v6.1.0-test-report.md` | 263/0/0/1 + 15 用例 + UI 坐标 |
| `docs/reviews/2026-12-10-tester.md` | 测试员验收记录（首跑 manifest 漂移、复跑转绿） |
| `docs/reviews/2026-12-10-{referee-J1,J3,J4,security,auditor}.md` | 裁判/安全/监察员报告 |
| `docs/reviews/2026-12-10-auditor-{start,patrol}.md`、`failure-log.md` | 开工、5 轮巡视、失败日志 |
| `docs/reviews/2026-12-10-pause.md`、`2026-12-10-v602-analysis.html` | 暂停记录、方案分析 |
| `docs/reviews/2026-12-10-pr-body.md`、`cleanup-plan.md` | PR 四块、清理计划 |

### C 看板数据（可重生成，建议保留追溯）

| 文件 | 说明 |
|---|---|
| `docs/board/ledger.jsonl` | 唯一数据源（只追加） |
| `docs/board/board.json` / `BOARD.html` / `BOARD.md` | `ledger.py derive` + `gen-board.mjs` 可重算 |
| `docs/board/config.json` | 本轮 pin：spec / track=feature / mode / issue |

### D 可删（下次可自行决定）

| 文件 | 为什么可删 |
|---|---|
| `docs/reviews/2026-12-10-retrospective.md` | 含对主脑的批评，若不想长期公开可删（历史仍可查） |
| 本索引 `2026-12-10-archive-index.md` | 归档后可删 |
| `docs/reviews/2026-12-10-gate-step6/7-*.log` | 验收/重验日志，收尾后可删（先跑 `check_board --protect-evidence`） |

### E 已清空（不在库里）

`tmp/`（27 个文件：board-measure、emit 脚本、event.json、spec-before-1.md、test-run.json、chunk 文件、pr-followup-body、push_api.py 等）已全部删除；本地/远端 `feature/v6.1.0-gates-board-fusion` 已删；`git status` 干净。

## 三、本轮结束时的状态

| 项 | 值 |
|---|---|
| 版本 | ship-it `6.1.0`（SKILL/CHANGELOG/README 一致） |
| 契约 | `accepted`，核销 9/9，`sign_hash=91426df8…`，`accept_commit=9c4096a` |
| 看板 | 第 4 轮，Step 9，事件 339+，门禁 115+，决策 49 |
| GitHub | PR #69/#70 已合并；main CI 两次 success；#59/#60 已关闭 |
| 测试 | 263/0/0/1（206.4 秒 / 360 秒预算）；新增 15 条 |
| 安全 | P0=0 / P1=0 / P2=2（B-52/B-53）/ P3=2 |

## 四、下次接手的三个入口

1. **看板**：`docs/board/BOARD.html` → 一眼看到 Step 9、决策与门禁。
2. **未做清单**：`docs/backlog.md`（B-50–B-53）+ 开着的 issue（#23/#35）。
3. **最该先做**：B-52/B-53（gen-board 的 `</script>` 转义与路径 containment），或 #35/#23 架构项。
