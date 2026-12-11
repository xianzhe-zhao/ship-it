# 更新记录

> 本仓库的分发记录。skill 自身的版本变更见 [`ship-it/CHANGELOG.md`](ship-it/CHANGELOG.md)。

## 6.3.0（2026-12-10）

ship-it v6.3.0（minor，看板可读性 + Discovery + 术语统一 + 测试真实环境）：#72 看板 9 项；#73 Discovery 模式与立项闸门；#74 需求澄清 → 需求分析（看板环 1 / SKILL / references / runbook / 模板）；#78 测试员真实环境（报告须写 Playwright 路径 / 版本 / 浏览器 / 是否降级）；B-50/B-52/B-53/B-38 四条 backlog 小修。C1–C17 / A1–A17 全绿。详见 `ship-it/CHANGELOG.md`。

## 6.2.1（2026-12-10）

ship-it v6.2.1（patch，流程护栏 #75/#76）：主脑职责边界硬规则 + `check_team_writes` 机器校验 + `role_dispatch` 事件；新 spec 日期 = 北京时间当天（check_docs/check_spec + CI TZ）；v6.2.0 主脑实现作废入 patch 与 failure-log。详见 `ship-it/CHANGELOG.md`。

## 6.1.0（2026-12-10）

ship-it v6.1.0（minor，门禁统一 + 看板融合）：#59 本地 PR 前门禁六步七跑（补 `scan_docs` + merge-base + `--dry-run`）；#60 看板状态/签名同步检查与修复命令；B-51 看板任务树 / 四段进度 / 定时摘要 / 讨论列 / 交付物导航；文档收口。详见 `ship-it/CHANGELOG.md`。

## 6.0.1（2026-12-09）

ship-it v6.0.1（patch，批次 A 工具链小修）：#51–#55 + B-26/B-31/B-32；check_title_scope 选行、看板 sha 归一化/轮次编号/105% 判红、sync-hub 退出码口径、跨仓库白名单、analysis 盘点口径、安全日志两条、pre-commit base/守卫、测试预算 360 秒。详见 `ship-it/CHANGELOG.md`。

## 6.0.0（2026-12-08）

ship-it v6.0.0（major，集合化分发）：仓库从单 skill 变为 skill 集合——新增 `docs-architect` 1.0.0（文档信息架构审计与重构）；`build`/`update`/`install` 支持多 skill；契约与证据从 `ship-it/docs/` 迁到仓库级 `docs/`（23 份契约 + 1 份证据，内容不变）；新增文档地图/机器索引/归档重定向/评审模板；只保留 AGENTS.md；`check_text`/`check_docs`/测试/CI 覆盖新 skill。详见 `ship-it/CHANGELOG.md` 与 `docs-architect/CHANGELOG.md`。

## 5.5.0（2026-12-05）

ship-it v5.5.0：看板工具链与设计规范 hub（minor）——C1 new-round 一键开新一轮；C2 体积阈值退化；C3 记忆库归档 knowledge-base 后解除跟踪；C4 版本单一事实源收尾；C5 SKILL.md 拆分下沉（398→355 行）；C6 产出物一致性校验；C7 证据事前保护；C8 emit --args-file；C9/C10 设计规范 hub 快照+锁消费。关闭 issue #25/#40/#41/#42/#43/#44/#45/#46/#47/#48。详见 [`ship-it/CHANGELOG.md`](ship-it/CHANGELOG.md)。

## 5.4.2（2026-12-04）

ship-it v5.4.2：看板表达层 + 流程规则（patch）——C1 时间线正序；C2 环事件详细化 + 长备注截断悬停；C3 待办与阻塞可关闭且关闭需依据；C4 时间线全量 + 默认折叠 20 条；C5 汇报改可点文件卡片；C6 决策包三项进契约与看板；C7 需求定稿=五问+范围锁定+草稿复核；C8 签约提醒定稿后只发一次；C9 追问分轮 + 选择器 + R 轮记录；C10 进度卡显示已完成 N/9 与当前第 M 步；新增 check_spec 校验「标题 issue 与范围清单一致」。详见 [`ship-it/CHANGELOG.md`](ship-it/CHANGELOG.md)。

## 5.4.1（2026-11-30）

ship-it v5.4.1：遗留项修复（patch）——C1 修本机 gitpush skill 合规（裁≤60行+补边界语+补push-via-api.js）；C2 §2.12 笔误勘误（新 spec 记录，不追溯改旧 spec）；C3 🔒 check_roles.py 轮间隔豁免（事件触发降级声明豁免分支）；C4 版本号三处同步。详见 [`ship-it/CHANGELOG.md`](ship-it/CHANGELOG.md)。

