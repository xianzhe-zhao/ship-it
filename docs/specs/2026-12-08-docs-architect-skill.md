---
spec_version: 3
name: v6.0.0 docs-architect skill + 仓库集合化 + 文档重构与目录迁移
hash_scope: sections_1_8_a_normalized
spec_revision: 6
created_at: 2026-12-08T10:45:00+08:00
created_by: lead
status: accepted
sign_prompt: "刚才的说明可能造成误解：是否要签约？如果需要签约，请发送“签约”两个字才可以；不发送“签约”两个字，我不会开始编码。只发送这两个字，不要加标点、引号或其他内容。 spec：`ship-it/docs/specs/2026-12-08-docs-architect-skill.md`；请核对条款与决策。继续/同意/可以/确认/通过/按这个做/没问题/OK 均不算签约；“签约，按这个做”也不算。"
sign_requested_at: 2026-12-08T11:34:00+08:00
signed_by: lead
signed_at: 2026-12-08T11:55:33+08:00
sign_quote: 签约
sign_hash: ca17108018b69344ecf94ff8be1e2df5016e2d3af3a3a4fa038738caed4bb29a
confirmed_clauses: C1,C2,C3,C4,C5,C6,C7,C8,C9,C10,C11,C12,C13
accept_prompt: "刚才的说明可能造成误解：是否需要验收？如果需要验收，请发送“验收”两个字才可以；不发送“验收”两个字，我不会进入 PR。只发送这两个字，不要加标点、引号或其他内容。 请按 A1–A14 验收。没问题/测试通过/提交 PR/发吧/可以/同意 均不算验收；“验收，可以发”也不算。"
accept_requested_at: 2026-12-08T15:09:40+08:00
accepted_by: lead
accepted_at: 2026-12-08T15:20:44+08:00
accept_quote: 验收
accept_commit: 10081d700a879cc34b6c0c79f21c9e6f621ccfaa
accepted_items: A1,A2,A3,A4,A5,A6,A7,A8,A9,A10,A11,A12,A13,A14
decisions: "轨道=feature; 形态=3 大改（团队）; issue=记录并跟进（#56 关联 #23）; 版本=ship-it 6.0.0 + docs-architect 1.0.0; 范围=新增 skill + 集合化 + 文档重构 + 目录迁移 + 自审（C1–C13/A1–A14）; 迁移=ship-it/docs/** → docs/**（specs 23 + reviews 1）; CLAUDE.md=删除引用与 stub，只保留 AGENTS.md（历史档案不改）; 签约方式=草稿复核问询后用户直接发送严格「签约」，正式提醒未另行发送（如实记录）; 分支=feature/v6.0.0-docs-architect"
---

# 2026-12-08 v6.0.0 docs-architect skill + 集合化 + 文档重构与目录迁移（#23 / #56）— spec 契约

> 本文件是本次需求的唯一事实来源。
> 签约唯一判定：用户消息 `strip()` 后**严格等于“签约”**；验收唯一判定：**严格等于“验收”**。
> 方案分析产出物：`docs/reviews/2026-12-08-docs-architect-analysis.html`

## 1. 背景与目标（what & why）

仓库是单 skill 结构：build、update、check_text、check_docs、测试套件、CI 都按 ship-it 一个 skill 硬编码，第二个 skill 装不进分发链路。
目标：新增 `docs-architect` skill（文档信息架构审计与重构），把仓库升级为 skill 集合分发（6.0.0）。
本轮一并完成本仓库文档重构与目录迁移：契约与证据迁到仓库级 `docs/`，新增文档地图、索引、归档与重定向、评审模板，并用新 skill 自审一遍；只保留 AGENTS.md。

### 需求澄清记录（Step 1 产出，签约时展示给用户确认）

