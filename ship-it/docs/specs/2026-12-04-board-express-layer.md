---
spec_version: 3
name: 看板表达层（时间线正序 / 环事件详细化 / 待办可关闭 / 时间线看全部）
hash_scope: sections_1_8_a_normalized
spec_revision: 1
created_at: 2026-12-04T14:42:00+08:00
created_by: lead
status: accepted
sign_prompt: "刚才的说明可能造成误解：是否要签约？如果需要签约，请发送“签约”两个字才可以；不发送“签约”两个字，我不会开始编码。只发送这两个字，不要加标点、引号或其他内容。 spec：ship-it/docs/specs/2026-12-04-board-express-layer.md；请核对条款与决策。继续/同意/可以/确认/通过/按这个做/没问题/OK 均不算签约；“签约，按这个做”也不算。"
sign_requested_at: 2026-12-04T15:19:59+08:00
signed_by: lead
signed_at: 2026-12-04T15:19:59+08:00
sign_quote: 签约
sign_hash: 8497c1d5f96a971f89ec4f8311544d25d6a2b3bd1c90f55a12a4c393e098fca8
confirmed_clauses: C1,C2,C3,C4,C5,C6,C7,C8,C9,C10
decisions: "轨道=新增功能(feature); 形态=0 单干(主脑+自测); issue=记录并跟进; 版本=5.4.2; 范围=9 条(#27/#28/#29/#30/#31/#36/#37/#38/#39); 定稿判定=gstack 五问+范围锁定+草稿复核; C10 显示=已完成 N/9 + 当前第 M 步; 分支=只提交分支不建 PR"
accept_prompt: "刚才的说明可能造成误解：是否需要验收？如果需要验收，请发送“验收”两个字才可以；不发送“验收”两个字，我不会进入 PR。只发送这两个字，不要加标点、引号或其他内容。 请按 A1–A10 验收。没问题/测试通过/提交 PR/发吧/可以/同意 均不算验收；“验收，可以发”也不算。"
accept_requested_at: 2026-12-04T15:29:55+08:00
accepted_by: lead
accepted_at: 2026-12-04T15:29:55+08:00
accept_quote: 验收
accept_commit: 97023b80f67c45180882e4ce7e5b736acee7f434
accepted_items: A1,A2,A3,A4,A5,A6,A7,A8,A9,A10
---

# 2026-12-04 看板表达层与流程规则（#27 / #28 / #29 / #30 / #31 / #36 / #37 / #38 / #39）— spec 契约

> 本文件是本次需求的唯一事实来源。
> 签约唯一判定：用户消息 `strip()` 后**严格等于“签约”**；验收唯一判定：**严格等于“验收”**。
> 方案分析产出物：`docs/reviews/2026-12-04-board-express-layer-analysis.html`

## 1. 背景与目标（what & why）

看板能记录 9 步与门禁，但**读起来不好用**：时间线方向反着（最新在上）、环事件只有「环 5 → done」、
已解决的待办与阻塞一直挂着、时间线只给最近 20 条看不到历史。
目标：把这四件事修好，让看板成为「一眼能读懂当前状态」的界面，而不是只能证明「动作发生过」的日志。

### 需求澄清记录（Step 1 产出，签约时展示给用户确认）

- **方案分析产出物**：`docs/reviews/2026-12-04-board-express-layer-analysis.html`（4 个决策点的决策树 / 选项 / 推荐 / 理由）。
- **原始需求**（用户原话）：
  1. 「事件时间线是从下往上写的时间顺序。我要求从上往下的时间线进行书写并展示。」
  2. 「13:56 ring 环 5 → done 这个显示的太笼统了。能不能详细一点。」
  3. 「已经解决的记得关闭 issue。」→ 对应看板侧「已解决的待办/阻塞要能关掉」。
  4. 「概览时间线只显示最近 20 条，历史看不到」（由主脑盘点提出，用户确认纳入本轮）。
- **优化后需求**：看板表达层四项改造 —— ①时间线固定时间正序（最旧在上）；②环事件渲染带环名 / 门禁 / 用时 / 备注；
  ③待办与阻塞支持 `done` / `resolved` 关闭，且关闭必须带依据；④概览时间线给全量数据 + 默认折叠、可展开。
