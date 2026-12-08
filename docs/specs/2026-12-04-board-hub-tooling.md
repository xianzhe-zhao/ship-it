---
spec_version: 3
name: v5.5.0 看板工具链与设计规范 hub（new-round 复位 / 体积阈值 / 记忆库治理 / 版本单一事实源 / SKILL 行数预算 / 产出物一致性 / 证据保护 / emit 加固 / hub 迁移 H0-H2）
hash_scope: sections_1_8_a_normalized
spec_revision: 1
created_at: 2026-12-04T23:40:00+08:00
created_by: lead
status: accepted
sign_prompt: "刚才的说明可能造成误解：是否要签约？如果需要签约，请发送“签约”两个字才可以；不发送“签约”两个字，我不会开始编码。只发送这两个字，不要加标点、引号或其他内容。 spec：`ship-it/docs/specs/2026-12-04-board-hub-tooling.md`；请核对条款与决策。继续/同意/可以/确认/通过/按这个做/没问题/OK 均不算签约；“签约，按这个做”也不算。"
sign_requested_at: 2026-12-04T23:58:01+08:00
signed_by: lead
signed_at: 2026-12-05T00:09:09+08:00
sign_quote: 签约
sign_hash: 37d3285c6207bc5a5525a0cebdc06df085634c8108ef338f34ed343d7bd2fc7d
confirmed_clauses: C1,C2,C3,C4,C5,C6,C7,C8,C9,C10
decisions: "轨道=feature; 形态=2 中改（单干）; issue=记录并跟进; 版本=5.5.0; 范围=10 条(#25/#40/#41/#42/#43/#44/#45/#46/#47/#48); #44=拆分下沉; #25=快照+锁（路径随现状）; #40=new-round 命令+round 事件; #41=阈值 300KB+截断嵌入 200 条; 记忆库=同步 KB 后解除跟踪（历史保留、不 force push）; 签约方式=草稿复核问询（23:58）后用户直接发送严格「签约」，正式提醒未另行发送（意图明确、条款全文已贴出核对，如实记录）; 分支=feature/v5.5.0-board-hub-tooling"
accept_prompt: "刚才的说明可能造成误解：是否需要验收？如果需要验收，请发送“验收”两个字才可以；不发送“验收”两个字，我不会进入 PR。只发送这两个字，不要加标点、引号或其他内容。 请按 A1–A10 验收。没问题/测试通过/提交 PR/发吧/可以/同意 均不算验收；“验收，可以发”也不算。"
accept_requested_at: 2026-12-05T14:21:18+08:00
accepted_by: lead
accepted_at: 2026-12-05T14:25:42+08:00
accept_quote: 验收
accept_commit: e01af31dfa6a8515621392cea54c5470fc51a9e0
accepted_items: A1,A2,A3,A4,A5,A6,A7,A8,A9,A10
---

# 2026-12-04 v5.5.0 看板工具链与设计规范 hub（#25 / #40 / #41 / #42 / #43 / #44 / #45 / #46 / #47 / #48）— spec 契约

> 本文件是本次需求的唯一事实来源。
> 签约唯一判定：用户消息 `strip()` 后**严格等于“签约”**；验收唯一判定：**严格等于“验收”**。
> 方案分析产出物：`docs/reviews/2026-12-04-v550-analysis.html`

## 1. 背景与目标（what & why）

上轮（v5.4.2）复盘与归档登记了 10 条工具链缺口：看板开新一轮没有复位原语、HTML 体积无阈值守护、
记忆库被 git 跟踪与 Step 9 规则长期打架、版本判定留冗余常量、SKILL.md 只剩 2 行余量、产出物一致性无校验、
证据删除无事前保护、emit 传参被 shell 吃掉、设计规范 hub 迁移（访问阻塞已解除）。
目标：一轮做完 10 条，让看板工具链可持续（复位/体积/证据/传参四个日常痛点清零），SKILL.md 恢复行数预算，
版本号真正单一事实源，ship-it 成为 living-styleguide hub 的第一个「快照+锁」消费者；版本 5.5.0。

### 需求澄清记录（Step 1 产出，签约时展示给用户确认）

