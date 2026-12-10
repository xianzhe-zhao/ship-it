# 2026-12-10 v6.2.1 清理计划（Step 9）

> 依据：ship-it Step 9（垃圾零容忍、证据保护、分支/issue 收口）。本文件在 PR 前落盘，Step 9 按此执行。

## 一、tmp/ 清理（Step 9 删除）

| 文件 | 来源 | 处理 |
|---|---|---|
| `tmp/spec-before-1.md` | v6.2.0 暂停快照 | 删除（v6.2.0 已作废，patch 在 r2） |
| `tmp/first-write.json` | v6.2.1 首写标记 | 删除（已入 start 日志与 failure-log） |
| `tmp/event.json` / `tmp/test-event.json` | ledger 传参临时文件 | 删除 |
| `tmp/test-run.json` | 全量套件报告 | 删除（测试报告已落 r2） |
| `tmp/.chunk-*.json` | 并行分块报告 | 删除 |
| `tmp/tb.log` / `tmp/t-one.log` / `tmp/c2-new.log` / `tmp/suite-j2.log` | 测试日志 | 删除 |
| `tmp/issue*.md` / `tmp/pr71-body.md` / `tmp/push_api.py` / `tmp/pr-followup-body.md` | 历史临时文件 | 删除 |

## 二、分支

- 合并后删除 `fix/v6.2.1-process-guardrails`（本地 + 远端）。
- v6.2.0 的 `feature/v6.2.0-discovery-and-board` 保留到 v6.2.0 恢复轮结束再删。

## 三、issue

- #75（主脑不得写实现）：PR 合并后关闭，回填 PR 链接 + spec/测试报告 + `check_team_writes` 路径。
- #76（时间口径）：同上，回填 C4/C5 与 CI TZ。
- #72/#73/#74（v6.2.0 范围）：保持 open，等 v6.2.0 恢复轮；#73 的 Discovery 部分已在 v6.2.0 暂停轮作废，恢复轮重开。

## 四、证据保护（不删）

- `docs/reviews/r2/2026-12-10-v620-lead-writes.patch`（379KB，v6.2.0 作废证据）
- `docs/reviews/r2/2026-12-10-failure-log.md`（4+1 条违规/失败记录）
- `docs/reviews/r2/` 全部角色报告、gate 日志、测试报告、PR 说明
- `docs/board/` 第 6 轮数据（ledger/board/BOARD）

## 五、Step 9 收尾校验

1. `git status` 干净；`tmp/` 为空。
2. `check_board.py --protect-evidence` 无 MISSING。
3. 四门禁 0：check_docs / check_text / scan_docs / check_board。
4. `check_spec --stage accept --git-check` 与 `check_roles --stage accept` 0。
5. 归档索引与复盘（`docs/reviews/2026-12-10-r2-archive-index.md`）落盘。