- **优化说明**：把「关闭 issue」这句项目管理诉求，翻译成看板数据模型里的「待办/阻塞可关闭」；
  并把四条按同一子系统（渲染 + 派生）打包成一个契约，避免四次签约与验收。
- **用户问答（分轮决策清单）**：
  - **R1**：查验 现有渲染与派生代码（`gen-board.mjs` 的 `timeline` / `recent` 切片、`ledger.py` 的 `events[-20:]`、`backlog`/`block` 无状态字段）→
    据此提问：轨道用哪条、执行形态、issue 是否记录跟进、版本号怎么升 → 用户答：`feature`（中文：新增功能）、
    `记录并跟进`、版本**5.4.2**（5.4 小版本线内递增）；形态用户未明确，主脑按推荐取 `0 单干` 并在此列明，用户可否决。
- **用户约束（裁判员规则源）**：只提交分支不合并 main；不改 9 步流程语义；样式只有一套（Ant Design）不另选；
  样式检查不在单子里判断；时间线固定从上到下。见 `docs/reviews/2026-12-04-board-standards.md`。
- **决策展示记录**：轨道 / 形态 / issue 三项目标已在对话中列表展示并附推荐，用户逐项回复（版本号 5.4.2、issue 记录并跟进）；
  形态一项用户回复不明确（原文「档案」），主脑按推荐取单干并在 R1 写明，**签约时请一并确认**。
- **范围清单（9 条，标题必须与之一致）**：#27 时间线正序 ｜ #28 环事件详细化 ｜ #29 决策包三项 ｜ #30 待办可关闭 ｜ #31 时间线全量折叠 ｜ #36 文件卡片交付 ｜ #37 签约提醒时机 ｜ #38 分轮追问 + 选择器 ｜ #39 需求定稿判定。
- **R 轮追问记录（选择器提问，详见 `docs/reviews/2026-12-04-r1-clarification.md`）**：
  - **R1**：查验 `gen-board.mjs` 的 `timeline` / `ledger.py` 的 `events[-20:]` 与 backlog/block 派生 / `SKILL.md` 签约提醒措辞 / `check_spec` draft 校验项 →
    据此提问 3 项（版本号 / 需求定稿判定 / 本轮范围）→ 用户答：**5.4.2** ｜ **gstack 那套定稿判定** ｜ **9 条全做**。
  - **R2**：查验 `gen-board.mjs` 已完成区与折叠实现 → 据此提问 4 项（已完成区显示 / 默认折叠条数 / 长备注渲染 / Phase 1 五问是否认可）→
    用户答：**独立「已完成」区** ｜ **固定 20 条** ｜ **截断 40 字 + 悬停看全文** ｜ **五问认可**。
- **Phase 1 五问（gstack 口径，用户已认可）**：①谁受影响＝看板读者（用户本人 + 接手人）；②现状＝时间线反序、环事件笼统、已解决项仍挂待办、只显示 20 条、交付靠截图/路径；
  ③期望＝正序、详细、可关闭、全量折叠、文件卡片交付；④为什么现在＝每轮读板要倒着找，已解决项让板不可信；⑤怎么算完成＝A1–A9 可验证（用例 + 肉眼）。

- **决策包（本轮开始前确认，2026-12-04）**：轨道 `新增功能（feature）` ｜ 形态 `0 单干（主脑+自测）` ｜ issue `记录并跟进`。三项已在对话中列表展示并附推荐，用户逐项确认（轨道 feature、issue 记录并跟进、版本 5.4.2）；形态用户回复不明确，主脑按推荐取单干并在 R1 写明，用户可拒签。
- **四零件清晰度自评**（C10）：角色 高（看板维护者）、任务 高（4 项渲染/派生改造）、背景 高（用户实际读板受阻）、要求 高（4 条可机器断言）。

## 2. 方案自审（怎么做）

