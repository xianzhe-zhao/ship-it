# 2026-12-10 文档体系检查报告（轻量审计）

> 范围：`docs/` + 根 `README.md` + `ship-it/` + `docs-architect/` 的活文档与机器索引。
> 批次日期：2026-12-10（2026-12-09 同日第二轮顺延，避免覆盖 v6.0.1 的 2026-12-09 证据）。
> 口径：先跑机器检查，再人工核验机器未覆盖的格式；结论只写实测证据（`path:line` / 命令 + 退出码）。
> 性质：本轮只做检查与收口建议，不做目录重构；历史证据（`docs/specs/`、`docs/reviews/` 旧文件）不回溯改写。

## 一、结论

文档体系整体健康：4 个机器检查全绿、189 份文档 0 孤儿、0 空文件、0 重复组。真实缺陷集中在“机器未覆盖的格式与状态漂移”共 18 条：P1 2 条、P2 11 条、P3 5 条。本轮修复其中 12 条（对应 spec C1–C5），其余 6 条转 backlog 或按历史证据保留。

## 二、采集口径与工具实测

| 检查 | 命令 | 结果 |
|---|---|---|
| 文档清单与死链 | `python docs-architect/scripts/scan_docs.py check --root . --manifest docs/manifest.yaml` | PASS（189 文件，0 死链，0 组重复），47 条历史死链 WARN |
| 全文一致性 | `python ship-it/scripts/check_docs.py --root .` | PASS（12 文件 / 2422 行 / C1–C9 / A1–A9） |
| 文本质量 | `python ship-it/scripts/check_text.py --root .` | PASS（0 错误 / 1 警告） |
| 看板三层校验 | `python ship-it/board/check_board.py --root .` | PASS（24 项） |
| 清单统计 | 解析 `docs/manifest.yaml` | 189 文档 / 2,060,291 字节 / 21,575 行；孤儿 0；空文件 0 |
| 引用完整性 | 提取 `ship-it/SKILL.md` 的 `references/*.md` | 10/10 存在 |
| 脚本语法 | PowerShell Parser + `bash -n` | `install/update/build` 的 ps1 与 sh 全部通过 |

规模分布：`docs/reviews/` 158 份 / 1,353,833 字节（65.7%）；`docs/specs/` 24 份 / 635,689 字节（30.9%）；其余 7 份。最大单文件 `docs/reviews/2026-11-21-auditor-patrol.md`（180,082 字节 / 2,172 行）。

## 三、问题清单

| # | 严重度 | 问题 | 证据 | 影响 | 优化动作 | 验收标准 |
|---|---|---|---|---|---|---|
| 1 | P1 | PR 前机器闸门缺 scan_docs / check_board / local_check | `ship-it/SKILL.md:275` | 本地绿、CI 红（PR 58 连红 4 次） | 闸门改为 local_check + 两条 accept 校验 | C2 用例断言 SKILL 文本含 local_check |
| 2 | P1 | local_check 未复刻 CI 的 scan_docs 步 | `ship-it/scripts/local_check.py:12-20` 步骤表无 scan_docs；CI `ship-it-gates.yml:86` 有 | 清单漂移只在 CI 暴露 | 新增第 6 步，参数逐字复刻 | C1 用例断言步骤存在且参数一致 |
| 3 | P2 | 根 README 版本表写 6.0.0 | `README.md:11` | 读者误判版本 | 改为 6.0.2 | C5 用例断言等于 frontmatter |
| 4 | P2 | 根 README 文件结构注释写 6.0.0 | `README.md:67` | 同上 | 改为 6.0.2 | 同上 |
| 5 | P2 | SKILL 文件地图称 local_check“四步” | `ship-it/SKILL.md:34` | 与脚本实际步数矛盾 | 改为“六步七跑” | C1 用例断言 |
| 6 | P2 | local_check 注释称“五步六跑” | `ship-it/scripts/local_check.py:3` | 同上 | 改为“六步七跑” | C1 用例断言 |
| 7 | P2 | backlog B-26 已完成仍列待办 | `docs/backlog.md:189`；完成证据 `docs/security-review-log.md:16` | 重复排期 | 标完成 + 证据 | C5 用例断言“已完成” |
| 8 | P2 | backlog B-31（看板三处脆弱点）已完成仍列待开契约 | `docs/backlog.md:164`；v6.0.1 C2 | 同上 | 标完成 + 证据 | C5 用例断言 |
| 9 | P2 | backlog B-32（analysis 盘点口径）已完成仍列待开契约 | `docs/backlog.md:171`；v6.0.1 C5 | 同上 | 标完成 + 证据 | C5 用例断言 |
| 10 | P2 | backlog B-31/B-32 编号各出现两次 | `docs/backlog.md:164/171` 与 `:195/196`；已登记 B-41 | 引用歧义 | 2026-12-08 两条改号 B-45/B-46 并标完成 | C5 用例断言无重复编号 |
| 11 | P2 | check_board 签名不一致无修复命令 | `ship-it/board/check_board.py:270-271` | 读者不知道下一步 | 报错附 derive + gen-board 命令 | C3 用例断言文案含命令 |
| 12 | P2 | check_board 未比较 meta.status 与 spec.status | `ship-it/board/check_board.py:258-271` 只比 step 区间与 hash | 状态漂移漏检 | 新增 status 比较 + 提示 | C3 用例构造 status 漂移判红 |
| 13 | P2 | accept 阶段无 derive + check_board 提示 | `ship-it/scripts/check_spec.py` main 输出；`ship-it/scripts/check_roles.py` emit | 验收后看板易过期 | 两处追加提示行 | C4 用例断言输出含命令 |
| 14 | P3 | backlog 文本损坏 | `docs/backlog.md:93`：`ecent 固定 events[-20:]` | 可读性 | 改为“最近固定 events[-20:]” | C5 用例断言无 `ecent 固定` |
| 15 | P3 | backlog 孤立行 | `docs/backlog.md:4`：`- **Issue**：[#25]` 无上下文 | 悬挂引用 | 删除该行 | C5 用例断言首节前无孤立 Issue 行 |
| 16 | P3 | 归档索引与复盘计数过期 | `docs/reviews/2026-12-09-archive-index.md:10/39/62` 写 299 事件 / 42 决策；ledger 实际 300 / 43 | 追溯偏差 | 历史证据不回改，审计记录在案 | 本轮不改 |
| 17 | P3 | 历史 reviews 死链 47 条 | `docs/reviews/2026-11-19-referee-J1-round1-BLOCK.md` 指向已迁移路径 | 断链 | 已登记 B-27，按 ARCHIVE 映射批量修 | 本轮不改 |
| 18 | P3 | `.pytest_cache/` 未被仓库 `.gitignore` 覆盖 | `git status --ignored` 显示 `!! .pytest_cache/`；`.gitignore` 无该项 | 依赖本机全局忽略 | 下轮评估是否补 `.gitignore` | 本轮不改 |

