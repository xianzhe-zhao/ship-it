---
spec_version: 2
name: 看板时间统一北京时间（+08:00）
hash_scope: sections_1_8_a_normalized
spec_revision: 1
created_at: 2026-12-04T13:40:00+08:00
created_by: lead
status: accepted
sign_prompt: "刚才的说明可能造成误解：是否要签约？如果需要签约，请发送“签约”两个字才可以；不发送“签约”两个字，我不会开始编码。只发送这两个字，不要加标点、引号或其他内容。 spec：ship-it/docs/specs/2026-12-04-beijing-timezone.md；请核对条款与决策。继续/同意/可以/确认/通过/按这个做/没问题/OK 均不算签约；“签约，按这个做”也不算。"
sign_requested_at: 2026-12-04T13:47:00+08:00
signed_by: lead
signed_at: 2026-12-04T13:51:54+08:00
sign_quote: 签约
sign_hash: e4d237d3035353561a67bb4e622c755600c0658549f716a9700080626da4fcfd
confirmed_clauses: C1,C2,C3,C4
decisions: 时间口径=写入归一/既有判红/渲染固定; 轨道=bug; 执行形态=1 小改（主脑单干+自测）; 版本号=保持 5.4.1; 分支=只提交分支不合 main
accept_prompt: "刚才的说明可能造成误解：是否需要验收？如果需要验收，请发送“验收”两个字才可以；不发送“验收”两个字，我不会进入 PR。只发送这两个字，不要加标点、引号或其他内容。 spec：ship-it/docs/specs/2026-12-04-beijing-timezone.md；请按 §6 验收清单逐条打勾。"
accept_requested_at: 2026-12-04T13:57:00+08:00
accepted_by: lead
accepted_at: 2026-12-04T14:01:10+08:00
accept_quote: 验收
accept_commit: 621b2de3dc1a102b3a651000035d35bf5190bff5
accepted_items: A1,A2,A3
---

# 2026-12-04 看板时间统一北京时间 — spec 契约

> 本文件是需求的唯一事实来源。
> 签约唯一判定：用户消息 `strip()` 后**严格等于“签约”**；验收唯一判定：**严格等于“验收”**。
> 方案分析产出物：`docs/reviews/2026-12-04-beijing-timezone-analysis.html`

## 1. 背景与目标（what & why）

看板的事件时间跟本机时区走（`datetime.now().astimezone()`），跨机器写入会出现混时区，
A2 的“时间单调”判定与看板显示都随之漂移。目标：**全链路固定 +08:00（北京时间）**——
写入归一、校验判红、渲染不随浏览器时区变化。数据已全为 `+08:00`，不迁移。

### 需求澄清记录（Step 1 产出，签约时展示给用户确认）

- **方案分析产出物**：`docs/reviews/2026-12-04-beijing-timezone-analysis.html`（决策树 + 三个决策点的选项/推荐/理由）。
- **原始需求**：“市区肯定要固定在北京时间”
- **优化后需求**：看板子系统（`ship-it/board/`）事件时间统一为北京时间 `+08:00`：`emit` 写入时归一为 `+08:00`；`check_board` 发现非 `+08:00` 的事件判红；`gen-board.mjs` 渲染时显式换算为 `+08:00`，不依赖浏览器时区。
- **优化说明**：把口语“固定北京时间”拆成三个可验证口径（写入口归一 / 已有数据判红 / 渲染固定），并确认现有 36 条事件（本仓库 21 + 样例 15）已全部是 `+08:00`，无需迁移。
- **用户问答（分轮决策清单）**：
  - **R1**：查验 现有时间处理 4 个点（`now_iso` / `parse_at` / A2 比较 / `fmt` 渲染）+ 扫两份 ledger 的 `at` 偏移分布（21/21 与 15/15 全为 `+08:00`）→ 据此提问：非 `+08:00` 输入是「归一」还是「拒绝」、已有非 `+08:00` 是「判红」还是「告警」、渲染「固定」还是「跟随浏览器」→ 用户答：**全按推荐**（归一 / 判红 / 固定）。
