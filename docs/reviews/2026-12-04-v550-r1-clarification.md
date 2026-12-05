# 2026-12-04 v5.5.0 看板工具链与 hub 迁移 · 需求澄清记录（Step 1）

> spec：`ship-it/docs/specs/2026-12-04-board-hub-tooling.md` ｜ 分支：`feature/v5.5.0-board-hub-tooling`
> 方案分析产出物：`docs/reviews/2026-12-04-v550-analysis.html`（Q0–Q9 决策树 + 三大危险假设）

## 原始需求（用户原话，2026-12-04 22:56 +08:00，逐条处置）

| 用户原话 | 处置 |
|---|---|
| 「[P1] 设计规范 hub（living-styleguide）迁移 这个准备修复」 | 入范围 → C9/C10（H0–H2；H3 发布不在本轮） |
| 「[P1] 看板同一轮次无法复位：开新一轮只能手工连发 ring pending 这个是什么问题」 | 先解释（见下「四问解答」），用户听完解释后在 R1 范围题选择纳入 → C1 |
| 「[P2] 看板 recent 全量后 HTML 体积无阈值、未实测 这是什么问题」 | 先解释，同上纳入 → C2 |
| 「[P2] .dsh-project-memory 被 git 跟踪（main 上已有）这个还需要修复吗」 | 答「建议修，与 #48 一个动作」，用户在 R1 确认 → C3 |
| 「[P2] 版本号仍非单一事实源：check_docs 硬编码 EXPECTED_VERSION 这个要修复」 | 入范围 → C4（实查后修正前提：动态读已在，剩常量收尾） |
| 「[P1] SKILL.md 已 398 / 400 行，只剩 2 行余量 这个也一起修复」 | 入范围 → C5（方向需用户 R2 拍板） |
| 「[P2] 方案分析产出物与契约条款没有一致性校验 修复」 | 入范围 → C6 |
| 「[P2] 闸门日志既是证据又像垃圾：Step 9 没有「证据受保护」校验 修复」 | 入范围 → C7 |
| 「[P3] emit 参数含中文引号/括号时被 shell 吃掉（PowerShell） 修复」 | 入范围 → C8 |
| 「[P2] DSH 记忆记录随分支归档，下次由用户决定是否删除 这个能同步到 git@github.com:xianzhe-zhao/knowledge-base.git 之后可以删除吗」 | 答「可行，路径已验证」，用户在 R1 选「同步后解除跟踪」 → C3 |

范围清单（10 条，与 spec §1、H1 标题、分析产出物一致）：#25、#40、#41、#42、#43、#44、#45、#46、#47、#48。

## 四问解答（向用户解释后纳入范围）

- **#40 是什么问题**：看板没有「开新一轮」原语。上轮开新契约只能手工连发 7 条 `ring pending`（ledger 14:42:07–08 七连发可查），重新签约又补 2 条；危害 = 事件灌水（129 条里 8 条复位噪声）、漏发即进度失真、pending 语义被复用成复位指令。
- **#41 是什么问题**：时间线改全量后 BOARD.html 体积随事件数线性涨（129 条 ≈ 90KB，双份嵌入：JSON + 渲染 HTML）；「200 条约 +40KB」是推算未实测；无阈值、无退化策略，上千条后打开变慢。
- **#42 还需要修吗**：建议修。Step 9「垃圾零容忍」要求删 `.dsh-project-memory`，但它被 git 跟踪（main 上 4 文件 34.7KB），DSH 运行时一写就污染 git status，规则与现实长期打架；修法 = 解除跟踪 + gitignore + runbook 注明，本地文件保留。
- **#48 能否同步 KB 后删**：可行。knowledge-base 仓库实测可访问（私有、main、最近推送 2026-12-03）；同步 4 文件入库 → ship-it 解除跟踪（即 #42 动作）→ 本地保留、历史保留；彻底清历史需 filter-repo + force push，风险高不推荐，用户已选「同步后解除跟踪（推荐项）」即不清历史。

## R1（选择器提问，2026-12-04 23:03 +08:00，用户已答）

- **查验**：10 条 issue 原文（gh issue view）；`living-styleguide` 实测可访问且有成熟骨架（DESIGN.md 分类原则、scripts/sync-design.py、sync-targets.json、无 dist/）；`knowledge-base` 实测可访问（PARA 结构；60-DSH 由 kb-sync 插件独占勿手工编辑 → 归档用 40-Archive）；`check_docs.py` 1168–1200 行动态读版本已在 main（v5.2.1 C2 落地，含 fail-closed 与 3 条既有测试）→ #43 前提修正为「常量收尾」；`check_text.py` 无版本硬编码（仅行数 LIMITS）；SKILL.md 398/400 行、8 处测试内容断言盘点到行号；`gen-board.mjs` 全量双份嵌入（308 行 embedded + 247–254 行时间线切片）；`ledger.py` derive/config/validate_event 结构；上轮手工复位事件序列。
- **据此提问（5 项，决策包三项 + 范围 + 治理方式）**：
  1. 轨道？→ 用户答：**feature（推荐项）**
  2. 执行形态？→ 用户答：**单干 · 形态 2 中改**（未选推荐的团队模式，按用户选择执行；单干纪律：至少 1 名只读 subagent 独立审查不可省）
  3. issue 口径？→ 用户答：**记录并跟进（推荐项）**
  4. 本轮范围？→ 用户答：**全套 10 项（推荐项）**——点名 6 项 + #40/#41 纳入 + #42/#48 合并治理；#25 只做 H0–H2
  5. 记忆库治理方式？→ 用户答：**同步后解除跟踪（推荐项）**——同步 knowledge-base → 解除跟踪 + gitignore + runbook；历史保留不清；拷前凭据扫描