- **方案分析产出物**：`docs/reviews/2026-12-08-docs-architect-analysis.html`（D1–D6 决策树 / 选项 / 推荐 / 理由 + 三大危险假设与验证方式）。
- **原始需求**（用户原话，2026-12-08）：把「文档体系规范性整理 + 结构性重构」的提示词做成 skill，作为 ship-it 下面的另一个小 skill；项目要做成 skill 合集；先分析方案。
- **优化后需求**：新增同级 `docs-architect/`（独立版本 1.0.0）；仓库与 ship-it 升 6.0.0（集合化分发）；build/update/README 多 skill 感知；check_text/check_docs/测试/CI 覆盖新 skill；本轮一并完成本仓库文档重构、目录迁移（`ship-it/docs/**` → `docs/**`）与自审报告；只保留 AGENTS.md，删除 CLAUDE.md 与 stub。
- **范围清单（2 条，标题必须与之一致）**：#23 skill 集合化方向 ｜ #56 新增 docs-architect skill、仓库集合化工具链、本仓库文档重构与目录迁移。
- **用户问答（分轮决策清单，选择器提问）**：
  - **R1**（2026-12-08）：查验 仓库单 skill 工具链硬编码点、issue #23 原文、install 脚本遍历逻辑、现有 skill 清单（无 IA 审计类）、check_text/check_docs/tests/CI 固定清单 → 据此提问：落位、版本、形态、交付范围、issue 口径五项（选择器，含推荐与理由）→ 用户答：形态 团队模式；范围 含本仓库文档重构；issue 新建 P2 关联 #23；落位与版本请主脑按集合化方向给指引。
  - **R2**（2026-12-08）：查验 install.ps1/sh 只遍历顶层目录、DSH 与 Claude 技能根只认一级目录、build/update 只打包与读取 ship-it、check_docs 版本三处一致校验、issue #23 的“单独版本化”要求 → 据此提问：落位与版本按推荐执行（同级独立 + 6.0.0 / 1.0.0）→ 用户答：采纳推荐，按主脑指引执行。
  - **R3**（2026-12-08）：查验 看板第 2 轮状态、v5.5.0 五问与产出物要求、团队角色矩阵、验收判定口径、文档重构涉及的文件面 → 据此提问：交付物展示、重构边界、skill 产出物形态、团队角色范围、验收方式五项（选择器）→ 用户答：看板 + 分析页 + spec + 测试报告与核销表；重构另立契约（R4 已改）；报告 + 机器清单；全角色；A1–A14 逐条人工核对。
  - **R4**（2026-12-08）：查验 文档重构涉及的文件面（docs 目录结构、check_docs 扫描清单、看板证据引用、已签约 spec 路径、既有测试断言）→ 据此提问：重构是否并入本轮，与 skill 和工具链一次做完 → 用户答：这次就做，一次性做好，都一起做好；目录也一起迁移。
  - **R5**（2026-12-08）：查验 `ship-it/docs` 文件数（23 份契约 + 1 份证据）、docs/reviews 现有 199 份、ledger 证据引用 16 行、CI 与脚本硬编码点 → 据此提问：迁移目标结构与范围 → 用户答：`ship-it/docs/specs` 与 `ship-it/docs/reviews` 全迁到仓库级 `docs/`，`ship-it/` 只留 skill 本体。
  - **R6**（2026-12-08）：查验 活代码与活文档中的 CLAUDE.md 引用（活文件 10 处 / 8 文件，其中 9 处需清理、CHANGELOG 1 处豁免）、仓库根无 AGENTS.md、既有测试断言“本仓库根无 AGENTS.md” → 据此提问：是否删除 CLAUDE.md 与 stub，只保留 AGENTS.md → 用户答：删除 CLAUDE.md，只保留 AGENTS.md，不留 stub。
- **决策包（本轮开始前确认）**：轨道 feature ｜ 形态 3 大改（团队模式）｜ issue 记录并跟进（#56 关联 #23）。
- **Phase 1 五问**：①谁受影响＝使用 ship-it 的用户、被审计项目的维护者、仓库维护者；②现状＝单 skill 硬编码、无文档 IA skill、README 单 skill 叙事、docs 无入口与索引；③期望＝两个 skill 可独立安装与版本化、门禁覆盖新 skill、文档有地图与索引、契约与证据迁到仓库级 docs/、自审报告可复核；④为什么现在＝#23 已立项且缺第一个手艺 skill 样本，文档入口缺失已影响阅读效率；⑤怎么算完成＝A1–A14 全绿 + 双 skill 安装打包实测 + 门禁全绿 + 自审报告 ≥15 问题。
- **四零件清晰度自评**（C10）：角色 高、任务 高、背景 高、要求 高。

## 2. 方案自审（怎么做）

