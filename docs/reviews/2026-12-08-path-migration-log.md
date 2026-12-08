# 2026-12-08 路径迁移日志（ledger 证据字段）

- 源：`ship-it/docs/specs/`、`ship-it/docs/reviews/`
- 目标：`docs/specs/`、`docs/reviews/`
- 重写事件数：20；重写路径值：20（分布在 5 条 ledger 事件行；实现提交内 ledger 另有本轮新增事件，故 diff 行数更多）
- 复核方式：`git show 6d27573 -- docs/board/ledger.jsonl | grep -c "docs/specs"`；非路径字段零变化见下断言
- 非路径字段零变化断言：PASS
- board.json / BOARD.html / BOARD.md 由 derive 与 gen-board 重生成。

| 事件 | 类型 | 原路径 | 新路径 |
|---|---|---|---|
| D-009 | decision | `ship-it/docs/specs/2026-12-04-beijing-timezone.md` | `docs/specs/2026-12-04-beijing-timezone.md` |
| D-021 | decision | `ship-it/docs/specs/2026-12-04-board-express-layer.md` | `docs/specs/2026-12-04-board-express-layer.md` |
| D-026 | decision | `ship-it/docs/specs/2026-12-04-board-hub-tooling.md` | `docs/specs/2026-12-04-board-hub-tooling.md` |
| B-27 | backlog | `ship-it/docs/specs/2026-12-04-board-hub-tooling.md` | `docs/specs/2026-12-04-board-hub-tooling.md` |
| D-028 | decision | `ship-it/docs/specs/2026-12-04-board-hub-tooling.md` | `docs/specs/2026-12-04-board-hub-tooling.md` |
| round | round | `ship-it/docs/specs/2026-12-08-docs-architect-skill.md` | `docs/specs/2026-12-08-docs-architect-skill.md` |
| D-031 | decision | `ship-it/docs/specs/2026-12-08-docs-architect-skill.md` | `docs/specs/2026-12-08-docs-architect-skill.md` |
| D-032 | decision | `ship-it/docs/specs/2026-12-08-docs-architect-skill.md` | `docs/specs/2026-12-08-docs-architect-skill.md` |
| D-033 | decision | `ship-it/docs/specs/2026-12-08-docs-architect-skill.md` | `docs/specs/2026-12-08-docs-architect-skill.md` |
| B-1 | backlog | `ship-it/docs/specs/2026-12-08-docs-architect-skill.md` | `docs/specs/2026-12-08-docs-architect-skill.md` |
| B-2 | backlog | `ship-it/docs/specs/2026-12-08-docs-architect-skill.md` | `docs/specs/2026-12-08-docs-architect-skill.md` |
| B-3 | backlog | `ship-it/docs/specs/2026-12-08-docs-architect-skill.md` | `docs/specs/2026-12-08-docs-architect-skill.md` |
| B-4 | backlog | `ship-it/docs/specs/2026-12-08-docs-architect-skill.md` | `docs/specs/2026-12-08-docs-architect-skill.md` |
| B-5 | backlog | `ship-it/docs/specs/2026-12-08-docs-architect-skill.md` | `docs/specs/2026-12-08-docs-architect-skill.md` |
| D-034 | decision | `ship-it/docs/specs/2026-12-08-docs-architect-skill.md` | `docs/specs/2026-12-08-docs-architect-skill.md` |
| D-035 | decision | `ship-it/docs/specs/2026-12-08-docs-architect-skill.md` | `docs/specs/2026-12-08-docs-architect-skill.md` |
| D-036 | decision | `ship-it/docs/specs/2026-12-08-docs-architect-skill.md` | `docs/specs/2026-12-08-docs-architect-skill.md` |
| D-037 | decision | `ship-it/docs/specs/2026-12-08-docs-architect-skill.md` | `docs/specs/2026-12-08-docs-architect-skill.md` |
| D-038 | decision | `ship-it/docs/specs/2026-12-08-docs-architect-skill.md` | `docs/specs/2026-12-08-docs-architect-skill.md` |
| D-039 | decision | `ship-it/docs/specs/2026-12-08-docs-architect-skill.md` | `docs/specs/2026-12-08-docs-architect-skill.md` |