- **决策包（本轮，写进 spec §1 与看板徽标）**：轨道 `feature` ｜ 形态 `2 中改（单干）` ｜ issue `记录并跟进` ｜ 目标版本 `5.5.0`（minor：新增 round 事件/new-round 命令/--args-file/--protect-evidence/产出物校验/hub 同步锁）。

## R2（选择器提问 2026-12-04 23:44 +08:00，用户已答 23:48 +08:00）

- **查验**：见 R1 查验 + 决策树十个决策点逐项代码核实（SKILL.md 拆分耦合面、hub 同步机制对比、derive 轮界设计、体积退化方案、扫描口径、证据保护形态、emit 加固、常量哨兵化、归档路径）。
- **据此提问（4 项，均需用户拍板）**：
  1. Q0 #44 方向：拆分下沉（推荐）/ 提上限 450 / 双管齐下
  2. Q1 #25 机制：hub manifest + ship-it 快照锁（推荐）/ 注册 hub sync-design.py / 直读
  3. Q2 #40 形态：new-round 命令 + round 事件（推荐）/ ring --reset
  4. Q3 #41 退化：阈值 300KB + 截断嵌入 200 条（推荐）/ 分片加载
- **用户答**：Q0 **拆分下沉** ｜ Q1 **快照+锁（路径随现状）** ｜ Q2 **new-round 命令** ｜ Q3 **阈值+截断嵌入**——四项均选推荐项，已回填 spec §1 R2 行与 C5 条款。

## Phase 1 五问（gstack 口径）

1. **谁受影响**：用户本人（每轮读板/开工）；使用 ship-it skill 的 agent（SKILL.md 规则与闸门脚本）；ship-it 看板工具链的下游项目；living-styleguide hub 的消费关系。
2. **现状实际行为（核实过）**：复位靠手工连发 pending（ledger 实证）；HTML 双份嵌入无阈值（gen-board 308 行实证）；`.dsh-project-memory` 4 文件被跟踪且 DSH 持续写入；check_docs 动态读已在但 52 行留冗余常量；SKILL.md 398/400 行；draft 阶段产出物无一致性校验（check_spec 858–891 仅标题）；证据删除无事前保护（check_board 205–209 仅事后）；emit 中文引号/括号静默失败（上轮两次实证）；living-styleguide 可访问、无 dist/；knowledge-base 40-Archive 可用。
3. **期望行为**：一键 new-round；体积有阈值守护与退化；记忆库归档后解除跟踪、git status 永久干净；版本判定无冗余常量；SKILL.md 有 ≥20 行余量；产出物编号机器比对；清理前能拿到证据白名单；emit 传参不怕 shell；hub 出 dist+manifest、ship-it 快照+锁消费且指纹可校验。
4. **为什么现在**：下一轮立刻撞两堵墙（复位无原语、SKILL 只剩 2 行）；记忆库每轮污染 git status；10 条均为上轮复盘/归档登记在案的缺口，趁上下文热一次做完，避免同批文件二次开工。
5. **怎么算完成（可观测）**：A1–A10 全部可机器断言或肉眼核对（见 spec §6）；10 条 issue 回填证据并关闭；全量测试套件绿；CI 绿；看板以 new-round 开轮（自举）。

## 范围锁定

- **做**：C1–C10（对应 10 条 issue）+ 版本 5.5.0 三处同步 + 本轮看板/证据记录。
- **不做**：#25 H3 公开发布；git filter-repo 历史清除；issue 23 skill 集合化拆分（C5 只下沉 references，不动 skill 架构）；issue 24 看板嵌 DSH；issue 35 gstack 整合；视觉回归/打印样式；9 步流程语义变更。
- **最小可用版本**：跨仓库项（C3 同步、C9/C10 hub）若网络/凭据受阻 → 本侧全部就绪（脚本+锁+文档+用例）并汇报阻塞，其余 7 项照常交付（P4 降级预案）。
- **失败模式与回滚**：按提交逐个 revert；合并后整体回滚 = revert 合并提交；看板 round 事件为 schema 加法，旧版工具读新 ledger 会在 emit 校验层拒绝 round 类型（回滚后需连同 ledger 尾部事件一起 revert——记入 spec §7 边界）。

## 用户约束（裁判员规则源）

- 上轮契约沿用的长期约束：不代合并（合并仅用户）；样式只有 Ant Design 一套；docs/board/ 产物一律重生成不手改；汇报用可点击文件卡片、禁截图、禁起本地服务（`docs/reviews/2026-12-04-board-standards.md`）。
- 本轮新增：跨仓库写边界（P2）——living-styleguide 只写 dist/** 与 projects/ship-it-board/**；knowledge-base 只写 40-Archive/ship-it/**；两仓库禁止 force push；推送前 dry-run。
- 记忆库治理不做历史清除（R1 用户已确认推荐项）。

## 四零件清晰度自评（C10）

角色 高（看板/skill 维护者，单人用户）｜ 任务 高（10 项各有 issue 原文与验收口径）｜ 背景 高（全部来自上轮复盘实证）｜ 要求 高（A1–A10 可机器断言）。
