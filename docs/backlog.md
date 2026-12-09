# Backlog（无关新项 / 暂缓项）

> 规则见 SKILL.md Step 2「中途变更三分流」：无关新项记在这里，当前契约完成后另开 spec 独立走 9 步。
> 格式：时间 / 描述 / 严重度 / 来源 / 状态。

## 2026-12-04 · 每轮流程开始先问清「轨道 / 形态 / issue 记录」（B-8）

- **状态**：待开契约 ｜ **严重度**：P1 ｜ **Issue**：[#29](https://github.com/xianzhe-zhao/ship-it/issues/29)
- **问题**：轨道与执行形态现在 Step 2 才在 spec §2 出现，用户签约时才看到；issue 要不要记更是从没问过。
- **要求**：**每轮流程开始（含首次使用）把 3 项一起摆出来问，带推荐，用户确认后再往下走。**
- **决策包（3 项）**：

| # | 决策点 | 取值 | 推荐 |
|---|---|---|---|
| D1 | 变更轨道 | feature / bug / refactor / perf / framework | 按改动性质 |
| D2 | 执行形态 | 0 单干 / 1 小改 / 2 中改 / 3 大改高风险 | 按文件数 + 是否动接口/数据/UI |
| D3 | issue 记录 | 不记录 / 只记录 / 记录并跟进 | 记录并跟进 |

- **不设「口径」格**：口径类问题分两条通道——已有既定规范的（风格、样式检查、时间线方向、时区）见
  docs/reviews/2026-12-04-board-standards.md，单子只引用；规范没覆盖且影响验收的，写进 Step 2 的 C 条款签约确认。
- **三条约束**：① 每轮都问，不沿用上一轮答案；② **D3 不进闸门**（选「不记录」也合法）；③ 选「记录并跟进」就按 issue 号回填证据并在完成时手动关闭。
- **用户原话（2026-12-04）**：「看板样式不用想，就留一个风格」「样式检查在生成看板时就已经确定」「时间线不用考虑，就要从上到下」。

## 2026-12-04 · 看板事件时间线顺序反了（应从上往下 = 时间正序）

- **状态**：待开契约（当前 timezone 契约收尾后另开 spec）
- **严重度**：P1
- **来源**：2026-12-04 用户验收前提出
- **描述**：`gen-board.mjs` 的 `timeline` 对 `recent` 做了 `.slice().reverse()`，最新事件排在最上面；
  用户要求「从上往下按时间顺序书写并展示」，即最旧在上、最新在下。
- **影响**：只看概览视图时，时间轴读起来跟正文相反，判断「现在在做什么」需要从下往上找。
- **修复方向**：去掉 `.reverse()`；同步检查 `.tl` 的 CSS 是否需要调整间距/滚动锚点（最新在底部时是否要自动滚到底）。
- **Issue**：[#27](https://github.com/xianzhe-zhao/ship-it/issues/27)

## 2026-12-04 · 环事件在时间线里太笼统（`环 5 → done`）

- **状态**：待开契约
- **严重度**：P2
- **来源**：同上
- **描述**：`ring` 事件的渲染只有 `环 ${id} → ${state}`，看不出环名、门禁、用时、备注——
  例如 `13:56 RING 环 5 → done`，读的人不知道第 5 环叫什么、靠哪道闸门过的。
- **修复方向**：渲染成「环 5 契约核销 → 完成（门禁 check_spec verify，用时 6m，备注…）」，
  字段取自事件的 `gate` / `elapsed` / `note` 与 `rings[id].name`；缺字段时降级显示不报错。
- **Issue**：[#28](https://github.com/xianzhe-zhao/ship-it/issues/28)

## 2026-12-04 · 把 /ship-it 拆成 skill 集合（插件化管理）

- **状态**：暂缓（用户明确「先不要动 /ship-it 的流程」）
- **严重度**：P2
- **来源**：2026-12-04 与用户讨论「ship-it 定流程 + 按情况派 gstack 技能」
- **描述**：现状是一个 389 行的单 skill 承载 9 步；拆分方向是「入口 skill 定流程与闸门，环节 skill 各管一段」，
  以集合（插件）方式安装、单独版本化。
- **为什么先不动**：拆分会改流程口径（环边界、闸门归属、行数上限），必须先有 spec + 用户签约；
  当前优先补流程缺失项（看板），不做结构手术。
- **前置条件**：`tests/test_board.py` 绿（看板是拆分后各环节共享的状态源，先保证它稳定）。
- **Issue**：[#23](https://github.com/xianzhe-zhao/ship-it/issues/23)

## 2026-12-04 · 看板嵌进 DSH（插件 / 可视化）

- **状态**：暂缓
- **严重度**：P3
- **来源**：同上；用户「不要插件可视化了。后面可以加一个插件的设计」
- **描述**：把 `BOARD.html` 换成 DSH 面板（读 `board.json` 渲染），省掉手动开文件。
- **为什么先不做**：插件要跟着 DSH 版本走，先让 `board.json` 契约（`board.schema.json`）稳住，
  面板只是它的一个消费者。
- **Issue**：[#24](https://github.com/xianzhe-zhao/ship-it/issues/24)

## 2026-12-04 · 设计规范 hub（living-styleguide）

- **状态**：暂缓（等 hub 仓库可访问）
- **严重度**：P1
- **来源**：2026-12-04 与用户讨论看板样式时提出
- **描述**：把「长什么样」这类知识从 ship-it 抽到独立仓库 `xianzhe-zhao/living-styleguide`，ship-it 只做消费者。
  - hub 出资产（tokens / components / boards / dist），不出流程；9 步、闸门、核销仍归 ship-it。
  - ship-it 侧用「快照 + 锁」引用：`board/style/hub.json` 记 `{repo, ref, css_sha256}`，`board/style/board.css` 为同步副本；`check_board` 校验副本指纹与 hub.json 一致。
  - 迁移顺序：H0 建骨架并搬资产 → H1 加 `dist/` 与 manifest → H2 ship-it 改为同步 + 锁 → H3 公开发布（GitHub Pages）。
- **当前阻塞**：`living-styleguide` 仓库 API 返回 404（私有），本机无 GitHub 凭据；`github.com:443` 不可达，需走 `api.github.com` / `codeload` 通道。
- **已完成的前置**：看板样式已锁定为 Ant Design 一套（`ship-it/board/board.css` + `design.lock.json`），参考链接记在 `board/DESIGN.md` 第 10 节。
- **Issue**：[#25](https://github.com/xianzhe-zhao/ship-it/issues/25)
- **下一步（拿到访问后）**：先搬 `board.css` / `DESIGN.md` / 20 套主题生成器，再按 H1–H3 推进。

## 2026-12-04 · 看板待办与阻塞无法关闭（B-9）

- **状态**：待开契约 ｜ **严重度**：P1 ｜ **Issue**：[#30](https://github.com/xianzhe-zhao/ship-it/issues/30)
- **现象**：B-5（时间口径）已由 D-008 解决并实现、K-1（推送阻断）已恢复，但看板仍把它们当未完成。
- **修法**：emit backlog --id B-5 --state done（block 加 --state resolved）；derive 折叠到「已完成」；check 校验关闭必须有依据。

## 2026-12-04 · 概览时间线只显示最近 20 条（B-10）

- **状态**：待开契约 ｜ **严重度**：P2 ｜ **Issue**：[#31](https://github.com/xianzhe-zhao/ship-it/issues/31)
- **现象**：
最近固定 events[-20:]；已有 53 条事件，前 33 条在 HTML 里不存在。
- **修法**：三选一——全量 + 分页 / 按环折叠 / 最近 N 条 + 「查看全部」。

## 2026-12-04 · PR 描述过期（B-11）

- **状态**：待开契约 ｜ **严重度**：P2 ｜ **Issue**：[#32](https://github.com/xianzhe-zhao/ship-it/issues/32)
- **现象**：docs/reviews/2026-12-04-pr-body.md 仍写「未经 9 步流程」「版本号未 bump」，而时间口径契约已走完 9 步。
- **修法**：改成两段式（首轮直提 / 时区契约已走完），附 sign_hash 与 accept_commit。

## 2026-12-04 · 仓库跟踪了垃圾文件 tmp/test-conn.txt（B-12）

- **状态**：待开契约 ｜ **严重度**：P3 ｜ **Issue**：[#33](https://github.com/xianzhe-zhao/ship-it/issues/33)
- **现象**：git ls-files tmp 有该文件，而 .gitignore 已忽略 	mp/。
- **修法**：git rm --cached，复查同类遗留。

## 2026-12-04 · 版本号仍 5.4.1（K-2，按决策保留）

- **状态**：保留 ｜ **严重度**：P2 ｜ **Issue**：[#34](https://github.com/xianzhe-zhao/ship-it/issues/34)
- **说明**：决策 D-007 要求走完流程再升；下次契约收尾时按 minor 升 5.5.0 并三处同步。

## 2026-12-04 · ship-it × gstack 整合（B-13）

- **状态**：待开契约 ｜ **严重度**：P2 ｜ **Issue**：[#35](https://github.com/xianzhe-zhao/ship-it/issues/35)
- **结论**：gstack 是「router + 56 个子技能」的**技能集合**（扁平装 ~/.claude/skills，sections/ 按需加载），不是单个 skill。
- **分工**：流程 / 闸门 / 看板归 ship-it；具体手艺（写 spec、审查、安全审、QA、复盘）按环派 gstack 子技能，产物落 docs/reviews/ 由闸门校验。
- **红线**：gstack 技能不得改 spec、不得写 docs/board/、不得自己合并 PR；**禁用 gstack 的 /ship**，发布只走 ship-it Step 7/8。
- **方案**：推荐 A（只借不并：按环派发 + 产物契约），B（ship-it 当 router）/ C（按环重写）= 后置。
- **顺序**：先 #23 拆分 → 本项试点 Step 3/4（/review + /qa）→ 结论为正再扩环。

## 2026-12-04 · 签约与验收汇报必须附看板（B-14）

- **状态**：待开契约 ｜ **严重度**：P1 ｜ **Issue**：[#36](https://github.com/xianzhe-zhao/ship-it/issues/36)
- **现象**：本轮签约只给了 spec 链接，没给看板，用户问「我的看板为什么在签约的时候不给展示」。
- **根因**：Step 2 / Step 6 的报告要求里没有「附看板」；「看板」一节只规定了机器校验，没规定给人看。
- **建议**：签约与验收汇报都附 ①**可点击的实时 HTML 链接**（本地静态服务，如 http://127.0.0.1:8791/docs/board/BOARD.html；截图与纯路径不合格）②当前状态三行摘要（现在在哪 / 进度 / 待办阻塞）③展示前先 config --spec + derive 且探一次 200 再发链接。
- **正确顺序**：签约 → check_spec --stage spec 绿 → config --spec 本轮 → 记 ring 事件 → derive → gen-board → 展示 → 请用户签约/验收。

## 2026-12-04 · 签约提醒不得提前出现（B-17）

- **状态**：待开契约 ｜ **严重度**：P1 ｜ **Issue**：[#37](https://github.com/xianzhe-zhao/ship-it/issues/37)
- **现象**：契约还在 draft、用户还在提意见时，我就在每条回复尾部贴正式签约提醒，被用户指出「还没到契约那一步」。
- **修法**：提醒的三条触发条件（draft 闸门绿 + 用户明确说讨论完 + 本轮未提醒过）；只提醒一次；未满足时最多说「后面会请你签约」。
- **落点**：SKILL.md Step 2「签约与 spec-first」增加「提醒时机与次数」。

## 2026-12-04 · Step 1 必须真的分轮追问（B-18）

- **状态**：待开契约 ｜ **严重度**：P1 ｜ **Issue**：[#38](https://github.com/xianzhe-zhao/ship-it/issues/38)
- **现象**：本轮 Step 1 做成一次性总结直接落 spec，跳过追问；用户未确认的假设（执行形态）被我按推荐写进条款。
- **修法**：至少 1 轮追问并记录「查验→据此提问→用户答」；一轮只问前置已定的决策、附推荐与理由；未确认的假设不得进条款、不得请签约。
- **落点**：SKILL.md Step 1 + check_spec --stage draft（可选校验 R 轮记录）。

## 2026-12-04 · 追问必须用选择器交互（B-20）

- **状态**：待开契约 ｜ **严重度**：P1 ｜ **Issue**：[#38](https://github.com/xianzhe-zhao/ship-it/issues/38)（评论追加）
- **现象**：R 轮追问写成聊天表格，让用户逐条手打回答，交互极差。
- **要求**：每次追问用选择器（sk_user_question），一次 3–5 个问题、每问 2–4 个选项、推荐项排第一并标「（推荐）」、保留「另有要求/有遗漏」自由输入；选择结果写进 spec §1 的 R 轮记录；无选择器时降级为「编号选项 + 回编号」。

## 2026-12-05 · 契约 P2 白名单与 C9 后置措辞自相矛盾（B-29）

- **状态**：已完成（v6.0.1 C4：跨仓库白名单补 `CHANGELOG.md`） ｜ **严重度**：P3 ｜ **Issue**：[#52](https://github.com/xianzhe-zhao/ship-it/issues/52)
- **现象**：spec §2 P2 白名单只列 `dist/**`、`projects/ship-it-board/**`，未含 hub `CHANGELOG.md`；而 C9 后置要求「hub 侧 CHANGELOG 记一行」。本轮实现从 C9（写了 CHANGELOG）。
- **修法**：下轮统一措辞——P2 白名单补 `CHANGELOG.md`（或 C9 后置去掉该行），并同步写进 SKILL 的跨仓库边界规则。
- **来源**：独立审查 P3-1（docs/reviews/2026-12-05-independent-review-v550.md）。

## 2026-12-05 · sync-hub --check 网络失败退出码口径有解释空间（B-30）

- **状态**：已完成（v6.0.1 C3：sync / `--check` 退出码口径） ｜ **严重度**：P3 ｜ **Issue**：[#53](https://github.com/xianzhe-zhao/ship-it/issues/53)
- **现象**：spec §3 蓝图「网络失败 → 退出码 1」可被读成覆盖 --check；C10 条款把失败行为限定在 sync 模式。实现：--check 网络失败时 WARN + 本地一致性 PASS + 退出码 0（本地锁已一致）。
- **修法**：下轮在 §3/C10 措辞中显式区分「sync 模式网络失败退出码 1、零改动；--check 网络失败降级本地校验 WARN + 退出码 0」。
- **来源**：独立审查 P3-2。

## 2026-12-05 · 看板/校验三处脆弱点（B-31）

- **状态**：已完成（v6.0.1 C2：CRLF 归一 / 轮次计数 / 105% 判红） ｜ **严重度**：P3 ｜ **Issue**：[#54](https://github.com/xianzhe-zhao/ship-it/issues/54)
- **现象**：①check_board S10 的文本 sha256 依赖 board.css 为 LF/无 BOM（Windows CRLF 会误报）；②退化模式下轮次分隔线编号在 recent 截断后可能偏移；③退化后产物仍超 105% 只 console.warn 不判红。
- **修法**：下轮逐条评估——①sha 计算前归一换行；②分隔线编号改由 round 事件计数独立计算；③超 105% 改为可配置硬判红或明确声明为警告级。
- **来源**：独立审查 P3-7。

## 2026-12-05 · analysis 产出物危险假设 2 的盘点口径（B-32）

- **状态**：已完成（v6.0.1 C5：盘点口径按文件列全） ｜ **严重度**：P3 ｜ **Issue**：[#55](https://github.com/xianzhe-zhao/ship-it/issues/55)
- **现象**：docs/reviews/2026-12-04-v550-analysis.html 假设 2 写「8 处 SKILL 断言已盘点」，实际为 4+3+2+短语集口径，且漏列唯一实际迁移点所在文件 test_reviewer_judge_contract.py（已登记于测试报告 C5 行）。
- **修法**：产出物归档后不回溯改写；下轮决策树盘点口径统一为「按文件列全断言清单 + 实际迁移点」，避免「N 处」泛称。
- **来源**：独立审查 P3-4。

## 2026-12-05 · check_title_scope 选行同源隐患（B-28）

- **状态**：已完成（v6.0.1 C1：选行同时含「范围清单」与 #编号） ｜ **严重度**：P2 ｜ **Issue**：[#51](https://github.com/xianzhe-zhao/ship-it/issues/51)
- **现象**：check_title_scope（ship-it/scripts/check_spec.py）取 §1 第一个含「范围清单」的行，若该行是无 #编号 的叙述行（如「优化后需求」提到「范围清单」），scope_ids 为空 → 静默 return，标题-范围一致性校验形同虚设。与 v5.5.0 C6 已修复的选行逻辑同源（C6 已改「同时含范围清单和 #编号」）。
- **修法**：check_title_scope 同样改为选第一个同时含「范围清单」和 #编号 的行。
- **来源**：v5.5.0 轮 Step 3 发现（看板 B-28）。

## 2026-12-08 v6.0.0 docs-architect（#56）

- #56：新增 docs-architect skill + 仓库集合化 + 文档重构与目录迁移（spec：docs/specs/2026-12-08-docs-architect-skill.md）。
- 待办（P2，来自自审与审查报告）：
  - B-26 已完成（v6.0.1 C6：安全日志补 2026-12-05 条目，见 `docs/security-review-log.md:16`）。
  - B-27 历史 reviews 死链清理（按 docs/ARCHIVE.md 映射批量修）—— 待开契约。
  - B-45 docs/specs 文件名版本号策略（原 2026-12-08 重复编号 B-28；check_docs 默认选择规则）—— 待开契约。
  - B-46 孤儿文档季度清理（原重复编号 B-29；scan_docs orphan 列表）—— 待开契约。
  - B-47 review 事件增加 clauses 字段（原重复编号 B-30；看板留痕，需另走契约）—— 待开契约。

- B-48 pre-commit hook 在多提交 spec-first 场景误报（原重复编号 B-31；v6.0.1 C7 已修：merge-base + fail-closed）。
- B-49 全量套件预算（原重复编号 B-32；v6.0.1 C8 已修：预算 360 秒）。

## 2026-12-08 v6.0.0 归档遗留（J4/安全 P2）

- **B-33** A12「16 行」与迁移日志「20 路径值 / 5 事件行」口径差异；spec §6 已签不可改，PR 与验收已披露。
- **B-34** C5 allowlist 载体：spec 写 LEGACY_LAYOUT_ALLOWLIST 表项，实现为 8 处 # legacy-layout 行内标记；后续统一为同名常量。
- **B-35** A2 边界用例缺 >2MB / 非 UTF-8 / --out / --manifest 越界自动化（现由安全员人工审查覆盖）。
- **B-36** 孤儿作用域（排除 docs/specs、docs/reviews、docs/board）已实现但未写入 spec C2/§3（已签不可改）。
- **B-37** C12 用例未正向断言「只认 AGENTS.md」句；A1「五个一级节」未列名。
- **B-38** 安全 C-S11-R：B-33..B-37 的关闭事件 desc=null，看板显示「[已完成] B-33 null」；建议 derive 保留上一条描述或关闭事件带 desc。

## 2026-12-09 v6.0.1 批次 A 需求审查转 backlog（3 条 P2）

- **B-39** §7 边界表与分析页 H3 缺「超预算 → 退出码 1」行（需求审查 P2-1）。
- **B-40** A3 未把 sync/--check 的退出码数字写成断言串（需求审查 P2-2）。
- **B-41** docs/backlog.md 中 B-31/B-32 各出现两次（:164/:171 vs :195/:196），引用易歧义（需求审查 P2-3）—— **已完成**：2026-12-09 本轮把 2026-12-08 的重复项改号 B-45–B-49。

## 2026-12-09 v6.0.1 归档遗留（3 条）

- **B-42** spec_revision 在重签后未递增（同一 revision 对应 d3f24c08 / d9329066 两个 hash）；建议重签强制 bump。
- **B-43** gitpush skill 缺“无 gz 的 chunked 推送 + 大文件 403 重试”路径（本轮多次 403/EPIPE）。
- **B-44** 测试报告元数据（HEAD/文件数/条数）易过期；建议报告生成时自动填或去掉易变字段。

## 2026-12-09 v6.0.2 用户看板反馈（1 条）

- **B-50** 看板头部「修订」显示为空：`ship-it/board/ledger.py:213` 的 `read_spec` 只解析 `revision:`，而 spec 模板与 `check_spec` 用 `spec_revision:`；建议 `read_spec` 同时识别 `spec_revision`（优先于 `revision`）。来源：2026-12-09 用户看板反馈。

## 2026-12-09 看板融合时间线优点（B-51）

- **状态**：待开契约 ｜ **严重度**：P2
- **来源**：用户 2026-12-09 反馈——①时间线与看板功能重叠；②时间线有时不主动更新，任务树与实际不符；③希望两者各取所长；④最终只看看板，不再看时间线。
- **现状**：DSH 时间线插件 `@deepseek-ai/dsh-timeline` 已于 2026-12-09 永久禁用（`plugin_manager` applied）；看板成为唯一状态源。
- **候选融合项**：①任务树（层级 + 权重 + 进度）；②分段进度条（完成 / 进行 / 待开始 / 阻塞）；③定时报告（15m / 1h / 4h 摘要）；④任务讨论与暂停/继续；⑤阻塞与优先级。
- **约束**：只写 `docs/board/ledger.jsonl` 派生；不改 DSH 插件；不新增第三方依赖；不复制时间线的 UI 框架。

## 2026-12-09 v6.1.0 安全 P2（2 条，来自安全终审）

- **B-52** `gen-board.mjs` 把 `JSON.stringify(board)` 直接注入 `<script>`（`:642` 附近），未转义 `<`、U+2028/2029；`decisions[].note` 含 `</script>` 时可截断脚本块（既有 sink，当前产物干净）。修法：注入前 `replace(/</g,'\\u003c')` 并处理 U+2028/2029。来源：`docs/reviews/2026-12-10-security.md` C-S20。
- **B-53** `gen-board.mjs` 读 `meta.spec`、`relHref` 与 gate/decision 路径时未做仓库内 containment；建议 `startsWith(root + sep)` 兜底，越界路径按「缺失」处理。来源：`docs/reviews/2026-12-10-security.md` C-S21。
