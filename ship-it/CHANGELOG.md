# Changelog — ship-it

## 8.0.2（2026-12-18）

**P1 闸门判据修复**（#26 #27 #28）：三处判据把合法操作判成违规。

- **C1（#26）** `--git-check` 改以「首次签约 + 当前契约 hash」为准；「实现早于后一次修订」降级为 WARN，`--base` 是 spec 提交且等于 HEAD 时不再报「没有提交」。不变式保留：实现早于任何签约仍 FAIL。
- **C2（#27）** 证据有效性以 SHA-256 为准；mtime 晚于 `run_started_at` 只告警（`git reset`/`checkout` 常见），hash 不一致才作废。
- **C3（#28）** 验收后 `README.md` 与 `ship-it/SKILL.md` 允许仅版本号字面值变化（两侧归一化后逐行比对）；改正文仍判红。
- **C4** `SKILL.md` 两处口径同步（Step 4 证据规则、Step 6 允许集）。
- **C5** 5 处过期断言：4 处硬编码 `8.0.0` 改动态读 frontmatter；`test_c7_no_deprecated_words` 排除 `ship-it/CHANGELOG.md`。
- **安全审查两轮**：第 1 轮 BLOCK（C3 清单读提交、内容读工作区，可放行已提交正文改动），修 6 项后第 2 轮 PASS。
- **测试**：全量连跑两次 329/0/0/6；静态闸门 14 项 exit 0。B-60（超 600s 预算）、B-61（c6-run 空转）已记 backlog。

## 8.0.1（2026-12-17）

**P0 闸门修复**（#13 #14 #15）：修复 public 仓开箱即崩、`local_check` 与 CI 不一致、self_consistency 四用例失败。

- **C1** `run_suite` 两条路径（`--jobs 1` / `--jobs 4`）对缺失模块行为一致；`tests_run==0` 不再假绿（返回 1）
- **C2** public 快照无 `docs/` 与 `.github/` 时，依赖它们的用例 skip 而非 fail
- **C3** `local_check.py` 从 7 步扩到 15 步，覆盖 CI 全部 10 项静态检查；`node --check` 加 `--` 分隔符与 `git ls-files -z`，防文件名选项注入
- **C4** 每步退出码与单独执行 CI 命令一致
- **C5** `test_v5_1_0_self_consistency.py` 10 passed（原 4 failed）
- **C6** `run_py` timeout 30→120（patrol 体积增长使 `check_roles` 耗时翻倍，3 次运行 2 次超时）
- **C7** 现行文档不留「已废除」类说明
- **D1-D4** 同源衍生改动：`import_or_none` 判据收紧 + WARN 改 stderr、`check_text` 降级判据改目录、统一「文档 vs 实现」判据

## 8.0.0（2026-12-15）

**流程结构重构**（⚠️ 破坏性变更）：

- **9 步固定**：所有改动走完整 9 步；废除 mini-spec 快速通道与纯文档免流程；纯文档改动照样走 9 步，Step 4 检查项按改动文件类型选（只改 `.md` → `check_text` + `check_docs`）。
- **6 轨道**：feature / bug / refactor / perf / framework / spike；轨道只决定 Step 2/3/4 必做项，不改变步数。
- **两形态**：单干 / 团队，只决定角色多少、不决定步数；由用户决定、AI 推荐，按场景配角色不按改动大小。
- **Discovery 并入 Step 1**：取消 Step 0；决策包三项改两项（执行形态 + issue，轨道由 AI 判断并写入 spec）。
- **docs-architect 定位为工具层**：Step 1/2 的文档审计工具，产出的改动仍走 9 步。
- **spike 走完整 9 步**：只合并结论文档，实验代码进 scratch 分支、Step 9 删除；验证成功后的正式实现是新需求。
- **新增 `ship-it/board/step_gate.py`**：一条命令完成「跑闸门 + 记看板」。
- **看板强化**：9 步总览表加「看板记录」列；核销表加「看板」行。
- **发布**：PR #12 合并 `425faa4`；public orphan 重建 `1b4b814`（101 blobs）。
- 版本 8.0.0。

## 7.0.0（2026-12-11）

**整合重构**：

- 仓库拆分：开发仓承载代码与开发资料，发布仓只发布产品（无 `docs/`、无 CI）。
- 新增 `ship-it/scripts/check_quality.py`：幻觉 / 链接 / 编码 / 密钥 / 行尾符 / 版本 六项静态检查。
- dev CI 精简为 10 项静态检查；完整闸门保留在 `local_check.py`。
- 版本 7.0.0。
