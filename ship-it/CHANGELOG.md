# Changelog — ship-it

## 6.3.0（2026-12-10）

**看板可读性 + Discovery 模式 + 术语统一 + 测试真实环境**（feature / minor）：

- #72 看板 9 项：图例不拆词、交付物 · 快速链接六项、头部版本迭代标题、完成态去「当前」、决策/测试/时间线最近 5 条 + 折叠、时间线最新在上、工具栏导出 MD、概览状态条 + 三卡重排。
- #73 Discovery 模式：11 项内容清单 / 轮次按需 / 第二轮确认单干或团队并问三问 / 大白话 / 立项闸门（严格「立项」）/ 立项后先分析页再契约。
- #74 术语统一：需求澄清 → 需求分析（看板环 1、SKILL、references、runbook、模板）；旧角色名「需求澄清员」按 allowlist 保留；check_spec 兼容新旧 §1 标题。
- #78 测试真实环境：报告须写 Playwright 路径 / 版本 / 浏览器版本 / 是否降级；未验证即降级由 check_roles 判红；self-check 增开工前环境确认。
- 四条 backlog 小修：B-50 看板「修订」兼容 spec_revision、B-52 看板脚本注入转义、B-53 路径 containment、B-38 关闭事件沿用上一条描述；另加 C10 立项闸门机器校验、C17 版本三处 + README 两处。共 17 条契约（C1–C17 / A1–A17）。

## 6.2.1（2026-12-10）

**流程护栏（#75 / #76）**：

- #75 主脑职责边界：SKILL 硬规则 + 实现文件禁用清单；团队模式实现由前端开发 / 后端开发写；新增 `check_team_writes.py`（pre-commit 与 verify 调用）；ledger 新增 `role_dispatch` 事件。
- #76 日期口径：新 spec 文件名日期 = Asia/Shanghai 当天（允许 `-r2` 后缀），`check_docs` / `check_spec` 校验；CI 固定 `TZ: Asia/Shanghai`；`check_roles` 兼容带后缀 pause 与 `--reviews-dir` 子目录。
- 整改：v6.2.0 主脑实现作废入 patch 并回滚，failure-log 记录违规；新增 C1–C6 / A1–A6 用例。

## 6.1.0（2026-12-10）

**门禁统一 + 看板融合**：

- #59 本地 PR 前门禁统一：`local_check.py` 补 `scan_docs check --manifest docs/manifest.yaml`（六步七跑）、`--pr-base` 改用 `merge-base`、新增 `--dry-run`；SKILL Step 7 闸门改为 local_check + 两条 accept 校验。
- #60 看板与 spec 状态同步：`check_board.py` 增加 `meta.status` 与 `sign_hash` 比较，不一致时给出 `ledger.py derive && gen-board.mjs` 修复命令；`check_spec` / `check_roles` 的 accept 输出追加看板同步提示。
- B-51 看板融合：新增任务树视图（9 环 + 权重 + 进度）、四段进度条、定时摘要（15m/1h）、决策「讨论」列、交付物导航（契约 / 分析页 / preview / 测试报告 / 门禁日志 / 决策依据，点击跳转；缺失显示「缺失」）。
- 文档收口：README 版本、backlog 重复编号（B-28–B-32 → B-45–B-49）、损坏行、孤立行；local_check 注释。
- 新增 C1–C9 / A1–A14 用例；全量套件与四条门禁退出码 0 或 2。

spec：`docs/specs/2026-12-10-v6.1.0-gates-board-fusion.md`。minor。

## 6.0.1（2026-12-09）

**批次 A 工具链小修（patch）**：

- #51 `check_title_scope` 选行修复；#54 看板 S10/sync-hub sha 归一化、gen-board 轮次编号、>105% 判红；#53 sync-hub 退出码口径；#52 跨仓库白名单补 `CHANGELOG.md`；#55 analysis 盘点口径。
- B-26 安全日志补 2026-12-05/12-08 两条；B-31 pre-commit base=merge-base + 全量 spec 守卫 + fail-closed；B-32 测试预算 360 秒。
- 新增 15 条用例；全量 248/0/0/1（315.3 秒 / 360 秒预算）。

spec：`docs/specs/2026-12-09-v6.0.1-batch-a-tooling.md`。patch。

## 6.0.0（2026-12-08）

**集合化分发（major）**：

- 多 skill 分发：`install` 链接全部 skill；`build` 遍历含 SKILL.md 的目录；`update` 打印各 skill 版本；README 增加 Skills 矩阵。
- 目录迁移：契约与证据从 `ship-it/docs/` 迁到 `docs/`（23 份契约 + 1 份证据，正文不变）；迁移提交 docs-only；ledger 只重写 evidence/spec 字段。
- 文档重构：`docs/README.md` 地图、`docs/manifest.yaml` 索引、`docs/ARCHIVE.md` 重定向、`docs/templates/review-report.md`。
- 门禁：`check_text` 覆盖 docs-architect；`check_docs` 每 skill 版本自校验；CI 增加 `scan_docs.py check`。
- 规则：只保留 AGENTS.md，活文档与脚本中的 CLAUDE.md 引用清零；历史档案不改。

## 5.5.0（2026-12-05）

**看板工具链与设计规范 hub（minor）**：

- C1 `new-round` 一键开新一轮（round 事件 + 轮界语义 + 向后兼容）；C2 体积阈值 300KB 自动退化（四档实测入 README）；C4 版本单一事实源收尾（哨兵化）；C5 SKILL.md 398→355 行（细则下沉 clarification.md）；C6 产出物 issue 集合机器比对；C7 `--protect-evidence` 证据白名单；C8 `emit --args-file` 防 shell 吃参。
- C3 记忆库治理：`.dsh-project-memory/` 归档 knowledge-base 后解除跟踪 + gitignore。
- C9/C10 设计规范 hub：living-styleguide 发布 `dist/board.css`+`manifest.json`；ship-it 以 `sync-hub.mjs`+`hub.json` 快照+锁消费，`check_board` S10 三方指纹校验。

spec：`ship-it/docs/specs/2026-12-04-board-hub-tooling.md`。minor。

## 5.4.2（2026-12-04）

**看板表达层 + 流程规则（patch）**：

- C1 时间线改时间正序（最旧在上）；C2 环事件带环名/门禁/用时，备注超 40 字截断 + 悬停看全文；
- C3 待办与阻塞可关闭（`state=done/resolved`），关闭必须带依据，已关闭进独立「已完成」区；
- C4 时间线数据给全量，默认折叠最近 20 条、可展开更早；
- C5 签约/验收汇报改用**可点击文件卡片**交付（不起本地服务、不用截图）；
- C6 决策包三项（轨道/形态/issue）写进 spec §1 + `docs/board/config.json` + 看板徽标；`check_spec` 对 `spec_version>=3` 校验；
- C7 需求定稿=五问 + 范围锁定 + 草稿复核；C8 签约提醒只在定稿后发一次；C9 追问分轮 + 选择器 + R 轮记录；
- C10 概览进度卡显示「已完成 N/9 步」+「当前第 M 步」，消除 Step 2 与 1/9 并排的误解；
- 新增 `check_spec` 校验：标题 issue 编号必须与 §1 范围清单一致（防标题漏 issue，负向实测通过）；
- 清理：删除被跟踪的 `tmp/test-conn.txt`；PR 描述改两段式口径。