- **复用盘点**：实查 `ship-it/board/` 四个文件与 34 条用例 —— `gen-board.mjs`（`fmt` / `short` / `timeline` / `recent.map`、各视图渲染）、
  `ledger.py`（`derive`、`recent[-20:]`、`backlog`/`block` 派生、9 类事件校验）、`check_board.py`（A/B/C 三层）、`tests/test_board.py`。
  无现成「折叠视图」「关闭状态」能力。
- **决策**：**B 扩展** —— 在现有事件模型上加一个 `state` 字段、在渲染层加折叠与分区，不改事件类型数量、不改 `board.schema.json` 的既有字段语义；
  放弃了 C（新增 `close` 事件类型 + 独立视图页）的解耦收益，代价是「同 id 后写胜」的覆盖语义需要文档写清。
- **影响面**：页面 无（看板是产物）；接口/调用方 `derive` 输出结构（新增 `backlog_closed` / `blocks_closed` 两个数组，旧字段不动）；
  表/字段 无；配置/缓存 无。影响面分析用 `grep`（无 ast-grep/LSP），精度有限。
- **入口清单**：无 UI 变更。
- **兼容性**：既有 ledger 无 `state` 字段 → 视为未关闭，行为不变；`recent` 由 20 条改全量属输出扩容，消费方（`gen-board.mjs`）同步改，向后兼容。
- **成本预算**：无（无 LLM / 付费 API）。
- **安全增量**：自上次周期审查（2026-12-04）无新增依赖、无新外部输入面。
- **测试策略**：`tests/test_board.py` 新增 4 条（正序 / 环详细 / 关闭 / 全量），34 → 38 条；回归 = 全量 159 条 + 两份 ledger 的 `check_board --strict-style`；
  另加体积实测（造 200 条事件看 HTML 大小）。
- **前端演示**（C3）：N/A（无 UI 变更）。
- **变更涉及的文件清单**（C12）：`ship-it/board/gen-board.mjs`、`ship-it/board/ledger.py`、`ship-it/board/check_board.py`、
  `tests/test_board.py`、`ship-it/board/README.md`、`ship-it/SKILL.md`（版本号）、`ship-it/CHANGELOG.md`、`CHANGELOG.md`、
  `docs/board/*`（重生成）、`docs/reviews/2026-12-04-*`、`ship-it/docs/specs/2026-12-04-board-express-layer.md`、`tmp/test-conn.txt`（删除）。
- **降级声明**（C13）：无 ast-grep/LSP（影响面用 grep）；无 Playwright（渲染用「生成 HTML 后断言文本」替代，不测视觉）；无 CI/CD 部署（单系统形态）。
- **执行形态/角色矩阵**：形态 **0 单干**（主脑 + 自测）。理由：改动集中在看板两个文件，无接口/数据表/权限变更，用例可机器验证。
  **用户可否决**：若要团队模式（代码安全员 / 监察员 / 裁判员 / 测试员 + `check_roles` 闸门），签约前说一声，我改形态重跑本节。
- **闸门**：`check_spec --stage draft|spec|verify|accept`；`check_docs` / `check_text` / `check_board` 退出码 0。

**流程规则（P1..Pn）**：