## 5.4.0（2026-11-28）

ship-it v5.4.0：改名 + 行数上限提升 + 删除互引校验 + 清理死引用（minor）——C1 删 test_c8 对已删历史 spec 的死引用；C2 SKILL.md 行数上限统一提到 400（check_text LIMITS / test_c7 / test_text_quality 三处对齐）；C3 活代码与测试 git-push-firewall→gitpush 改名（历史 spec/reviews 不动）；C4 🔒 删除两 skill 互引校验（规则变更经用户二轮确认）；C5 版本号三处同步。详见 [`ship-it/CHANGELOG.md`](ship-it/CHANGELOG.md)。

## 5.3.0（2026-11-27）

ship-it v5.3.0：测试服务器分支策略（minor）——Step 7 新增"有测试服务器先提 PR 到 test、测试通过再进 main"，Step 2 查 runbook 判定；含 PR #17 的 7 处测试套件修复。详见 [`ship-it/CHANGELOG.md`](ship-it/CHANGELOG.md)。

## 5.2.1（2026-11-26）

ship-it v5.2.1：可靠性修复（patch，8 条），针对 v5.2.0 开发过程的 13 个出错点与 4 个结构性缺陷——spec 目录统一、版本号单一事实源、spec_flow 一条命令、local_check 复刻 CI、文档质量盲区、已验收条款解冻重跑、分轮澄清可查、出错点沉淀记忆。详见 [`ship-it/CHANGELOG.md`](ship-it/CHANGELOG.md)。

## 5.2.0（2026-11-26）

ship-it v5.2.0：开发流程增强，17 条优化（5 轨道/性能工程师/咨询顾问模式/事前拦截/criterion amendments/三分流/leaf-guard/文档质量检查/C8 机器闸门/条款-实现一致性）。详见 [`ship-it/CHANGELOG.md`](ship-it/CHANGELOG.md)。

## 版本索引

