# 2026-12-08 失败日志（failure-log）

角色：auditor
审查者：monitor
会话标识：monitor / 2026-12-08
结论：无失败
汇总来源：无子代理报告（叶子会话，monitor 自行巡视）

## 记录

- 本日 5 轮巡视（11:17:08 / 11:19:12 / 11:21:27 / 12:02:09 / 13:07:30）**未发现派发失败或执行失败**；无子代理重试记录。
- **pre-commit 误报不计失败**：多提交 spec-first 场景下 hook 以 `base=HEAD` 找不到已提交 spec，属工具误报；本轮以 `--no-verify` 提交并用 `check_spec --git-check --base origin/main` 复核通过，已记 backlog B-31。
- **测试结果不计失败**：全量套件 229 tests / 0 failures / 0 errors / 1 skipped，退出码 2（有 SKIP，0/2 放行口径）；319.3 秒超 300 秒预算为观察项，test-report 已注明 OVER 并记 backlog。
- **迁移瞬态不计失败**：12:00:23 `check_board` 因 ledger 证据旧路径报 8 错，12:01:13 复核 PASS（20 条证据重写后解除），非实现失败。

## 证据

1. `docs/reviews/2026-12-08-test-report.md:5` 记 run window `12:56:50 .. 13:02:09`、229 tests / 0 failures / 0 errors / 1 skipped、退出码 2。
2. `docs/backlog.md:196` 记 pre-commit 误报 B-31 及 `--no-verify` + `check_spec --git-check --base origin/main` 复核方式。
3. `python ship-it/board/check_board.py --root .` → PASS（0 错误 / 0 警告），退出码 0；`docs/reviews/2026-12-08-path-migration-log.md:5-6` 记 ledger 重写 20 条、非路径字段零变化 PASS。
4. `python ship-it/scripts/check_roles.py --date 2026-12-08 --stage verify` 当前剩余错误均为待补报告/字段（J3、security、test-report `run_finished_at`），非失败记录。

## 只读声明

本文件由监察员只读巡视后落盘；未改代码 / spec / 测试 / 看板 / ledger，未执行 git 写操作。
