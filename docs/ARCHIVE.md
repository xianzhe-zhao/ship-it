# 归档与重定向（docs/ARCHIVE.md）

> 被移动、改名或废弃的路径登记在这里；旧链接按表跳转，不删除历史证据。

## 归档策略

- 已签约契约：保留在 `docs/specs/`，正文不改；路径变更只登记本表。
- 证据文件：保留在 `docs/reviews/`，不搬迁、不删除；被看板引用时先跑 `check_board --protect-evidence`。
- 生成物：`docs/board/` 由 `ledger.py derive` 与 `gen-board.mjs` 重生成，不归档。
- 废弃文档：保留原路径并标 `status: deprecated`，在本文登记替代文档。

## 重定向表

| 旧路径 / 旧 ID | 新路径 / 新 ID | 原因 | 日期 |
|---|---|---|---|
| `ship-it/docs/specs/` | `docs/specs/` | 2026-12-08 目录迁移（C6） | 2026-12-08 |
| `ship-it/docs/reviews/` | `docs/reviews/` | 2026-12-08 目录迁移（C6） | 2026-12-08 |
| `docs/specs/2026-12-10-v6.0.2-gates-board-docs.md` | `docs/specs/2026-12-10-v6.1.0-gates-board-fusion.md` | 暂停后并入看板融合（B-51），版本升 6.1.0 | 2026-12-09 |

## 校验

```bash
python docs-architect/scripts/scan_docs.py check --root .
python ship-it/board/check_board.py --root . --protect-evidence
```

两条退出码均为 0 才算归档一致。

## 归档索引

- [2026-12-08 v6.0.0 归档索引](reviews/2026-12-08-archive-index.md)：记录清单 + 可删性分组 + 下次入口。
- [2026-12-08 v6.0.0 复盘](reviews/2026-12-08-retrospective.md)：问题分类、清理实查、未解决项。
- [2026-12-09 v6.0.1 归档索引](reviews/2026-12-09-archive-index.md)：记录清单 + 可删性分组 + 下次入口。
- [2026-12-09 v6.0.1 复盘](reviews/2026-12-09-retrospective.md)：问题分类、清理实查、未解决项。
- [2026-12-10 v6.1.0 归档索引](reviews/2026-12-10-archive-index.md)：记录清单 + 可删性分组 + 下次入口。
- [2026-12-10 v6.1.0 复盘](reviews/2026-12-10-retrospective.md)：暂停/重签、CI 修复、清理实查、未解决项。
