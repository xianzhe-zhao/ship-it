# 2026-12-04 看板表达层与流程规则 · 复盘（Step 9 记录）

> 本单：spec `ship-it/docs/specs/2026-12-04-board-express-layer.md`（C1–C10，核销 10/10，用户验收通过，accept_commit=97023b8）。
> 看板：9/9 步、126 条事件、21 条决策、37 次门禁；分支 `feature/board-ledger-antd-theme`（`945d7cd`），`main` 未动。

## 一、这轮踩到的问题（按性质分类）

### A. 流程类（已修：写成 C7/C8/C9 + 进 SKILL.md）

| # | 问题 | 根因 | 现状 |
|---|---|---|---|
| A1 | 契约还在 draft、用户还在提意见，我就贴了正式签约提醒 | 把「提醒」当汇报模板尾巴；`SKILL.md` 只规定措辞不规定时机 | C8：定稿后只提醒一次 |
| A2 | Step 1 做成一次性总结，跳过追问；用户没答的假设（执行形态）被按推荐写进条款 | 缺「分轮追问」的机制与记录要求 | C9：每轮 3–5 问、选择器、R 轮记录 |
| A3 | 「什么时候算需求定稿」没有定义 | 只有「输出澄清记录」，没有出口判定 | C7：五问 + 范围锁定 + 草稿复核 |

### B. 契约质量类（已修：加机器校验）

| # | 问题 | 根因 | 现状 |
|---|---|---|---|
| B1 | 契约标题只写 4 条 issue，正文 9 条 | 标题不受任何校验 | `check_spec.check_title_scope`：标题与 §1 范围清单不一致即红（负向实测通过） |
| B2 | 方案分析产出物同样只写了 4 条 | 产出物与条款没有一致性校验 | 重写：需求清单 9 条（每条→条款）+ Q0–Q8 |
| B3 | 决策包设计过度（我加的 D4「关键口径」被用户否掉） | 把「规范」误当「要问的口径」 | 收敛为 3 项；口径归既定规范 `board-standards.md` 或 C 条款 |

### C. 交付交互类（已修：C5）

| # | 问题 | 根因 | 现状 |
|---|---|---|---|
| C1 | 交付先给截图 → 再给路径 → 再起本地服务，三次返工 | 没先确认「你要怎么看我做的页面」 | C5：可点击文件卡片；禁止截图、禁止起服务；写进 SKILL.md |

### D. 工具 / 环境类（部分已修）

| # | 问题 | 根因 | 现状 |
|---|---|---|---|
| D1 | Step 9 清理时误删 Step 3/4 的闸门日志 → `check_board` 立刻红 | 把「证据文件」当「临时文件」 | 已从 git 恢复；结论：证据 ≠ 垃圾 |
| D2 | `emit --name "check_board(self)"` / `--note "…「签约」…"` 两次被 PowerShell 吃括号与引号 | 参数未加引号 | 加引号补写；教训写进本轮 |
| D3 | `check_docs.EXPECTED_VERSION` 硬编码 `5.2.1`，落后仓库两个版本 | 版本单一事实源没覆盖到脚本 | 已改 5.4.2；但这类硬编码仍可能漂移 |
| D4 | 环重置为 `pending` 时旧 `gate/elapsed` 残留，卡片显示「未开始 · 完成 · 19m」自相矛盾 | `derive` 只写不清 | 已修：`state=pending` 时清空证据字段 |

### E. 设计缺口（未修，已记录）

| # | 缺口 | 影响 |
|---|---|---|
| E1 | **同一看板开新一轮没有复位机制** | 本轮靠连发 7 条 `ring pending` 模拟复位；事件多、易错，应内置「新一轮」语义 |
| E2 | 看板 `recent` 全量后 HTML 会持续变大 | 200 条时体积待实测；到阈值需要分片或按环折叠 |
| E3 | `.dsh-project-memory/` 被 git 跟踪（main 上就有） | SKILL Step 9 要求删，但它是 DSH 运行时写的记忆库，删了会再生；建议 `git rm --cached` + 加 `.gitignore`，需用户确认 |

## 二、清理结果（Step 9 实查）