- **复用盘点**（实际查过）：`install.ps1:11` / `install.sh` 已遍历顶层含 `SKILL.md` 的目录；`check_text.py:51` 的 LIMITS 与 `main()` 扫描块可扩展；`check_docs.py:40` 的 SCAN_FILES 与动态版本读取可扩展；`tests/run_suite.py:30` 的 SUITES 可注册；`~/.codex/skills/documentation-and-adrs` 只覆盖 ADR 写法，无信息架构审计；`ship-it/references/spec-template.md` 与既有 check 脚本可复用为门禁。
- **决策**：C 新建（`docs-architect`）。复用成本 vs 新建成本：复用 `documentation-and-adrs` 要把它改造成审计流程并与 ship-it 职责混叠，改造成本高于新建；新建一个独立 skill 目录，职责单一、可单独版本化。
- **影响面**：README 与安装/构建/更新脚本（用户可见）；check_text/check_docs/tests/CI（维护者可见）；docs 入口与索引（读者可见）；契约与证据路径（CI、看板、测试）。影响面分析用 grep（无 ast-grep/LSP），精度有限。
- **入口清单**：无 UI 变更。
- **成本预算**：无 LLM/付费 API；无网络调用。
- **测试策略**（DoD → 条款）：C1 结构与内容、C2 脚本正负向与资源边界、C3 分发脚本、C4 版本一致、C5 门禁注册与残留检查、C6 迁移与提交顺序、C7 自审报告、C8 链接、C9 边界语、C10 issue 更新、C11 全量套件、C12 AGENTS.md 口径、C13 token 预算；回归 = 全量套件 + check_text + check_docs + check_board --protect-evidence。
- **测试服务器**：无（仓库无 test/staging 分支与部署脚本，Step 7 直接 PR main）。
- **安全增量**：自上次周期审查（`docs/security-review-log.md` 最后条目 2026-11-16；2026-12-05 结论见 `docs/reviews/2026-12-05-independent-review-v550.md`）无新增依赖、无新增网络面；`scan_docs.py` 的本地路径输入面在 C2 限定。
- **变更涉及的文件清单**（变更清单）：
  - skill 与脚本：`docs-architect/**`、`ship-it/scripts/{check_text.py,check_docs.py,check_roles.py,local_check.py,pre_commit_check.py,check_writes_before_sign.py}`、`ship-it/SKILL.md`、`ship-it/references/{project-adaptation.md,self-check.md,team-mode.md}`。
  - 测试与分发：`tests/{run_suite.py,test_docs_architect.py,test_v5_2_1_reliability.py,test_v5_1_0_self_consistency.py,test_v5_5_0_tooling.py,test_board.py,test_process_gates.py}`、`tests/support/harness.py`、`README.md`、`CHANGELOG.md`、`ship-it/CHANGELOG.md`、`build.ps1`、`build.sh`、`update.ps1`、`update.sh`、`.github/workflows/ship-it-gates.yml`。
  - 文档与迁移：`docs/deploy-runbook.md`、`ship-it/docs/**`、`docs/specs/**`、`docs/reviews/**`、`docs/board/config.json`、`docs/README.md`、`docs/manifest.yaml`、`docs/ARCHIVE.md`、`docs/templates/review-report.md`、`docs/backlog.md`、`docs/reviews/2026-12-08-path-migration-log.md`、`docs/reviews/2026-12-08-docs-ia-audit.md`、`docs/reviews/2026-12-08-docs-inventory.json`、`docs/reviews/2026-12-08-test-report.md`、`ship-it/docs/specs/2026-12-08-docs-architect-skill.md`、`docs/reviews/2026-12-08-docs-architect-analysis.html`。
- **迁移点清单**（C6 逐项改）：`.github/workflows/ship-it-gates.yml:41`（spec glob）；`check_docs.py:265/270-272`（specs_dir 与提示语）；`check_roles.py:727`（默认 spec 模式）；`local_check.py:59`；`pre_commit_check.py:130`；`check_terms.py:48-49`（allowlist 保留两处）；`check_spec.py:1549-1552`（双前缀兼容点）；`tests/test_v5_2_1_reliability.py`（C1 三条）；`tests/test_v5_1_0_self_consistency.py:174/179/190/202/204/221/227/300`；`tests/test_v5_5_0_tooling.py:103`；`tests/test_board.py:392/399/410`；`tests/test_process_gates.py:6/68/1793/2164/2450`；`tests/support/harness.py`；`README.md`；`CHANGELOG.md` 链接；`docs/deploy-runbook.md`；`docs/board/config.json`；ledger 证据字段 16 行。
- **CLAUDE.md 清理点**（C12）：`ship-it/SKILL.md:48,352`；`references/project-adaptation.md:10`；`references/self-check.md:45`；`references/team-mode.md:189`；`team-mode.md:204` 与 `docs/deploy-runbook.md:211` 只删 `/ CLAUDE.md` 并保留“本仓库根**无** `AGENTS.md`”；`README.md:173`；`check_writes_before_sign.py:45` 白名单移除。
- **残留检查作用域**（C5）：只扫生效路径常量与活文档（`ship-it/scripts` 的常量与 argparse 默认值、SKILL.md、references、README、deploy-runbook、workflow）；排除注释/docstring/`--help`/双前缀兼容分支/`docs/ARCHIVE.md` 映射表/迁移日志；allowlist 由 `LEGACY_LAYOUT_ALLOWLIST` 表项维护（每项旁注 `# legacy-layout: 原因`）。
- **降级声明**（C13）：无 ast-grep/LSP（影响面用 grep，精度有限）；无 Playwright（无 UI 变更，不需要坐标断言）；无 ripgrep（判定统一用 Python 标准库）。
- **执行形态/角色矩阵**：本次执行模式：团队。必派角色清单：代码安全员、监察员、裁判员、测试员；主脑唯一汇总接口。

### 文件边界

- Step 3: docs-architect/ ship-it/scripts/ ship-it/references/ ship-it/SKILL.md ship-it/docs/ tests/ README.md CHANGELOG.md ship-it/CHANGELOG.md build.ps1 build.sh update.ps1 update.sh .github/workflows/ docs/README.md docs/manifest.yaml docs/ARCHIVE.md docs/templates/ docs/specs/ docs/reviews/ docs/board/config.json docs/backlog.md docs/deploy-runbook.md .dsh-project-memory/
- Step 5: ship-it/docs/specs/ docs/specs/ docs/reviews/ docs/board/ .dsh-project-memory/

