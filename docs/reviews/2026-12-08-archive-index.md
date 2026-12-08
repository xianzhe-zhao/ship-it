# 2026-12-08 归档索引（v6.0.0 轮全部记录，供下次查阅与删除决策）

> PR #57 已合并（merge commit `5be0542`）入 main；收尾提交 `7f37bfa`；版本 ship-it 6.0.0 + docs-architect 1.0.0。
> 本索引用于「下次在 Git 上看到记录后，决定哪些可以删」。

## 一、先看这三个（了解这轮做了什么）

| 入口 | 路径 | 说明 |
|---|---|---|
| 看板 | `docs/board/BOARD.html` | 9/9 步、264 事件、80 门禁、40 决策；点开即读 |
| 契约 | `docs/specs/2026-12-08-docs-architect-skill.md` | C1–C13 + A1–A14 + 核销 13/13 + 验收块 |
| 复盘 | `docs/reviews/2026-12-08-retrospective.md` | 问题分类、清理实查、未解决项索引 |

## 二、全部记录清单（按可删性分组）

### A 交付物（建议长期保留）

| 文件 | 内容 |
|---|---|
| `docs-architect/**`（SKILL.md、scripts/scan_docs.py、3 references、6 templates、CHANGELOG） | 新 skill 本体（1.0.0） |
| `docs/README.md`、`docs/manifest.yaml`、`docs/ARCHIVE.md`、`docs/templates/review-report.md` | 文档地图 / 机器索引 / 归档重定向 / 评审模板 |
| `ship-it/scripts/{check_docs,check_roles,check_text,local_check,pre_commit_check,check_writes_before_sign}.py` | 多 skill 与 docs 路径适配 |
| `tests/test_docs_architect.py`、`tests/support/fixture_docs/**` | 18 条契约用例 + fixture |
| `ship-it/SKILL.md`、`CHANGELOG.md`、`ship-it/CHANGELOG.md` | 6.0.0 版本与变更记录 |

### B 本轮证据（**不建议删**，删了闸门会红）

| 文件 | 内容 |
|---|---|
| `docs/reviews/2026-12-08-gate-step*.log` | Step 1–9 闸门实跑，被 ledger 引用 |
| `docs/reviews/2026-12-08-test-report.md` | 测试报告（18 用例 + 233 全量 + 哈希证据块） |
| `docs/reviews/2026-12-08-{requirements-review,referee-J1,referee-J3,referee-J4,security,auditor}.md` | 需求/裁判/安全/监察员审查 |
| `docs/reviews/2026-12-08-auditor-{start,patrol}.md`、`failure-log.md` | 开工、9 轮巡视、失败日志 |
| `docs/reviews/2026-12-08-docs-architect-analysis.html` | 方案分析决策树（D1–D6 + 危险假设） |
| `docs/reviews/2026-12-08-path-migration-log.md` | 迁移日志（20 路径值 / 非路径字段零变化） |
| `docs/reviews/2026-12-08-docs-ia-audit.md`、`docs-inventory.json` | 新 skill 自审六件套 + 机器清单 |

### C 看板数据（可重生成，建议保留追溯）

| 文件 | 说明 |
|---|---|
| `docs/board/ledger.jsonl` | 唯一数据源（264 事件，只追加，删了历史就没了） |
| `docs/board/board.json` | 派生结果（`ledger.py derive` 可重算） |
| `docs/board/BOARD.html` / `BOARD.md` | 生成物（`gen-board.mjs` 可重算） |
| `docs/board/config.json` | 本轮 pin：spec / track / mode / issue |

### D 可删（下次可自行决定）

| 文件 | 为什么可删 |
|---|---|
| `docs/reviews/2026-12-08-retrospective.md` | 复盘含对主脑自己的批评，若不想长期公开可删（历史仍可查） |
| `docs/reviews/2026-12-08-docs-inventory.json` | 机器清单可由 `scan_docs inventory` 重生成（但自审证据价值在） |
| 本索引 `2026-12-08-archive-index.md` | 归档后可删（内容已入本文件与看板） |

### E 已清空（不在库里）

`tmp/`（API 推送脚本、bundle、test-run JSON、PR 草稿）、`dist/`、`__pycache__` 全部删除；分支 `feature/v6.0.0-docs-architect` 本地与远程已删；`git status` 干净。

## 三、本轮结束时的状态

| 项 | 值 |
|---|---|
| 版本 | ship-it `6.0.0`（三处同步 + 根 CHANGELOG 索引行）、docs-architect `1.0.0` |
| 契约 | `accepted`，`accept_commit=10081d7`，核销 13/13 |
| 看板 | 9/9 步，264 事件 / 80 门禁 / 40 决策，三层校验 0 错 0 警 |
| GitHub | PR #57 已合并（`5be0542`）；合并与收尾两次 main CI success；#56 已关闭 |
| 迁移 | `docs/specs` 23 份、`docs/reviews` 207 份；`ship-it/docs` 已删除 |

## 四、下次接手的三个入口

1. **看板**：`docs/board/BOARD.html` → 一眼看到 9/9 步与全部决策/门禁；
2. **未做清单**：`docs/backlog.md`（B-26～B-38）+ 开着的 8 条 issue（#23/#24/#35/#51–#55）；
3. **最该先做的**：#23（skill 集合化下一步）与 #51（check_title_scope 一行修复）。