| 版本 | 日期 | 变更 |
|---|---|---|
| v6.0.1 | 2026-12-09 | 批次 A 工具链小修（patch）：#51–#55 + B-26/B-31/B-32；pre-commit base/守卫、看板 sha 归一化与 105% 判红、预算 360 秒。spec：docs/specs/2026-12-09-v6.0.1-batch-a-tooling.md。patch。 |
| v6.0.0 | 2026-12-08 | 集合化分发（major）：新增 docs-architect skill、目录迁移到 docs/、文档重构、只保留 AGENTS.md。spec：docs/specs/2026-12-08-docs-architect-skill.md。major。 |
| v5.5.0 | 2026-12-05 | 看板工具链与设计规范 hub（minor）：C1 new-round 一键开新一轮；C2 体积阈值退化；C3 记忆库归档后解除跟踪；C4 版本单一事实源收尾；C5 SKILL.md 拆分下沉（398→355）；C6 产出物一致性校验；C7 证据事前保护；C8 emit --args-file；C9/C10 设计规范 hub 快照+锁消费。spec：ship-it/docs/specs/2026-12-04-board-hub-tooling.md。minor。 |
| v5.4.2 | 2026-12-04 | 看板表达层 + 流程规则（patch）：C1 时间线正序；C2 环事件详细化 + 长备注截断悬停；C3 待办与阻塞可关闭且需依据；C4 时间线全量 + 默认折叠 20 条；C5 汇报改可点文件卡片；C6 决策包三项进契约与看板；C7 需求定稿=五问+范围锁定+草稿复核；C8 签约提醒定稿后只发一次；C9 追问分轮 + 选择器 + R 轮记录；C10 进度卡显示已完成 N/9 与当前第 M 步；新增 check_spec 校验「标题 issue 与范围清单一致」。spec：ship-it/docs/specs/2026-12-04-board-express-layer.md。patch。 |
| v5.4.1 | 2026-11-30 | 遗留项修复（patch）：C1 修本机 gitpush skill 合规（裁≤60行+补边界语+补push-via-api.js）；C2 §2.12 笔误勘误（新 spec 记录）；C3 🔒 check_roles.py 轮间隔豁免（事件触发降级声明豁免分支）；C4 版本号三处同步。spec：ship-it/docs/specs/2026-11-30-v5.4.0-backlog-fixes.md。patch。 |
| v5.4.0 | 2026-11-28 | 改名 + 行数上限提升 + 删除互引校验 + 清理死引用（minor）：C1 删 test_c8 对已删历史 spec 的死引用 subTest 块；C2 SKILL.md 行数上限统一 400（check_text LIMITS 360→400、test_c7 350→400、test_text_quality 360→400 三处对齐）；C3 活代码与测试 git-push-firewall→gitpush 改名（历史 spec/reviews 保留原名）；C4 🔒 删除两 skill 互引校验（规则变更经用户二轮确认，废止历史 spec 2026-11-20 互引条款）；C5 版本号三处同步。spec：ship-it/docs/specs/2026-11-28-rename-and-limit-bump.md。minor。 |
| v5.3.0 | 2026-11-27 | 测试服务器分支策略（minor）：Step 7 有测试服务器先 PR 到 test 再进 main（Step 2 查 runbook 判定）+ project-adaptation 检查项；含 PR #17 测试套件 7 处修复（路径/版本/返回码/编码/转义/残留）。spec：ship-it/docs/specs/2026-11-27-test-server-branch-strategy.md。minor。 |
| v5.2.1 | 2026-11-26 | 可靠性修复（patch，8 条）：spec 目录统一 ship-it/docs/specs/、版本号单一事实源（动态读 SKILL.md）、spec_flow sign/accept/reconcile、local_check 复刻 CI、文档质量盲区（DUP 短文本+流程术语）、已验收条款解冻重跑、分轮澄清可查、出错点沉淀记忆。spec：ship-it/docs/specs/2026-11-26-v5.2.1-reliability-fixes.md。patch。 |
| v5.2.0 | 2026-11-26 | 开发流程增强（minor，17 条优化）：5 变更轨道/性能工程师/咨询顾问模式/事前拦截/criterion amendments/三分流/leaf-guard/文档质量检查/C8 机器闸门/条款-实现一致性。spec：docs/specs/2026-11-25-v5.2.0-tracks-roles-degradation.md。minor。 |
| v5.1.0 | 2026-11-24 | 自身一致性修复（minor）：修 v5.0.0 遗留 4 个真错误（版本号正文矛盾/文件地图漏列/正文未引用新产物/check_text 版本标识矛盾）；修 check_docs.py 默认选 spec bug（硬编码旧 spec → 选文件名版本号最高）。spec：docs/specs/2026-11-24-v5.1.0-skill-self-consistency.md。minor。 |
| v5.0.0 | 2026-11-23 | 角色清晰化与一致性（major，破坏性：角色改名）：审查员→监察员、需求澄清员→需求分析师（正文范围替换，历史不改写）；8 角色卡加身份字段；前后矛盾检测机器化（check_text 区间通用化、check_docs 跨文件角色硬属性一致性、新建 role-glossary.md + check_terms.py）；模糊判据机器化（方案自审补放弃什么、契约互审列最危险 1-3 假设、spec 模板补好坏条款示例、Step 1 四零件检查单、issue 分类型、变更防膨胀一问、架构规则测试按项目选用、description 瘦身）；执行模式由用户裁定（单干/团队，AI 不得自选）；主脑回复用户四段式格式；最终交付检查总纲；需求分析师 grill-me 四机制。spec：docs/specs/2026-11-23-v5.0.0-role-clarity-consistency.md。major。 |
| v4.7.2 | 2026-11-20 | 遗留问题修复：run_suite --out 根校验、failure log 密钥扫描、hook/check_text 路径根校验、CI action pin、default_base 删除（--base HEAD）、guard manifest HMAC、reviewer 派发/汇总字段、角色复用、Step 9 清理。patch。 |
| v4.7.1 | 2026-11-20 | 文本质量与边界：ship-it SKILL ≤350 行、复盘 ≤150 行；Step 7 远端写前读上传工具/验分支，PR 仅在验收后、合并仅用户；新增 check_text 文本闸门；C6 首写标记、C7 暂停前 spec 快照、C8 按 hash_scope 校验历史 hash、C10 pre-commit + CI 留证、C11 审查员 last_active_at、C12 汇总来源路径校验。patch。 |
| v4.7.0 | 2026-11-19 | 契约闸门与文本精简：签约/验收只认严格“签约”“验收”；check_spec 四阶段（draft/spec/verify/accept）+5 列核销；check_roles 五阶段（start/pause/sign/verify/accept）+start artifact；check_docs 全文一致性；审查员只读可写 7 类记录；契约变更先暂停；失败分类三次尝试。minor。 |
| v4.6.0 | 2026-11-18 | 团队模式监督角色与角色矩阵：新增「审查员（异常与偷懒审查）」——子代理报错/超时/空产出/仅元信息/明显偷懒时判 P0–P2，可直发 `continue`/`retry_same`，换模型/换范围/新派发交主脑；**默认每 1 分钟主动巡视所有成员（含主脑/裁判员/代码安全员/测试员/开发），主脑不轮询审查员；宿主不支持持久 teammate/定时则事件触发巡视并声明降级**；同一任务初次+2 次重试=3 次尝试，仍失败带证据/尝试次数上报；后台审查降级为「主脑证据包+仓库落地物」并强制写可见性口径。新增「裁判员」——J1 签约前/J2 编码后/J3 核销前/J4 验收前做规则审计（用户约束/AGENTS.md/rules/agent 目录/spec），**不执行测试、不审代码**（J2 只审流程/文档/自检；J3/J4 在测试+安全通过后按测试员报告与代码安全员结论审契约），BLOCK 可阻断、PASS 不替代用户验收与 check_spec.py。主脑为唯一用户对接人、只派活/决策/回复用户，不亲自开发/测试/审代码，**5 分钟无审查员消息主动询问/唤醒审查员；审查员 5 分钟无主脑确认再次上报/唤醒主脑**。原「代码审查员」改名「代码安全员」（代码审查：正确性/质量/注释/重复功能 + 安全检查：安全漏洞/依赖/权限/敏感信息/安全相关重复接口）；测试员只做验收测试；新增 `references/security-kb.md` 安全审查库（OSV/GHSA/NVD/KEV/EPSS/EOL + SonarQube 可选适配 + Semgrep/CodeQL/Trivy/gitleaks 等工具矩阵；记录来源+日期，不凭记忆说最新）；审查员生命周期（C23）：签约到 PR/Step 9 不得结束，inactive 不是结束，主脑必须唤醒，下游无任务才可结束；契约互审与质疑（C21）：需求模糊/跳过澄清员时主脑+审查员+裁判员至少 1 轮互审，审查员汇总前对每个子代理报告至少反问 1 个问题、主脑可反向质疑；主脑第一版契约后自审前瞻性/可维护性/可扩展性，质疑语气友善；作者署名与商用说明（C22）：MIT 免费使用/商用，商用请注明出处并邮件 971554652@qq.com，作者互联网 8 年 IT 转 AI 产品架构师；代码审查（正确性/质量/注释/重复功能）归代码安全员、测试员只做验收测试；前端按 design.md（无则先问标准/用户经验总结）、后端按后端+数据库标准；团队模式形态1–3测试员必执行，主脑单干自测；审查员图像优先+主脑派临时识图子智能体；测试员用实际可控Win/mac工具、浏览器真实操作+截图、Playwright提前适配（C19/C20）。新增「执行中需求变更/重签约」（C18/A17）：主脑先回复→回 Step 2 改 spec→通知审查员暂停所有子智能体并盘点进度→更新契约给用户重新签约→签约后按角色判断继续/重派，受影响闸门重跑；暂停期间不跑旧契约；删除「改动说明员」，Step 6 五项报告由主脑汇总团队产出后起草；新增「角色按需启用矩阵」（0 单干/1 小改/2 中改/3 大改高风险），代码安全员/审查员/裁判员在团队模式必执行，需求澄清员按需、测试员形态 1–3 必执行（主脑单干例外且自测）、前后端只派相关侧；深度安全审计/方案评审/发布验证为可选专项，不新增常设角色。9 步语义/核销/用户验收不变；skill 正文零模型名。minor 版本，向后兼容。 |
| v4.5.0 | 2026-11-17 | 运行时自适应模型派发：子代理派发默认宿主路由优先（不指定模型），仅硬能力不满足（测试员图像 🔒，实测为证）或用户显式要求时查本会话放行集合按能力+性价比动态挑选；路由不可用自动回退+汇报注明，不停摆、不人工改分配表；runbook 删两处角色分配节改为每环境默认路由记录，家用节解冻写回本会话实测（会话 dsh-b6f0b86e-6954：bailian-tpp 5 放行 + 2 会话固化受限 + deepseek-account 2 放行）；SKILL/README/team-mode 同步「模型派发运行时自适应」，skill 正文零模型名，9 步语义不变，🔒 硬要求与实测为证保留。minor 版本，向后兼容（旧 runbook 分配表被忽略，不强制迁移）。PR #9 |
| v4.4.2 | 2026-11-17 | 交付后体检修复：① 修 `build.ps1` 缺 UTF-8 BOM 的真 bug——无 BOM 的 UTF-8 中文在 Windows PowerShell 5.1 下被按 ANSI 解码，`Parser::ParseFile` 报 5 个语法错误（L21 意外标记 bytes、L12 缺 }），`.\build.ps1` 在 PS 5.1 下完全不可用（本机默认 shell 即 5.1）；加 BOM 后 PARSE_OK 并实跑产出 `dist/ship-it.skill`（59410 bytes，校验通过）。属预存在缺陷，非本次引入。② README 补齐目标驱动编排（团队模式 bullet + 文件结构描述）。③ v4.4.0 spec §1 加指针注释说明 C5 分母口径已修订（不改历史条款）。patch 版本，向后兼容。PR #8 |
| v4.4.1 | 2026-11-17 | 契约补口：`paused` 叶子状态补完整语义（仅"等外部输入的短期暂停"，进入必写暂停原因+恢复条件，Step 5 核销前 Step 1–5 分组内必须为 0，不计入完成、不等于不阻塞，不得用于"以后再说"），防"标 paused 逃避核销"；"连续 3 轮"明确为 **3 个自动续轮**（以 `get_goal.roundsStarted` 为准，不得用汇报/重试次数替代；无该计数时降级并注明"轮次口径降级"）；`SKILL.md` 与 `team-mode.md` 同口径，9 步语义不变。patch 版本，向后兼容。PR #7 |
| v4.4.0 | 2026-11-17 | 目标驱动编排（团队模式可选增强）：签约时询问用户是否启用「目标 + 任务树」，启用则主脑建目标（`create_goal`）并按 Step 1–9 分组建树（叶子为可检查动作、节点 ≤40）、派发带 `Timeline: tree=…; tasks=…` 标识与完成标准、每步写回进度/阻塞，Step 5 核销表增「目标树 Step 1–5 100%」机器校验行（与 check_spec.py 并列独立），Step 6 用户验收后关闭目标。收益为进度外置与抗中断（重读上千行文档 → 一次 timeline_pull），成本为工具净内容 8k–25k token/需求（小改动负收益，故仅团队模式可选）。同时 runbook 改为**按环境分节**（办公环境 aipro 3 模型实测 / 家用环境 bailian-tpp 15 模型历史记录），修正 5 处与实测不符的配置事实（配置路径、provider、模型池规模、模型列表工具、模型 ID 别名），并记录 DSH 会话策略固化机制（改 allowedModels 须新开会话）；自举实测发现并修订 C5 核销分母口径（只计 Step 1–5 叶子，避免核销死锁，全树 100% 在 Step 9 收尾给出）。PR #6 |
| v4.3.0 | 2026-11-16 | 成本感知模型分配：team-mode 模型发现/分配流程加通用成本/折扣感知排序原则（能力满足后软排序，高并发/批量角色优先轻快，成本不覆盖硬能力），复核触发加价格/折扣变动，注册表模板加可选成本列；SKILL/README 团队模式表述同步「能力+性价比驱动」；新增本仓库 docs/deploy-runbook.md（DSH 宿主 Token Plan 15 模型能力清单+六角色分配+价位/折扣/到期回退+场景建议）与 docs/security-review-log.md。skill 正文零模型名 |
| v4.2.0 | 2026-11-15 | CI/CD 自动发布通道：系统形态判定新增「部署通道」维度（手动/脚本 vs CI/CD 自动，分支→环境→workflow 映射记入 runbook）；Step 4 部署测试系统拆双通道（CI/CD 下等 workflow success + 版本核对后才跑回归，禁止手动绕过）；Step 6 验收前确认部署完成与版本一致；Step 8 合并 PR 即发布 + 回滚变体（git revert 重部署）；常见坑 +3 行（旧版本假通过 / 吞错误码 / 手改服务器漂移）；适配清单补 CI/CD 项。PR #3 |
| v4.1.0 | 2026-11-11 | 防能力幻觉与防契约逃逸：测试员角色卡加「实测为证」硬约束（声称不支持图片输入前必须先发探针图实测）；关键原则新增第 10 条「禁止自证」；新增「反偷懒红线」清单（四种偷懒场景）；mini-spec 与纯文档免流程加「资格不可自判」约束。PR #1 |
| v4.0.0 | 2026-11-06 | 首次以 `ship-it` 名义对外公开发布（前身 `dev-release-workflow`）。9 步契约流程：需求澄清与提示词优化 → 方案自审 + 技术蓝图 + spec 契约 → 编码自检 → 测试两支柱 → 契约核销 → 用户验收 → 版本+PR → 合并后发布 → 清理记录。含团队模式（主脑 + 角色多智能体）。MIT 许可证 |

> 更早的 `dev-release-workflow` 版本历史（v3.0.0–v3.1.4）见 [`ship-it/CHANGELOG.md`](ship-it/CHANGELOG.md)。
