# 更新记录

> 本仓库的分发记录。skill 自身的版本变更见 [`ship-it/CHANGELOG.md`](ship-it/CHANGELOG.md)。

## 8.14.0（2027-01-02）

`check_quality` 加 `--fix`：自动把产品文件里的 CRLF 转 LF（`.ps1` 除外，C6 不变式）。根因无法复现（`git checkout` / 重新检出 / stash 往返都不引入 CRLF），故用「自动修复」而非「根治来源」。详见 [`ship-it/CHANGELOG.md`](ship-it/CHANGELOG.md)。

## 8.13.0（2027-01-01）

修 `run_suite --jobs 4` 的并行死锁（B-115）：`run_parallel()` 逐个 `communicate()` 会让后面的子进程因 PIPE 缓冲区（64KB）写满而阻塞，与父进程互相等待。改为 `ThreadPoolExecutor` 并发收集。全量回归从 1688 秒降到约 10 分钟。详见 [`ship-it/CHANGELOG.md`](ship-it/CHANGELOG.md)。

## 8.12.0（2027-01-01）

新增 `tests/test_v8_12_0_auto_e2e.py`——ship-it-auto 的端到端测试。所有 auto 零件（队列 / rounds / `--auto` 闸门 / 合并授权 / 自动立项）各有单元测试，但**没有一个把它们串起来跑一遍**。本测试在临时仓库里跑「spec → verify」全链路，并用「缺授权文件」「缺 auto_authorized」反证 A+C 双保险真的在起作用。详见 [`ship-it/CHANGELOG.md`](ship-it/CHANGELOG.md)。

## 8.11.0（2027-01-01）

取消 `ship-it-auto` 的「立项」人工闸门：Discovery 的 21 项全过后，主脑自动创建/认领 issue，不需用户说「立项」。**保留唯一安全阀**：破坏性变更（DB schema / API 不兼容）仍须用户确认。这是 auto 模式最后一道人工输入。详见 [`ship-it/CHANGELOG.md`](ship-it/CHANGELOG.md)。

## 8.10.0（2026-12-31）

`check_roles.py` 的 4 处 `resolve_report_filename` 调用从 `spec.get("hash")` 改为 `spec.get("body_hash")`。原传参恒为 `None`（`load_spec()` 只返回 `body_hash`），导致 v8.4.0 的「按 `spec_hash` 精确匹配报告」从未生效、退化到 mtime 兜底。新增接线测试断言传参非 None（原测试只测了函数、没测接线）。详见 [`ship-it/CHANGELOG.md`](ship-it/CHANGELOG.md)。

## 8.9.0（2026-12-31）

`AGENTS.md:22` 与 `ship-it/SKILL.md:21` 各开一个 **auto 模式例外**：当 `docs/issue-loop/authorization.md` 含 `merge_authority: auto` 且 `ship-it-auto/SKILL.md` 的七道阀全过时，agent 可执行 `gh pr merge`。**人工模式行为一字不改**；agent 仍不得自行修改 `AGENTS.md` 或授权文件。详见 [`ship-it/CHANGELOG.md`](ship-it/CHANGELOG.md)。

## 8.8.0（2026-12-31）

新增 `ship-it-auto/SKILL.md`——全自动迭代模式的装配图：Discovery（21 项清单 + 11 轮对话）→ 立项 → 9 步执行（引用 ship-it，不复制）→ 代理签约/验收（用 v8.6.0 的 `--auto`）→ 合并授权（manual / auto）→ post-merge 闭环。`ship-it/SKILL.md` 一字不改。详见 [`ship-it/CHANGELOG.md`](ship-it/CHANGELOG.md)。

## 8.7.0（2026-12-31）