| 项 | 状态 |
|---|---|
| `tmp/` | 0 个文件（`test-conn.txt` 已删，`.gitignore` 的 `tmp/` 生效） |
| `__pycache__/` | 4 处全部删除（`board/`、`scripts/`、`tests/`、`tests/support/`） |
| 截图 / `.bak` / `.tmp` / `*.gz` | 0 个 |
| `git status` | 干净 |
| 一次脚本（`tmp/*.py`） | 全部删除，无用例残留 |
| `.dsh-project-memory/` | **未删**：被 git 跟踪且由 DSH 运行时写入，见 E3，待用户决定 |
| 闸门日志 `docs/reviews/*.log` | **保留**：是门禁证据，删了 `check_board` 会判红（踩过，见 D1） |

## 三、这轮记录了什么（可回查的清单）

| 类别 | 产物 |
|---|---|
| 契约 | spec 签约块（`sign_hash=8497c1d5…`）+ 10 条 C 修订台账 + §9 核销 10/10 + 验收块（`accept_commit=97023b8`） |
| 版本 | `5.4.2` 三处同步：`SKILL.md` frontmatter、`ship-it/CHANGELOG.md`（详细）、根 `CHANGELOG.md`（摘要 + 版本索引行） |
| 测试 | `docs/reviews/2026-12-04-test-report-board-express.md`：48 条看板用例、全量 173 条、hash 证据块、负向测试记录 |
| 澄清 | `docs/reviews/2026-12-04-r1-clarification.md`：R1/R2 选择器问答 + Phase 1 五问 |
| 方案 | `docs/reviews/2026-12-04-board-express-layer-analysis.html`：需求清单 9 条 + 决策树 Q0–Q8 |
| 流程 | `docs/reviews/2026-12-04-pause.md`（重新签约的暂停记录）、`2026-12-04-board-standards.md`（既定规范 4 条） |
| 交付 | `docs/reviews/2026-12-04-pr-body.md`（三段式口径）、7 份闸门日志 `2026-12-04-g-ex-*.log` |
| 看板 | `docs/board/ledger.jsonl`（126 条事件）+ `board.json` + `BOARD.html` + `BOARD.md`，9/9 步 |
| GitHub | 13 个 issue 回填证据并关闭（#26 #27 #28 #29 #30 #31 #32 #33 #34 #36 #37 #38 #39）；#29/#36/#38 追加范围评论 |
| 决策 | 看板决策台账 21 条（D-001–D-022），含本轮 12 条 |

## 四、下轮优先修

1. **E1 看板「新一轮」复位**（本轮手工模拟，最易出错）；
2. **D3 版本号单一事实源**：让 `check_docs` 从 `SKILL.md` 读版本，别硬编码；
3. **B1/B2 扩展到分析产出物**：产出物里的 issue 清单也纳入一致性校验；
4. **E3 `.dsh-project-memory`** 是否移出版本库（需用户拍板）。

## 五、未解决项已登记为 issue（2026-12-04 归档时补）

| Issue | 内容 | 对应复盘条目 |
|---|---|---|
| [#40](https://github.com/xianzhe-zhao/ship-it/issues/40) | 看板同一轮次无法复位 | E1 |
| [#41](https://github.com/xianzhe-zhao/ship-it/issues/41) | `recent` 全量后 HTML 体积无阈值、未实测 | E2 |
| [#42](https://github.com/xianzhe-zhao/ship-it/issues/42) | `.dsh-project-memory` 被 git 跟踪 | E3 |
| [#43](https://github.com/xianzhe-zhao/ship-it/issues/43) | 版本号非单一事实源（`EXPECTED_VERSION` 硬编码） | D3 |
| [#44](https://github.com/xianzhe-zhao/ship-it/issues/44) | `SKILL.md` 398/400 行，只剩 2 行余量 | 本轮实测 |
| [#45](https://github.com/xianzhe-zhao/ship-it/issues/45) | 分析产出物与条款无一致性校验 | B2 |
| [#46](https://github.com/xianzhe-zhao/ship-it/issues/46) | 闸门日志缺少「证据受保护」校验 | D1 |
| [#47](https://github.com/xianzhe-zhao/ship-it/issues/47) | `emit` 参数含中文引号/括号被 shell 吃掉 | D2 |

**已解决的不再登记**（C1–C10 全部核销，13 个 issue 已关闭）。