spec：`ship-it/docs/specs/2026-12-04-board-express-layer.md`。patch。

## 5.4.1（2026-11-30）

**遗留项修复（patch）**：

- C1 修本机 gitpush skill 合规：裁剪 `~/.dsh/skills/gitpush/SKILL.md` 从 121 行到 ≤60 行 + 补边界语"不由此 skill 决定" + 新建 `push-via-api.js`（Git Data API 推送脚本，凭据用环境变量）。
- C2 修 §2.12 笔误：新 spec 记录勘误（2026-11-28 spec §2.12 "单干"系笔误，实际团队模式，以 frontmatter decisions 为准，不追溯改旧 spec）。
- C3 🔒 修 check_roles.py 轮间隔豁免：C12 轮间隔检查增加"事件触发降级声明"豁免分支（有声明时跳过 >60 秒检查，无声明时向后兼容）。
- C4 版本号 v5.4.1 三处同步。

spec：`ship-it/docs/specs/2026-11-30-v5.4.0-backlog-fixes.md`。patch。

## 5.4.0（2026-11-28）

**改名 + 行数上限提升 + 删除互引校验 + 清理死引用（minor）**：

- C1 删除 test_c8 对已删历史 spec `2026-11-18-process-violation-retrospective-and-gates.md` 的死引用 subTest 块（该 spec 在 commit 1e3fca7 已删）。
- C2 SKILL.md 行数上限统一提到 400（check_text.py LIMITS 360→400、test_c7 断言 350→400、test_text_quality 行数断言 360→400 三处对齐，消除既有口径分裂）。
- C3 活代码与测试中 `git-push-firewall`→`gitpush` 改名（check_text.py / test_text_quality.py / test_process_gates.py，历史 spec/reviews 保留原名不追溯）。
- C4 🔒 删除两 skill 互引校验（check_text.py 互引 error + test_text_quality C1/C2/C3/C4 互引断言与 FAIL 用例，规则变更经用户二轮确认，废止历史 spec 2026-11-20 的 C1/A1/A3 互引条款）。
- C5 版本号 v5.4.0 三处同步。

spec：`ship-it/docs/specs/2026-11-28-rename-and-limit-bump.md`。minor。

## 5.3.0（2026-11-27）

**测试服务器分支策略（minor，含测试套件修复）**：C1 SKILL.md Step 7 新增「测试服务器分支策略」——有测试服务器（Step 2 查 runbook 判定：test/staging 分支、服务器地址、部署脚本）时先提 PR 到 `test`，测试通过后再提 PR 到 `main`，无则直接进 `main`；C2 Step 2 方案自审新增第 7 项与 `project-adaptation.md` 检查清单同步；C3/C4 方案分析与可视化修复报告产出物入契约。同步修复 PR #17 的 7 处测试不同步（路径对齐 `ship-it/docs/specs/`、版本动态读、run_suite FAIL 优先于 SKIP、local_check 编码兜底、check_docs raw docstring、测试残留清理）；check_text SKILL 行数上限 350→360。spec：`ship-it/docs/specs/2026-11-27-test-server-branch-strategy.md`。minor。

## 5.2.1（2026-11-26）

**可靠性修复（patch，8 条）**：针对 v5.2.0 的 13 出错点与 4 结构性缺陷。C1 spec 目录统一 `ship-it/docs/specs/`（迁 13 旧 spec+前缀对齐+ALLOW 双保留）；C2 EXPECTED_VERSION 动态读 SKILL.md（读不到 exit 1）；C3 `spec_flow.py` sign/accept/reconcile（自校验+回滚）；C4 `local_check.py` 1:1 复刻 CI 四步；C5 文档盲区（DUP 核心对阈值 15+`term-glossary.md`）；C6 已验收条款被改强制解冻重跑（WARNING→ERROR）🔒；C7 分轮追问+先查验塑形可查；C8 出错点沉淀记忆。spec：`ship-it/docs/specs/2026-11-26-v5.2.1-reliability-fixes.md`。patch。

## 5.2.0（2026-11-26）

**开发流程增强（minor，17 条优化）**：借鉴 omd/trellis/ship-it 三方对比，落地 17 条契约条款。核心：C1 5 变更轨道+步骤序列；C2 性能工程师（咨询顾问模式）；C3 前端演示页；C4 bug 复现契约；C5 check_writes_before_sign.py 事前拦截；C6 ast-grep/LSP 影响面；C7 代码安全员出有依据方案（P0 不对称否决）；C8 中途变更三分流+冻结+backlog；C9 criterion amendments（revision+台账防改弱）；C10 歧义度自评；C11 ai/human 核销；C12 局部 Git 校验；C13 降级系统化；C14 leaf-guard（DSH 建议启用）；C15 文档质量检查（机器+裁判员 J2）；C16 C8 机器闸门；C17 条款-实现一致性。spec：docs/specs/2026-11-25-v5.2.0-tracks-roles-degradation.md。minor。

## 5.1.0（2026-11-24）

**自身一致性修复（minor，含结构优化）**：修 v5.0.0 升级遗留的 4 个真错误——①SKILL.md 正文两处「当前 v4.7.1」未同步到 5.0.0（现统一 5.1.0）；②文件地图漏列 v5.0.0 新产物 role-glossary.md / check_terms.py / watchdog_daemon.py / install-hooks.py / spec_hash.py（现补全）；③SKILL.md 正文未引用 v5.0.0 新产物（现文件地图补用途说明）；④check_text.py docstring(v4.7.1) 与 argparse(v4.7.2) 版本标识矛盾（现统一 5.1.0）。修 check_docs.py 默认选 spec 的 bug——原硬编码 DEFAULT_SPEC 优先导致默认跑用过期契约比对，改为选文件名版本号最高（SemVer），无版本号降级日期+mtime。spec：docs/specs/2026-11-24-v5.1.0-skill-self-consistency.md。minor。

## 5.0.0（2026-11-23）

**角色清晰化与一致性（major，破坏性：角色改名）**：审查员→监察员、需求澄清员→需求分析师（正文范围替换，历史不改写）；8 角色卡顶部加身份字段；前后矛盾检测机器化（check_text 区间通用化、check_docs 跨文件角色硬属性一致性、新建 role-glossary.md + check_terms.py）；模糊判据机器化（方案自审补放弃什么、契约互审列最危险 1-3 假设、spec 模板补好坏条款示例、Step 1 四零件检查单、issue 分类型、变更防膨胀一问、架构规则测试按项目选用、description 瘦身）；执行模式由用户裁定（单干/团队，AI 不得自选）；主脑回复用户四段式格式；最终交付检查总纲；需求分析师 grill-me 四机制。spec：`docs/specs/2026-11-23-v5.0.0-role-clarity-consistency.md`。major。