- **闸门**：`check_spec --stage draft|spec|verify|accept`；`check_roles`（团队模式）；`check_docs`；`check_text`；`check_board --protect-evidence`；`python -m tests.run_suite`（退出码 0 或 2）。

**流程规则（P1..P6，一行一条）**：

- **P1** 版本先行：ship-it/SKILL.md、ship-it/CHANGELOG.md、根 CHANGELOG.md 三处 6.0.0 在 README 与文档改动之前同步，避免 check_docs 版本判定打红。
- **P2** 门禁先注册后写入：新 skill 的文件先进入 check_text/check_docs/run_suite 清单，再写正文，避免无门禁内容落盘。
- **P3** 提交顺序：开工先建工作分支 `feature/v6.0.0-docs-architect`（`--base origin/main` 以分支起点为准）；签约提交（docs-only，含 spec 与分析页）→ 迁移提交（docs-only，只含 specs/reviews 移动）→ 实现提交；迁移提交必须是签约提交之后的第一个提交。
- **P4** 迁移纪律：ledger 只重写 `evidence` 与 `spec` 字段，不改 `chosen`/`question` 正文；迁移日志附“非路径字段零变化”diff 断言；`board.json`/`BOARD.html`/`BOARD.md` 由 `derive` 与 `gen-board` 重生成；回滚用 `git revert`，不依赖 `tmp/` 备份。
- **P5** 外部不可用降级：GitHub 网络不可达时，issue 更新与 CI 校验延后，本侧文件与用例照常交付，汇报中写明未完成项。
- **P6** 汇报附文件卡片：签约与验收汇报附分析产出物、spec、看板三件，用可点击文件卡片，禁止截图代替。

## 3. 技术蓝图（按涉及领域填）

- **前端**：无变更（纯文档与脚本，无页面、无布局、无浮层）。
- **后端**（CLI 契约，纯 Python 3.11 标准库）：
  - `scan_docs.py inventory --root <dir> --out <file>`：扫描 `<dir>/docs/**`、`<dir>/README.md` 与规格目录，输出 JSON；每条含 `id`、`path`、`bytes`、`lines`、`headings`、`frontmatter`、`links`、`inbound`、`orphan`、`sha256`、`mtime`；成功退出码 0。
  - `scan_docs.py check --root <dir> [--manifest <file>]`：校验清单漂移（缺/多）、相对链接死链、孤儿、重复内容（规范化后 ≥80 字符且跨 ≥2 文件；gate 日志与模板固定行在 allowlist）；任一命中退出码 1。
  - 资源边界：`--root` 必须是存在的目录；越界 = `--root` 的 realpath 不在仓库根之下（root 为符号链接/junction 时按 realpath 判定）→ 退出码 2；遍历不跟随任何符号链接/junction（目录与文件均跳过并告警）；单文件 >2MB 跳过并告警；非 UTF-8 用 `errors=replace` 并告警；`--out` 只允许写入 `<root>` 内；`--manifest` 只允许读取 `<root>` 内文件，>2MB 或 JSON 解析失败 → 退出码 1、打印原因、不写文件、不 traceback。
- **数据库**：无变更（`docs/manifest.yaml` 为派生清单，Step 9 前最后一步重生成）。
- **环境依赖**：无新增依赖；Python 3.11 标准库；不访问网络。

## 4. 非目标（out of scope）

- 不做：ship-it 9 步拆分、环边界调整、看板数据结构变更（属 #23 后续）。
- 不做：gstack 整合（见 #35）。
- 不做：删除 ledger 历史事件（只重写 `evidence` 与 `spec` 字段）；不迁移 `docs/board/**`。
- 不做：修改已签约 spec 正文（移动文件不改内容，sign_hash 不变）；不改历史 spec/reviews/CHANGELOG 中的 CLAUDE.md 记载。
- 不做：在仓库根新建 AGENTS.md；“只保留 AGENTS.md”是对被适配/被审计项目的产出规范。
- 不做：自动改写被审计仓库；新 skill 默认只读诊断。
- 不做：DSH 插件化安装、远程分发渠道变更。
- 不做：签约与验收判定规则、安全审查周期规则的变更。

## 变更类型（5 轨道 + spike 特殊态）

本契约轨道：**feature**（新增 skill、集合化分发能力、文档地图与索引、目录迁移）。无 bug/perf/framework/spike 条目。

## 5. 契约条款（C1–C13）

### C1 docs-architect skill 骨架与内容（#56）（revision: 1）