- **方案分析产出物**：`docs/reviews/2026-12-04-v550-analysis.html`（Q0–Q9 决策树 / 选项 / 推荐 / 理由 + 三大危险假设）。
- **原始需求**（用户原话，2026-12-04 22:56）：对 10 条 issue 逐条处置——#25「准备修复」、#43「要修复」、#44「也一起修复」、#45/#46/#47「修复」、#40/#41「是什么问题」（解释后经 R1 纳入）、#42「还需要修复吗」（答建议修，R1 确认）、#48「能同步到 knowledge-base 之后可以删除吗」（答可行，R1 选「同步后解除跟踪」）。全文见 `docs/reviews/2026-12-04-v550-r1-clarification.md`。
- **优化后需求**：C1 一键 new-round 复位；C2 体积实测+阈值+退化+用例；C3 记忆库同步 knowledge-base 后解除跟踪；C4 删版本冗余常量+钉用例；C5 SKILL.md 行数预算治理；C6 产出物 issue 集合与范围清单机器比对；C7 证据事前保护清单+Step 9 文案；C8 emit --args-file+写后回读；C9 hub 出 dist+manifest；C10 ship-it 快照+锁消费 hub。
- **优化说明**：#42 与 #48 合并为 C3 一个动作链（同步→解除跟踪→gitignore→runbook）；#43 实查后修正前提——动态读已在 v5.2.1 C2 落地（check_docs.py 1168–1200 行 + 3 条既有测试），本轮只做常量哨兵化收尾；#25 修正前提——hub 骨架已存在（仓库 2026-12-02 有推送），H0 缩窄为「搬 ship-it 看板设计资产」。
- **范围清单（10 条，标题必须与之一致）**：#25 hub 迁移 H0–H2 ｜ #40 new-round 复位 ｜ #41 体积阈值 ｜ #42 记忆库解除跟踪 ｜ #43 版本单一事实源 ｜ #44 SKILL 行数预算 ｜ #45 产出物一致性校验 ｜ #46 证据保护 ｜ #47 emit 防吃参 ｜ #48 记忆库归档同步。
- **用户问答（分轮决策清单，选择器提问，记录见 `docs/reviews/2026-12-04-v550-r1-clarification.md`）**：
  - **R1**：查验 10 条 issue 原文、两外部仓库实测（living-styleguide 可访问有骨架无 dist/；knowledge-base 40-Archive 可用、60-DSH 插件独占）、check_docs 动态读已在 main、SKILL.md 398/400 行与 8 处测试断言盘点、gen-board 双份嵌入、ledger derive/config 结构、上轮手工复位序列 →
    据此提问 5 项（轨道 / 形态 / issue 口径 / 范围 / 记忆库治理方式）→ 用户答：**feature** ｜ **单干 · 形态 2 中改** ｜ **记录并跟进** ｜ **全套 10 项** ｜ **同步后解除跟踪**。
  - **R2**：查验 决策树十个决策点逐项代码核实（SKILL 拆分耦合面、hub 同步机制对比、derive 轮界设计、体积退化、扫描口径、证据保护形态、emit 加固、常量哨兵化、归档路径）→
    据此提问 4 项（#44 拆分或提上限 / #25 快照锁或注册 hub 同步 / #40 new-round 或 ring --reset / #41 截断嵌入或分片）→ 用户答（2026-12-04 23:48）：**#44 拆分下沉** ｜ **#25 快照+锁（路径随现状）** ｜ **#40 new-round 命令 + round 事件** ｜ **#41 阈值 300KB + 截断嵌入 200 条**（四项均选推荐项）。
- **用户约束（裁判员规则源）**：不代合并（合并仅用户）；样式只有 Ant Design 一套；docs/board/ 产物一律重生成不手改；汇报用可点击文件卡片、禁截图、禁起本地服务；跨仓库写边界（P2）；记忆库不做历史清除（R1 已确认）。
- **决策展示记录**：决策包三项与范围、治理方式已在 R1 选择器完整列出（含推荐与理由），用户逐项点选；R2 四项技术方向已在选择器完整列出（2026-12-04 23:44），用户全选推荐项（23:48），已回填 R2 用户答行。
- **Phase 1 五问（gstack 口径）**：①谁受影响＝用户本人 + 使用 ship-it 的 agent + hub 消费关系；②现状＝复位靠手工 7 连发、HTML 双份嵌入无阈值、记忆库污染 git status、常量冗余、SKILL 剩 2 行、产出物无校验、证据无事前保护、emit 静默失败、hub 无 dist/；③期望＝一键复位、阈值守护、git status 永久干净、单一事实源、≥20 行余量、机器比对、证据白名单、传参免疫 shell、快照+锁消费 hub；④为什么现在＝下一轮立刻撞复位与行数两堵墙，10 条都是同批文件的登记缺口，一次做完避免二次开工；⑤怎么算完成＝A1–A10 可验证 + 10 条 issue 回填关闭 + 套件与 CI 绿 + 本轮看板以 new-round 自举开轮。
- **决策包（本轮开始前确认，2026-12-04）**：轨道 `新增功能（feature）` ｜ 形态 `2 中改（单干：主脑+自测+只读 subagent 独立审查）` ｜ issue `记录并跟进`。三项已在 R1 选择器列表展示并附推荐，用户逐项确认；目标版本 **5.5.0**（minor）。
- **四零件清晰度自评**（C10）：角色 高、任务 高、背景 高、要求 高（全部有 issue 原文与机器断言口径）。

## 2. 方案自审（怎么做）