## 4.7.2（2026-11-20）

**遗留问题修复**：`run_suite --out` 根校验、failure log 密钥扫描、hook 目录根校验、`check_text` 三路径根校验、CI action pin SHA + 引号、删除 `default_base`（默认 `--base HEAD`）、guard manifest HMAC、reviewer `reviewer_dispatch`/`role_dispatch`/`last_active_at`/`汇总来源` 校验、角色复用、Step 9 清理、版本 4.7.2。spec：`docs/specs/2026-11-21-v4.7.2-fixes.md`。patch。

## 4.7.1（2026-11-20）

**文本质量与边界**：ship-it SKILL ≤350 行、复盘 ≤150 行；Step 7 写明远端写前读上传工具与脚本参数、确认目标分支，PR 仅在验收后创建、合并仅用户；新增 `check_text.py`（行数/禁词/重复/矛盾/互引）；C6 首写标记、C7 暂停前 spec 快照、C8 按 `hash_scope` 校验历史 hash、C10 `pre_commit_check.py` + `install-hooks` + CI 留证、C11 审查员末轮 `last_active_at`、C12 `汇总来源` 路径校验。spec：`docs/specs/2026-11-20-skill-concision.md`。patch。

## 4.7.0（2026-11-19）

**契约闸门与文本精简**：签约/验收只认严格“签约”“验收”；`check_spec.py` 四阶段（draft/spec/verify/accept）+ 5 列核销；`check_roles.py` 五阶段（start/pause/sign/verify/accept）+ start artifact；`check_docs.py` 全文一致性；审查员只读可写 7 类记录；契约变更先暂停；失败分类三次尝试。spec：`docs/specs/2026-11-19-contract-gates-and-concision.md`（C1–C18/A1–A19）。minor。

## 4.6.0（2026-11-18）

**团队模式监督角色与角色矩阵（用户裁定：删改动说明员、代码审查员改名代码安全员、新增审查员/裁判员）**：团队模式此前只有「主脑 + 开发 + 代码审查员 + 测试员 + 改动说明员」，缺运行期异常/偷懒分诊与规则符合性检查；且「代码审查员」与新增「审查员」撞名、改动说明员只起草报告而主脑仍需汇总。本次按用户要求调整。

- **角色调整（8 个常设角色）**：主脑 / 需求澄清员 / 后端开发 / 前端开发 / **代码安全员** / **审查员（异常与偷懒审查）** / **裁判员** / 测试员。
  - **删除「改动说明员」**：Step 6 五项报告由主脑汇总团队产出（安全审查报告/测试报告/裁判单/核销表）后起草；裁判员 J4 只审合规、不代写。
  - **原「代码审查员」改名「代码安全员」**：团队模式形态 1–3 必执行；**测试通过后**做安全检查（安全漏洞/依赖/权限/敏感信息/安全相关重复接口）；代码审查（正确性/质量/注释/重复功能）由**代码安全员**；**测试员只做验收测试**。
  - **新增 `references/security-kb.md` 安全审查库（C17/A16）**：OSV/GitHub Advisory/NVD/CISA KEV/EPSS/endoflife.date 数据源；SonarQube/SonarScanner 可选适配（`SONAR_HOST_URL`/`SONAR_TOKEN`/`SONAR_PROJECT_KEY` 只读环境变量，token 不入库/入报告）；Semgrep/CodeQL/Bandit/npm audit/pip-audit/OSV-Scanner/Trivy/Grype/OWASP Dependency-Check/gitleaks/trufflehog/Checkov/kics/Syft/ZAP 工具矩阵；KEV/可达性/修复版本/CVSS/EPSS 定级（P0–P3）；报告模板；周/月更新机制；离线降级。每次审查记录来源+日期，无网络/无工具标「未联网核验/工具缺失」，不得凭记忆说「最新」。
  - **角色边界与设计/测试标准（C19/A18）**：代码审查（正确性/质量/注释/重复功能）归**代码安全员**，测试员**只做验收测试**（找问题/给建议，不审代码）；前端有 `design.md` 必须遵循，无则先问是否建立标准（首次/新项目），否则按用户经验总结；后端遵循后端+数据库标准；团队模式形态 1–3 测试员必执行，主脑单干必须自测。
  - **图像审查与测试执行环境（C20/A19）**：审查员优先图像输入模型，收到图片/截图报告主脑，由主脑决定是否派临时识图子智能体，结果经审查员汇总；测试员必要时使用实际可控 Windows/macOS 工具，浏览器真实操作+截图汇总，Playwright 环境提前适配，不可用声明降级。
  - **作者署名与商用说明（C22/A21）**：README / SKILL / team-mode 增加作者 xianzhe.zhao（互联网公司 8 年 IT 技术岗，转 AI 产品架构师）；MIT 免费使用/商用，商用请注明出处并邮件 971554652@qq.com（友好请求，不改 MIT）。
  - **审查员生命周期（C23/A22）**：审查员从签约到 PR 创建/Step 9 完成不得结束；同一会话复用，inactive 不是结束标志，主脑必须唤醒；只有下游无任务、无内容可汇总时才可结束。
  - **契约互审与质疑（C21/A20）**：需求模糊或跳过需求澄清员时，主脑+审查员+裁判员至少 1 轮互审（假设/反驳/替代/风险/全局影响）后再向用户总结最终契约；审查员汇总每个子代理报告前必须自己分析并至少反问 1 个问题，拿到回答后再总结；主脑可反向质疑；未解决疑问不得向用户呈现为最终结论。
  - **新增「执行中需求变更/重签约」（C18/A17）**：主脑先回应用户 → 回 Step 2 改 spec → 通知审查员暂停所有子智能体并盘点进度 → 更新契约给用户重新签约 → 签约后审查员汇报进度、主脑按角色判断继续/重派，受影响 J1–J4/测试/安全闸门重跑；暂停期间不跑旧契约，已产出保留；宿主无中断能力时等在跑子智能体到安全点/自然结束，只停止新派发并记录「未能立即停住」。
