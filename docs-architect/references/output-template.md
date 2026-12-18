# 六件套交付模板（output-template）

> 报告路径：`docs/reviews/<date>-docs-ia-audit.md`；清单：`docs/reviews/<date>-docs-inventory.json`。

## 1. 问题清单表

| 编号 | 问题 | 类别 | 严重度 | 证据 | 影响 | 优化动作 | 验收标准 |
|---|---|---|---|---|---|---|---|
| S-01 |  |  | P0/P1/P2 | path:line |  |  |  |

要求：≥15 条；P0 必须给出“本轮修复或阻断”的结论。

## 2. 重构后目录树

```text
docs/
├── README.md      # 文档地图（读者/权威性/生命周期）
├── manifest.yaml  # 机器可读索引
├── ARCHIVE.md     # 归档与重定向
├── specs/         # 契约
├── reviews/       # 证据
├── templates/     # 模板
└── backlog.md
```

每个目录写：读者、权威性、生命周期。

## 3. agent 阅读路径与 token 节省点

| 任务 | 现状路径 | 目标路径 | 节省 token | 依据 |
|---|---|---|---|---|
|  |  |  |  |  |

## 4. 迁移步骤与回滚

1. 备份/记录 HEAD。
2. docs-only 提交迁移文件。
3. 更新引用（脚本/CI/测试）。
4. 重写索引与重定向。
5. 验证：死链 0、清单一致、门禁 0。
- 回滚：`git revert` + 恢复索引；不依赖临时目录。

## 5. 模板引用

- README 入口：`templates/readme-entry.md`
- manifest：`templates/manifest.yaml`
- frontmatter：`templates/frontmatter.md`
- ADR：`templates/adr.md`
- 归档说明：`templates/archive-note.md`
- 文档骨架：`templates/doc-template.md`

## 6. 只做三件事

1. （影响最大、成本最低）
2. 
3. 

每条写：动作、验收、负责人/时间。
