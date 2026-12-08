# 归档与重定向说明模板

> 放在 `docs/ARCHIVE.md`；每个被移动或废弃的路径一行，机器可读。

## 归档策略

- 现行文档：`docs/`（canonical）。
- 历史证据：`docs/reviews/`（只读，不删）。
- 废弃文档：`docs/archive/` 或保留原路径并标 `status: deprecated`。
- 归档不搬迁被引用的证据；只登记路径。

## 重定向表

| 旧路径 / 旧 ID | 新路径 / 新 ID | 原因 | 日期 |
|---|---|---|---|
| `old/path.md` | `docs/new.md` | 目录重构 | YYYY-MM-DD |

## 校验

- `python docs-architect/scripts/scan_docs.py check --root .` 退出码 0。
- 旧路径在表中 100% 覆盖。