- **验收方式**：ai
- **前置条件**：仓库根可写；不存在同名 `docs-architect/` 目录。
- **后置条件**：目录含 `SKILL.md`（frontmatter name/description/version 1.0.0）、`scripts/scan_docs.py`、`references/{issue-taxonomy.md,agent-friendly.md,output-template.md}`、`templates/{readme-entry.md,manifest.yaml,frontmatter.md,adr.md,archive-note.md,doc-template.md}`、`CHANGELOG.md`；SKILL.md 含角色、触发、八步名称与顺序（采集盘点→现状 IA 与阅读路径→问题清单→归属与规范性→agent 友好度→接口化与 token 预算→可移植性→六件套交付）、六件套产出、五个一级节与边界节 5 条子项。
- **失败行为**：缺任一文件或缺节 → `tests/test_docs_architect.py` 判红。
- **不变式**：SKILL.md 不写代码实现、不写 spec 模板、不碰看板数据结构。
- **修订台账**：rev1（原始）：C1 条款确立，authority: user

### C2 扫描脚本 inventory 与 check（#56）（revision: 2）

- **验收方式**：ai
- **前置条件**：目标根存在且为目录；Python 3.11 可用。
- **后置条件**：`inventory` 输出 JSON，字段见 §3；`check` 对清单漂移、死链、孤儿、重复内容判红；重复阈值、资源边界与 allowlist 按 §3；通过时退出码 0。
- **失败行为**：根不存在或越界 → 退出码 2；清单缺失 → 退出码 1；坏链接 → 退出码 1；manifest 越界/超 2MB/坏 JSON → 退出码 1 并打印原因；单文件超限 → 告警不判红。
- **不变式**：脚本只读，不改被扫描文件；输出确定性（同输入同输出，路径按字典序）。
- **修订台账**：rev1（原始）：inventory/check 契约；rev2：补资源边界（越界定义、不跟随符号链接/junction、manifest 限根与坏 JSON）；原因：安全员 C-S1 未闭合；authority: user

### C3 仓库多 skill 分发（#23）（revision: 1）

- **验收方式**：ai
- **前置条件**：仓库根存在两个含 `SKILL.md` 的目录。
- **后置条件**：`build.ps1`/`build.sh` 遍历全部 skill 目录产出 `<name>.skill`；`update.ps1`/`update.sh` 打印每个 skill 的 `version`；`README.md` 有 Skills 矩阵两行；`install.ps1 -Force` 建出两个链接。
- **失败行为**：打包器缺失 → 退出码 1 且不留下半成品；单个 skill 打包失败 → 不影响已成功的产物并报错。
- **不变式**：单 skill 用户的安装与更新命令保持不变。
- **修订台账**：rev1（原始）：C3 条款确立，authority: user

### C4 版本 6.0.0 与独立版本校验（#23）（revision: 1）

- **验收方式**：ai
- **前置条件**：两个 skill 的 SKILL.md frontmatter 版本可读。
- **后置条件**：ship-it 三处（SKILL.md、ship-it/CHANGELOG.md 顶部、根 CHANGELOG.md 顶部）为 6.0.0；docs-architect 自成一对（SKILL.md = 自身 CHANGELOG.md 顶部 = 1.0.0）；check_docs 新增独立函数校验该对，不修改既有 `check_versions` 单字典逻辑。
- **失败行为**：ship-it 三处不一致或 docs-architect 对不一致 → check_docs 退出码 1 并指出文件。
- **不变式**：EXPECTED_VERSION 仍动态读 ship-it/SKILL.md，不新增版本字面量。
- **修订台账**：rev1（原始）：C4 条款确立，authority: user

### C5 门禁覆盖与迁移残留检查（#56）（revision: 2）

- **验收方式**：ai
- **前置条件**：C1 文件已落盘。
- **后置条件**：check_text LIMITS 含 `docs-architect/SKILL.md` 320；check_docs SCAN_FILES 含两文件；run_suite SUITES 含 `tests.test_docs_architect`；CI 增加 `scan_docs.py check --root .`；残留检查按 §2「残留检查作用域」执行。
- **失败行为**：任一未注册，或出现不在 `LEGACY_LAYOUT_ALLOWLIST` 内的残留 → 对应用例判红。
- **不变式**：除 C6 明确废止的目录统一断言（`2026-11-26-v5.2.1-reliability-fixes-redo.md` C1 三条与相关路径常量）外，其余断言语义不改；废止项在 §9 核销表登记。
- **修订台账**：rev1（原始）：门禁注册 + 残留检查；rev2：收窄残留检查作用域（排除 ARCHIVE 映射、迁移日志、双前缀兼容点与 docstring），加 `# legacy-layout` allowlist；原因：字面 0 命中与 C8 映射表互斥；authority: user

### C6 文档结构重构与目录迁移（#56）（revision: 2）

