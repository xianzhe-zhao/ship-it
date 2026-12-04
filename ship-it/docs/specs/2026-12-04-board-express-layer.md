---
spec_version: 2
name: 看板表达层（时间线正序 / 环事件详细化 / 待办可关闭 / 时间线看全部）
hash_scope: sections_1_8
spec_revision: 1
created_at: 2026-12-04T14:42:00+08:00
created_by: lead
status: signed
sign_prompt: "刚才的说明可能造成误解：是否要签约？如果需要签约，请发送“签约”两个字才可以；不发送“签约”两个字，我不会开始编码。只发送这两个字，不要加标点、引号或其他内容。 spec：ship-it/docs/specs/2026-12-04-board-express-layer.md；请核对条款与决策。继续/同意/可以/确认/通过/按这个做/没问题/OK 均不算签约；“签约，按这个做”也不算。"
sign_requested_at: 2026-12-04T14:55:00+08:00
signed_by: lead
signed_at: 2026-12-04T14:41:52+08:00
sign_quote: 签约
sign_hash: 0d2ecf228c5947f3adfd980f5ccb3e5f8eba9cd4a563126333f16602a82a5ea7
confirmed_clauses: C1,C2,C3,C4
decisions: 轨道=新增功能(feature); 形态=0 单干(主脑+自测); issue=记录并跟进; 版本=5.4.2; 分支=只提交分支
accept_prompt: ""
accept_requested_at: ""
accepted_by: ""
accepted_at: ""
accept_quote: ""
accept_commit: ""
accepted_items: ""
---

# 2026-12-04 看板表达层（#27 / #28 / #30 / #31）— spec 契约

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
- **后置条件**：时间线里的 `ring` 条目包含环名（如「契约核销」）与状态中文（完成 / 进行中 / 跳过），有 `gate` 时显示门禁名，有 `elapsed` 时显示用时。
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

## 6. 验收标准（用户逐条打勾）

- [ ] A1 `python -m unittest tests.test_board` 全绿（≥38 条），含「正序 / 环详细 / 关闭+依据 / 全量」四条新用例。
- [ ] A2 打开 `docs/board/BOARD.html`：时间线最旧在上、最新在下；`环 5` 那条显示成「环 5 契约核销 → 完成（门禁 check_spec verify，用时 6m…）」。
- [ ] A3 跑 `ledger.py status` 后看板「待办与阻塞」里不再有已关闭项（B-5、K-1 关闭后转「已完成」区）。
- [ ] A4 `check_board.py --root . --strict-style` 与 `--root ship-it/board/example` 均 0 错误 0 警告。
- [ ] A5 版本号升到 `5.4.2` 且三处一致（`SKILL.md` frontmatter / `ship-it/CHANGELOG.md` / 根 `CHANGELOG.md`）。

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
| C1 | 待测 | `tests/test_board.py` | 待测 | 机器：待跑 |
| C2 | 待测 | `tests/test_board.py` | 待测 | 机器：待跑 |
| C3 | 待测 | `tests/test_board.py` | 待测 | 机器：待跑 |
| C4 | 待测 | `tests/test_board.py` | 待测 | 机器：待跑 |

- 测试报告：`docs/reviews/2026-12-05-test-report.md`
- 核销率：0/4（Step 5 回填）
- 分级回归：待跑
