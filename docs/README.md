# 文档地图（docs/README.md）

> 本仓库文档的唯一入口。按“读者 → 权威性 → 生命周期”组织；新增文档先在这里登记。

## 一、按读者

| 读者 | 从这里开始 | 说明 |
|---|---|---|
| 新用户 | 根 [README.md](../README.md) | 安装、更新、两个 skill 的用途 |
| 维护者 | [deploy-runbook.md](deploy-runbook.md) | 环境、部署通道、核心功能清单 |
| 契约读者 | [specs/](specs/) | 已签约契约（权威，只读） |
| 审计/复盘 | [reviews/](reviews/) | 证据、测试报告、审查记录（只读） |
| agent | 本文件 + [manifest.yaml](manifest.yaml) | 机器可读索引与任务路由 |

## 二、按权威性

| 目录 | 权威性 | 生命周期 | 规则 |
|---|---|---|---|
| `specs/` | canonical | 签约后冻结 | 只增不改；正文改动必须回 draft 重签 |
| `reviews/` | evidence | 只读 | 被看板引用的文件不得删除 |
| `board/` | derived | 可重生成 | 只写 `ledger.jsonl`，其余由 derive/gen-board 生成 |
| `templates/` | reference | 可迭代 | 模板变更需同步使用方 |
| `backlog.md` | reference | 活跃 | 未排期事项 |
| `ARCHIVE.md` | reference | 活跃 | 归档与重定向表 |

## 三、任务路由

| 我要做 | 读什么 | 做完的判据 |
|---|---|---|
| 安装/更新 skill | 根 README「安装」「更新」 | 两个 skill 链接存在、版本号正确 |
| 改 skill 并交付 | `specs/` 最新契约 + ship-it 的 9 步 | `check_spec --stage accept` 退出码 0 |
| 看本轮进度 | `board/BOARD.html` | `check_board --root .` 退出码 0 |
| 查历史决策 | `board/ledger.jsonl` + `reviews/` | 事件可追到报告路径 |
| 查归档/旧路径 | `ARCHIVE.md` | 旧路径→新路径可查 |
| 做文档体系审计 | `docs-architect` skill | 六件套报告 + 清单校验 0 |

## 四、相关入口

- [ARCHIVE.md](ARCHIVE.md)：归档与重定向表。
- [backlog.md](backlog.md)：未排期事项。
- [deploy-runbook.md](deploy-runbook.md)：环境、部署通道、核心功能清单。
- [security-review-log.md](security-review-log.md)：周期安全审查记录。
- [templates/review-report.md](templates/review-report.md)：评审报告模板。

## 五、约定

1. 单一事实源：同一事实只写一处，其余深链。
2. 先索引后正文：入口先给地图与路由，细节放深链。
3. 机器可读：`manifest.yaml` 由 `docs-architect/scripts/scan_docs.py` 生成，不手改。
4. 短摘要 + 深链：入口不复制长文。
5. 稳定锚点：文档 `id` 与路径变更必须登记到 `ARCHIVE.md`。
