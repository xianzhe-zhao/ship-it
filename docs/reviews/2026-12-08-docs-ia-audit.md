# 2026-12-08 文档信息架构自审（docs-ia-audit）

> 审计对象：本仓库（ship-it + docs-architect）。方法：`docs-architect/scripts/scan_docs.py` 机器盘点 + 人工判据。
> 机器清单：`docs/reviews/2026-12-08-docs-inventory.json`（160 文件）。

## 1. 问题清单

| 编号 | 问题 | 类别 | 严重度 | 证据 | 影响 | 优化动作 | 验收标准 |
|---|---|---|---|---|---|---|---|
| S-01 | 根入口缺任务路由 | 入口 | P1 | README.md:1-5（改前只有简介与 9 步） | agent 需扫描多个文件才知从哪开始 | 新增 Skills 矩阵与文档地图入口 | README 含 Skills 矩阵与 docs/README 链接 |
| S-02 | 契约散落在 skill 目录内 | 归属 | P0 | 改前 `ship-it/docs/specs/` 23 份 | skill 包携带仓库契约，路径与读者错位 | 迁到 `docs/specs/`（正文不变） | `ship-it/docs/` 不存在；docs/specs 23 份 |
| S-03 | 证据散落在 skill 目录内 | 归属 | P1 | 改前 `ship-it/docs/reviews/` | 证据与仓库级 reviews 分裂 | 迁到 `docs/reviews/` | 迁入文件存在；计数 207 |
| S-04 | 无文档地图 | 索引 | P0 | 改前 `docs/README.md` 不存在 | 读者与 agent 无入口 | 新增三栏地图（读者/权威性/生命周期） | 地图含三栏与任务路由 |
| S-05 | 无机器索引 | 索引 | P1 | 改前无 manifest | agent 需全量扫描 | 新增 `docs/manifest.yaml`（脚本生成） | `scan_docs check` 退出码 0 |
| S-06 | 无归档与重定向 | 归档 | P1 | 改前无 ARCHIVE | 旧路径失效无说明 | 新增 `docs/ARCHIVE.md` 映射表 | 旧→新路径可查 |
| S-07 | 根 README 与 ship-it CHANGELOG 双源 | 单一事实源 | P1 | README.md、CHANGELOG.md | 版本与变更描述可能漂移 | 根 CHANGELOG 只记分发，skill 变更链到各自 CHANGELOG | 版本三处一致（check_docs 0） |
| S-08 | 无 token 预算约束 | token | P2 | 改前入口无行数上限 | 入口膨胀 | 新增 C13：SKILL ≤320、references ≤200 | 测试断言行数 |
| S-09 | 无 AGENTS.md 单一入口 | 规范 | P1 | 改前 9 处活文件含 CLAUDE.md | 规则入口分裂 | 清 9 处引用，只保留 AGENTS.md | 活文件命中 0 |
| S-10 | 审查报告格式不统一 | 规范 | P2 | docs/reviews 多种报告格式 | 机器难比对 | 新增 `docs/templates/review-report.md` | 新报告套用模板 |
| S-11 | 历史证据存在死链 | 链接 | P1 | 2026-11-19-referee-J1-round1-BLOCK.md 等 | 深链失效 | 归档映射 + 历史死链降级告警 | live 文档死链 0 |
| S-12 | 测试硬编码旧目录 | 可移植性 | P1 | tests/test_v5_2_1_reliability.py:38-54 等 | 迁移即红 | 随契约迁移断言 + 替代断言 | 全量套件 0/2 |
| S-13 | 脚本硬编码旧 spec 路径 | 可移植性 | P1 | check_roles.py:727、check_docs.py:265 等 | 迁移后静默空转 | 迁移点清单逐项改 | `check_roles` 默认发现新路径 |
| S-14 | 无 docs-architect 门禁 | 门禁 | P1 | check_text/check_docs 未覆盖新 skill | 新 skill 无质量门 | 注册 LIMITS/SCAN_FILES/run_suite/CI | 四条命令退出码 0 |
| S-15 | issue #56 正文曾与契约相反 | 记录 | P2 | issue #56 原“不移动”表述 | 公开范围声明与契约冲突 | 更新正文并引用 spec/R4/R5 | issue 正文含 spec 路径 |
| S-16 | 安全周期日志缺 2026-12-05 条目 | 记录 | P2 | docs/security-review-log.md:6 | 审查基线不可追 | 记入 backlog，下一轮补写 | 日志含该日期条目 |
| S-17 | docs/board 生成物与文档混放 | 归属 | P2 | docs/board/* | 扫描与索引噪声 | 扫描排除 docs/board | manifest 不含 board 文件 |
| S-18 | 孤儿文档无归档动作 | 归档 | P2 | scan 输出 orphan 列表 | 长期堆积 | P1/P2 入 backlog，按季度清理 | 孤儿数季度下降 |

## 2. 重构后目录树

```text
/
├── ship-it/                  # 入口 skill（流程与闸门）
├── docs-architect/           # 手艺 skill（文档 IA）
├── docs/                     # 仓库级文档唯一真源
│   ├── README.md             # 地图（读者/权威性/生命周期）
│   ├── manifest.yaml         # 机器索引
│   ├── ARCHIVE.md            # 归档与重定向
│   ├── specs/                # 契约（23 份）
│   ├── reviews/              # 证据（207 份）
│   ├── board/                # 看板（生成物）
│   ├── templates/
│   └── backlog.md / deploy-runbook.md / security-review-log.md
└── tests/
```

## 3. agent 阅读路径与 token 节省点

| 任务 | 改前路径 | 改后路径 | 节省 |
|---|---|---|---|
| 找文档入口 | 扫描根目录 + 多个 md | README → docs/README.md（2 跳） | ≈3 次全目录扫描 |
| 找契约 | 猜 `ship-it/docs/specs` | `docs/specs/`（固定） | 1 跳 |
| 找证据 | 两个 reviews 目录 | `docs/reviews/`（固定） | 1 跳 |
| 机器索引 | 无 | `docs/manifest.yaml` | 1 次脚本替代人工扫描 |
| 规则入口 | CLAUDE.md / AGENTS.md 二选一 | 只读 AGENTS.md | 去掉歧义 |

## 4. 迁移步骤与回滚

1. 签约提交（docs-only）→ 迁移提交（docs-only，specs 与 review 各一次）→ 实现提交。
2. 迁移点清单逐项改：CI glob、check_docs/check_roles/local_check/pre_commit_check、测试与 harness。
3. ledger 只重写 `evidence`/`spec` 字段；`derive` 重生成看板。
4. 验证：`check_spec --git-check`、`check_board --protect-evidence`、`check_docs`、`check_text`、全量套件。
- 回滚：`git revert` 迁移提交；ledger 由 revert 恢复。

## 5. 模板引用

- README 入口：`docs-architect/templates/readme-entry.md`
- manifest：`docs-architect/templates/manifest.yaml`
- frontmatter：`docs-architect/templates/frontmatter.md`
- ADR：`docs-architect/templates/adr.md`
- 归档说明：`docs-architect/templates/archive-note.md`
- 文档骨架：`docs-architect/templates/doc-template.md`
- 仓库评审模板：`docs/templates/review-report.md`

## 6. 只做三件事

1. **固化入口与索引**：README → docs/README → manifest，任何新文档先登记（影响最大、成本最低）。
2. **单一事实源**：契约在 `docs/specs/`、证据在 `docs/reviews/`、规则只认 AGENTS.md。
3. **机器校验常态化**：`scan_docs check` + `check_board --protect-evidence` 进 CI，漂移当天发现。