三个闸门机器化，解决三个反复踩的坑（3/5/2 次）：① 新增 `verify_public_tests.py`——在无 `docs/` 副本里实测每个测试文件能否跑（`pass`/`skip`/`fail`/`timeout` 四类）；② `run_suite` 开始前自动重生成 manifest（失败只警告不阻断）；③ `check_quality` 扫测试里写死当前版本号的断言。详见 [`ship-it/CHANGELOG.md`](ship-it/CHANGELOG.md)。

## 8.6.0（2026-12-31）

`check_spec.py` 与 `check_roles.py` 各加 `--auto`（默认关闭），支持 `agent-proxy` 代签代验。三重校验补偿：授权文件（项目级）+ spec 的 `auto_authorized`（本轮级）+ 三方独立（签约代理 ≠ 执行者 ≠ 验收代理）。**不带 `--auto` 时行为不变**。详见 [`ship-it/CHANGELOG.md`](ship-it/CHANGELOG.md)。

## 8.5.0（2026-12-31）

`ledger.derive()` 产出 `rounds[]` 历史轮快照：按 round 事件切段，每段复用 `derive()` 单独算九环。新增 `split_rounds()` / `derive_rounds()`；`validate_event()` 接受 `change` / `merge` / `release` / `revert` 四种事件；`new-round` 加可选 `--issue`。**旧 ledger（无 round 事件）输出逐字节不变**。详见 [`ship-it/CHANGELOG.md`](ship-it/CHANGELOG.md)。

## 8.4.0（2026-12-30）

`check_roles` 的报告文件改为**按 spec_hash 匹配**，不再按日期硬绑。原实现用 `<date>-<role>.md` 拼固定名，同一天跑两轮必然撞名——v8.3.0 实测时 8 个报告全报 `spec_hash 不一致`。现改为四级优先级：精确名（hash 匹配或无 hash）→ spec_hash 匹配 → mtime 兜底 → None。`--date` 降为可选（`--spec` 给了就够）。详见 [`ship-it/CHANGELOG.md`](ship-it/CHANGELOG.md)。

## 8.3.0（2026-12-30）

新增 `ship-it/scripts/issue_loop.py`——issue 队列管理，四个子命令 `sync` / `next` / `mark` / `register`。这是 A 路线（ship-it 先跑通 auto 闭环）的第一个新模块：没有队列管理，「AI 自己修 issue、我负责看」就无从开始。

优先级从 GitHub label 读：`priority:P0`=500 / `P1`=400 / `P2`=200 / `P3`=100 / 无标签=100（+警告）/ `priority:top`=1000（终值，不叠加）；再加「被依赖数 × 50」与「min(等待天数, 30) × 2」。`sync` 只读 GitHub 且幂等（不覆盖已有终态）；`mark` 只改本地队列不改 GitHub；`register` 是唯一允许写 GitHub 的命令。详见 [`ship-it/CHANGELOG.md`](ship-it/CHANGELOG.md)。

## 8.2.2（2026-12-28）

解两道 P1 闸门阻塞。`pre_commit_check` 的 spec-first 基线改多候选（`dev/main` 优先、`origin/main` 次选）——本项目 `origin` 是 orphan 单 commit，`merge-base` 恒失败，导致每次提交必红、只能 `--no-verify`，连带跳过 `board_runtime_fields` 与 `team_writes_gate`。同时 spec 筛选改读暂存区，三处 `DOC_EXTS` 加 `.log`，`HOOK_MARKER` 改前缀匹配，`run_suite` 对含 `WorkspaceCase` 的套件强制串行。详见 [`ship-it/CHANGELOG.md`](ship-it/CHANGELOG.md)。

## 8.2.1（2026-12-25）

修复五处「闸门写了但没接进回路」的缺陷：`run_suite` 改自动发现测试（原硬编码漏了 3 个文件）、`step_gate` 加 `--skip-board-check` 解验收死锁、`check_quality` 补正文版本检查、`check_roles` 证据节不再被小标题劫持。详见 [`ship-it/CHANGELOG.md`](ship-it/CHANGELOG.md)。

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