- **P1** 本次只改看板表达层与版本号，不动 9 步流程语义、不改 `board.schema.json` 既有字段语义。
- **P2** `docs/board/` 下产物一律重生成，不手改。
- **P3** 顺手清理：删除被跟踪的 `tmp/test-conn.txt`；`docs/reviews/2026-12-04-pr-body.md` 改为两段式口径（首轮直提 / 时区契约已走完 9 步）。
- **P7** 本轮流程按 C7–C9 执行，并同步写进 `SKILL.md` Step 1（五问 / 范围 / 草稿复核 / 选择器追问）与 Step 2（提醒时机与次数）。
- **P6** 决策包每轮重问、不沿用上一轮；三项写进 spec §1 与 `docs/board/config.json`，看板顶部可见。
- **P5** 本轮的呈现方式按 C5 执行：可点击文件卡片；禁止截图代替、禁止起本地服务。
- **P4** 签约汇报与验收汇报必须同时呈现三件：①方案分析产出物（docs/reviews/*-analysis.html）②契约（本 spec）③看板（docs/board/BOARD.html，且展示前已 config --spec 锁本轮契约 + derive）。缺任一件 = 汇报不合格，用户可拒签；看板与 spec 状态不一致时先修再请签。

## 3. 技术蓝图

- **前端**：**无变更**（`gen-board.mjs` 是产物生成器，不是页面/组件/样式）。改动限于渲染函数：`timeline` 去掉 `.reverse()` 并改用详细渲染；
  `recent` 改为全量 + 首屏折叠；新增「已完成」分区。
- **后端**：`ledger.py` 支持 `emit backlog|block --state done|resolved`；`derive` 输出 `backlog_closed` / `blocks_closed` 并把 `recent` 改为全量；
  `check_board.py` B 层新增「关闭必须有依据」（同 id 的 `decision` 或 `gate`）。
- **数据库**：无变更。
- **环境依赖**：无新增依赖（Python 标准库 + 内建 JS）。

## 4. 非目标（out of scope）

- 不做：新增独立「全部事件」视图页（用折叠展开实现）。
- 不做：把 `board.json` 拆成分片或引入前端框架。
- 不做：修 #29（Step 1 决策包进流程）、#23（拆 skill）、#35（gstack 整合）。
- 不做：看板视觉改版（风格只有一套，不重选）。

## 变更类型（5 轨道）

**新增功能（feature）**。

### 缺陷部分的复现契约（#27，C4 借用 bug 轨道做法）

- **复现步骤**：1) 跑 `node ship-it/board/gen-board.mjs`；2) 打开 `docs/board/BOARD.html`；3) 看「事件时间线」区。
- **当前现象**：最新事件在最上面，最早的在最下面（渲染前对 `recent` 做了 `.slice().reverse()`）。
- **期望现象**：最旧在上、最新在下，与阅读顺序一致。
- **严重度**：P1 —— 看板是每环必读的状态界面，方向反了每次读都要倒着找。
- **修复前后对比**：N/A（无前端页面），用 `tests/test_board.py` 的时间顺序断言替代截图。

## 5. 契约条款（C1 / C2 / …）

### C1 事件时间线按时间正序渲染（revision: 1）

- **验收方式**：ai
- **前置条件**：`board.json` 的 `recent` 按追加序排列（时间单调）。
- **后置条件**：`BOARD.html` 中「事件时间线」的第一条事件时间 **≤** 最后一条事件时间；最新一条仍在同一区块内可见。
- **失败行为**：`recent` 为空时不渲染时间线区块，不报错。
- **不变式**：时间线顺序 = 追加顺序 = 时间顺序，三者一致。
- **修订台账**：rev1（原始）：去掉 reverse，改时间正序 —— 签约时确立，authority: user

### C2 环事件渲染带环名 / 门禁 / 用时 / 备注（revision: 1）

- **验收方式**：ai
- **前置条件**：`ring` 事件可带 `gate` / `elapsed` / `note`；环名取 `rings[id].name`。
- **后置条件**：时间线里的 `ring` 条目包含环名（如「契约核销」）与状态中文（完成 / 进行中 / 跳过），有 `gate` 时显示门禁名，有 `elapsed` 时显示用时；`note` 超过 40 字时显示前 40 字 + `…`，全文放在 `title` 属性里悬停可看。
- **失败行为**：字段缺失时降级显示（只显示环名 + 状态），不得出现 `undefined` / `null`。
- **不变式**：任一 `ring` 条目至少含「环号 + 环名」两部分。
- **修订台账**：rev1（原始）：详细化渲染 —— 签约时确立，authority: user

### C3 待办与阻塞可关闭，且关闭必须有依据（revision: 1）

- **验收方式**：ai
- **前置条件**：同一 `id` 可多条事件，后写覆盖前写；关闭状态取值 `done`（backlog）/ `resolved`（block）。
- **后置条件**：已关闭项不出现在「待办与阻塞」区，出现在「已完成」区或带删除线；`board.json` 新增 `backlog_closed` / `blocks_closed` 两个数组，旧字段仍在。
- **失败行为**：关闭事件缺少依据（同 id 的 `decision` 或 `exit=0` 的 `gate`）时，`check_board` 退出码 1 并指出来源；`emit` 对非法 `--state` 拒绝写入（退出码 1）。
- **不变式**：任一被关闭项都能追到一条依据事件。
- **修订台账**：rev1（原始）：state 字段 + 依据校验 —— 签约时确立，authority: user

### C4 时间线数据给全量，首屏折叠可展开（revision: 1）

- **验收方式**：ai
- **前置条件**：`board.json` 的 `recent` 包含全部事件（不再截断 20 条）。
- **后置条件**：`BOARD.html` 里存在最近 20 条之外的更早事件条目（可用事件总数校验）；页面默认只展开最近 20 条，提供「展开全部」控件，展开后全部可见。
- **失败行为**：事件数为 0 时只显示空态，不报错；事件数 ≤ 20 时不显示「展开全部」控件。
- **不变式**：`board.json.recent.length == stats.events`。
- **修订台账**：rev1（原始）：全量 + 折叠 —— 签约时确立，authority: user

### C5 签约与验收汇报用可点击文件卡片交付（revision: 1）

- **验收方式**：ai + human
- **前置条件**：本轮 spec 已 config --spec 锁到看板并 derive 过，BOARD.html 与分析页均为本轮重新生成的产物。
- **后置条件**：签约汇报与验收汇报必须给出三件**可点击的文件卡片**（GUI 内点击可右侧预览，或用默认应用打开）：①看板 BOARD.html ②方案分析产出物 *-analysis.html ③契约 spec。卡片必须指向已重生成的文件，不含本地服务地址。
- **失败行为**：只给截图、只给不可点击的纯文本路径、指向未重生成的旧文件、或用「起本地 HTTP 服务发链接」代替卡片 → 汇报不合格，用户可拒签/拒验。
- **不变式**：**不起任何本地服务**；静态 HTML 重生成即更新（同一路径内容自动变新，卡片重新点击即最新）；产物路径跨会话稳定。
- **修订台账**：
  - rev1（原始）：可点击实时链接（本地静态服务）—— 2026-12-04 签约前，authority: user
  - rev2（当前）：改为**可点击文件卡片**，禁止起服务、禁止截图 —— 原因：用户要求「像文件卡片一样点了能右侧展示/默认应用打开，不要起服务」，authority: user

### C6 每轮开始先确认决策包三项，并写进契约与看板（revision: 1）

- **验收方式**：ai + human
- **前置条件**：每轮流程开始（含首次使用该 skill）。
- **后置条件**：①`spec` §1 写「决策包」三项（轨道 / 形态 / issue 口径）；②`docs/board/config.json` 记 `track` / `mode` / `issue`；
  ③看板顶部显示「轨道 … ｜ 形态 … ｜ issue …」徽标；④`check_spec --stage draft` 对 `spec_version >= 3` 的 spec 校验三项齐全且取值合法。
- **失败行为**：缺项或取值非法 → draft 判红；**issue 口径选「不记录」属合法结果，不得因此判红**；选了「记录并跟进」但收尾未回填证据/未关闭 issue → 验收时可拒。
- **不变式**：决策包随本轮 spec 走，每轮重问，不沿用上一轮结论。
- **修订台账**：rev1（原始）：决策包 3 项 + 写入契约与看板 —— 签约时确立，authority: user

### C7 需求定稿按「五问 + 范围锁定 + 草稿复核」判定（revision: 1）

- **验收方式**：human
- **前置条件**：Step 1 澄清进行中。
- **后置条件**：需求定稿必须依次满足 ①Phase 1 五问全部能答（谁受影响 / 现状 / 期望 / 为什么现在 / 怎么算完成）；
  ②范围锁定（做什么、不做什么、最小版本、失败与回滚）经用户确认；③**草稿复核**：把 spec 摘要与条款摆给用户，问「这准确吗？我哪里理解错了？」，
  用户明确认可后才算定稿。三样齐了才允许进入「请签约」环节。
- **失败行为**：任一步未完成就落 spec 或提醒签约 → 流程不合格；用户提出修改 → 回到对应步骤重来，不得在未确认的假设上继续。
- **不变式**：定稿判定只由用户确认草稿产生，机器检查（draft 闸门）只做质量门，不替代定稿。
- **修订台账**：rev1（原始）：采用 gstack 五问 + 范围锁定 + 草稿复核 —— 签约时确立，authority: user

### C8 签约提醒只在定稿后发一次（revision: 1）

- **验收方式**：ai + human
- **前置条件**：C7 的三步已完成，且本轮尚未提醒过签约。
- **后置条件**：签约提醒在本轮**只出现一次**，且出现在需求定稿与 `check_spec --stage draft` 绿之后；未定稿时最多说「后面会请你签约」，不贴正式提醒模板。
- **失败行为**：定稿前贴正式提醒、或一轮内提醒多次 → 流程不合格（列为回归项，写进 SKILL.md Step 2）。
- **不变式**：提醒次数 ≤ 1 / 轮；提醒措辞必须含 `SKILL.md` 规定的关键词。
- **修订台账**：rev1（原始）：提醒时机与次数 —— 签约时确立，authority: user

### C9 追问必须分轮且用选择器（revision: 1）

- **验收方式**：ai + human
- **前置条件**：需要向用户澄清时。
- **后置条件**：①至少 1 轮追问（无疑问也写「R1：查验 X → 无需追问」）；②每轮 3–5 个问题、编号、歧义最大者在前；
  ③**用选择器提问**（DSH `ask_user_question`），每问 2–4 个选项、推荐项排第一并标「（推荐）」、保留「另有要求/有遗漏」自由输入；
  ④每轮记录「查验 → 据此提问 → 用户答」，写入 spec §1。
- **失败行为**：一次抛完所有问题、用聊天表格让用户手打、无 R 轮记录 → 视为澄清未完成，不得进 Step 2；宿主无选择器时降级为「编号选项 + 回编号」并注明降级。
- **不变式**：每轮问题数 ≤ 5；未答项必须显式列出，不得默认。
- **修订台账**：rev1（原始）：分轮 + 选择器 + 记录 —— 签约时确立，authority: user

### C10 概览「进度」与「当前步」必须语义一致（revision: 1）

- **验收方式**：ai
- **前置条件**：`rings` 中至少 1 个环为 done/skip。
- **后置条件**：概览的进度卡同时给出「已完成 N / 9 步」与「当前第 M 步（名称）」两个数，且满足：M = N+1 或 M = N（当第 N 步仍为 active 时）；
  不得出现「Step 2」与「1/9 步」并排却不解释的情况（真实翻车：用户看到 Step 2 / 1-9 认为是 bug）。
- **失败行为**：N 与 M 不自洽（如 N=1、M=5）→ 渲染时以 rings 重算并在卡片里标出冲突，不得静默显示。
- **不变式**：进度卡的分子只数 done/skip；当前步由 rings 的 active 或「最后一个 done 的下一步」推出。
- **修订台账**：rev1（原始）：进度与当前步并列显示且语义解释 —— 签约时确立，authority: user

## 6. 验收标准（用户逐条打勾）

- [x] A1 `python -m unittest tests.test_board` 全绿（≥38 条），含「正序 / 环详细 / 关闭+依据 / 全量」四条新用例。
- [x] A2 打开 `docs/board/BOARD.html`：时间线最旧在上、最新在下；`环 5` 那条显示成「环 5 契约核销 → 完成（门禁 check_spec verify，用时 6m…）」。
- [x] A3 跑 `ledger.py status` 后看板「待办与阻塞」里不再有已关闭项（B-5、K-1 关闭后转「已完成」区）。
- [x] A4 `check_board.py --root . --strict-style` 与 `--root ship-it/board/example` 均 0 错误 0 警告。
- [x] A5 版本号升到 `5.4.2` 且三处一致（`SKILL.md` frontmatter / `ship-it/CHANGELOG.md` / 根 `CHANGELOG.md`）。
- [x] A6 汇报给的是**可点击文件卡片**（看板 / 分析页 / 契约三件），点击可预览或默认应用打开；未起本地服务、未用截图；SKILL.md Step 2 与 Step 6 已写入该规则。
- [x] A7 决策包三项同时出现在 spec §1、`docs/board/config.json`、看板顶部徽标；`check_spec --stage draft` 绿（`spec_version: 3`）。
- [x] A8 需求定稿三步齐（五问 / 范围锁定 / 草稿复核）且签约提醒本轮只出现一次。
- [x] A9 本轮追问均为选择器提问，R1/R2 记录完整（见 `docs/reviews/2026-12-04-r1-clarification.md`）。
- [x] A10 概览进度卡同时显示「已完成 N / 9」与「当前第 M 步」，且 M ∈ {N, N+1}。

## 7. 边界与异常

| 场景 | 期望表现 |
|---|---|
| 关闭一个不存在的 id | `emit` 拒绝（退出码 1），提示该 id 尚未登记 |
| 同一 id 关闭两次 | 后写覆盖，不报错；`check_board` 只认最后一次状态 |
| 关闭无依据 | `check_board` 判红，指出缺依据的 id |
| 事件数 0 | 时间线显示空态，不显示折叠控件 |
| 事件数 ≤ 20 | 不显示「展开全部」控件 |
| 事件数 200 | 全量写入 HTML；体积实测记录进测试报告 |
| `note` 含换行/引号 | 渲染转义，不破坏 HTML 结构 |
| 旧 ledger 无 `state` 字段 | 视为未关闭，行为与改前一致 |

## 8. 三问完整性检查 + DoR

- [x] ① 取值范围：`state` ∈ {`open`(默认), `done`, `resolved`}；`recent` 长度 = `stats.events`；环条目字段组合可枚举（有/无 gate × 有/无 elapsed）。
- [x] ② 状态流转：待办/阻塞 `open → done|resolved`（后写覆盖）；时间线渲染无状态，仅排序。
- [x] ③ 生成逻辑：`timeline = recent.map(renderEvent).join('')`（正序）；`closed = items.filter(x => x.state in {done,resolved})`。

**DoR 自检**：需求无歧义 ☑、技术可行 ☑、影响面已盘 ☑。

## 9. 核销记录（Step 5 填写）

| 条款 | 用例名 | 用例文件 | 结果 | 路径真实性 |
|---|---|---|---|---|
| C1 | `test_c1_timeline_is_ascending` | `tests/test_board.py` | ✅ | 机器：`python -m unittest tests.test_board` 退出码 0 |
| C2 | `test_c2_ring_event_shows_name_and_detail` | `tests/test_board.py` | ✅ | 机器：`python -m unittest tests.test_board` 退出码 0 |
| C3 | `test_c3_closed_moves_to_closed_bucket` | `tests/test_board.py` | ✅ | 机器：`python -m unittest tests.test_board` 退出码 0 |
| C4 | `test_c4_all_events_present_with_toggle` | `tests/test_board.py` | ✅ | 机器：`python -m unittest tests.test_board` 退出码 0 |
| C5 | `test_c5_file_card_delivery` | `tests/test_board.py` | ✅ | 机器：`python -m unittest tests.test_board` 退出码 0 |
| C6 | `test_config_writes_meta` | `tests/test_board.py` | ✅ | 机器：`python -m unittest tests.test_board` 退出码 0 |
| C7 | `test_c7_dor_is_defined_and_recorded` | `tests/test_board.py` | ✅ | 机器：`python -m unittest tests.test_board` 退出码 0 |
| C8 | `test_c8_reminder_once_rule` | `tests/test_board.py` | ✅ | 机器：`python -m unittest tests.test_board` 退出码 0 |
| C9 | `test_c9_selector_questioning` | `tests/test_board.py` | ✅ | 机器：`python -m unittest tests.test_board` 退出码 0 |
| C10 | `test_c10_progress_matches_current_step` | `tests/test_board.py` | ✅ | 机器：`python -m unittest tests.test_board` 退出码 0 |

- 测试报告：`docs/reviews/2026-12-04-test-report-board-express.md`
- 测试证据：`tests/test_board.py` pre/post sha256 相同（`4c9c29dce314…`），运行窗口内未变更
- 核销率：10/10
- 分级回归：核心回归全量 173 条 0 失败；轻量冒烟 = 两份 ledger 的 `check_board --strict-style` 均 0 错误 0 警告
