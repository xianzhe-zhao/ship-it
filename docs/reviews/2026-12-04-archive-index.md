# 2026-12-04 归档索引（本轮全部记录，供下次在 Git 上查阅与删除决策）

> 分支：`feature/board-ledger-antd-theme` ｜ 归档时 HEAD：`2269896` ｜ `main` 未动（`7ae0cfa`）
> 环境是一次性临时环境；本条索引用于「下次在 Git 上看到记录后，决定哪些可以删」。

## 一、先看这三个（了解这轮做了什么）

| 入口 | 路径 | 说明 |
|---|---|---|
| 看板 | `docs/board/BOARD.html` | 9/9 步、129 条事件、22 决策、38 门禁；点开即读 |
| 契约 | `ship-it/docs/specs/2026-12-04-board-express-layer.md` | C1–C10 + A1–A10 + 核销 10/10 + 验收块 |
| 复盘 | `docs/reviews/2026-12-04-retrospective.md` | 问题分类、清理实查、未解决项索引 |

## 二、全部记录清单（按可删性分组）

### A. 交付物（建议长期保留）

| 文件 | 内容 |
|---|---|
| `ship-it/board/{ledger.py, gen-board.mjs, check_board.py, board.css, DESIGN.md, README.md, board.schema.json, design.lock.json}` | 看板工具本体 |
| `ship-it/board/example/**` | 活样例（15 条事件 + 生成好的看板） |
| `tests/test_board.py` | 48 条用例（C1–C10 各有用例 + 负向断言） |
| `ship-it/SKILL.md` | 流程规则：五问 / 范围锁定 / 草稿复核 / 提醒时机 / 选择器追问 / 汇报用文件卡片 |
| `ship-it/references/spec-template.md` | `spec_version: 3` + 决策包小节 |
| `CHANGELOG.md`、`ship-it/CHANGELOG.md` | 5.4.2 摘要版 + 详细版 |

### B. 本轮证据（**不建议删**，删了闸门会红）

| 文件 | 内容 |
|---|---|
| `docs/reviews/2026-12-04-g-ex-*.log`（7 份） | Step 3/4/5/6/7/9 的闸门实跑输出，被 ledger 引用（B5 校验存在性） |
| `docs/reviews/2026-12-04-test-report-board-express.md` | 测试报告 + hash 证据块 + 负向测试 |
| `docs/reviews/2026-12-04-r1-clarification.md` | R1/R2 选择器问答 + Phase 1 五问 |
| `docs/reviews/2026-12-04-board-express-layer-analysis.html` | 方案分析产出物（9 条需求清单 + Q0–Q8） |
| `docs/reviews/2026-12-04-pause.md` | 重新签约的暂停记录 |
| `docs/reviews/2026-12-04-board-standards.md` | 既定规范 4 条（风格 / 样式检查 / 时间线方向 / 时区） |
| `docs/reviews/2026-12-04-pr-body.md` | 三段式交付说明 |

### C. 看板数据（可重生成，但建议保留以便追溯）

| 文件 | 说明 |
|---|---|
| `docs/board/ledger.jsonl` | 唯一数据源（129 条，只追加，**删了历史就没了**） |
| `docs/board/board.json` | 派生结果（`ledger.py derive` 可重算） |
| `docs/board/BOARD.html` / `BOARD.md` | 生成物（`gen-board.mjs` 可重算） |
| `docs/board/config.json` | 本轮 pin：spec / track / mode / issue |

### D. 可删（你下次可自行决定）

| 文件 | 为什么可删 |
|---|---|
| `.dsh-project-memory/**`（4 个文件） | DSH 运行时记忆库：`admission-shadow.jsonl`、`injection-audit.jsonl`、`shards/<hash>.json`、内部 `.gitignore`。**本会话没有新写入**（最后修改 2026-12-03），随分支归档只是为了在临时环境里留证；删除方式见 issue [#48](https://github.com/xianzhe-zhao/ship-it/issues/48) |
| `docs/reviews/2026-12-04-retrospective.md` | 复盘：含对我自己的批评，若不想长期公开可删（历史里仍可查） |

### E. 已清空（不在库里）

`tmp/` 下的一次性脚本与截图、`__pycache__/`（4 处）、`.chunk-*.json`、`test-run.json` —— 全部删除，`git status` 干净。

## 三、本轮结束时的状态

| 项 | 值 |
|---|---|
| 版本 | `5.4.2`（三处同步） |
| 契约 | `accepted`，`accept_commit=97023b8`，核销 10/10 |
| 看板 | 9/9 步，129 事件 / 22 决策 / 38 门禁，三层校验 0 错误 0 警告 |
| 分支 | `feature/board-ledger-antd-theme`，25 个提交，`main` 未动 |
| GitHub | 关闭 13 个 issue；新开 8 个（#40–#47）+ 记忆归档（#48）；押后 4 个（#23/#24/#25/#35） |

## 四、下次接手的三个入口

1. **看板**：`docs/board/BOARD.html` → 一眼看到 9/9 步与全部决策/门禁；
2. **未做清单**：`docs/backlog.md` + 开着的 12 个 issue；
3. **最该先做的**：[#44](https://github.com/xianzhe-zhao/ship-it/issues/44)（SKILL.md 只剩 2 行余量）与 [#40](https://github.com/xianzhe-zhao/ship-it/issues/40)（每轮复位靠手工）。
