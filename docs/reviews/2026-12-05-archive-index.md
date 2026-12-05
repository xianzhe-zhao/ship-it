# 2026-12-05 归档索引（v5.5.0 轮全部记录，供下次查阅与删除决策）

> 分支 `feature/v5.5.0-board-hub-tooling` 已合并（merge commit `7197db9`）入 main（HEAD `4b20825`）｜ 版本 5.5.0
> 本条索引用于「下次在 Git 上看到记录后，决定哪些可以删」。

## 一、先看这三个（了解这轮做了什么）

| 入口 | 路径 | 说明 |
|---|---|---|
| 看板 | `docs/board/BOARD.html` | 9/9 步、204 事件、63 门禁、28 决策；点开即读 |
| 契约 | `ship-it/docs/specs/2026-12-04-board-hub-tooling.md` | C1–C10 + A1–A10 + 核销 10/10 + 验收块 |
| 复盘 | `docs/reviews/2026-12-05-retrospective.md` | 问题分类、清理实查、未解决项索引 |

## 二、全部记录清单（按可删性分组）

### A 交付物（建议长期保留）

| 文件 | 内容 |
|---|---|
| `ship-it/board/{ledger.py, gen-board.mjs, check_board.py, sync-hub.mjs, hub.json, board.schema.json, DESIGN.md, README.md, board.css, design.lock.json}` | 看板工具链本体 + hub 快照锁 |
| `ship-it/references/clarification.md` | Step 1/2 澄清签约细则（C5 下沉） |
| `ship-it/SKILL.md` | 流程规则（C5 拆分 + C1/C7 增量，355 行） |
| `tests/test_board.py`、`tests/test_v5_5_0_tooling.py` | 用例（本轮 +42 条） |
| `CHANGELOG.md`、`ship-it/CHANGELOG.md` | 5.5.0 摘要版 + 详细版 |

### B 本轮证据（**不建议删**，删了闸门会红）

| 文件 | 内容 |
|---|---|
| `docs/reviews/2026-12-05-v550-gate-*.log`（21 份） | Step 3/4/5/6/7/9 闸门实跑，被 ledger 引用（B5 存在性校验） |
| `docs/reviews/2026-12-04-v550-gate-*.log`（4 份） | Step 1/2 签约前闸门（draft/r1/r2） |
| `docs/reviews/2026-12-05-test-report-v550.md` | 测试报告 + 哈希证据块 |
| `docs/reviews/2026-12-05-independent-review-v550.md` | 独立审查报告（CONCERNS 无 BLOCK） |
| `docs/reviews/2026-12-05-v550-crossrepo-log.md` | 跨仓库写通道留痕（KB/hub API 提交） |
| `docs/reviews/2026-12-04-v550-analysis.html` | 方案分析决策树（Q0–Q9 + 三大危险假设） |
| `docs/reviews/2026-12-04-v550-r1-clarification.md` | R1/R2 澄清记录 |

### C 看板数据（可重生成，建议保留追溯）

| 文件 | 说明 |
|---|---|
| `docs/board/ledger.jsonl` | 唯一数据源（204 事件，只追加，**删了历史就没了**） |
| `docs/board/board.json` | 派生结果（`ledger.py derive` 可重算） |
| `docs/board/BOARD.html` / `BOARD.md` | 生成物（`gen-board.mjs` 可重算） |
| `docs/board/config.json` | 本轮 pin：spec / track / mode / issue |

### D 可删（下次可自行决定）

| 文件 | 为什么可删 |
|---|---|
| `docs/reviews/2026-12-05-v550-step9-record.md` | 收尾记录（关 10 + 开 5 issue 的清单；issue 本体已可查） |
| `docs/reviews/2026-12-05-retrospective.md` | 复盘：含对主脑自己的批评，若不想长期公开可删（历史仍可查） |

### E 已清空（不在库里）

`tmp/` 下一次性脚本（bench_board_size.py / kb_archive.py / hub_publish.py / pr-body-v550.md）、test-run JSON、`.chunk-*.json` —— 全部删除；`.dsh-project-memory/` 已解除 git 跟踪（本地保留）。`git status` 干净。

## 三、本轮结束时的状态

| 项 | 值 |
|---|---|
| 版本 | `5.5.0`（三处同步 + 根 CHANGELOG 版本索引行） |
| 契约 | `accepted`，`accept_commit=e01af31`，核销 10/10 |
| 看板 | 9/9 步（环 8 = skip 单系统），204 事件 / 63 门禁 / 28 决策，三层校验 0 错 0 警 |
| GitHub | 关闭 10 条（#25/#40–#48）；新开 5 条（#51–#55）；押后 3 条（#23/#24/#35） |

## 四、下次接手的三个入口

1. **看板**：`docs/board/BOARD.html` → 一眼看到 9/9 步与全部决策/门禁；
2. **未做清单**：`docs/backlog.md` + 开着的 8 条 issue（#51–#55 本轮 + #23/#24/#35 押后）；
3. **最该先做的**：[#51](https://github.com/xianzhe-zhao/ship-it/issues/51)（check_title_scope 选行，一行修复）与 [#54](https://github.com/xianzhe-zhao/ship-it/issues/54)（看板三处脆弱点）。
