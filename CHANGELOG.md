# 更新记录

> 本仓库的分发记录。skill 自身的版本变更见 [`ship-it/CHANGELOG.md`](ship-it/CHANGELOG.md)。

## 8.2.0（2026-12-24）

`board.json` 顶层不再代言任何工作区：删 `current` / `rings` / `conflicts`，`stats` / `gates` / `recent` 改全量，`meta` 只留位置无关六键，spec 四件套与 `rounds` 下沉到 `workspaces[]`（八键扩九键），`schema` 从 2 升到 3。修掉「一份产物只能提交一份、主仓与 worktree 重算必然不等」的幂等死锁（B-101 / #59）。升级后需重跑 `ledger.py derive`。详见 [`ship-it/CHANGELOG.md`](ship-it/CHANGELOG.md)。

## 8.1.0（2026-12-22）

看板产物与 checkout 解耦：`board.json` 不再含 `current_workspace` 与 `meta.root`，工作区存活改用 `git worktree list` 判定，`step_gate --log` 收紧为五步校验并新增 `waive` 事件类型。详见 [`ship-it/CHANGELOG.md`](ship-it/CHANGELOG.md)。

## 8.0.4（2026-12-22）

Step 9 增加「归纳总结」为必做项：每轮必须落盘 `docs/reviews/<日期>-retrospective.md`，回答「本轮改了什么 / 有没有可优化的 / 该记哪些 issue」三问；`check_board` 新增机器校验，走完 Step 9 的工作区缺复盘即判红。详见 `ship-it/CHANGELOG.md`。

## 8.0.3（2026-12-21）

看板按工作区隔离（#24）：所有 git worktree 共享主仓库同一份 ledger，看板按工作区分组并支持切换器；并发追加用跨进程锁 + 单次二进制 write；`.gitattributes` 声明 ledger `merge=union`，合并后按 `at` 稳定排序。详见 `ship-it/CHANGELOG.md`。

## 8.0.2（2026-12-18）

P1 闸门判据修复（#26 #27 #28）：重签过的 spec 跑 `--git-check` 不再永久红、`git reset` 刷 mtime 不再让测试证据作废、验收后升版本不再被判「验收后代码变更」。另有 5 处过期断言修正（4 处硬编码版本号改动态读 + `test_c7` 排除 CHANGELOG）。详见 `ship-it/CHANGELOG.md`。

## 8.0.1（2026-12-17）

P0 闸门修复（#13 #14 #15）：public 仓开箱即崩、`local_check` 与 CI 只有 2/10 重叠、self_consistency 四用例失败。修复后 public 可直接使用、`local_check` 覆盖 CI 全部 10 项、PR 前闸门可绿。详见 `ship-it/CHANGELOG.md`。

## 8.0.0（2026-12-15）

ship-it v8.0.0（major，⚠️ 破坏性变更）：流程结构重构——9 步固定、6 轨道、两形态（单干/团队）；废除 mini-spec 与纯文档免流程；Discovery 并入 Step 1；docs-architect 纳入工具层；新增 `step_gate.py` 看板闸门一条命令。详见 `ship-it/CHANGELOG.md`。

已发布：PR #12 合并（`425faa4`）；public 仓 orphan 重建 `1b4b814`（101 blobs，无 `docs/`、无 CI）；全量套件 304/0/0/4，新增 17 条契约用例 17/17 PASS。

## 7.0.0（2026-12-11）

ship-it v7.0.0（major，整合重构）：开发仓与发布仓分离；新增 `check_quality.py` 六项静态检查；dev CI 精简为 10 项静态检查，完整闸门保留在 `local_check.py`；版本 7.0.0。详见 `ship-it/CHANGELOG.md`。