- **新增「审查员（异常与偷懒审查）」**：子代理失败/超时/空产出/仅元信息/产出不可追溯/工具被拒/上下文超限/明显偷懒/疑似偏移时判 P0–P2；可直接向子代理发 `continue`/`retry_same`（同任务同条件）；换模型/换 prompt/缩范围/新派发/续派交主脑；同一任务初次 + 最多 2 次重试 = 共 3 次尝试，第 3 次失败带报错原文、尝试次数、已试方案、建议上报；**默认每 1 分钟主动巡视所有成员（含主脑/裁判员/代码安全员/测试员/开发），发现 inactive 未完成/主脑 idle 有剩余任务/running 无进展即催办/上报；主脑不轮询审查员；无异常每 5 分钟心跳；宿主不支持定时则事件触发巡视并声明降级**；后台审查降级为「主脑证据包 + 仓库落地物」，报告强制写「后台可见性：完整/降级/不可见」，禁止声称审查不可见对象。
- **新增「裁判员」**：J1 签约前 / J2 编码后 / J3 核销前 / J4 验收前做规则符合性审计（用户约束 / 项目 AGENTS.md·CLAUDE.md·rules / agent 目录 / 全局 AGENTS.md / skill 正文 / spec / 任务树·看板）；**不执行测试、不审代码**（测试执行归测试员；代码审查+安全检查归代码安全员；J2 只审流程/文档/自检；J3/J4 在测试+审查/安全通过后按测试员报告与代码安全员结论审契约；裁判单引用测试员报告与代码安全员结论）；防主脑未等子代理结论就推进、自判核销/验收/PASS、未按 spec 派发、提前合并 PR、擅自扩大范围；防子代理超作用域、改 spec、跳自检、只回元信息、伪造测试结果、明显偷懒；BLOCK 可阻断进入下一步（≤2 轮），PASS 不替代用户验收与 `check_spec.py`；裁判员不是最终裁定者。
- **主脑-审查员双向心跳**：主脑是唯一用户对接人、不亲自执行测试/开发；用户提问优先回复当前状态/在等什么；审查员无异常每 5 分钟心跳，主脑 5 分钟无审查员消息 → 主动询问/唤醒审查员重试；审查员 5 分钟无主脑确认 → 再次上报/唤醒主脑；双方卡住 → 主脑换新审查员并记录尝试次数。
- **新增「角色按需启用矩阵」**：形态 0 单干 / 1 小改 / 2 中改 / 3 大改高风险；代码安全员/审查员/裁判员在团队模式形态 1–3 必执行；需求澄清员按需；测试员在形态 1–3 必执行（主脑单干例外且必须自测）；前后端只派相关侧；深度安全审计/方案评审/发布验证为可选专项，不新增常设角色。矩阵只决定「派谁」，不降低任何闸门。
- **文档同步**：`team-mode.md` 角色表/角色卡/派发协议/矩阵/协调原语/DSH 映射/失败表/契约把控；`SKILL.md` 团队模式节、Step 2/3/5/6/7、关键原则 11、常见坑、反偷懒/反越权红线、版本 4.6.0；`README.md` 团队模式节；`docs/deploy-runbook.md` 服务红线 + 监督规则源；`spec-template.md` §1 用户约束/决策展示 + §2 角色矩阵 + §9 裁判员行。skill 正文零模型名；9 步编号、核销、用户验收不变。
- **平台事实**：DSH `send_message` 支持同一 subagent 树任意成员互发（含兄弟/堂兄弟/回主脑；源码 `tool-subagent-control/src/list-agents.ts:48-50`、`subagent/src/manager.ts:561-586`、`sibling-messages.spec.ts:196-221`）；子代理看不到主脑后台 job/会话日志，故后台审查按证据包降级。
- 版本 4.5.0 → 4.6.0（minor，向后兼容：单干/mini-spec 不启用监督角色时行为与 4.5.0 一致）。
- spec：`docs/specs/2026-11-18-reviewer-judge-roles.md`。

## 4.5.0（2026-11-17）

**运行时自适应模型派发（取代静态分配表）**：团队模式模型分配此前是「runbook 角色分配表静态绑定」——配置变更 / 会话策略固化 / 模型下线都要人工改表，且本会话实测发现 2 条路由会话固化被拒、deepseek-account 未记录（用户：「每次调整也不是办法」）。本次把派发决策移到运行时。

- **`references/team-mode.md` 新增「派发时模型决策」节**：默认路由优先（派发不指定 provider/model，宿主默认路由/继承会话模型）；动态挑选仅限两类触发（硬能力不满足 / 用户显式要求），查本会话实际放行集合按硬 > 软 > 性价比过滤，DSH 显式入口 `workflow` 的 `agent(prompt,{provider,model})`；硬能力未知先探针（实测为证 🔒）；路由不可用自动回退（放行候选 → 主脑自做/降级）+ 汇报注明，不停摆、不每次问用户；真源 = 本会话实测，非静态白名单 / runbook 历史列。
- **模型发现流程第 5 步改「记录能力注册表」**：不维护角色 → 模型分配表；注册表模板删分配行、加默认路由记录；复核触发「重分配写回」改「更新能力注册表」+ 默认路由变动触发；主脑角色卡、失败处理表同步（+2 行）。
- **`SKILL.md` 团队模式 bullet 与 `README.md` 同步**为「模型派发运行时自适应」；skill 正文零模型名；9 步语义不变。
- **`docs/deploy-runbook.md` 删「角色分配 · 办公/家用环境」两节**，改为每环境「默认路由」记录；家用节解冻并写回本会话实测（会话 `dsh-b6f0b86e-6954`：bailian-tpp 5 放行 + 2 会话固化受限，deepseek-account 2 放行）；环境识别家用行补全实测配置真源（SENCER / `C:\Users\ASUS\.dsh\profiles\desktop\cordis.patch.yml`）。
- **v4.3.0 spec §1 加指针注释**：角色分配表机制已被 v4.5.0 取代（历史条款不改写）。
- 测试员图像输入硬要求 🔒 与「实测为证」保留不变（用户裁定）；性价比仍为动态挑选分支内的软排序因子。
- 版本 4.4.2 → 4.5.0（minor，向后兼容：旧 runbook 分配表被忽略，不强制迁移）。
- spec：`docs/specs/2026-11-17-runtime-model-dispatch.md`。

## 4.4.2（2026-11-17）

**交付后体检修复**（体检脚本 + 人工复核；无新增 spec，按 mini-spec / 纯文档处理）：

- **修 `build.ps1` 缺 UTF-8 BOM 的真 bug**：无 BOM 的 UTF-8 中文在 Windows PowerShell 5.1 下被按 ANSI 解码，`Parser::ParseFile` 报 **5 个语法错误**（L21 意外标记 `bytes`、L12 缺 `}`），`.\build.ps1` 在 PS 5.1 下**完全不可用**（本机默认 shell 即 5.1，`Get-Command pwsh` 不存在）。加 BOM 后 `PARSE_OK`，并**实跑成功**产出 `dist/ship-it.skill`（59410 bytes，skill 校验通过）。属**预存在缺陷**（脚本自 `000ef3e` 未改），非本次引入。
- **README 补齐目标驱动编排**：团队模式节新增 bullet（启用时机 / 树结构 / 派发标识 / 核销目标树行 / 验收后关目标，含 v4.4.1 的 `paused` 与轮次口径）；文件结构 `team-mode.md` 描述补「目标驱动编排」。
- **v4.4.0 spec §1 加指针注释**：说明 C5 已修订为「分母 Step 1–5 叶子」，避免读者按 §1 签约摘要的旧口径理解（不改历史条款正文）。
- 版本 4.4.1 → 4.4.2（patch）。

## 4.4.1（2026-11-17）

**契约补口：`paused` 语义 + 阻塞轮次口径**。v4.4.0 自举实跑暴露两处"只有名字、没有规则"的空白，本次按用户裁定补齐（spec：`docs/specs/2026-11-17-goal-orchestration-contract-gaps.md`）。