- **复用盘点**（实际查过）：`ledger.py`（emit/derive/config/validate_event，derive 的 ring pending 清空逻辑 326–332 行可复用为轮界归零）；`check_board.py`（A5 决策依据限域 119–136 行、B5 门禁留痕 205–209 行——C7 在其上加事前模式）；`gen-board.mjs`（recent 切片 247–254、embedded 308——C2 在此加阈值退化）；`check_spec.py`（check_analysis_artifact 811–855 已定位产出物文件、check_title_scope 858–891 已实现集合比对文风——C6 直接扩展）；`check_docs.py`（动态读 1168–1200 已在，C4 只删 52 行常量）；`tests/`（test_board 48 条基线、test_v5_2_1_reliability 已有 C2 动态读 3 条用例、8 处 SKILL 内容断言已盘点到行号）；hub 侧 `scripts/sync-design.py` + `sync-targets.json`（面向 CLAUDE.md/DESIGN.md 文档同步，不适用 CSS 资产，仅作机制参照）；`knowledge-base` 40-Archive（人工归档区）。
- **决策**：**B 扩展**——全部在现有工具链上加事件类型/子命令/校验函数，不新建平行工具；hub 消费按 issue 既定「快照+锁」方案（路径随现状不搬家）。放弃了 C（独立新工具链/搬 board.css 目录）的解耦收益，代价是 derive/gen-board 的轮界与阈值逻辑要向后兼容旧 ledger（用幂等重算 + 48 条既有用例钉住）。
- **影响面**：页面 无（BOARD.html 是生成物：新增轮次分隔线、超阈值提示语）；接口/调用方 `derive` 输出（meta 增 rounds 计数、事件增 round 类型——schema 加法）、`check_board` CLI（增 --protect-evidence/--json）、`emit` CLI（增 --args-file）、`check_spec` draft 阶段（增产出物集合比对）、`check_docs`（常量哨兵化）；表/字段 无；配置/缓存 新增 `ship-it/board/hub.json`、`docs/board/config.json` 复用。影响面分析用 grep（无 ast-grep/LSP），精度有限。
- **入口清单**：`docs/board/BOARD.html`（双击打开）→ 预期：新一轮进度 0/9、轮次分隔线可见、（构造超阈值时）提示语可见；`ship-it/board/example/docs/board/BOARD.html` → 预期：不受影响（example 无 hub.json、无 round 事件，走旧行为）。
- **兼容性**：无 round 事件的旧 ledger 整本视为第 1 轮，derive 输出与归档 board.json 幂等一致（用例钉住）；`round` 是第 10 类事件，旧版 ledger.py 的 emit 会拒绝它（回滚需连 ledger 尾部一起 revert，见 §7）；hub.json 缺失时 check_board 对 example 与普通项目不报错，仅 --strict-style 的本仓库要求存在且指纹一致（C10 落地后）。
- **成本预算**：无 LLM/付费 API；gh api/git 网络调用为个位数次。
- **安全增量**：无新增运行依赖。新外部输入面 = 从 hub 拉取 CSS 副本：以 sha256 指纹锁定 + 同步脚本只写 `ship-it/board/board.css` 与 `ship-it/board/hub.json` 两个路径；knowledge-base 拷入前对 4 文件做凭据模式扫描（token/key/password）；两外部仓库写边界见 P2，禁止 force push。
- **测试策略**（DoD → C 条款）：test_board.py 新增约 14 条（C1 三轮场景含「第二轮 done 环不得引用第一轮 gate」、C2 超/未超阈值双向、C7 清单与 MISSING 判红、C8 中文引号+全角括号 JSON 无损落盘与坏 JSON 拒绝、C10 指纹不一致判红、旧 ledger 幂等回归）；test_process_gates.py / test_text_quality.py 新增约 5 条（C4 源码无版本字面量、C6 正负向、C5 行数预算与下沉段落可 grep）；回归 = 全量套件（现 173 条）+ check_board 双根 --strict-style + check_docs/check_text；C2 另做 200/500/1000 三档体积实测记入 board/README.md。E2E：本轮看板自身以 new-round 开轮（C1 自举）+ 归档 KB 实推（C3）+ hub dist 实推（C9）。
- **前端演示**（C3）：N/A——本轮 UI 变更仅为看板生成器输出（分隔线/提示语），生成器产物 BOARD.html 本身即演示页，不另建 preview.html（偏离说明：无独立前端应用）。
- **变更涉及的文件清单**（C12）：`ship-it/board/{ledger.py, check_board.py, gen-board.mjs, board.schema.json, README.md, DESIGN.md, board.css, hub.json(新), sync-hub.mjs(新)}`、`ship-it/scripts/{check_docs.py, check_spec.py, check_text.py(若提上限)}`、`ship-it/SKILL.md`、`ship-it/references/clarification.md(新，若拆分)`、`tests/{test_board.py, test_process_gates.py, test_text_quality.py}`、`docs/deploy-runbook.md`、`.gitignore`、`docs/board/*`、`docs/reviews/2026-12-04-v550-*`、`docs/backlog.md`（B-23/B-24/B-25 等销账）、`ship-it/CHANGELOG.md`、`CHANGELOG.md`、`ship-it/docs/specs/2026-12-04-board-hub-tooling.md`；外部：`living-styleguide`（dist/board.css、dist/manifest.json、projects/ship-it-board/DESIGN.md）、`knowledge-base`（40-Archive/ship-it/dsh-project-memory/2026-12-04/**）。
- **降级声明**（C13）：无 ast-grep/LSP（影响面用 grep，精度有限）；无 Playwright（HTML 断言用文本/字节数检查替代视觉与首屏渲染计时，渲染耗时降级为 node 侧生成耗时 + 体积数字，精度影响：不测真实浏览器首屏）；hub/KB 推送若受阻走 P4 降级。
- **执行形态/角色矩阵**：形态 **2 中改 · 单干**（用户在 R1 明确选择，否决了推荐的团队模式）。单干纪律不豁免：核销前派 ≥1 名只读 subagent 出独立审查报告（覆盖代码变更 + C 条款核销证据 + 危险假设验证），主脑不得以自检替代；报告路径写入 §9。
- **闸门**：`check_spec --stage draft|spec|verify|accept`；`check_roles` 不适用（单干）；`check_docs` / `check_text` / `check_board --strict-style`（双根）/ `python -m tests.run_suite` 退出码 0（SKIP 口径 = 2 放行）；每步看板 derive + check_board 后才进下一步。

**流程规则（P1..P5，一行一条）**：

- **P1** #44 先行：C5（SKILL.md 行数预算）在其余任何 SKILL.md 文本增量（C7 Step 9 文案、C1 用法一行、C6 写作纪律）之前完成，否则 400 行上限会打红 check_text。
- **P2** 跨仓库写边界：living-styleguide 只写 `dist/**` 与 `projects/ship-it-board/**`；knowledge-base 只写 `40-Archive/ship-it/**`；两仓库禁止 force push；每次推送前 `git push --dry-run` 预检并在看板 gate 留痕。
- **P3** 范围纯净写作纪律：本轮新产出物与文档引用范围外 issue 一律写「issue NN」不带井号（C6 上线后会被机器比对，本 spec 与分析产出物自身先遵守）。
- **P4** 外部阻塞降级：hub/KB 因网络或凭据不可达时，本侧全部就绪（脚本+锁+文档+用例）并如实汇报，看板记 block 事件，C3/C9/C10 的外部动作延后由用户决定；其余 7 项照常交付，不带病等待。
- **P5** 汇报纪律沿用既定规范：签约/验收汇报附三件（分析产出物 + 本 spec + 看板 BOARD.html，可点击文件卡片）；看板先更新再汇报；展示前 config 已锁本轮 spec。

## 3. 技术蓝图（按涉及领域填）

- **前端**：BOARD.html 生成物两处变化——①时间线在 round 事件位置渲染分隔行「── 第 N 轮 · <spec 短名> ──」；②产物超过阈值（默认 300KB，具名常量 `SIZE_LIMIT_KB`）时只嵌入/渲染最近 200 条（具名常量 `EMBED_LIMIT`），页脚追加提示「更早 N 条未嵌入，全量见 docs/board/board.json」。无坐标断言项（非布局变更）；断言用文本存在性 + 文件字节数。
- **后端**（CLI 契约，全部零依赖）：
  - `ledger.py new-round --spec <path> [--note <str>]`：校验 spec 文件存在（不存在 → 退出码 1，报错不写盘）→ 追加 `{"at","type":"round","by","spec","note"}` 事件 → 自动执行 config --spec → derive。退出码 0 并打印新轮次号。
  - `ledger.py emit --args-file <json>`：JSON 单对象（字段与 emit 参数一一映射；type 必填）；坏 JSON/缺字段 → 退出码 1 不写盘；与命令行参数冲突 → args-file 优先并报 WARN；成功后回读 ledger 末行打印 `at/type/id`。
  - `ledger.py derive`：以最后一个 round 事件为轮界；环状态/gate 追溯/当前步只认界内事件；界外事件保留进 timeline/gates/decisions 等全量列表；`meta.rounds` = round 事件数 + 1；无 round 事件时行为与现行完全一致。
  - `check_board.py --protect-evidence [--json]`：遍历 ledger 被引用路径（gate.log、decision/backlog/block.evidence、review.report、test.report），存在逐行输出、缺失输出 `MISSING <path>` 且退出码 1；--json 输出 `{"files":[...],"missing":[...]}`。
  - `check_spec.py` draft 阶段新增 `check_analysis_scope`：定位 §1/§2 引用的产出物（复用 check_analysis_artifact 的路径解析）→ 剥离 `<style>`/`<script>` 区块 → 提取 `#(\d+)` 集合 → 与 §1 范围清单集合比对，缺/多判红列出编号；产出物无编号且范围清单非空 → 判红。
  - `check_docs.py`：第 52 行 `EXPECTED_VERSION = "5.4.2"` 改为 `EXPECTED_VERSION = None`（哨兵）；动态赋值逻辑不变；任何在动态赋值前使用哨兵值的路径 → fail closed 报错退出。
  - `sync-hub.mjs`（新，node 零依赖）：读 `hub.json` → 经 GitHub raw/API 拉 `dist/manifest.json` → 校验 manifest.ref 与 hub.json.ref → 拉 `dist/board.css` → sha256 比对 manifest → 一致才写 `ship-it/board/board.css` + 更新 `hub.json.{css_sha256,synced_at}`；`--check` 只校验不写。网络失败 → 退出码 1 且不改动任何文件（原子性：先写临时文件再 rename）。
- **数据库**：无变更（文件型数据：ledger.jsonl 追加第 10 类事件 round；board.schema.json 增 meta.rounds 与 round 事件说明；hub.json 结构 `{repo, ref, path, css_sha256: ^[0-9a-f]{64}$, synced_at}`）。
- **环境依赖**：无新增运行依赖；node 仅生成/同步脚本用（既有）；网络访问 github.com（hub/KB 推送与 raw 拉取），受阻走 P4。

## 4. 非目标（out of scope）

- 不做：#25 H3 公开发布（GitHub Pages / 仓库转公开）——留用户单独拍板。
- 不做：git filter-repo 历史清除与任何 force push（R1 用户已确认历史保留）。
- 不做：issue 23 skill 集合化拆分（C5 只下沉 references 文件，不动 skill 架构与触发方式）。
- 不做：issue 24 看板嵌 DSH 插件、issue 35 gstack 整合。
- 不做：视觉回归、打印样式、对比度实测（沿上轮既定不做项）。
- 不做：9 步流程语义、签约/验收判定规则的任何变更。
- 不做：`.dsh-project-memory` 本地磁盘文件删除（解除跟踪后保留供 DSH 运行时用）。

## 变更类型（5 轨道 + spike 特殊态）

本契约轨道：**feature**（新增 round 事件/new-round 命令/--args-file/--protect-evidence/产出物校验/hub 同步锁）。Step 2 前端演示页要求按 §2「前端演示」N/A 说明执行；Step 4 每条 C 至少一个用例。无 bug/perf/framework/spike 条目；#43/#44 属 refactor 性质的子项，随 feature 主轨道执行，但遵守 refactor 纪律：既有 173 条用例不为迁就改动而改断言语义（C5 的断言**目标文件**迁移除外——那是条款本身要求的同步迁移，逐条在核销表登记）。

## 5. 契约条款（C1–C10）

### C1 看板一键开新一轮：new-round 命令与 round 事件（#40）（revision: 1）

- **验收方式**：ai
- **前置条件**：`--spec` 路径存在且为文件；ledger 可写。
- **后置条件**：追加一条 round 事件；config 锁定该 spec；derive 后九环全 pending（gate/elapsed/note 清空）、进度 0/9、current.step=1、meta.rounds 递增；旧轮事件在 timeline/gates/decisions 全量保留；环 done 的 gate 追溯只匹配最新轮界之后的 gate 事件。
- **失败行为**：spec 路径不存在 → 退出码 1、stderr 报错、不写任何文件；无 round 事件的旧 ledger → derive 输出与本轮改动前逐字节一致（幂等重算比对）。
- **不变式**：ledger 只追加；同一 ledger 连续两次 new-round，两轮进度各自独立归零、旧轮可查（issue 验收原句）。
- **修订台账**：rev1（原始）：如上 —— 签约时确立，authority: user

### C2 BOARD.html 体积阈值守护与退化（#41）（revision: 1）

- **验收方式**：ai
- **前置条件**：阈值 `SIZE_LIMIT_KB=300`、截断数 `EMBED_LIMIT=200` 为 gen-board.mjs 顶部具名常量。
- **后置条件**：产物 ≤300KB 时全量嵌入（行为同现行）；>300KB 时只嵌入/渲染最近 200 条且页脚含「更早 N 条未嵌入」提示；200/500/1000 条合成事件的实测字节数与生成耗时记入 `ship-it/board/README.md`（含 130 条现状基线行）。
- **失败行为**：退化后 board.json 仍为全量真源（derive 不截断）；实测脚本失败 → 用例红，不放行。
- **不变式**：任何事件数下 BOARD.html 单文件 ≤300KB + 5%（提示语浮动），用例守住。
- **修订台账**：rev1（原始）：如上 —— 签约时确立，authority: user

### C3 记忆库治理：同步 knowledge-base 后解除跟踪（#42 + #48）（revision: 1）

- **验收方式**：ai（同步/解除动作机器可查）+ human（用户在验收时核对 KB 仓库文件）
- **前置条件**：knowledge-base 可推送（dry-run 预检过）；4 文件凭据模式扫描无命中。
- **后置条件**：KB 仓库存在 `40-Archive/ship-it/dsh-project-memory/2026-12-04/`（4 文件 + 来源 README）且已推送；ship-it `git ls-files` 无 `.dsh-project-memory`；根 `.gitignore` 含 `.dsh-project-memory/`；`docs/deploy-runbook.md` 注明「DSH 运行时记忆库，不入库」；本地磁盘 4 文件保留；此后 DSH 运行时写入不再污染 `git status`。
- **失败行为**：KB 推送失败 → P4 降级（本侧解除跟踪仍执行与否由用户定，默认等推送成功一起做，避免归档缺失）；扫描命中凭据模式 → 停止同步，报用户。
- **不变式**：不做历史清除、不 force push；解除跟踪不删本地文件。
- **修订台账**：rev1（原始）：如上 —— 签约时确立，authority: user

### C4 版本号单一事实源收尾（#43）（revision: 1）

- **验收方式**：ai
- **前置条件**：`ship-it/SKILL.md` frontmatter 有合法 `version: X.Y.Z`。
- **后置条件**：check_docs.py 的 EXPECTED_VERSION 不再被赋任何版本字面量（改为 None 哨兵）；版本判定全部走动态读；新增用例断言源码无「EXPECTED_VERSION = 引号包版本号」形态且动态读随 SKILL.md 变化跟随（fixture 改版本重跑）；既有 fail-closed 3 条用例保持绿。
- **失败行为**：SKILL.md 缺失或 version 非法 → check_docs 退出码非 0（既有 fail-closed 行为不变）。
- **不变式**：任何脚本/测试不出现第二个版本真源。
- **修订台账**：rev1（原始）：如上 —— 签约时确立，authority: user

### C5 SKILL.md 行数预算治理（#44，方向已定：拆分下沉）（revision: 1）

- **验收方式**：ai（行数/断言机器查）+ human（用户抽查下沉后语义无损）
- **前置条件**：方向已由用户在 R2 拍板为拆分下沉（上限 400 不动）；拆分走 guard_large_write prepare/check。
- **后置条件**：SKILL.md 行数 ≤ 380（上限 400 不变，腾出 ≥20 行预算）；8 处 SKILL 内容断言全部绿（允许断言目标改为「SKILL.md+references 合并文本」，逐处登记）；下沉的每个小节标题与关键句可在 `ship-it/references/clarification.md` grep 到（语义零丢失用例）；check_text LIMITS 与 test_text_quality 常量保持 400 不动。
- **失败行为**：guard check 失败 → 立即 restore；断言红且无法定位迁移 → 回滚该段重拆。
- **不变式**：SKILL.md 铁律 16 条、9 步表格、红线两节不下沉（必须留在正文）。
- **修订台账**：rev1（原始）：如上 —— 签约时确立，authority: user

### C6 方案分析产出物一致性校验（#45）（revision: 1）

- **验收方式**：ai
- **前置条件**：spec §1/§2 引用了 `docs/reviews/*.html` 产出物且 §1 有范围清单行（既有 C9[A5-C]/C10 前提）。
- **后置条件**：draft 阶段剥离产出物 `<style>`/`<script>` 后提取 `#\d+` 集合，与范围清单集合不一致（缺/多）→ 退出码 1 并列出编号；本契约自己的产出物通过该校验（自举）。
- **失败行为**：产出物读取失败 → 沿用既有 C9[A5-C] 报错；范围清单为空 → 跳过（沿用 check_title_scope 行为）。
- **不变式**：仅 draft 阶段执行（signed spec 不追溯）；比对逻辑与 check_title_scope 同源同文风。
- **修订台账**：rev1（原始）：如上 —— 签约时确立，authority: user

### C7 闸门证据事前保护（#46）（revision: 1）

- **验收方式**：ai
- **前置条件**：ledger 存在且含被引用路径的事件。
- **后置条件**：`check_board --protect-evidence` 输出全部被引用文件清单（gate.log/decision.evidence/review.report/test.report/backlog/block.evidence），存在者逐行、缺失者 `MISSING` 前缀且退出码 1；`--json` 输出 files/missing 两数组；SKILL.md Step 9 清理清单含「被 ledger 引用的 docs/reviews/ 日志是证据，不得删；清理前先跑 --protect-evidence」一行（C5 完成后加）。
- **失败行为**：ledger 不存在 → 退出码 2（SKIP 语义，与 check_board 现行一致）。
- **不变式**：事后 B5 校验行为不变（事前清单是加法不是替换）。
- **修订台账**：rev1（原始）：如上 —— 签约时确立，authority: user

### C8 emit 防 shell 吃参：--args-file 与写后回读（#47）（revision: 1）

- **验收方式**：ai
- **前置条件**：`--args-file` 指向可读 JSON 单对象文件。
- **后置条件**：JSON 含中文引号「」、全角括号（）、反引号的参数经 --args-file 落盘后逐字节无损（用例断言 ledger 末行内容）；emit 成功一律回读末行打印 `at/type/id`；README 已知限制节补 PowerShell 引号纪律一条。
- **失败行为**：坏 JSON / 缺 type / 校验不过 → 退出码 1、不写 ledger、报错指明字段；args-file 与命令行参数冲突 → args-file 优先 + WARN 一行。
- **不变式**：validate_event 单一入口不变（args-file 不绕过任何校验）。
- **修订台账**：rev1（原始）：如上 —— 签约时确立，authority: user

### C9 hub 侧：dist 资产与 manifest（#25 H0+H1）（revision: 1）

- **验收方式**：ai（推送成功 + manifest 指纹机器可查）+ human（用户核对 hub 仓库）
- **前置条件**：living-styleguide push dry-run 通过（假设 1 验证）；写入仅限 P2 边界路径。
- **后置条件**：hub 仓库新增 `dist/board.css`（与 ship-it 现行 board.css v1 内容一致，sha256 相同）+ `dist/manifest.json`（`{files:[{path,sha256}], ref, built_at}`）+ `projects/ship-it-board/DESIGN.md`（指针文档：资产在 dist、消费方 ship-it、锁机制说明），已推送到 main；hub 侧 CHANGELOG 记一行。
- **失败行为**：推送受阻 → P4 降级：产物在本地 clone 准备齐、看板记 block、汇报用户；不 force push、不写边界外路径。
- **不变式**：不触碰 hub 既有 DESIGN.md 共享核心/projects 其他项目/同步脚本；H3 发布不做。
- **修订台账**：rev1（原始）：如上 —— 签约时确立，authority: user

### C10 ship-it 侧：快照 + 锁消费 hub（#25 H2）（revision: 1）

- **验收方式**：ai
- **前置条件**：C9 完成（hub dist 可达）；`ship-it/board/hub.json` 存在。
- **后置条件**：`sync-hub.mjs` 按 manifest 拉取并 sha256 校验后原子写 board.css + hub.json（--check 只校验不写）；`check_board --strict-style` 对本仓库校验 hub.json.css_sha256 == 本地 board.css sha256 == design.lock 一致性，三者齐绿；example 项目（无 hub.json）不受影响。
- **失败行为**：指纹不一致 → check_board 退出码 1 指明三方哪两者不等；网络失败 → sync 退出码 1 且零文件改动；manifest.ref 与 hub.json.ref 不符 → 拒绝同步。
- **不变式**：board.css 只能由 sync-hub.mjs 或经 check_board 指纹校验的路径变更；design.lock.json「设计 v1」语义不变。
- **修订台账**：rev1（原始）：如上 —— 签约时确立，authority: user

## 6. 验收标准（用户逐条打勾）

- [x] A1 在演示 ledger 上执行 `new-round --spec <p>` 一条命令：BOARD.html 进度 0/9、当前第 1 步、九环 pending；连续两次 new-round 两轮各自归零；旧轮事件在时间线可查；本仓库 130 条旧 ledger 幂等重算 diff 为空。
- [x] A2 `board/README.md` 有 130/200/500/1000 条四档实测表（字节数+生成耗时）；构造 >300KB 场景产物被截断到最近 200 条且含提示语、单文件 ≤315KB；未超阈值场景全量嵌入；两条用例绿。
- [x] A3 knowledge-base 仓库网页可见 `40-Archive/ship-it/dsh-project-memory/2026-12-04/` 下 4 文件+README；ship-it `git ls-files | grep dsh-project-memory` 为空；`.gitignore` 含该目录；runbook 有一句注明；本地文件仍在；模拟 DSH 写入后 `git status` 干净。
- [x] A4 `grep 'EXPECTED_VERSION = "' ship-it/scripts/check_docs.py` 无命中；改 SKILL.md 版本 fixture 后 check_docs 判定跟随（用例绿）；SKILL.md 缺失时退出码非 0（既有用例绿）；新增「无字面量」用例绿。
- [x] A5 `python ship-it/scripts/check_text.py` 显示 SKILL.md 行数 ≤ 上限−20；全量套件绿（含迁移后的 8 处断言）；拆分路线下随机抽 3 个下沉小节在 references/clarification.md 可 grep；铁律/9 步表/红线仍在 SKILL.md 正文。
- [x] A6 对本 spec 跑 `check_spec --stage draft` 绿（自举）；负向用例：产出物人为多写一个范围外编号 → 退出码 1 且报「多出」；少写一个 → 报「缺」。
- [x] A7 `check_board --protect-evidence` 列出 ≥ 本轮 gate 日志数的文件清单且退出码 0；删除一个被引用日志后重跑 → MISSING 行 + 退出码 1；恢复后绿；SKILL.md Step 9 有证据保护一行。
- [x] A8 用 --args-file 写入含「中文引号」（全角括号）`反引号` 的 decision 事件，ledger 末行逐字节无损；emit 后 stdout 有 at/type/id 回读行；坏 JSON 拒绝且 ledger 行数不变；README 已知限制有新条目。
- [x] A9 living-styleguide 仓库网页可见 dist/board.css、dist/manifest.json、projects/ship-it-board/DESIGN.md；manifest 内 sha256 与 ship-it 本地 board.css 计算值一致；hub 推送记录为普通 push（非 force）。
- [x] A10 `ship-it/board/hub.json` 存在且 css_sha256 == 本地 board.css sha256；`sync-hub.mjs --check` 退出码 0；人为改坏 board.css 一个字节后 `check_board --strict-style` 退出码 1；example 根校验仍 0 错 0 警。

## 7. 边界与异常

| 场景 | 期望表现 |
|---|---|
| new-round 的 --spec 不存在 | 退出码 1，报错，不写任何文件 |
| --args-file 是坏 JSON / 缺 type | 退出码 1，不写 ledger，报错指明字段 |
| ledger 无 round 事件（旧数据） | derive 输出与改动前逐字节一致（整本视为第 1 轮） |
| BOARD.html 恰好等于阈值 | 不触发退化（>300KB 才退化） |
| hub/KB 网络不可达或凭据不足 | P4 降级：本侧就绪 + block 事件 + 汇报；其余 7 项照常 |
| manifest sha 与拉到的 CSS 不符 | sync 拒绝写盘，退出码 1 |
| 回滚本轮 | revert 提交；旧版 ledger.py 遇 round 事件 emit 拒绝（读侧 derive 忽略未知类型则无害）——回滚说明写入 PR |
| 凭据扫描命中（KB 同步前） | 停止同步，报用户，不推送 |

> 本表即 Step 4 异常路径测试的清单来源：只测这里声明的项。

## 8. 三问完整性检查 + DoR（不过不得开工）

- [x] ① **取值范围**：round 事件 `{at: ISO8601+08:00, type: "round", by: lead|user, spec: 存在的文件路径, note: str}`；hub.json `{repo: str, ref: str, path: "dist/board.css", css_sha256: ^[0-9a-f]{64}$, synced_at: ISO8601}`；阈值 300KB/200 条整数常量；SKILL 行数上限 400（R2 已定拆分下沉，上限不变）。
- [x] ② **状态流转**：轮次状态机 = round 事件把九环从任意态置 pending（guard：spec 路径存在）；环内 pending→active→done 语义不变；看板 meta.status 跟随 config 锁定的 spec（draft↔Step1-2 / signed↔3-7 / accepted↔9，既有 B3 规则不变）。
- [x] ③ **生成逻辑**：new-round = append(round) + config(spec) + derive()；sync-hub = fetch(manifest) → verify(sha256) → atomic_write(css, hub.json)；protect-evidence = walk(events) → collect(log/evidence/report) → print/check_exists。

**DoR 自检**：需求无歧义 ☑（10 条 issue 各有原文与验收口径）、技术可行 ☑（全部机制核实到文件行号）、影响面已盘 ☑（grep + 测试断言盘点到行号，精度有限已声明）。

---

## 9. 核销记录（Step 5 填写，PR 里引用）

| 条款 | 用例名 | 用例文件 | 结果 | 路径真实性 |
|---|---|---|---|---|
| C1 | `test_c1_new_round_resets_progress` | `tests/test_board.py` | ✅ | 机器：NewRoundTest+NewRoundRenderTest 7 条退出码 0 |
| C2 | `test_c2_over_limit_degrades` | `tests/test_board.py` | ✅ | 机器：SizeDegradeTest 4 条退出码 0 + README 四档实测表 |
| C3 | `test_c3_untracked_and_ignored` | `tests/test_v5_5_0_tooling.py` | ✅ | 机器：3 条退出码 0 + KB API 回读留痕；A3 用户网页核对 |
| C4 | `test_c4_no_version_literal_in_check_docs` | `tests/test_v5_5_0_tooling.py` | ✅ | 机器：C4VersionSingleSourceTest 4 条退出码 0 |
| C5 | `test_c5_line_budget` | `tests/test_v5_5_0_tooling.py` | ✅ | 机器：C5SkillBudgetTest 4 条退出码 0；断言迁移 1 处已登记（reviewer_judge:208 改合并文本） |
| C6 | `test_c6_extra_issue_in_artifact_is_red` | `tests/test_v5_5_0_tooling.py` | ✅ | 机器：C6AnalysisScopeTest 4 条退出码 0（含本契约自举绿） |
| C7 | `test_c7_missing_evidence_is_red` | `tests/test_board.py` | ✅ | 机器：ProtectEvidenceTest 4 条退出码 0 |
| C8 | `test_c8_tricky_chars_roundtrip` | `tests/test_board.py` | ✅ | 机器：ArgsFileTest 6 条退出码 0 |
| C9 | `test_c9_hub_snapshot_consistency` | `tests/test_v5_5_0_tooling.py` | ✅ | 机器：C9HubDistTest 2 条退出码 0 + crossrepo-log API 回读；A9 用户网页核对 |
| C10 | `test_c10_fingerprint_mismatch_is_red` | `tests/test_board.py` | ✅ | 机器：HubLockTest 4 条退出码 0 + sync-hub --check E2E PASS（via=gh-api） |

- 测试报告：`docs/reviews/2026-12-05-test-report-v550.md`
- 独立审查报告：`docs/reviews/2026-12-05-independent-review-v550.md`
- 测试与审查摘要：全量 215 条，0 failures / 0 errors / 4 环境性 SKIP（退出码 2 = CI 口径 PASS）；哈希证据窗口 2026-12-05T13:39:48..13:40:17+08:00；独立审查者 = 只读 subagent reviewer-v550（单干模式最小独立审查，Step 5 前产出）
- 核销率：10/10（100%）
- 分级回归：核心功能回归（触及 runbook 核心清单第 1/2/4/8 项）——既有 173 条全数重跑绿 + check_docs/check_text 退出码 0 + check_board 双根 --strict-style 0 错 0 警，详见测试报告「支柱 1」节。
