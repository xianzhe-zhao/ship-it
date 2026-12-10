# 2026-12-10 v6.2.1 归档索引（流程护栏 #75 / #76）

> PR #77 合并（merge `14dc426`，head `d27e354`）；main CI success；版本 ship-it **6.2.1**；分支 `fix/v6.2.1-process-guardrails` 已删；`tmp/` 已清空。

## 一、先看三个

| 入口 | 路径 | 说明 |
|---|---|---|
| 看板 | `docs/board/BOARD.html` | 第 6 轮，Step 9 |
| 契约 | `docs/specs/2026-12-10-v6.2.1-process-guardrails.md` | C1–C6 / A1–A6，核销 6/6 |
| 复盘 | `docs/reviews/r2/2026-12-10-r2-retrospective.md` | 违规根因、协调问题、清理实查 |

## 二、记录清单

### A 交付物（长期保留）
`ship-it/scripts/check_team_writes.py`、`check_roles.py`、`check_docs.py`、`check_spec.py`、`pre_commit_check.py`、`ship-it/board/ledger.py`、`ship-it/SKILL.md`、`references/team-mode.md`、`references/clarification.md`、`tests/test_v6_2_1_process.py`、版本 6.2.1（SKILL/CHANGELOGs/README）、`.github/workflows/ship-it-gates.yml`。

### B 证据（不删）
`docs/reviews/r2/`：测试报告、tester、J1–J4、security、auditor、start、patrol、failure-log、gate 日志、v6.2.0 patch（379KB）、PR 说明、cleanup-plan。

### C 可删（下次可决定）
`docs/reviews/r2/2026-12-10-r2-retrospective.md`、本索引。

### D 已清空
`tmp/`（53 个文件全部删除）、本地/远端 `fix/v6.2.1-process-guardrails`。

## 三、结束时状态

| 项 | 值 |
|---|---|
| 版本 | 6.2.1（三处 + README 两处） |
| 契约 | accepted，核销 6/6，`sign_hash=8a89cda4…`，`accept_commit=58d0d21` |
| 看板 | 第 6 轮 Step 9，371 事件 / 54 决策 / 127 门禁 |
| GitHub | PR #77 合并；main CI success；#75/#76 已关闭 |
| 测试 | 269/0/0/1（308.65 秒 / 360 预算）；新增 6/6 |

## 四、下次入口

1. 看板：`docs/board/BOARD.html`（第 6 轮 Step 9）。
2. 下一轮：v6.2.0 看板优化恢复（图例/交付物链接/版本标题/最近 5 条/导出 MD）+ #78 测试员真实环境（Playwright `D:\project\ms-playwright`）；之后评估 #23 插件化（P1）。