- **`paused` 从枚举补成完整语义（C1/C2）**：仅用于"等外部输入的短期暂停"；进入必须同时写**暂停原因**与**恢复条件**（缺一只能保持 `active` 或置 `blocked`）；恢复条件满足 → 回 `active` 或直接 `done`；**Step 5 核销前 Step 1–5 分组内 `paused` 必须为 0**，否则核销不合格；`paused` 不计入 done、不等于不阻塞；不得用于"以后再说"（那属 `retired`/`blocked`）。防的是"把卡住的叶子标成 paused 逃避核销"。
- **"连续 3 轮"明确为 3 个自动续轮（C3）**：以 `get_goal` 返回的 `roundsStarted` 为准，**不得**用汇报次数或重试次数替代；宿主无该计数时降级为"每轮汇报显式记录同一阻塞出现次数"并注明"轮次口径降级"。
- **两文件同口径（C4）**：`SKILL.md` Step 6 的 blocked 段与 Step 5「目标树」行说明同步；9 步流程、闸门、核销、用户验收语义不变。
- 版本 4.4.0 → 4.4.1（patch，契约澄清、向后兼容）。

## 4.4.0（2026-11-17）

**目标驱动编排（团队模式可选增强）**：团队模式此前只靠主脑会话上下文维护进度——换模型、上下文压缩、跨天续做时，主脑必须重读全部文档才能恢复"做到哪、剩什么、卡在哪"（2026-11-17 实测一次中断重读约 40k token）；且 Step 5 核销表由主脑自填，与「禁止自证」存在缝隙。本次把 DSH 既有原语（`create_goal` + `timeline_*`）写进团队模式流程，让进度外置为机器可查的状态。

- **`references/team-mode.md` 新增「目标驱动编排」节**：何时启用（签约时问用户，主脑不代选，未答=不启用）、目标生命周期表（创建/进行/关闭/阻塞，阻塞须连续 3 轮）、任务树结构（按 Step 1–9 分组、叶子为可检查动作、节点 ≤40）、派发标识（`Timeline: tree=…; tasks=…`，条款号不得被替代）、进度写回（状态与汇报冲突以树为准）、Step 5 核销增强（「目标树」行，与 check_spec.py 并列独立）、中断恢复（`timeline_pull` 恢复，不重读文档）。
- **`team-mode.md` 协调原语表 +2 行**（目标生命周期、任务树）与其 DSH 映射（`create_goal`/`update_goal`、`timeline_tree`/`timeline_tasks`/`timeline_pull`/`timeline_read`）；模型列表映射修正为 `list_subagent_models`。
- **`team-mode.md` 模型发现流程新增第 6 步「派发可行性预检」**：DSH 子代理白名单 `allowedModels` 在会话创建时固化进事件流，改配置只对新会话生效；区分两类报错（`has no configured model` = 模型池无此 ID；`not allowed for this Session` = 会话白名单未放行 → 新开会话，不反复改配置）。第 1 步配置路径修正为 `~/.dsh/profiles/<profile>/cordis.patch.yml`（旧版 `settings.yaml` 可能不存在）。
- **失败处理表 +5 行**：目标/任务树原语不可用、子代理无 timeline 工具、节点超 40、会话白名单固化、目标已存在（续做复用）。
- **`SKILL.md` 五处同步**：团队模式 bullet 增目标驱动（含收益/成本口径）；Step 2 签约节增"顺带问是否启用目标"；Step 5 核销表增「目标树」行及并列必要条件说明；Step 6 增"验收后关闭目标、未验收不得关闭"；流程总览表与文件地图同步；description 补目标树机器行。全文**零模型名**（模型信息仍只在 runbook）。
- **`docs/deploy-runbook.md` 改为按环境分节**：新增「环境识别」节（办公环境：`USERDOMAIN=CORP` + 公司代理；家用环境：无域无代理；都不匹配记「未知环境」且只用会话默认模型）；「模型能力清单」拆办公环境（`aipro` 3 模型实测：`DeepSeek-V4.1-Flash-1017` 1M 图文、`GLM-5.2-NVFP4` 512K **纯文本**、`QWEN3.8-27B-FP8-256K` 256K 图文）与家用环境（`bailian-tpp` 15 模型历史记录，标注本机未实测）两节；「角色分配」同样分环境（办公环境测试员不能用纯文本 GLM）。修正 5 处与实测不符的配置事实，记录会话策略固化机制与两类报错含义；并在新会话 `dsh-1812d807-63a2` 实测三条路由全部放行（C8 闭环）。
- **自举实测发现并修订契约缺陷（C5）**：原 C5 要求核销时点「目标树 X = Y 且无未完成叶子」，但任务树按 C2 覆盖 Step 1–9，其中 Step 6（用户验收）与 Step 9（清理）只能在 Step 5 之后完成 → 核销时点必然存在未完成叶子，形成死锁。修订为：**分母只计 Step 1–5 分组的叶子**，核销通过后 Step 6–9 叶子仍须全部 `done`，**全树 100% 在 Step 9 收尾汇报给出**。spec C5、SKILL.md Step 5、team-mode.md「核销增强」与测试断言同步。
- 版本 4.3.0 → 4.4.0（minor，向后兼容：不启用目标时流程与原版完全一致）。
- spec：`docs/specs/2026-11-17-goal-driven-orchestration.md`。

## 4.3.0（2026-11-16）

**成本感知模型分配 + Token Plan 模型注册表落地**：团队模式模型分配此前只按「能力」（图像输入/大上下文/定位）排序，不考虑成本——在 Token Plan 订阅（Credits 动态计费 + 限时折扣）下可能把最贵旗舰分给所有角色。本次把性价比加为能力满足后的软排序因子，并将本机 DSH 宿主 Token Plan 模型分析落地为本仓库 runbook。

- **`references/team-mode.md` 新增通用成本/折扣感知原则**（零模型名）：角色能力要求表加「性价比是能力满足后的软排序因子」（硬要求 > 软要求 > 性价比，成本不得覆盖硬能力）；模型发现流程第 5 步加性价比排序（按 Credits 消耗/折扣窗口，高并发/批量角色优先轻快模型）；复核触发加「订阅价格/折扣变动（促销开始/结束、模型到期下线）」，到期模型按 runbook 回退备注切换；注册表模板加可选「成本档位/折扣」列（能力列必填，促销到期须写回退模型）。
- **`SKILL.md` 团队模式 bullet 与 `README.md` 同步**为「模型分配能力+性价比驱动」；SKILL.md 全文零模型名。
- **新增 `docs/deploy-runbook.md`**（本仓库 runbook）：DSH 宿主 bailian-tpp 15 个文本模型能力清单（上下文/图像输入/定位，经探针实测）+ 六角色成本感知分配表（测试员硬要求图像输入）+ 价位/折扣表（夜间 4 折/5 折、qwen4-max-preview 预览期 2 折/夜间 0.8 折、2026-11-25 到期回退）+ 场景选型建议 + 系统形态/部署通道/核心功能清单/回滚卡/服务红线。
- **新增 `docs/security-review-log.md`**：本仓库首次安全审查日志，记录本次零依赖纯文档改动的零新增攻击面结论。
- 版本 4.2.0 → 4.3.0（minor，向后兼容：成本原则为追加规则，成本列为可选）。
- spec：`docs/specs/2026-11-16-token-plan-model-registry.md`。