- **用户约束（裁判员规则源）**：不改 9 步流程语义；不动 `main` 分支；只在分支上提交；版本号保持 `5.4.1` 不递增。
- **决策展示记录**：三个口径的选项、推荐与理由已完整写入方案分析产出物（决策树），并在对话中向用户列出三选一；用户选择“全按推荐”，非工具默认值。
- **四零件清晰度自评**（C10）：角色 高（看板子系统维护者）、任务 高（4 个处理点统一时区）、背景 高（混时区已实际发生过误判）、要求 高（三条可机器断言的 C 条款）。

## 2. 方案自审（怎么做）

- **复用盘点**：实查 `ship-it/board/` 四个文件——`ledger.py`（`now_iso` / `parse_at` / `at_le`）、`check_board.py`（A2 / A2b）、`gen-board.mjs`（`fmt` / `short`）、`tests/test_board.py`（24 条）。无现成“时区统一”能力可复用。
- **决策**：**B 扩展** —— 在现有 4 个处理点各加一层归一/校验，不改事件格式、不改 `board.schema.json`、不迁数据；放弃了 C（重写时间层并统一为 UTC 存储）的彻底解耦，代价是所有对外时间必须显式带 `+08:00`。
- **影响面**：页面 无（看板 HTML 是产物）；接口/调用方 `ledger.py emit` 的所有 9 类事件、`check_board` 全部校验入口；表/字段 无（`at` 字段语义不变，取值收窄为 `+08:00`）；配置/缓存 无。
- **入口清单**：无 UI 变更。
- **兼容性**：现有 36 条事件全为 `+08:00`，判定不变；`--at` 传 `Z`/`+00:00`/无时区仍可用（归一后落盘），属向后兼容扩展。
- **成本预算**：无（无 LLM / 付费 API 调用）。
- **安全增量**：自上次周期审查无新增依赖、无新外部输入面（仍只读本地文件）。
- **测试策略**：单元级（`tests/test_board.py`）覆盖三条 C 条款；回归范围 = 看板全部 24 条用例 + 全量 149 条；无 E2E（无 UI）。
- **前端演示**（C3）：N/A（无 UI 变更）。
- **变更涉及的文件清单**（C12）：`ship-it/board/ledger.py`、`ship-it/board/check_board.py`、`ship-it/board/gen-board.mjs`、`tests/test_board.py`、`ship-it/board/README.md`、`docs/board/*`（派生重生成）、`ship-it/docs/specs/2026-12-04-beijing-timezone.md`、`docs/reviews/2026-12-04-*.md|log`。
- **降级声明**（C13）：无 ast-grep/LSP，影响面分析用 `grep`（精度有限）；无 Playwright，渲染用「生成 HTML 后断言文本」替代。
- **执行形态/角色矩阵**：形态 **1 小改（主脑单干 + 自测）**。理由：改动全部集中在 `ship-it/board/` 一个子系统的 4 个时间处理点上，无接口/数据表/UI/依赖变更，判定逻辑内聚、用例可机器验证；按“多文件即团队”机械套用会为一个百行改动派 4 个角色，流程税高于收益。**用户可否决**：若要求团队模式（代码安全员/监察员/裁判员/测试员），在签约前一并说明，我按形态 2 重跑本节的角色矩阵与 `check_roles --stage start`。
- **闸门**：开工前 `check_roles.py --stage start`；核销 `--stage verify`；验收 `--stage accept`。

**流程规则（P1..Pn）**：

- **P1** 本次只改时区处理，不动 9 步流程语义与看板事件格式。
- **P2** `docs/board/` 下产物一律重生成，不手改。

## 3. 技术蓝图

