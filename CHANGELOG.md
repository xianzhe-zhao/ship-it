# 更新记录

> 本仓库的分发记录。skill 自身的版本变更见 [`ship-it/CHANGELOG.md`](ship-it/CHANGELOG.md)。

## 8.0.2（2026-12-18）

P1 闸门判据修复（#26 #27 #28）：重签过的 spec 跑 `--git-check` 不再永久红、`git reset` 刷 mtime 不再让测试证据作废、验收后升版本不再被判「验收后代码变更」。另有 5 处过期断言修正（4 处硬编码版本号改动态读 + `test_c7` 排除 CHANGELOG）。详见 `ship-it/CHANGELOG.md`。

## 8.0.1（2026-12-17）

P0 闸门修复（#13 #14 #15）：public 仓开箱即崩、`local_check` 与 CI 只有 2/10 重叠、self_consistency 四用例失败。修复后 public 可直接使用、`local_check` 覆盖 CI 全部 10 项、PR 前闸门可绿。详见 `ship-it/CHANGELOG.md`。

## 8.0.0（2026-12-15）

ship-it v8.0.0（major，⚠️ 破坏性变更）：流程结构重构——9 步固定、6 轨道、两形态（单干/团队）；废除 mini-spec 与纯文档免流程；Discovery 并入 Step 1；docs-architect 纳入工具层；新增 `step_gate.py` 看板闸门一条命令。详见 `ship-it/CHANGELOG.md`。

已发布：PR #12 合并（`425faa4`）；public 仓 orphan 重建 `1b4b814`（101 blobs，无 `docs/`、无 CI）；全量套件 304/0/0/4，新增 17 条契约用例 17/17 PASS。

## 7.0.0（2026-12-11）

ship-it v7.0.0（major，整合重构）：开发仓与发布仓分离；新增 `check_quality.py` 六项静态检查；dev CI 精简为 10 项静态检查，完整闸门保留在 `local_check.py`；版本 7.0.0。详见 `ship-it/CHANGELOG.md`。