- **验收方式**：ai + human（用户抽看地图与索引）
- **前置条件**：签约提交（docs-only）已存在；迁移前已记录 HEAD。
- **后置条件**：`docs/specs/` 含原 23 份契约且内容不变；`docs/reviews/` 含原 1 份证据；`ship-it/docs/` 删除；迁移点清单逐项改完；脚本常量与 CI 指向 `docs/specs`；`docs/board/config.json` 指向本轮 spec；ledger 只重写 evidence/spec 字段，迁移日志逐条记录 id/原路径/新路径；地图/索引/归档/模板四件落盘。
- **失败行为**：顺序问题 → 重排提交；实质问题（protect-evidence 或 git-check 非零）→ revert 迁移提交并重跑。
- **不变式**：已签约 spec 正文不改；不删除 ledger 事件；不迁移 `docs/board/**`；迁移提交必须是签约提交后的第一个提交。
- **修订台账**：rev1（原始）：目录迁移 + 文档重构；rev2：🔒 废止 2026-11-26 C1 的目录统一断言（用户 R4/R5 确认迁移）；原因：目录契约反转，authority: user

### C7 用新 skill 自审本仓库（#56）（revision: 1）

- **验收方式**：ai
- **前置条件**：C1、C2 完成。
- **后置条件**：产出 `docs/reviews/2026-12-08-docs-ia-audit.md` 与 `docs/reviews/2026-12-08-docs-inventory.json`；报告 ≥15 问题、P0/P1/P2、每条含证据（path:line）、影响、动作、验收；含六件套（问题表、重构树、阅读路径与 token 节省、迁移与回滚、模板引用、只做三件事＝按影响×成本排序的前三条动作）；P0 由 C6 第二轮修补，P1/P2 入 `docs/backlog.md`。
- **失败行为**：问题数 <15、缺四要素、证据不可追 → 用例判红。
- **不变式**：报告只诊断，不直接改仓库。
- **修订台账**：rev1（原始）：C7 条款确立，authority: user

### C8 链接与兼容（#56）（revision: 1）

- **验收方式**：ai
- **前置条件**：C6 文档已落盘。
- **后置条件**：README 与 docs/README.md 的相对链接 0 死链；旧入口（README 章节锚点）保留或在 `docs/ARCHIVE.md` 给出重定向；ARCHIVE 覆盖 `ship-it/docs/specs/` → `docs/specs/` 与 `ship-it/docs/reviews/` → `docs/reviews/` 的旧 URL 映射；仓库首页、安装命令、issue 链接不变。
- **失败行为**：死链 → 退出码 1 并列出文件与行号。
- **不变式**：不破坏既有安装命令与 issue 链接；被移动文件的旧 URL 有映射表。
- **修订台账**：rev1（原始）：C8 条款确立，authority: user

### C9 边界与安全（#56）（revision: 1）

- **验收方式**：ai
- **前置条件**：C1 的 SKILL.md 已落盘。
- **后置条件**：SKILL.md 边界节写明：只读诊断、不改代码、不写 spec、不碰看板、凭据不入文档；正文不含 PR 与合并授权语；不点名其他 skill（允许“上传工具”通用表述，禁止具体 skill 名）；无网络依赖。
- **失败行为**：出现授权语、点名或网络调用 → 用例判红。
- **不变式**：安全增量 = 无新增依赖、无新增外部网络面。
- **修订台账**：rev1（原始）：C9 条款确立，authority: user

### C10 issue 记录与更新（#23 / #56）（revision: 1）

- **验收方式**：ai
- **前置条件**：GitHub 可读可写。
- **后置条件**：issue #56 正文更新，引用本 spec 与 R4/R5 决策，删除“不移动已签约 spec 与证据”的相反表述；`docs/backlog.md` 记一条并指向 #56；spec §1 范围清单含 #23 与 #56。
- **失败行为**：issue 不可读 → 用例 SKIP 退出码 2；issue 未更新或仍含相反表述 → 判红。
- **不变式**：不关闭 #23。
- **修订台账**：rev1（原始）：C10 条款确立，authority: user

### C11 测试与验收闭环（#56）（revision: 1）

- **验收方式**：ai
- **前置条件**：除 C11 外全部条款完成。
- **后置条件**：每条 C 至少一个用例；全量套件退出码 0 或 2（含 C6 废止断言的替代断言）；check_text、check_docs、scan_docs check、check_board --protect-evidence 退出码 0；双 skill 安装与打包实测写入 `docs/reviews/2026-12-08-test-report.md`。
- **失败行为**：任一门禁非零 → 不放行。
- **不变式**：测试从契约派生；除 C6 废止项外不改既有断言语义。
- **修订台账**：rev1（原始）：C11 条款确立，authority: user

### C12 只保留 AGENTS.md（#56）（revision: 2）

- **验收方式**：ai
- **前置条件**：活文档与活代码清单已盘点。
- **后置条件**：仓库内不存在 CLAUDE.md 与 stub（stub = <20 行且指向 AGENTS.md）；9 处活文件引用清零（清单见 §2「CLAUDE.md 清理点」）；`docs-architect/SKILL.md` 写明“只认 AGENTS.md”；CHANGELOG、历史 spec/reviews、`.dsh-project-memory` 不在此列。
- **失败行为**：上述 9 处任一命中，或出现 CLAUDE.md/stub → 用例判红。
- **不变式**：不改历史档案；不在仓库根新建 AGENTS.md。
- **修订台账**：rev1（原始）：清理 CLAUDE.md 引用；rev2：🔒 收窄 2026-11-18-reviewer-judge-roles.md C6 的实现文本（team-mode.md:189 裁判员规则源），经用户 R6 确认；authority: user