## 4.2.0（2026-11-15）

**CI/CD 自动发布通道**：skill 部署相关内容此前全部假设"agent 手动/脚本部署"；本项目用户已在实际项目落地 GitHub Actions + 自托管 Runner 双分支自动发布（test→测试环境、main 合并→生产），本次为 9 步流程补上 CI/CD 通道（条件分支，不影响手动部署项目）。

- **前置「判断系统形态」新增「部署通道」维度**：手动/脚本部署 vs CI/CD 自动发布；判定依据 = 项目文档与流水线配置文件（`.github/workflows/`、`.gitlab-ci.yml`）中的分支→环境部署映射（只有测试/构建 job 不算）；CI/CD 时把 分支→环境→workflow 名记入项目 runbook；无法判定直接问用户。
- **Step 4 部署测试系统拆双通道**：通道 B（CI/CD）= 推分支触发 → **等 workflow 结论 success** → 核对线上版本/产物与待测 commit 一致 → 才跑回归；workflow 失败/取消/卡住 → 遇阻即停，**禁止手动部署绕过**（环境与 git 漂移，下次自动部署覆盖手工改动）。手动部署指引原样保留为通道 A。
- **Step 6 加验收前部署确认**：通知用户"测试环境已更新"前必须确认 workflow success 且线上版本与待验收 commit 一致，不让用户验收旧版本；汇报模板新增"部署"行。
- **Step 8 补 CI/CD 发布语义与回滚变体**：合并 PR = 触发生产部署（合并就是发布动作，用户验收未过不得合并）；workflow 绿灯不免除独立端到端验证；回滚预案表加 CI/CD 变体——当前版本 = main commit/成功 run，回滚动作 = `git revert` 推回 main 自动重部署或重跑旧 run；禁止手改服务器回滚，应急介入事后以 commit 补回。
- **常见坑表 +3 行**：workflow 未完成就跑回归（旧版本假通过）/ 为消流水线警告 `|| true` 吞掉真失败 / 手改服务器救火（真源漂移下次被冲掉）。
- **`references/project-adaptation.md` 逐项替换清单与接入检查清单补 CI/CD 项**：分支→环境→workflow 映射、runner 形态、CI/CD 回滚方式、workflow 状态查询命令。
- spec：`docs/specs/2026-11-15-cicd-auto-release-adapt.md`。

## 4.1.0（2026-11-11）

**防能力幻觉与防契约逃逸**：补两道"同源共错"防线（agent 既是执行者又自判合规的漏洞）。

