# 2026-12-10 v6.3.0 归档索引（看板可读性 + Discovery + 术语统一 + 测试真实环境）

> PR #80 合并（merge `e121a32`，head `7462814`）；main CI success；版本 ship-it **6.3.0**；分支 `feature/v6.3.0-board-discovery` 已删（本地 + 远端）；`tmp/` 81 个文件已清空。

## 一、先看三个

| 入口 | 路径 | 说明 |
|---|---|---|
| 看板 | `docs/board/BOARD.html` | 第 7 轮，Step 8/9 |
| 契约 | `docs/specs/2026-12-10-v6.3.0-board-discovery.md` | C1–C17 / A1–A17，核销 17/17（19 条用例） |
| 复盘 | `docs/reviews/r3/2026-12-10-r3-retrospective.md` | 过程偏差、门禁问题、清理实查 |

## 二、记录清单

### A 交付物（长期保留）

`ship-it/board/gen-board.mjs`（+336 行：状态条 + 三卡、交付物六项、头部版本标题、完成态、最近 5 条折叠、时间线倒序 + 日期分隔行、导出 MD、注入转义、路径 containment）、`ship-it/board/ledger.py`（`spec_revision` 兼容、关闭事件 desc 继承、环 1 改名）、`ship-it/scripts/check_spec.py`（C10 立项闸门、C11 新旧 §1 标题双认）、`check_roles.py`（C12 环境节校验）、`check_docs.py`、`ship-it/SKILL.md`（Discovery 节 + 术语统一 + 版本 6.3.0）、`references/`（clarification / team-mode / role-glossary / term-glossary / spec-template / self-check）、`board/README.md`、`docs/deploy-runbook.md`、两份 CHANGELOG、`README.md`、`tests/test_v6_3_0_board_discovery.py`（19 条）。

### B 证据（不删）

`docs/reviews/r3/`：Discovery 记录、分析页、J1（v1 BLOCK → v2 PASS）、J3、J4、security（start + 终审）、auditor（start + patrol 7 轮 + 终审）、failure-log（3 条全闭环）、测试报告、gate 日志（step1/2/3/5/6）、PR 说明、本索引与复盘。

### C 可删（下次可决定）

`docs/reviews/r3/2026-12-10-r3-retrospective.md`、本索引、`docs/reviews/r3/2026-12-10-pr-body.md`（内容已进 PR）。

### D 已清空

`tmp/`（81 个文件：`.chunk-*.json` × 18、截图 × 15、日志 × 20、一次性脚本 × 5、`first-write.json`、`test-run.json` 等）、本地与远端 `feature/v6.3.0-board-discovery`。

## 三、结束时状态

| 项 | 值 |
|---|---|
| 版本 | 6.3.0（SKILL frontmatter + 两份 CHANGELOG + README 两处） |
| 契约 | `accepted`，核销 17/17，`sign_hash=1c067a0f…39dc6`，`accept_commit=dbd694de` |
| 验收 | 用户 2026-12-11T08:47:30 严格「验收」，A1–A17 全勾 |
| 看板 | 第 7 轮，407 事件 / 56 决策 / 137 门禁，`check_board --strict-style` 0/0 |
| GitHub | PR #80 合并；main CI success（`spec-first` pass）；#72/#73/#74/#78 已关闭并回填 |
| 测试 | 288/0/0/1（194.953 秒 / 360 预算）；新增 19/19 PASS；真实 Playwright 1.64.1 / Chromium 156.0.8078.4，未降级 |
| 角色 | J1 v2 PASS｜J3 PASS｜J4 PASS｜安全 P0/P1/P2=0｜监察 7 轮 PASS |

## 四、下次入口

1. **下一轮候选**：`#23` 把 /ship-it 拆成 skill 集合（插件化管理，P1）——前置条件 `tests/test_board.py` 稳定**已满足**（288 用例全绿）。
2. **之后**：`#35` gstack 整合（依赖 #23）；`#61–#68` ship-it-auto（独立产品线，8 个 issue）。
3. **MCP 化**：经查 DSH 只有 MCP client（`packages/mcp` 下 mcp-client / mcp-manager / mcp-resources / mcp-account），无 server 模式；建议排在 #23 之后，且只包跨客户端复用的只读闸门（check_spec / check_roles / check_board），不包全部。

## 五、遗留问题（登记 backlog，不阻断归档）

| ID | 问题 | 影响 | 建议 |
|---|---|---|---|
| **B-54** | `check_spec.check_test_evidence` 用文件 **mtime** 判断「测试运行后是否被改」；`git checkout` 会更新 mtime → 任何 checkout 后 `--stage accept` 必然误报 | 归档/复审轮无法复跑 accept 门禁（合并前已 PASS，日志在 `r3/2026-12-10-gate-step6-accept.log`） | 改为「hash 一致时跳过 mtime 检查」，或改用 git 内容比对 |
| **B-55** | API 推送（`push_api.py`）重建 commit → SHA 变化 → spec 里 `accept_commit` 指向本地 SHA，远端不存在 | 已在本轮修（`57ab5970` → `dbd694de`） | 推送后自动回填 accept_commit，或推送改用 `git push` 保 SHA |
| **B-56** | 测试证据 hash 记录的是**工作区形态**（CRLF），git 存储为 LF → checkout 后 hash 不一致 | 已在本轮修（报告 hash 改为 LF 形态 + 加换行口径说明） | 测试员记 hash 时统一按 `git ls-files --eol` 的存储形态 |
| **B-57** | §7 三个边界场景无专测（280px 视口 / `board.json` 无 rings / 300KB 退化模式） | J3 记 P2，用户已验收时知情 | 补 3 条用例 |
| **B-58** | 安全 4 条 P3：C10 只匹配「立项」关键词、跨盘符 href 死链、`noopener` 缺 `noreferrer`、`BOARD.md` 表格竖线未转义 | 不阻断 | 见 `r3/2026-12-10-security.md` |