### C13 token 预算与按需加载（#56）（revision: 1）

- **验收方式**：ai
- **前置条件**：C1 文件已落盘。
- **后置条件**：SKILL.md ≤320 行；3 个 references 各 ≤200 行；6 个 templates 不默认加载（SKILL.md 只给路径）；`docs-architect` 的六件套产出按“短摘要 + 深链”组织。
- **失败行为**：行数超限或模板被内联（SKILL.md 出现 templates 的标题或正文行）→ 用例判红。
- **不变式**：渐进披露：元数据 → SKILL.md → references/templates 三层。
- **修订台账**：rev1（原始）：C13 条款确立，authority: user

## 6. 验收标准（用户逐条打勾）

- [x] A1 `docs-architect/` 含 SKILL.md、`scripts/scan_docs.py`、3 个 references、6 个 templates、CHANGELOG；SKILL.md 含八步名称与顺序、五个一级节与边界节 5 条子项；frontmatter version 为 1.0.0。
- [x] A2 `inventory --root . --out tmp/inv.json` 退出码 0 且字段齐全；`check --root .` 对坏链/孤儿/漂移/重复/manifest 坏 JSON 分别退出码 1，修复后退出码 0；越界根退出码 2；单文件超限告警；不跟随链接。
- [x] A3 `build.ps1` 产出两个 `.skill`；`update.ps1` 打印两个版本；`install.ps1 -Force` 后 `~/.agents/skills/ship-it` 仍指向本仓库（测前记录 Target、测后比对）、`docs-architect` 新建成功；只删本次新建的 `docs-architect` 链接，`ship-it` 既有 junction 不得删除；README Skills 矩阵两行。
- [x] A4 改坏 ship-it 一处 → check_docs 退出码 1；改坏 docs-architect 一处 → 独立校验退出码 1；两处分别验证；EXPECTED_VERSION 动态读 ship-it/SKILL.md、无版本字面量。
- [x] A5 check_text 含新 skill 上限 320；check_docs SCAN_FILES 含新文件；run_suite 含新模块；CI 含 scan_docs 步骤；残留检查排除 ARCHIVE 映射/迁移日志/双布局兼容点、allowlist 由 `LEGACY_LAYOUT_ALLOWLIST` 表项维护、无表外命中；上述命令退出码 0。
- [x] A6 `docs/README.md`、`docs/manifest.yaml`、`docs/ARCHIVE.md`、`docs/templates/review-report.md` 存在且通过 scan_docs check；地图含读者/权威性/生命周期三栏；manifest 含稳定 `id`；README 有文档地图入口；`docs/specs/` 含原 23 份、`docs/reviews/` 含迁入 1 份、`ship-it/docs/` 已删除。
- [x] A7 自审报告 ≥15 问题且每条含证据/影响/动作/验收；含六件套；inventory JSON 字段齐全；P0 已修补，P1/P2 已入 backlog。
- [x] A8 死链判红；修复后 0 死链；ARCHIVE 含旧 URL 映射；旧入口保留或重定向。
- [x] A9 SKILL.md 边界节存在；无 PR/合并授权语；无其他 skill 点名；脚本无网络调用（`urllib.request`/`http.client`/`socket`/`requests` 零命中，`urllib.parse` 不算）。
- [x] A10 issue #56 正文已更新并引用本 spec 与 R4/R5；不含“不移动”相反表述；docs/backlog.md 有记录。
- [x] A11 全量套件退出码 0 或 2；3 条废止断言有替代断言；测试报告含双 skill 安装与打包实测。
- [x] A12 迁移提交是**签约提交之后的第一个提交**且两者之间无其他提交；`check_spec --git-check --base origin/main` 退出码 0；CI glob 为 `docs/specs/*.md`；`check_docs.py --root . --spec docs/specs/2026-12-08-docs-architect-skill.md` 退出码 0 且 `clause_count ≥ 13`；`check_board --protect-evidence` 退出码 0；迁移日志逐条记录 id/原路径/新路径（16 行 evidence 字段全覆盖），并附“非路径字段零变化”diff 断言。
- [x] A13 用 Python 检查脚本扫描 C12 的 9 处活文件，CLAUDE.md 命中 0；仓库无 CLAUDE.md 与 stub；排除 `docs/specs/**`、`docs/reviews/**`、`**/CHANGELOG.md`、`.dsh-project-memory/**`。
- [x] A14 SKILL.md ≤320 行；3 个 references 各 ≤200 行；templates 未被内联。

## 7. 边界与异常