- **前端**：**无变更**（`gen-board.mjs` 是产物生成器，不是页面/组件/样式；仅调整 `fmt` / `short` 两个时间格式化函数：解析成毫秒 → 加 8 小时 → 用 UTC getter 输出，使显示与浏览器时区无关）。
- **后端**：`ledger.py` 新增 `BEIJING` 常量、`to_beijing()`、`has_explicit_offset()`；`now_iso()` 固定 `+08:00`；`emit` 对 `--at` 归一并在解析失败时拒绝写入（退出码 1）；`check_board.py` 的 A2b 从「能解析」升级为「必须带显式 `+08:00`」。
- **数据库**：无变更。
- **环境依赖**：无新增依赖（Python 标准库 `datetime.timezone` + JS 内建 `Date`）。

## 4. 非目标（out of scope）

- 不做：事件时间存储为 UTC（跨时区协作场景不在本次范围）。
- 不做：历史 36 条事件的重写或迁移。
- 不做：看板增加时区切换 UI。
- 不做：`docs/reviews/*.log`、`BOARD.md` 之外的文档时间格式改造。

## 变更类型（轨道）

**bug**（修复缺陷）：`bug-2026-12-04-beijing-timezone`。

### bug 轨道复现契约（C4）

- **复现步骤**：1) `emit` 一条 `--at 2026-12-04T03:00:00Z`；2) 再 `emit` 一条 `--at 2026-12-04T10:00:00+08:00`；3) 跑 `check_board`；4) 打开 `BOARD.html`。
- **当前现象**：两条事件落盘时区不同（`Z` 与 `+08:00`）；`BOARD.html` 的时间按字符串截断显示，换台机器打开显示的小时数会变。
- **期望现象**：两条都落成 `+08:00`；`check_board` 判定顺序按真实时刻；`BOARD.html` 无论在哪台机器打开都显示 `11:00`（北京时间）。
- **严重度**：P1 —— 看板是每环必跑的流程依赖，时间错会导致 A2 误判与对账失败。
- **修复前后对比**：N/A（无前端变更，用 `tests/test_board.py` 断言替代截图）。

## 5. 契约条款（C1 / C2 / …）

### C1 emit 写入时把时间归一为北京时间（revision: 1）

- **验收方式**：ai
- **前置条件**：`--at` 可解析为 ISO 8601；允许带 `Z`、`+HH:MM`、`-HH:MM`，或省略时区（省略即视为北京时间）。
- **后置条件**：`ledger.jsonl` 落盘事件的 `at` 一律以 `+08:00` 结尾，且表示同一时刻。
- **失败行为**：`--at` 解析失败 → 打印 `emit 被拒绝` + 原因，退出码 1，**不写入任何行**。
- **不变式**：`ledger.jsonl` 中任一行的 `at` 都能被 `datetime.fromisoformat` 解析且偏移为 `+08:00`。
- **修订台账**：rev1（原始）：`emit` 归一为 `+08:00` —— 签约时确立，authority: user

### C2 非 +08:00 的既有事件判红（revision: 1）

- **验收方式**：ai
- **前置条件**：`ledger.jsonl` 中存在 `at` 缺显式时区或偏移不是 `+08:00` 的事件（只可能来自手改或绕过 `emit`）。
- **后置条件**：`check_board.py` 退出码 1，输出含 `时区` 与 `+08:00` 字样并指出行号。
- **失败行为**：无（本条款本身就是失败路径的判定）。
- **不变式**：全库时区口径唯一。
- **修订台账**：rev1（原始）：A2b 升级为时区校验 —— 签约时确立，authority: user

### C3 看板渲染固定北京时间（revision: 1）

- **验收方式**：ai
- **前置条件**：`board.json` 中 `at` / `updated` 为 ISO 8601 且带 `+08:00`。
- **后置条件**：`BOARD.html` 与 `BOARD.md` 中的时间显示为北京时间（`YYYY-MM-DD HH:MM`），与该浏览器的本地时区无关。
- **失败行为**：时间不可解析时原样输出字符串，不抛异常、不显示 `NaN`/`undefined`。
- **不变式**：同一份 `board.json` 在任何时区的机器上生成的结果字节一致。
- **修订台账**：rev1（原始）：`fmt`/`short` 显式 +8 小时换算 —— 签约时确立，authority: user