## 四、目录与权威性核对

| 目录 | 权威性 | 生命周期 | 核对结果 |
|---|---|---|---|
| `docs/specs/` | canonical | 签约后冻结 | 24 份，最新 `2026-12-09-v6.0.1-batch-a-tooling.md`；无改动 |
| `docs/reviews/` | evidence | 只读 | 158 份；0 孤儿；被看板引用的闸门日志齐全 |
| `docs/board/` | derived | 可重生成 | `check_board` 幂等 PASS；`BOARD.html` 260KB 未触发退化 |
| `docs/templates/` | reference | 可迭代 | 仅 `review-report.md`，被 `docs/README.md:43` 引用 |
| `docs/manifest.yaml` | derived | 机器索引 | 189 条，与磁盘一致（scan_docs PASS） |
| 根 `README.md` | reference | 活跃 | 版本表漂移（见 #3/#4） |

结论：目录归属与权威性无需重构；本轮只修“活文档内容漂移”。

## 五、agent 阅读路径与 token 节省点

1. 入口路径：根 `README.md` → `docs/README.md` → `docs/manifest.yaml` → 目标文档。三层跳转，无断链。
2. `docs/README.md` 的任务路由表覆盖 7 类任务，新增文档必须登记（本轮新增 2 份 review）。
3. token 节省点：`docs/reviews/` 占总量 65.7%，agent 默认不整目录加载；按任务路由只读单文件。
4. 单文件上限：`ship-it/SKILL.md` 359 行；`docs-architect/SKILL.md` 90 行；均低于 400 行上限。
5. 建议（本轮不实施）：`docs/reviews/` 按年份或版本分目录，可把默认扫描面从 158 份降到当轮 10 份级。

## 六、迁移步骤与回滚

本轮无目录迁移、无路径改名，迁移表为 N/A。回滚方式：`git revert <commit>`；本轮只改活文档与脚本，无数据迁移。

## 七、模板

沿用 `docs/templates/review-report.md` 与 `ship-it/references/spec-template.md`，本轮不新增模板。

## 八、只做三件事（按影响 × 成本排序）

1. **PR 前门禁统一**（#59）：local_check 补 scan_docs + SKILL 闸门清单更新，直接消除“本地绿 CI 红”。
2. **看板同步提示**（#60）：check_board 增加 status/hash 检查与修复命令，accept 阶段追加提示。
3. **活文档收口**：README 版本、backlog 状态/损坏/重复编号、local_check 注释，一次清掉机器未覆盖的漂移。

## 九、本轮不做

- 不做目录重构（`docs/reviews/` 分目录）、不改历史证据文件、不补 `.pytest_cache` 忽略规则（转 backlog）。
- 不处理 issue 23 / issue 35（架构级，需独立 spec）。