| 场景 | 期望表现 |
|---|---|
| scan_docs 目标根不存在或越界 | 退出码 2，打印原因，不写文件 |
| 清单缺失时执行 check | 退出码 1，提示先生成 inventory |
| 清单与磁盘不一致 | 退出码 1，逐行列出差异 |
| 相对链接指向不存在文件 | 退出码 1，列出文件与行号 |
| 重复内容命中 allowlist | 告警不判红 |
| 自审问题数不足 15 | 用例判红，补足后重跑 |
| 打包器缺失 | build 退出码 1，不产出半成品 |
| GitHub 不可达 | issue 更新与 CI 校验延后，汇报写明 |
| 迁移提交早于签约提交 | 重排提交顺序，不 revert |
| ledger 证据路径未重写 | protect-evidence 报 MISSING，重跑字段级重写 |
| 出现 CLAUDE.md 或 stub | 用例判红，删除并把引用改为 AGENTS.md |
| 回滚本轮 | revert 迁移提交与实现提交；ledger 由 revert 恢复 |

> 本表即 Step 4 异常路径测试的清单来源：只测这里声明的项。

## 8. 三问完整性检查 + DoR（不过不得开工）

- [x] ① **取值范围**：skill 版本 `\d+\.\d+\.\d+`；SKILL.md ≤320 行；references ≤200 行；inventory 字段名固定；退出码 0/1/2；自审问题数 ≥15；活文件 CLAUDE.md 命中数 = 0；重复阈值 ≥80 字符且跨 ≥2 文件。
- [x] ② **状态流转**：清单 = 无清单（1）→ 生成（0）→ 一致（0）→ 漂移（1）；迁移 = 签约提交 → 迁移提交 → 实现提交 → 三重校验；skill = 目录存在且 frontmatter 合法才可加载。
- [x] ③ **生成逻辑**：inventory = walk(docs, README, specs) → 解析 frontmatter/标题/链接 → 计算 inbound/orphan/sha256/id → 排序写 JSON；check = 读清单 → 比对磁盘 → 校验链接与重复 → 汇总退出码；迁移 = git mv → 迁移点替换 → 字段级重写 → 三重校验。

**DoR 自检**：需求无歧义 ☑（六轮问答已确认，范围清单两条）、技术可行 ☑（机制核实到文件行号）、影响面已盘 ☑（迁移点清单 + 测试清单）。

## 9. 核销记录（Step 5 填写，PR 里引用）

| 条款 | 用例名 | 用例文件 | 结果 | 路径真实性 |
|---|---|---|---|---|
| C1 | `test_c1_skill_structure` | `tests/test_docs_architect.py` | ✅ | 机器：unittest 退出码 0 |
| C2 | `test_c2_inventory_fields` | `tests/test_docs_architect.py` | ✅ | 机器：inventory 字段齐全；负向 `test_c2_check_negative_paths` 同文件覆盖 0/1/2 退出码 |
| C3 | `test_c3_multi_skill_distribution` | `tests/test_docs_architect.py` | ✅ | 机器：脚本与 README 断言 |
| C4 | `test_c4_versions` | `tests/test_docs_architect.py` | ✅ | 机器：check_docs 退出码 0 |
| C5 | `test_c5_gates_and_migration_points` | `tests/test_docs_architect.py` | ✅ | 机器：门禁注册与迁移点断言； test_c5_legacy_allowlist_marked 覆盖 # legacy-layout 标记 |
| C6 | `test_c6_migration_and_docs` | `tests/test_docs_architect.py` | ✅ | 机器：docs/specs 23 份、ship-it/docs 不存在 |
| C7 | `test_c7_self_audit` | `tests/test_docs_architect.py` | ✅ | 机器：报告 ≥15 行 S- 条目 |
| C8 | `test_c8_links` | `tests/test_docs_architect.py` | ✅ | 机器：scan_docs check 退出码 0 |
| C9 | `test_c9_boundary` | `tests/test_docs_architect.py` | ✅ | 机器：边界语与无网络断言 |
| C10 | `test_c10_issue_record` | `tests/test_docs_architect.py` | ✅ | 机器：backlog 含 #56 |
| C11 | `test_c11_test_report` | `tests/test_docs_architect.py` | ✅ | 机器：报告文件存在 |
| C12 | `test_c12_agents_md_only` | `tests/test_docs_architect.py` | ✅ | 机器：活文件 CLAUDE.md 0 命中 |
| C13 | `test_c13_token_budget` | `tests/test_docs_architect.py` | ✅ | 机器：行数断言 |

- 测试报告：`docs/reviews/2026-12-08-test-report.md`
- 核销率：13/13（100%）
- 分级回归：全量套件 233 条（含 18 条新增；0 失败 / 0 错误 / 1 跳过，退出码 2）；check_docs / check_text / scan_docs / protect-evidence 均退出码 0。
- C5 废止项：2026-11-26-v5.2.1-reliability-fixes-redo.md C1 三条目录统一断言随 C6 迁移废止（C5 例外），替代断言见  tests/test_v5_2_1_reliability.py C1 类。