### C4 时间单调判定按真实时刻（revision: 1）

- **验收方式**：ai
- **前置条件**：事件按追加序写入。
- **后置条件**：相邻两条事件若前者的真实时刻晚于后者，`check_board` 判红并给出 `时间倒序`；若字符串顺序与真实时刻顺序相反但真实时刻有序，则不判红。
- **失败行为**：`at` 缺失时不参与比较（沿用现状）。
- **不变式**：A2 的结论只依赖时刻，不依赖字符串形态。
- **修订台账**：rev1（原始）：沿用 `at_le` 的时刻比较 —— 签约时确立，authority: user

## 6. 验收标准（用户逐条打勾）

- [x] A1 `python -m unittest tests.test_board` 全绿（≥27 条），其中含“UTC 输入归一”“非 +08:00 判红”“渲染固定 11:00”三条新用例。
- [x] A2 仓库里两份 ledger（`docs/board/`、`ship-it/board/example/`）跑 `check_board --strict-style` 仍为 0 错误 0 警告。
- [x] A3 用 `--at 2026-12-04T03:00:00Z` 写一条事件后，`grep` 该行可见 `+08:00`，且 `BOARD.html` 显示 `11:00`。

## 7. 边界与异常

| 场景 | 期望表现 |
|---|---|
| `--at` 写 `Z` 结尾 | 归一并落成 `+08:00`，退出码 0 |
| `--at` 写 `+00:00` / `-05:00` | 归一并落成 `+08:00`，退出码 0 |
| `--at` 省略时区（naive） | 按北京时间理解，落成 `+08:00` |
| `--at 昨天下午` | 拒绝写入，退出码 1 |
| ledger 出现 `+00:00` 的 `at`（手改） | `check_board` 判红，退出码 1 |
| `at` 不可解析（手改） | `check_board` 判红，退出码 1 |
| 时区正确但时间倒序 | 判红 `时间倒序`（与本次改动无关，保持现状） |

## 8. 三问完整性检查 + DoR

- [x] ① 取值范围：`at` = ISO 8601，后缀 ∈ {`+08:00`}（落盘后唯一）；`--at` 输入后缀 ∈ {`Z`, `±HH:MM`, 空}。
- [x] ② 状态流转：`--at 输入` → 解析 → 归一 → 追加；解析失败 → 拒绝（不落盘）。状态机两态，无环。
- [x] ③ 生成逻辑：`at_beijing = parse_at(at).astimezone(BEIJING).isoformat(timespec="seconds")`；渲染 = `new Date(at) + 8h` 后取 UTC 字段。

**DoR 自检**：需求无歧义 ☑、技术可行 ☑、影响面已盘 ☑。

## 9. 核销记录（Step 5 填写）

| 条款 | 用例名 | 用例文件 | 结果 | 路径真实性 |
|---|---|---|---|---|
| C1 | `test_c1_utc_input_normalized_to_beijing` | `tests/test_board.py` | ✅ | 机器：`python -m unittest tests.test_board` 退出码 0 |
| C2 | `test_c2_foreign_offset_in_ledger_is_red` | `tests/test_board.py` | ✅ | 机器：同上，退出码 0 |
| C3 | `test_c3_renders_beijing_time` | `tests/test_board.py` | ✅ | 机器：同上，退出码 0 |
| C4 | `test_mixed_timezone_is_ordered_by_instant` | `tests/test_board.py` | ✅ | 机器：同上，退出码 0 |

- 测试报告：`docs/reviews/2026-12-04-test-report.md`
- 测试证据：`tests/test_board.py` pre/post sha256 相同（`d6c2d092…`），运行窗口 2026-12-04T13:53:16..13:54:14 内未变更
- 核销率：4/4
- 分级回归：核心回归 `python -m tests.run_suite` 全量 157 条 0 失败；轻量冒烟 = 两份 ledger 的 `check_board --strict-style` 均 0 错误 0 警告