- **测试员角色卡加「实测为证」硬约束**（`references/team-mode.md`）：声称"不支持图片输入"前**必须先发一张探针图实测**，只有实测失败才能降级；凭记忆/印象直接说"不支持"就降级 = 违规。降级决定必须附实测失败证据（哪张图、什么报错）写入测试报告。失败处理表新增"凭记忆声称不支持"行。直击"明明支持图片输入却说不支持"的能力幻觉根因。
- **SKILL.md 关键原则新增第 10 条「禁止自证」**：agent 不可自判合规，关键节点（mini-spec 资格 / 纯文档免流程资格 / 核销✅ / 能力声明）必须机器可查或用户确认。执行者 ≠ 裁定者。
- **新增「反偷懒红线」清单**（SKILL.md 常见坑表后）：覆盖四种偷懒场景——滥用 mini-spec 快速通道 / 滥用纯文档免流程 / 跳过需求澄清 / 测试从代码派生或核销表自填✅，每种加"不可自判"约束。
- **mini-spec 与纯文档免流程加「资格不可自判」约束**：门槛由客观事实（文件数/接口签名/表结构/权限/外部输入）判定，不由 agent 主观判断；**改动涉及流程规则/skill 本身时不可免流程**（本次改动即范例：改 skill 规则走了完整 spec）。
- 调研来源：业界"evidence-first / trust but verify"共识（[Evidence-First Agentic Verification](https://arxiv.org/html/2610.17724v1)、[Verification and Self-Improvement in Agentic AI](https://arxiv.org/html/2610.10611v2)）。
- spec：`docs/specs/2026-11-11-anti-hallucination-anti-bypass.md`。

## 4.0.0（2026-11-06）

**破坏性重排**：8 步 → 9 步，新增需求澄清与提示词优化步骤 + 技术蓝图节（spec 契约模式不变）。

- **新增 Step 1 需求澄清与提示词优化**（每次做、分轻重）：用户提示词不够好/不准确时，方案自审在错误前提下盘能力全浪费；本步消除"歧义税"——联网搜索 + 向用户提问 + 主脑优化，输出优化后需求 + 澄清记录进 spec，签约时展示给用户确认。团队模式派需求澄清员 subagent（联网搜索+分析+输出问题清单，不直接面对用户）；单干主脑兼任。调研来源：Spec-Driven Development（specdriven.ai 6 阶段含 Clarify）。用户看到优化后的专业表述，间接学到"原来该这么问"。
- **spec 新增技术蓝图节**（第 3 节）：前端/后端/数据库/环境依赖 4 子领域，按涉及领域填、不涉及写"无变更"；项目有 design.md 时前端子节引用并声明遵守。编码前定技术契约，避免边写边改。调研来源：SpecKit（多领域蓝图文档）。
- **spec 新增需求澄清记录**（第 1 节）：原始需求 → 优化后需求 + 优化说明 + 用户问答，签约时展示。
- **契约条款支持受保护规则 🔒 标记**：不可被悄悄改的业务事实标 🔒，改需显式 Diff 等用户审批——防"同源共错"（实现/测试/验收都由同一 Agent 解释，一致通过却偏离业务）。调研来源：微软拆解 SDD。
- **步骤重编号 8→9 整数步**（去 X.Y 子号）：原 Step 1–8 顺延为 Step 2–9，新增 Step 1；TL;DR 表 9 行；前置系统形态表 Step 引用同步（Step 3→4 部署、Step 7→8 发布）；安全增量检查归入 Step 2；DoR 自检加入第 8 节。
- **check_spec.py 适配新 9 节布局**：REQUIRED_SECTIONS 含技术蓝图（节 3）；条款节 4→5；验收节 5→6；非目标节 3→4；三问节 7→8；边界节 6→7；核销节 8→9。旧 8 节 spec 用新校验器会报缺技术蓝图节（属主版本预期行为）。
- **team-mode.md 新增需求澄清员角色卡** + 角色能力要求表 + 9 步引用同步。
- spec：`docs/specs/2026-11-06-v4-restructure.md`。

## 3.1.4（2026-11-03）

- **分配改为显式配置驱动**：角色 → 模型分配表明确为项目 runbook 配置（模型名只存在于配置，**禁止写死在 skill 正文或代码**）；「模型能力扫描与重分配」机制固化为：触发（用户更新模型列表 / **会话实际路由出现配置未记录的模型名** / 能力异常）→ 联网核实 + 探针 → 重分配 → **写回配置**，下次组队生效。
- **glm-5.3 入册**（实例）：会话实际路由 glm-5.3 而 DSH settings 模型列表未声明——**配置滞后于实际路由**的实证；联网核实其能力（编程最强开源、较 5.2 +50%、Agent 任务进阶、更省输出 token）后入册并升级分配：代码审查员 / 后端开发首选 glm-5.3。
- 复核触发新增"实际路由出现注册表未记录的模型名"条款（team-mode.md / SKILL.md 同步）。

## 3.1.3（2026-11-03）

- **模型发现流程新增「联网核实能力定位」步骤**：模型列表出现主脑不熟悉的新模型时，联网搜索官方文档/发布页确认"擅长定位 + 输入模态"，写入注册表「备注」列；**禁止凭记忆猜新模型能力**；查不到 → 按"无特殊能力"处理，不分配有硬要求的角色。复核触发同步加"新模型 → 联网核实"。
- 注册表模板更新：备注列改为"擅长定位（联网核实）"，图像输入列改为"官方声明 + 本环境探针"。
- 仓库 runbook 模型池完成首次联网核实（9 个模型全部定位）：**qwen3.7-plus / qwen3.8-flash / qwen3.8-max 官方为多模态（图像输入）** → 测试员理想人选 = qwen3.8-max（本环境是否透传图像需首次探针，失败回退主脑 `read_image`）；glm-5.2 专注 Coding/长程任务 → 审查员理想人选；kimi-k2.7-code 编程特化省 token；deepseek-v4-pro 百万上下文长时序推理优势（含来源链接，见 `docs/deploy-runbook.md`）。

## 3.1.2（2026-11-03）

- **实测修正 teammate 模型路由**：`spawn_teammate` 创建的 teammate **继承主脑会话模型**（用户在对话中选择的模型），**不是** `agent-default-model`——v3.1.1 写的"继承 agent-default-model 路由"有误，已更正（实测：主脑为 glm-5.3 时 spawn 的 teammate 为 glm-5.3，teammate 自报确认；`agent-default-model` 仅在会话未选模型时作为默认落点）。
- `list_agents` 的 `model` 字段为成员注册时模型，会话中途切换不回写——以实际执行为准（注明，防误判）。
- 涉及 `references/team-mode.md` 的 DSH 映射表与仓库 runbook 的「模型路由」节。

## 3.1.1（2026-11-03）

- **修正 DSH 映射与模型发现流程**（按当前 DSH 实测工具集）：删除不存在的 `list_subagent_models` 引用——模型列表改为"宿主工具优先；DSH 读 `~/.dsh/settings.yaml`（`agent-default-model` 给默认路由 + `llm-pi-ai.providers.*.models` 给模型池与上下文窗口）"。
- **指定模型的真实入口**：`subagent` / `spawn_teammate` / `subagent_fork` 均无模型参数（走默认路由）；**按调用指定模型 = `workflow` 的 `agent(prompt, {provider, model})`**（批量编排入口），`subagent_claude_code` / `subagent_codex` 切换 CLI 后端。
- **截图认证降级补充**：宿主主脑自带读图能力时直接由主脑核验（无需测试员模型具备图像输入）。
- 仓库 runbook（`docs/deploy-runbook.md`）按当前环境重写模型能力清单：qwen-token-plan-cn 模型池 9 个（deepseek-v4-flash/pro、glm-5.2、kimi-k2.6/k2.7-code、qwen3.7-max/plus、qwen3.8-flash/max）、默认路由 deepseek-v4-pro、图像输入全部"未声明未探针"、删除旧 aipro 环境的"≤4 张/轮"限制。

## 3.1.0（2026-11-03）

**新增团队模式执行形态**（8 步流程、闸门、契约模式不变；spec：`docs/specs/2026-11-03-team-mode.md`）：

- **新增 `references/team-mode.md`**：6 张角色卡（主脑 / 后端开发 / 前端开发 / 代码审查员 / 测试员 / 改动说明员，各含职责 / 输入 / 输出 / 能力要求 / 形态 / 闸门）、角色能力要求表、模型发现流程、注册表模板、派发协议（subagent prompt 模板）、截图协议、失败处理与降级。
- **能力驱动的模型分配**：skill 正文不硬编码具体模型名或模型特有数值限制；首次组队拉模型列表（DSH `list_subagent_models` / 其他环境 provider 接口），列表未声明的能力（如图像输入）用一次性实测探针确定，记入项目 `docs/deploy-runbook.md`「模型能力清单」节；角色 → 模型按能力匹配、用户偏好优先；仅当出现新模型 / 模型移除或改名 / 用户报告能力异常时增量复核。
- **新增审查闸门**（Step 2 与 Step 3 之间，团队模式）：审查员 subagent 做四项审查（安全增量 / 废代码 / 重复功能 / 注释审核），高危问题打回对应开发角色，修复后复审，最多 2 轮。
- **测试员 = 持久 teammate**（多轮记忆，必须图像输入能力）；其余一次性角色用 subagent（主脑统一派发）；teammate 创建失败 → 降级 subagent。
- **改动说明员**测试通过后起草五项报告（重点变更 / 验收标准清单 / 测试步骤与预期 / 回滚方式 / 明确请求），主脑审核后交付用户。
- **主脑自动触发判断**：多文件 / 全栈 / 用户明确要求 → 组队；mini-spec 快速通道单干；用户可随时否决。
- SKILL.md 新增「团队模式」节 + 文件地图条目（总行数 ≤500）；frontmatter 版本与 CHANGELOG 对齐（修复 3.0.0/3.0.1 漂移）。
- **发布后微修（同日）**：README.md 版本同步（内容总表 / 新增「v3.1.0 变了什么」节 / 更新记录表）；SKILL.md 项目适配节补注 `examples/baobao-deploy/SKILL.md` 位于仓库根目录（不在 skill 目录内），消除相对路径歧义。

## 3.0.1（2026-11-02）

- **`check_spec.py` 支持承接式条款编号**：条款编号校验从"必须从 C1 起"放宽为"连续即可"（如 C1、C2、C3 或 C13、C14、C15），支持多 spec 项目按项目级序列续编（实例：Resume 项目 2026-10-31 spec 用 C1-C12，2026-11-02 spec 承接 C13-C16，test 文件组名与之一致）。跳号/重号/乱序仍被拦截。

## 3.0.0（2026-10-31）

**破坏性重排**：编号从 0–7（12 个环节）改为干净的 1–8 步；产出物与检查项大幅削减；安全审查从"按次"改为"周期"。spec 契约模式不变（spec = 唯一事实来源，用户确认 = 签约，spec-first）。

### 编号映射（旧 → 新）

| v2.1.2 | v3.0.0 |
|---|---|
| Step 0 需求安全审查（按次，联网核验） | 周期安全审查（流程外，默认每月一次 / 高危每周）+ Step 1 前增量检查 |
| Step 0.5 方案自审（《开发方案卡》） | Step 1.1（并入 spec 的「方案自审」节，不再另出卡片） |
| Step 0.6 spec 契约落盘 | Step 1.2–1.5（落盘 / 三问 / 签约与 spec-first / 快速通道） |
| Step 1 编码 + 自检 | Step 2（2.1 验证无异常 / 2.2 UI 视觉自测 / 2.3 一致性复查六项） |
| Step 2 契约派生测试脚本 | Step 3.1（支柱 2：新功能达标）+ 3.3（路径真实性核销，条件触发） |
| Step 3 部署测试系统 + 只读冒烟回归 | Step 3.2（支柱 1：核心功能没修坏，分级回归）+ 3.4（部署测试系统 + 跑回归） |
| Step 3.5 契约核销表 | Step 4 |
| Step 4 用户验收 | Step 5 |
| Step 5 版本管理 + PR | Step 6 |
| Step 6 合并后发布正式系统 | Step 7 |
| Step 7 清理 + 变更记录 | Step 8 |

### 主要变化

- **产出物削减**：《开发方案卡》并入 spec 的「方案自审」节；《安全审查卡》废除（改为周期审查日志）；PR 说明从五块减为四块（版本号+变更摘要 / spec 路径+核销表+安全声明 / 测试情况（两支柱）/ 影响面+回滚）。
- **检查项收敛为两支柱**：① 核心功能没修坏——分级回归（触及核心 → 按 runbook 核心功能清单回归；不触及 → 轻量冒烟：路由可打开 + 无未捕获 JS 异常 + 无 5xx）；② 新功能达标——每条 C 条款至少一个用例。异常路径只测 spec「边界与异常」声明的场景，不再自由发挥。
- **安全审查周期化**：默认每月一次、高危项目每周，输出到项目 `docs/security-review-log.md`；每次变更只做增量检查（有无新增依赖 / 新外部输入面），无新攻击面时 PR 里一句话声明即可。P0 未清零不开工/不发布的规则保留。
- **核心功能清单一次性确认**：首次接入项目时问用户要（核心路由/接口/模块），写进 `docs/deploy-runbook.md`，之后每次变更直接读取，不再每次询问。
- **用户验收闸门放宽**：接受"测试没有问题 / 没问题 / 提交 PR / 发吧"等明确验收表述；回复含糊时主动询问"测试是否无异常？可以进入下一步吗？"。
- **条件附加保留**：鼠标操作路径真实性核销（定位/浮层/菜单/下拉类改动）、UI 坐标断言、一致性复查六项——触发条件不变，编号随新步骤走。
- **`check_spec.py` 适配 8 节 spec 布局**：必需节改为 1 背景与目标 / 2 方案自审 / 3 非目标 / 4 契约条款 / 5 验收标准 / 6 边界与异常 / 7 三问；核销表在第 8 节。**注意：旧布局（6 节 + 第 7 节核销）的 spec 会在新校验器下失败**——主版本升级，属预期行为，旧 spec 按新模板补「方案自审」节即可。
- `references/spec-template.md` 重写为 8 节（新增「方案自审」节：复用盘点 / 决策 / 影响面 / 兼容性 / 成本预算 / 安全增量 / 测试策略）；`references/security-review.md` 重写为周期审查 playbook；`references/self-check.md`、`references/project-adaptation.md` 编号与内容对齐。

## 2.1.2（2026-10-30）

- **正文瘦身到 500 行内**（613 → 499，skill-creator 建议 <500）：Step 0 安全审查细节移入 `references/security-review.md`；1.2 坐标断言样例与 1.3 六项判据移入 `references/self-check.md`；0.5.1 能力盘点表移入 `references/project-adaptation.md`。正文只留"做什么 + 闸门 + 指针"。
- **新增「文件地图」**：开头列出 5 个配套文件与读取时机，降低漏读概率。
- `references/project-adaptation.md` 增加「现有能力盘点」「逐项替换清单」两节，接管从正文移出的表格与清单。

## 2.1.1（2026-10-30）

- **修复 `check_spec.py` 占位符误判**：条款里出现 `<script>` / `<div>` 等 HTML 标签不再被当成"未填占位符"（只认 `<中文>`、`<YYYY-MM-DD>`、`<vX.Y.Z>`、`<...>`）。
- **修正 `check_spec.py` 调用路径**：原写法 `python scripts/check_spec.py …` 在项目根执行会找不到文件；改为指向 skill 目录下的脚本并给出说明。
- **对齐编号口径**：描述改为"12 个环节（11 个编号步骤）"；TL;DR 把"只读回归"归回 Step 3（原误写在 3.5），3.5 只保留核销表；系统形态表的 `⑥/⑪` 改为 `Step 3/6`。
- **小修**："PR 说明四块"→五块（实际 5 块）；"做完十二步"→"做完整个流程"；spec 模板头部的路径引用改为通用写法。

## 2.1.0（2026-10-30）

- **新增 `references/project-adaptation.md`**：项目适配默认用"两层"（全局 skill + 项目约定文件 + `docs/deploy-runbook.md`），不再建议给项目复制一份流程 skill；含编号对齐、保密脱敏、例外条件、接入检查清单。
- **新增 `scripts/check_spec.py`**：把验收闸门变成退出码——校验条款编号连续、四要素（前置/后置/失败/不变式）、验收项编号、三问勾选、核销表（用例名带条款号 / 结果 ✅ / 路径真实性已填）。Step 3.5 引用。
- **重写「项目适配」一节**：改为两层落地；`examples/baobao-deploy` 明确标注为 v2.0.0 时期历史快照，不代表当前推荐做法。
- **脱敏**：`examples/baobao-deploy/SKILL.md` 中的内网 IP、域名、Tailscale 地址、服务器别名、home 路径、测试账号全部替换为占位符。
- **安装方式改真源模式**：`install.ps1` / `install.sh` 改为建 junction / symlink 到 `~/.agents/skills`（不再复制，也不再把 `.gz` 解包到目标目录）。
- **修正文档漂移**：`skill-creator` 及其 `references/contract-workflow.md` 中把它称作 "7-step"，已更新为当前流程（12 个环节 / 11 个编号步骤）。

## 2.0.1（2026-10-30）

- 安装说明实测校正：DSH / Codex 原生读 `~/.agents/skills`，Claude Code 需链接。
- 新增「纯文档/流程改动免流程」规则与 mini-spec 快速通道的边界说明。

## 2.0.0（2026-10-30）

- 由 7 步扩为 12 步：需求安全审查、开发前方案自审、UI 坐标断言、一致性复查六项、测试路径真实性、契约核销表、回滚预案。
- 新增 `references/spec-template.md` 与 `examples/baobao-deploy`。
- 明确「合并后才碰生产」。

## 1.2.0（2026-10）

- 契约模式 7 步：spec → 代码 → 测试 → 用户验收 → PR → 清理 → 发布。
