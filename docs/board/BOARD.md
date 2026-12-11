# 看板 · ship-it

更新：2026-12-11T10:04:30+08:00 ｜ spec：docs/specs/2026-12-10-v6.3.0-board-discovery.md ｜ 状态：accepted ｜ 修订：1

## 现在在哪
Step 9 清理 + 记录 ｜ 门禁：cleanup（PASS）｜ 已用： ｜ 下一步：交付完成

进度：已完成 9/9 步（100%）· 当前第 9 步 清理 + 记录 ｜ 第 7 轮 ｜ 事件 411 条 ｜ 决策 56 条 ｜ 门禁 139 次

> 退化模式（C2）：预估产物超 300KB，各视图只保留最近 200 条，更早 211 条未嵌入；全量见 docs/board/board.json。

## 环进度
| 步 | 名称 | 状态 | 门禁 | 用时 | 备注 |
|---|---|---|---|---|---|
| 1 | 需求分析 | 完成 | check_spec draft |  | Discovery 3 轮 + 立项 + 分析页 + 契约 draft 绿 |
| 2 | spec 契约 + 签约 | 完成 | check_roles sign |  | J1 v2 PASS + 用户严格「签约」+ spec 已提交 |
| 3 | 编码 + 自检 | 完成 | check_roles start |  | 前端开发实现 C1-C8/C14/C15 + 后端开发实现 C9-C13/C16/C17；主脑未写实现 |
| 4 | 测试两支柱 | 完成 | check_roles verify |  | 全量 287/0/0/1 + 新增 18/18；真实 Playwright 未降级 |
| 5 | 契约核销 | 完成 | check_spec verify |  | 核销 17/17；J3/安全/监察全 PASS |
| 6 | 用户验收 | 完成 | check_spec accept |  | 用户 2026-12-11T08:47:30 严格「验收」；J4 PASS |
| 7 | 版本 + PR | 完成 | check_roles accept |  | 版本 6.3.0 + PR #80 已创建（CI pass），等待用户合并 |
| 8 | 发布正式系统 | 完成 | main-ci |  | main e4a3022 CI success；junction 侧 6.3.0 已生效；无生产部署 |
| 9 | 清理 + 记录 | 完成 | cleanup |  | tmp 81→0；两条分支本地+远端已删；#72/#73/#74/#78 关闭；归档索引+复盘入 main |

## 任务树（权重 1）
- 需求分析 · 权重 1 · 100% · 完成（二级：check_spec draft）
- spec 契约 + 签约 · 权重 1 · 100% · 完成（二级：check_roles sign）
- 编码 + 自检 · 权重 1 · 100% · 完成（二级：check_roles start）
- 测试两支柱 · 权重 1 · 100% · 完成（二级：check_roles verify）
- 契约核销 · 权重 1 · 100% · 完成（二级：check_spec verify）
- 用户验收 · 权重 1 · 100% · 完成（二级：check_spec accept）
- 版本 + PR · 权重 1 · 100% · 完成（二级：check_roles accept）
- 发布正式系统 · 权重 1 · 100% · 完成（二级：main-ci）
- 清理 + 记录 · 权重 1 · 100% · 完成（二级：cleanup）

## 定时摘要
| 窗口 | 门禁 | 决策 | 最近 3 条 |
|---|---|---|---|
| 最近 15m | 2 | 0 | main-ci · cleanup |
| 最近 1h | 3 | 0 | pr-ci · main-ci · cleanup |

分段进度：完成 9 / 进行 0 / 待开始 0 / 阻塞 0

## 决策台账
| 编号 | 步 | 问题 | 选择 | 由谁 | 讨论 | 依据 |
|---|---|---|---|---|---|---|
| D-001 |  | 看板长什么样：20 套设计规范里选一套 | Ant Design | 我拍的板 | — | docs/reviews/2026-12-04-pr-body.md |
| D-002 |  | 样式检查要不要拦闸门 | 只告警不拦 | 我拍的板 | — | docs/reviews/2026-12-04-pr-body.md |
| D-003 |  | 做不做视觉回归测试 | 不做 | 我拍的板 | — | docs/reviews/2026-12-04-pr-body.md |
| D-004 |  | 先拆 skill 集合还是先补流程缺失项 | 先补缺失项 | 我拍的板 | — | docs/reviews/2026-12-04-pr-body.md |
| D-005 |  | 设计规范 hub 现在做还是推迟 | 推迟并记 backlog | 我拍的板 | — | docs/reviews/2026-12-04-pr-body.md |
| D-006 |  | 分支直接合 main 还是只提交分支 | 只提交分支，不合并 main | 我拍的板 | — | docs/reviews/2026-12-04-pr-body.md |
| D-007 |  | 这批变更加版本号升到 5.5.0 还是保持 5.4.1 | 保持 5.4.1，走完 9 步再升 | 我拍的板 | — | docs/reviews/2026-12-04-pr-body.md |
| D-008 | 1 | 看板时间口径：归一 / 判红 / 渲染固定？ | 全按推荐：归一 + 判红 + 固定 +08:00 | 我拍的板 | — | docs/reviews/2026-12-04-beijing-timezone-analysis.html |
| D-009 | 6 | 时区契约是否验收通过 | A1-A3 全勾，验收通过 | 我拍的板 | — | docs/specs/2026-12-04-beijing-timezone.md |
| D-010 | 7 | Step 7 是否创建 PR | 不建 PR，全部提交到分支 | 我拍的板 | — | docs/reviews/2026-12-04-test-report.md |
| D-011 | 1 | 看板风格 / 样式检查严格度 / 时间线方向 要不要每单再问 | 不问，写死为既定规范 | 我拍的板 | — | docs/reviews/2026-12-04-board-standards.md |
| D-012 | 1 | R1-Q3 本轮范围 | 9 条全做 | 我拍的板 | — | docs/reviews/2026-12-04-r1-clarification.md |
| D-013 | 1 | R1-Q2 需求定稿判定 | gstack 那套：五问门槛 + 范围锁定 + 草稿复核 + 定稿后一次签约提醒 | 我拍的板 | — | docs/reviews/2026-12-04-r1-clarification.md |
| D-014 | 1 | R1-Q1 版本号 | 5.4.2（patch） | 我拍的板 | — | docs/reviews/2026-12-04-r1-clarification.md |
| D-015 | 1 | R2-Q1 已关闭项怎么显示 | 独立「已完成」区 | 我拍的板 | — | docs/reviews/2026-12-04-r1-clarification.md |
| D-016 | 1 | R2-Q2 时间线默认展开条数 | 固定 20 条 | 我拍的板 | — | docs/reviews/2026-12-04-r1-clarification.md |
| D-017 | 1 | R2-Q3 长备注渲染 | 截断 40 字 + 悬停看全文 | 我拍的板 | — | docs/reviews/2026-12-04-r1-clarification.md |
| D-018 | 1 | R2-Q4 Phase 1 五问是否认可 | 认可 | 我拍的板 | — | docs/reviews/2026-12-04-r1-clarification.md |
| D-019 | 1 | 契约草稿（C1-C9）是否准确、可否定稿 | 准确，可以定稿；九条完全对应 | 我拍的板 | — | docs/reviews/2026-12-04-r1-clarification.md |
| D-020 | 1 | 改版后（标题含 9 条 + C10）草稿能否定稿 | 可以定稿；C10 显示「已完成 N/9 + 当前第 M 步」 | 我拍的板 | — | docs/reviews/2026-12-04-r1-clarification.md |
| D-021 | 6 | C1-C10 是否验收通过 | A1-A10 全勾，验收通过 | 我拍的板 | — | docs/specs/2026-12-04-board-express-layer.md |
| D-022 | 9 | 本轮 13 个 issue 是否回填证据并关闭 | 已回填并关闭（#26/#27/#28/#29/#30/#31/#32/#33/#34/#36/#37/#38/#39） | 我拍的板 | — | docs/reviews/2026-12-04-test-report-board-express.md |
| D-023 | 7 | 分支通过全部门禁后以何种方式合入 main | 创建 PR 由用户点合并 | 我拍的板 | — | docs/reviews/2026-12-04-pr-merge-decision.md |
| D-024 | 1 | 决策包三项 + 本轮范围 + 记忆库治理方式 | feature / 单干形态2 / 记录并跟进 / 全套 10 项 / 同步后解除跟踪（历史保留） | 我拍的板 | — | docs/reviews/2026-12-04-v550-r1-clarification.md |
| D-025 | 2 | R2 四项技术方向：#44 SKILL 预算 / #25 hub 消费机制 / #40 复位形态 / #41 体积退化 | 拆分下沉 / 快照+锁（路径随现状） / new-round 命令+round 事件 / 阈值 300KB+截断嵌入 200 条 | 我拍的板 | — | docs/reviews/2026-12-04-v550-r1-clarification.md |
| D-026 | 2 | v5.5.0 契约签约（C1-C10 全文已贴出核对） | 签约（2026-12-05 00:09:09，strip 后严格两字） | 我拍的板 | — | docs/specs/2026-12-04-board-hub-tooling.md<br>docs/reviews/2026-12-04-v550-r1-clarification.md |
| D-027 | 3 | 跨仓库写通道：git clone/push 连败后怎么走 | 改走 gh api Contents 通道（一轮重试后切换） | agent 自主 | — | docs/reviews/2026-12-05-v550-crossrepo-log.md |
| D-028 | 6 | v5.5.0 验收（A1-A10） | 验收（2026-12-05 14:25:42，strip 后严格两字） | 我拍的板 | — | docs/specs/2026-12-04-board-hub-tooling.md<br>docs/reviews/2026-12-05-test-report-v550.md |
| D-030 | 1 | 本仓库文档重构边界（R3） | 重构另立契约，本轮不重构仓库文档 | agent 自主 | — | docs/reviews/2026-12-08-docs-architect-analysis.html |
| D-031 | 1 | docs-architect 默认产出物（R3） | 审计报告 + 机器清单（inventory JSON） | agent 自主 | — | docs/specs/2026-12-08-docs-architect-skill.md |
| D-032 | 1 | 团队模式角色范围（R3） | 全角色：监察员/裁判员/代码安全员/测试员 | agent 自主 | — | docs/specs/2026-12-08-docs-architect-skill.md |
| D-033 | 1 | Step 6 验收方式（R3） | A1–A8 逐条人工核对 | agent 自主 | — | docs/specs/2026-12-08-docs-architect-skill.md |
| D-029 | 1 | 交付物展示方式（R3） | 看板 + 分析页 + spec + 测试报告与核销表 | agent 自主 | — | docs/reviews/2026-12-08-docs-architect-analysis.html |
| D-034 | 1 | 文档重构是否并入本轮（R4） | 本轮一并做：skill + 工具链 + 文档重构 + 自审一次性完成 | agent 自主 | — | docs/specs/2026-12-08-docs-architect-skill.md |
| D-035 | 1 | 目录迁移范围（R5） | 全迁：ship-it/docs/specs 与 ship-it/docs/reviews 迁到仓库级 docs/ | agent 自主 | — | docs/specs/2026-12-08-docs-architect-skill.md |
| D-036 | 1 | D-030「重构另立契约」是否被推翻（R4） | 推翻：本轮一并做（见 D-034） | agent 自主 | — | docs/specs/2026-12-08-docs-architect-skill.md |
| D-037 | 1 | CLAUDE.md 去留（R6） | 删除 CLAUDE.md 与 stub，只保留 AGENTS.md | agent 自主 | — | docs/specs/2026-12-08-docs-architect-skill.md |
| D-038 | 1 | 验收项编号以哪份为准（D-033 写 A1–A8） | 以本轮 spec 为准：A1–A14（D-033 的 A1–A8 作废） | agent 自主 | — | docs/specs/2026-12-08-docs-architect-skill.md |
| D-039 | 2 | v6.0.0 契约签约（C1–C13 / A1–A14） | 签约（2026-12-08T11:55:33，strip 后严格等于「签约」） | agent 自主 | — | docs/specs/2026-12-08-docs-architect-skill.md |
| D-040 | 6 | v6.0.0 验收（A1–A14） | 验收（2026-12-08T15:20:44，strip 后严格等于「验收」） | agent 自主 | — | docs/specs/2026-12-08-docs-architect-skill.md |
| D-041 | 9 | v6.0.0 归档口径 | 保留证据与看板数据；复盘/索引可删；tmp/分支已清 | agent 自主 | — | docs/reviews/2026-12-08-archive-index.md |
| D-042 | 6 | v6.0.1 验收（A1–A9） | 验收（2026-12-09T09:39:54，strip 后严格等于「验收」） | agent 自主 | — | docs/specs/2026-12-09-v6.0.1-batch-a-tooling.md |
| D-043 | 9 | v6.0.1 归档口径 | 保留证据与看板数据；复盘/索引可删；tmp/分支已清 | agent 自主 | — | docs/reviews/2026-12-09-archive-index.md |
| D-044 | 1 | v6.0.2 本轮范围/形态/issue 记录 | A：#59+#60+文档收口；团队模式；记录并跟进 issue | 我拍的板 | — | docs/reviews/2026-12-10-v602-analysis.html |
| D-045 | 2 | v6.0.2 是否签约（C1–C7） | 签约（2026-12-09T13:18:20，strip 后严格等于「签约」） | 我拍的板 | — | docs/specs/2026-12-10-v6.1.0-gates-board-fusion.md |
| D-046 | 2 | v6.1.0 扩张后是否重签（C1–C9 / A1–A14） | 签约（2026-12-09T14:10:54，strip 后严格等于「签约」） | 我拍的板 | — | docs/specs/2026-12-10-v6.1.0-gates-board-fusion.md |
| D-047 | 6 | v6.1.0 验收（A1–A14） | 验收（2026-12-09T15:14:24，strip 后严格等于「验收」） | 我拍的板 | — | docs/specs/2026-12-10-v6.1.0-gates-board-fusion.md |
| D-048 | 6 | CI 首跑暴露测试用例环境适配问题后是否撤销验收 | 撤销验收并重验：accept_commit 后含 tests/test_v6_0_2_gates.py 变更 | agent 自主 | — | docs/reviews/2026-12-10-v6.1.0-test-report.md |
| D-049 | 6 | v6.1.0 重新验收（A1–A14，CI 修复后） | 验收（2026-12-09T16:15:15，strip 后严格等于「验收」） | 我拍的板 | — | docs/reviews/2026-12-10-v6.1.0-test-report.md |
| D-050 | 1 | 是否立项（Discovery 模式 + 看板修复） | 立项（2026-12-10T09:00，strip 后严格等于「立项」） | 我拍的板 | — | docs/reviews/2026-12-11-discovery.md |
| D-051 | 2 | 术语统一 #74 是否并入本轮 | 并入本轮（全局统一：看板+SKILL+references+runbook+模板+校验兼容） | 我拍的板 | — | docs/reviews/2026-12-11-v620-analysis.html |
| D-052 | 1 | 流程修复轮是否立项（#75/#76） | 立项（2026-12-10T11:57，strip 后严格等于「立项」） | 我拍的板 | — | docs/reviews/2026-12-10-r2-discovery.md |
| D-053 | 2 | v6.2.1 流程护栏是否签约 | 签约（2026-12-10T12:14，strip 后严格等于「签约」） | 我拍的板 | — | docs/specs/2026-12-10-v6.2.1-process-guardrails.md |
| D-054 | 6 | v6.2.1 是否验收 | 验收（2026-12-10T13:2x，strip 后严格等于「验收」） | 我拍的板 | — | docs/reviews/r2/2026-12-10-v6.2.1-test-report.md |
| D-055 | 2 | v6.3.0 契约是否定稿（草稿复核） | 准确（2026-12-10T15:59，用户确认「准确」） | 我拍的板 | — | docs/specs/2026-12-10-v6.3.0-board-discovery.md |
| D-056 | 6 | v6.3.0 是否验收 | 验收（2026-12-11T08:47:30，strip 后严格等于「验收」） | 我拍的板 | — | docs/reviews/r3/2026-12-10-v6.3.0-test-report.md |

## 门禁留痕
| 检查 | 阶段 | 步 | 退出码 | 结果 | 时间 | 日志 |
|---|---|---|---|---|---|---|
| check_board | verify |  | 0 | PASS | 2026-12-04T13:30:41+08:00 | docs/reviews/2026-12-04-gate-board.log |
| check_text | verify |  | 0 | PASS | 2026-12-04T13:30:41+08:00 | docs/reviews/2026-12-04-gate-text.log |
| check_docs | verify |  | 0 | PASS | 2026-12-04T13:30:41+08:00 | docs/reviews/2026-12-04-gate-docs.log |
| check_terms | verify |  | 0 | PASS | 2026-12-04T13:30:41+08:00 | docs/reviews/2026-12-04-gate-terms.log |
| tests.run_suite | test |  | 2 | SKIP | 2026-12-04T13:33:01+08:00 | docs/reviews/2026-12-04-gate-tests.log |
| check_board(self) | verify |  | 0 | PASS | 2026-12-04T13:33:02+08:00 | docs/reviews/2026-12-04-gate-self.log |
| tests.test_board | test |  | 0 | PASS | 2026-12-04T13:33:31+08:00 | docs/reviews/2026-12-04-gate-board-tests.log |
| check_spec | draft | 1 | 0 | PASS | 2026-12-04T13:50:22+08:00 | docs/reviews/2026-12-04-gate-spec-draft.log |
| check_spec | spec | 2 | 0 | PASS | 2026-12-04T13:52:07+08:00 | docs/reviews/2026-12-04-gate-spec.log |
| check_board(self) | verify | 3 | 0 | PASS | 2026-12-04T13:55:01+08:00 | docs/reviews/2026-12-04-gate-step3-board.log |
| check_text | verify | 3 | 0 | PASS | 2026-12-04T13:55:01+08:00 | docs/reviews/2026-12-04-gate-step3-text.log |
| check_docs | verify | 3 | 0 | PASS | 2026-12-04T13:55:01+08:00 | docs/reviews/2026-12-04-gate-step3-docs.log |
| tests.test_board | test | 4 | 0 | PASS | 2026-12-04T13:56:17+08:00 | docs/reviews/2026-12-04-gate-step4-board-tests.log |
| tests.run_suite | test | 4 | 2 | SKIP | 2026-12-04T13:56:17+08:00 | docs/reviews/2026-12-04-gate-step4-suite.log |
| check_spec | verify | 5 | 0 | PASS | 2026-12-04T13:56:18+08:00 | docs/reviews/2026-12-04-gate-step5-verify.log |
| check_spec | accept | 6 | 0 | PASS | 2026-12-04T14:01:16+08:00 | docs/reviews/2026-12-04-gate-step6-accept.log |
| git push | push | 7 | 0 | PASS | 2026-12-04T14:03:43+08:00 | docs/reviews/2026-12-04-gate-step7-push.log |
| check_text | verify | 9 | 0 | PASS | 2026-12-04T14:03:44+08:00 | docs/reviews/2026-12-04-gate-step9-text.log |
| check_docs | verify | 9 | 0 | PASS | 2026-12-04T14:03:44+08:00 | docs/reviews/2026-12-04-gate-step9-docs.log |
| check_board(self) | verify | 9 | 0 | PASS | 2026-12-04T14:03:54+08:00 | docs/reviews/2026-12-04-gate-step9-board.log |
| check_spec | draft | 1 | 0 | PASS | 2026-12-04T14:42:06+08:00 | docs/reviews/2026-12-04-gate-express-draft.log |
| check_spec | spec | 2 | 0 | PASS | 2026-12-04T14:42:06+08:00 | docs/reviews/2026-12-04-gate-express-spec.log |
| check_spec | draft | 2 | 0 | PASS | 2026-12-04T14:47:42+08:00 | docs/reviews/2026-12-04-gate-express-redraft.log |
| check_spec | draft | 2 | 0 | PASS | 2026-12-04T14:52:30+08:00 | docs/reviews/2026-12-04-gate-express-redraft2.log |
| check_spec | draft | 2 | 0 | PASS | 2026-12-04T14:56:48+08:00 | docs/reviews/2026-12-04-gate-express-redraft3.log |
| check_spec | draft | 1 | 0 | PASS | 2026-12-04T15:10:56+08:00 | docs/reviews/2026-12-04-gate-dor-draft.log |
| check_spec | spec | 2 | 0 | PASS | 2026-12-04T15:20:08+08:00 | docs/reviews/2026-12-04-gate-express-sign.log |
| check_board(self) | verify | 3 | 0 | PASS | 2026-12-04T15:26:58+08:00 | docs/reviews/2026-12-04-g-ex-3-board.log |
| check_text | verify | 3 | 0 | PASS | 2026-12-04T15:26:58+08:00 | docs/reviews/2026-12-04-g-ex-3-text.log |
| check_docs | verify | 3 | 0 | PASS | 2026-12-04T15:26:58+08:00 | docs/reviews/2026-12-04-g-ex-3-docs.log |
| tests.test_board | test | 4 | 0 | PASS | 2026-12-04T15:28:29+08:00 | docs/reviews/2026-12-04-g-ex-4-board-tests.log |
| tests.run_suite | test | 4 | 2 | SKIP | 2026-12-04T15:28:29+08:00 | docs/reviews/2026-12-04-g-ex-4-suite.log |
| check_spec | verify | 5 | 0 | PASS | 2026-12-04T15:28:29+08:00 | docs/reviews/2026-12-04-g-ex-5-verify.log |
| check_spec | accept | 6 | 0 | PASS | 2026-12-04T15:30:03+08:00 | docs/reviews/2026-12-04-g-ex-6-accept.log |
| git push | push | 7 | 0 | PASS | 2026-12-04T15:30:20+08:00 | docs/reviews/2026-12-04-g-ex-7-push.log |
| check_text | verify | 9 | 0 | PASS | 2026-12-04T15:30:38+08:00 | docs/reviews/2026-12-04-g-ex-9-text.log |
| check_docs | verify | 9 | 0 | PASS | 2026-12-04T15:30:38+08:00 | docs/reviews/2026-12-04-g-ex-9-docs.log |
| check_board(self) | verify | 9 | 0 | PASS | 2026-12-04T15:30:43+08:00 | docs/reviews/2026-12-04-g-ex-9-board.log |
| check_spec | draft | 1 | 0 | PASS | 2026-12-04T23:43:51+08:00 | docs/reviews/2026-12-04-v550-gate-draft.log |
| check_board | r1 | 1 | 0 | PASS | 2026-12-04T23:43:52+08:00 | docs/reviews/2026-12-04-v550-gate-r1-board.log |
| check_spec | draft | 2 | 0 | PASS | 2026-12-04T23:51:41+08:00 | docs/reviews/2026-12-04-v550-gate-draft-r2.log |
| check_board | r2 | 2 | 0 | PASS | 2026-12-04T23:51:42+08:00 | docs/reviews/2026-12-04-v550-gate-r2-board.log |
| check_spec | spec | 2 | 0 | PASS | 2026-12-05T00:14:15+08:00 | docs/reviews/2026-12-05-v550-gate-spec.log |
| check_writes_before_sign | start | 3 | 0 | PASS | 2026-12-05T00:14:15+08:00 | docs/reviews/2026-12-05-v550-gate-start.log |
| check_board | sign | 2 | 0 | PASS | 2026-12-05T00:14:16+08:00 | docs/reviews/2026-12-05-v550-gate-sign-board.log |
| tests.run_suite | step3 | 3 | 2 | SKIP | 2026-12-05T13:37:26+08:00 | docs/reviews/2026-12-05-v550-gate-step3-suite.log |
| check_text | step3 | 3 | 0 | PASS | 2026-12-05T13:37:26+08:00 | docs/reviews/2026-12-05-v550-gate-step3-text.log |
| check_docs | step3 | 3 | 0 | PASS | 2026-12-05T13:37:26+08:00 | docs/reviews/2026-12-05-v550-gate-step3-docs.log |
| check_board | step3 | 3 | 0 | PASS | 2026-12-05T13:37:26+08:00 | docs/reviews/2026-12-05-v550-gate-step3-board.log |
| check_board | step3-final | 3 | 0 | PASS | 2026-12-05T13:37:27+08:00 | docs/reviews/2026-12-05-v550-gate-step3-board2.log |
| tests.run_suite | step4 | 4 | 2 | SKIP | 2026-12-05T13:45:53+08:00 | docs/reviews/2026-12-05-v550-gate-step4-suite.log |
| check_board(--protect-evidence) | step4 | 4 | 0 | PASS | 2026-12-05T13:45:53+08:00 | docs/reviews/2026-12-05-v550-gate-step4-evidence.log |
| check_board | step4 | 4 | 0 | PASS | 2026-12-05T13:45:54+08:00 | docs/reviews/2026-12-05-v550-gate-step4-board.log |
| check_spec | verify | 5 | 0 | PASS | 2026-12-05T14:20:46+08:00 | docs/reviews/2026-12-05-v550-gate-step5-verify.log |
| check_docs | verify | 5 | 0 | PASS | 2026-12-05T14:20:47+08:00 | docs/reviews/2026-12-05-v550-gate-step5-docs.log |
| check_text | verify | 5 | 0 | PASS | 2026-12-05T14:20:47+08:00 | docs/reviews/2026-12-05-v550-gate-step5-text.log |
| check_board | verify | 5 | 0 | PASS | 2026-12-05T14:20:47+08:00 | docs/reviews/2026-12-05-v550-gate-step5-board.log |
| check_board | step5-final | 5 | 0 | PASS | 2026-12-05T14:20:48+08:00 | docs/reviews/2026-12-05-v550-gate-step5-board2.log |
| check_spec | accept | 6 | 0 | PASS | 2026-12-05T14:28:02+08:00 | docs/reviews/2026-12-05-v550-gate-step6-accept.log |
| check_board | step6 | 6 | 0 | PASS | 2026-12-05T14:28:03+08:00 | docs/reviews/2026-12-05-v550-gate-step6-board.log |
| check_board | step7 | 7 | 0 | PASS | 2026-12-05T14:32:21+08:00 | docs/reviews/2026-12-05-v550-gate-step7-board.log |
| check_board | step9 | 9 | 1 | FAIL | 2026-12-05T14:45:08+08:00 | docs/reviews/2026-12-05-v550-gate-step9-board.log |
| check_board | step9-final | 9 | 0 | PASS | 2026-12-05T14:45:38+08:00 | docs/reviews/2026-12-05-v550-gate-step9-board2.log |
| check_spec | spec | 2 | 0 | PASS | 2026-12-08T11:56:49+08:00 | docs/reviews/2026-12-08-gate-step2-spec.log |
| requirements-review | step1 | 1 | 0 | PASS | 2026-12-08T12:01:32+08:00 | docs/reviews/2026-12-08-requirements-review.md |
| check_spec | step3-spec | 3 | 0 | PASS | 2026-12-08T13:04:31+08:00 | docs/reviews/2026-12-08-gate-step3-check_spec.log |
| check_roles | step3-start | 3 | 0 | PASS | 2026-12-08T13:04:40+08:00 | docs/reviews/2026-12-08-gate-step3-check_roles.log |
| check_docs | step3 | 3 | 0 | PASS | 2026-12-08T13:04:43+08:00 | docs/reviews/2026-12-08-gate-step3-check_docs.log |
| check_text | step3 | 3 | 0 | PASS | 2026-12-08T13:04:46+08:00 | docs/reviews/2026-12-08-gate-step3-check_text.log |
| scan_docs | step3 | 3 | 0 | PASS | 2026-12-08T13:04:48+08:00 | docs/reviews/2026-12-08-gate-step3-scan_docs.log |
| test-suite | step4 | 4 | 0 | PASS | 2026-12-08T14:14:27+08:00 | docs/reviews/2026-12-08-test-report.md |
| check_spec | step5-verify | 5 | 0 | PASS | 2026-12-08T14:14:29+08:00 | docs/reviews/2026-12-08-gate-step5-spec.log |
| check_roles | step5-verify | 5 | 0 | PASS | 2026-12-08T14:14:29+08:00 | docs/reviews/2026-12-08-gate-step5-roles.log |
| check_docs | step5 | 5 | 0 | PASS | 2026-12-08T14:14:30+08:00 | docs/reviews/2026-12-08-gate-step5-docs.log |
| check_text | step5 | 5 | 0 | PASS | 2026-12-08T14:14:31+08:00 | docs/reviews/2026-12-08-gate-step5-text.log |
| scan_docs | step5 | 5 | 0 | PASS | 2026-12-08T14:14:32+08:00 | docs/reviews/2026-12-08-gate-step5-scan.log |
| check_spec | step6-accept | 6 | 0 | PASS | 2026-12-08T15:25:14+08:00 | docs/reviews/2026-12-08-gate-step6-accept.log |
| check_roles | step7-accept | 7 | 0 | PASS | 2026-12-08T15:34:47+08:00 | docs/reviews/2026-12-08-gate-step6-accept.log |
| main-ci | step8 | 8 | 0 | PASS | 2026-12-08T15:45:42+08:00 | docs/reviews/2026-12-08-gate-step8-main-ci.log |
| cleanup | step9 | 9 | 0 | PASS | 2026-12-08T15:46:15+08:00 | docs/reviews/2026-12-08-gate-step9-cleanup.log |
| check_roles | step1-sign | 1 | 0 | PASS | 2026-12-08T17:08:25+08:00 | docs/reviews/2026-12-09-gate-step1-sign.log |
| check_spec | step2-spec | 2 | 0 | PASS | 2026-12-09T08:04:52+08:00 | docs/reviews/2026-12-09-gate-step2-spec.log |
| check_roles | step3-start | 3 | 0 | PASS | 2026-12-09T08:32:04+08:00 | docs/reviews/2026-12-09-gate-step3-start.log |
| check_spec | step5-verify | 5 | 0 | PASS | 2026-12-09T09:18:44+08:00 | docs/reviews/2026-12-09-gate-step5-spec.log |
| check_docs | step5 | 5 | 0 | PASS | 2026-12-09T09:18:46+08:00 | docs/reviews/2026-12-09-gate-step5-docs.log |
| check_text | step5 | 5 | 0 | PASS | 2026-12-09T09:18:48+08:00 | docs/reviews/2026-12-09-gate-step5-text.log |
| scan_docs | step5 | 5 | 0 | PASS | 2026-12-09T09:18:50+08:00 | docs/reviews/2026-12-09-gate-step5-scan.log |
| check_board | step5 | 5 | 0 | PASS | 2026-12-09T09:18:52+08:00 | docs/reviews/2026-12-09-gate-step5-board.log |
| check_board | step5-final | 5 | 0 | PASS | 2026-12-09T09:23:14+08:00 | docs/reviews/2026-12-09-gate-step5-board-final.log |
| test-suite | step4 | 4 | 0 | PASS | 2026-12-09T09:28:09+08:00 | docs/reviews/2026-12-09-test-report.md |
| check_roles | step5-verify | 5 | 0 | PASS | 2026-12-09T09:28:10+08:00 | docs/reviews/2026-12-09-gate-step5-roles-verify.log |
| check_spec | step6-accept | 6 | 0 | PASS | 2026-12-09T09:51:09+08:00 | docs/reviews/2026-12-09-gate-step6-accept.log |
| check_roles | step7-accept | 7 | 0 | PASS | 2026-12-09T09:51:13+08:00 | docs/reviews/2026-12-09-gate-step7-accept.log |
| main-ci | step8 | 8 | 0 | PASS | 2026-12-09T10:45:10+08:00 | docs/reviews/2026-12-09-gate-step8-main-ci.log |
| cleanup | step9 | 9 | 0 | PASS | 2026-12-09T10:45:13+08:00 | docs/reviews/2026-12-09-gate-step9-cleanup.log |
| check_spec | draft | 1 | 0 | PASS | 2026-12-09T11:44:34+08:00 | docs/reviews/2026-12-10-gate-step1-draft.log |
| check_spec | spec | 2 | 0 | PASS | 2026-12-09T13:19:21+08:00 | docs/reviews/2026-12-10-gate-step2-spec.log |
| check_roles | start | 3 | 0 | PASS | 2026-12-09T13:19:25+08:00 | docs/reviews/2026-12-10-gate-step3-start.log |
| check_spec | spec-resign | 2 | 0 | PASS | 2026-12-09T14:11:21+08:00 | docs/reviews/2026-12-10-gate-step2-resign.log |
| check_docs | step3 | 3 | 0 | PASS | 2026-12-09T14:28:00+08:00 | docs/reviews/2026-12-10-gate-step3-docs.log |
| check_text | step3 | 3 | 0 | PASS | 2026-12-09T14:28:01+08:00 | docs/reviews/2026-12-10-gate-step3-text.log |
| scan_docs | step3 | 3 | 1 | FAIL | 2026-12-09T14:28:03+08:00 | docs/reviews/2026-12-10-gate-step3-scan.log |
| check_board | step3 | 3 | 0 | PASS | 2026-12-09T14:28:05+08:00 | docs/reviews/2026-12-10-gate-step3-board.log |
| tests.run_suite | step4 | 4 | 1 | FAIL | 2026-12-09T14:32:11+08:00 | docs/reviews/2026-12-10-gate-step4-suite.log |
| test-report | step4 | 4 | 0 | PASS | 2026-12-09T14:32:12+08:00 | docs/reviews/2026-12-10-gate-step4-report.log |
| check_spec | step5-verify | 5 | 0 | PASS | 2026-12-09T14:42:51+08:00 | docs/reviews/2026-12-10-gate-step5-spec.log |
| check_roles | step5-verify | 5 | 0 | PASS | 2026-12-09T14:42:54+08:00 | docs/reviews/2026-12-10-gate-step5-roles.log |
| check_docs | step5 | 5 | 0 | PASS | 2026-12-09T14:42:56+08:00 | docs/reviews/2026-12-10-gate-step5-docs.log |
| check_text | step5 | 5 | 0 | PASS | 2026-12-09T14:42:58+08:00 | docs/reviews/2026-12-10-gate-step5-text.log |
| scan_docs | step5 | 5 | 0 | PASS | 2026-12-09T14:43:00+08:00 | docs/reviews/2026-12-10-gate-step5-scan.log |
| check_board | step5 | 5 | 0 | PASS | 2026-12-09T14:43:02+08:00 | docs/reviews/2026-12-10-gate-step5-board.log |
| check_spec | step6-accept | 6 | 0 | PASS | 2026-12-09T15:15:21+08:00 | docs/reviews/2026-12-10-gate-step6-accept.log |
| check_roles | step7-accept | 7 | 0 | PASS | 2026-12-09T15:15:28+08:00 | docs/reviews/2026-12-10-gate-step7-accept.log |
| check_spec | step6-reaccept | 6 | 0 | PASS | 2026-12-09T16:17:05+08:00 | docs/reviews/2026-12-10-gate-step6-reaccept.log |
| check_roles | step7-reaccept | 7 | 0 | PASS | 2026-12-09T16:17:10+08:00 | docs/reviews/2026-12-10-gate-step7-reaccept.log |
| main-ci | step8 | 8 | 0 | PASS | 2026-12-09T16:25:31+08:00 | docs/reviews/2026-12-10-gate-step8-main-ci.log |
| cleanup | step9 | 9 | 0 | PASS | 2026-12-09T16:25:32+08:00 | docs/reviews/2026-12-10-gate-step9-cleanup.log |
| check_spec | step1-draft | 1 | 0 | PASS | 2026-12-10T09:12:41+08:00 | docs/reviews/2026-12-11-gate-step1-draft.log |
| check_spec | step2-spec | 2 | 0 | PASS | 2026-12-10T10:19:01+08:00 | docs/reviews/2026-12-11-gate-step2-spec.log |
| check_roles | step3-start | 3 | 0 | PASS | 2026-12-10T10:19:02+08:00 | docs/reviews/2026-12-11-gate-step3-start.log |
| check_spec | step1-draft | 1 | 0 | PASS | 2026-12-10T12:10:43+08:00 | docs/reviews/r2/2026-12-10-gate-step1-draft.log |
| check_spec | step2-spec | 2 | 0 | PASS | 2026-12-10T12:13:06+08:00 | docs/reviews/r2/2026-12-10-gate-step2-spec.log |
| check_roles | step3-start | 3 | 0 | PASS | 2026-12-10T12:13:08+08:00 | docs/reviews/r2/2026-12-10-gate-step3-start.log |
| check_spec | step5-verify | 5 | 0 | PASS | 2026-12-10T13:18:57+08:00 | docs/reviews/r2/2026-12-10-gate-step5-spec-verify.log |
| check_roles | step5-verify | 5 | 0 | PASS | 2026-12-10T13:18:57+08:00 | docs/reviews/r2/2026-12-10-gate-step5-roles-verify.log |
| test-report | step4 | 4 | 0 | PASS | 2026-12-10T13:19:15+08:00 | docs/reviews/r2/2026-12-10-gate-step4-suite.log |
| check_spec | step6-accept | 6 | 0 | PASS | 2026-12-10T13:26:44+08:00 | docs/reviews/r2/2026-12-10-gate-step6-accept.log |
| main-ci | step8 | 8 | 0 | PASS | 2026-12-10T13:38:01+08:00 | docs/reviews/r2/2026-12-10-gate-step8-main-ci.log |
| cleanup | step9 | 9 | 0 | PASS | 2026-12-10T13:38:04+08:00 | docs/reviews/r2/2026-12-10-gate-step9-cleanup.log |
| check_roles | step7-accept | 7 | 0 | PASS | 2026-12-10T13:38:31+08:00 | docs/reviews/r2/2026-12-10-gate-step7-roles-accept.log |
| check_spec | step1-draft | 1 | 0 | PASS | 2026-12-10T15:59:00+08:00 | docs/reviews/r3/2026-12-10-gate-step1-draft.log |
| check_roles | step2-sign | 2 | 0 | PASS | 2026-12-10T16:13:00+08:00 | docs/reviews/r3/2026-12-10-gate-step2-sign.log |
| check_roles | step3-start | 3 | 0 | PASS | 2026-12-10T16:17:30+08:00 | docs/reviews/r3/2026-12-10-gate-step3-start.log |
| check_roles | step5-verify | 4 | 0 | PASS | 2026-12-10T17:15:50+08:00 | docs/reviews/r3/2026-12-10-gate-step5-roles-verify.log |
| check_spec | step5-verify | 5 | 0 | PASS | 2026-12-10T17:21:00+08:00 | docs/reviews/r3/2026-12-10-gate-step5-spec-verify.log |
| check_spec | step6-accept | 6 | 0 | PASS | 2026-12-11T08:52:00+08:00 | docs/reviews/r3/2026-12-10-gate-step6-accept.log |
| pr-ci | step7 | 7 | 0 | PASS | 2026-12-11T09:24:00+08:00 | docs/reviews/r3/2026-12-10-pr-ci.log |
| main-ci | step8 | 8 | 0 | PASS | 2026-12-11T10:03:00+08:00 | docs/reviews/r3/2026-12-10-gate-step8-main-ci.log |
| cleanup | step9 | 9 | 0 | PASS | 2026-12-11T10:04:00+08:00 | docs/reviews/r3/2026-12-10-gate-step9-cleanup.log |

## 测试
- 2026-12-08T13:22:49+08:00 条款 C1-C13：用例 14，通过 14，失败 0，跳过 0
- 2026-12-08T13:57:10+08:00 条款 C1-C13：用例 16，通过 16，失败 0，跳过 0
- 2026-12-08T14:06:34+08:00 条款 C1-C13：用例 17，通过 17，失败 0，跳过 0
- 2026-12-08T14:37:40+08:00 条款 C1-C13：用例 18，通过 18，失败 0，跳过 0
- 2026-12-08T14:54:35+08:00 条款 C1-C13：用例 18，通过 18，失败 0，跳过 0
- 2026-12-08T15:02:08+08:00 条款 C1-C13：用例 18，通过 18，失败 0，跳过 0
- 2026-12-09T09:07:32+08:00 条款 C1-C9：用例 14，通过 14，失败 0，跳过 0
- 2026-12-09T09:17:22+08:00 条款 C1-C9：用例 15，通过 15，失败 0，跳过 0
- 2026-12-09T14:43:36+08:00 条款 C1/C2/C3/C4/C5/C6/C7/C8/C9：用例 15，通过 14，失败 1，跳过 0
- 2026-12-09T14:49:33+08:00 条款 C1/C2/C3/C4/C5/C6/C7/C8/C9：用例 15，通过 15，失败 0，跳过 0
- 2026-12-10T13:15:43+08:00 条款 C1/C2/C3/C4/C5/C6：用例 6，通过 6，失败 0，跳过 0
- 2026-12-10T18:24:00+08:00 条款 C1/C2/C3/C4/C5/C6/C7/C8/C9/C10/C11/C12/C13/C14/C15/C16/C17：用例 19，通过 19，失败 0，跳过 0

## 待办与阻塞
- [待办] B-1（P2）把 /ship-it 拆成 skill 集合（插件化管理）
- [待办] B-2（P3）看板嵌进 DSH（插件 / 可视化）
- [待办] B-3（P1）设计规范 hub（living-styleguide），阻塞于仓库访问
- [待办] B-4（P1）给看板这批变更补 mini-spec 或走完整 9 步（当前无 spec/签约/核销/验收）
- [待办] B-5（P1）时间口径待定：D1 非 +08:00 输入归一还是拒绝 / D2 已有非 +08:00 判红还是告警 / D3 渲染固定还是跟随浏览器
- [待办] B-6（P1）看板事件时间线顺序反了：gen-board 对 recent 做了 reverse，最新在最上；要求从上往下=时间正序
- [待办] B-7（P2）环事件渲染太笼统（环 5 → done），要带环名/门禁/用时/备注
- [待办] B-8（P1）每轮流程开始问 3 项：轨道 / 形态 / issue 记录(不进闸门)；口径不设决策格，归既定规范与 C 条款
- [待办] B-9（P1）待办与阻塞无法关闭：B-5/K-1 已解决仍挂着；需要 done/resolved 状态
- [待办] B-10（P2）概览时间线只显示最近 20 条，53 条里 33 条看不到
- [待办] B-11（P2）PR 描述过期：仍写未经 9 步流程/版本号未 bump
- [待办] B-12（P3）仓库跟踪了垃圾文件 tmp/test-conn.txt
- [待办] B-13（P2）ship-it x gstack 整合：gstack=router+56 子技能集合；流程/闸门/看板归 ship-it，手艺按环派 gstack；推荐方案 A（只借不并），禁用 gstack /ship
- [待办] B-14（P1）签约/验收汇报必须给可点击的实时 HTML 链接（本地静态服务 http://127.0.0.1:8791/docs/board/BOARD.html），截图与纯路径不合格
- [待办] B-15（P1）看板/分析页交付必须给可点击实时链接（会话内起一次静态服务，HTML 重生成刷新即更新；截图与纯路径不合格）
- [待办] B-16（P1）#29 已并入本轮：决策包三项（轨道/形态/issue）写进 spec §1 + config.json + 看板徽标，check_spec 对 spec_version>=3 校验
- [待办] B-17（P1）签约提醒不得提前：需 draft 绿 + 用户明确说讨论完 + 本轮未提醒过，且只提醒一次
- [待办] B-18（P1）Step 1 必须真正分轮追问：记录 查验→据此提问→用户答；未确认假设不得进条款、不得请签约
- [待办] B-20（P1）追问必须用选择器（一次 3-5 问、选项带推荐、保留自由输入），不用聊天表格让用户手打
- [待办] B-21（P2）概览「Step 2」与「1/9 步」并排不解释，需同时显示已完成 N/9 与当前第 M 步（C10）
- [待办] B-22（P2）契约标题漏 issue（只写 4 条，正文 9 条）；新增 check_spec 标题与范围清单一致校验
- [待办] B-23（P1）看板同一轮次复位机制缺失：本轮靠连发 7 条 ring pending 模拟，应内置「新一轮」语义
- [待办] B-24（P2）版本号单一事实源：check_docs 的 EXPECTED_VERSION 硬编码 5.2.1 已漂移两版，应改为读 SKILL.md
- [待办] B-25（P2）.dsh-project-memory 被 git 跟踪（main 上已有），是否 git rm --cached + 加 .gitignore
- [待办] B-27（P3）spec §1 五问含「本轮看板以 new-round 自举开轮」措辞，实际本轮开于 C1 实现前（手工复位）；A1 验收以演示 ledger 为准，下一轮实盘用 new-round 自举，验收时请用户复核此差异
- [待办] B-39（P2）轨道与版本：bug 修复为主，版本 6.0.1 patch？
- [待办] B-40（P1）执行形态：团队模式 vs 单干 + 1 名只读审查
- [待办] B-41（P1）范围：5 issue 全做 + B-26/B-31/B-32 是否全做
- [待办] B-42（P2）B-32 测试预算：标 @slow + --fast / 提高预算 / 拆套件
- [待办] B-43（P2）#52/#53 历史契约措辞：改 SKILL/references 口径 / 只登记 / 新 spec 重述
- [阻塞] K-1 推送被网络阻断：github.com:443 不通（DNS 解析到 57.155.223.240，无代理），远端分支仍停在 8c46187（自 2026-12-04T13:33:02+08:00，第 1 轮）
- [阻塞] K-2 版本号未升（保持 5.4.1）：这批变更不在 CHANGELOG，按 Step 7 走完流程再升（自 2026-12-04T13:33:02+08:00，第 1 轮）
- [已完成] B-26 R2 四项技术方向待用户拍板：Q0 #44 方向 / Q1 #25 机制 / Q2 #40 形态 / Q3 #41 退化
- [已完成] B-28 已回填 issue 并跟进（#51-#55，见 docs/backlog.md）
- [已完成] B-29 已回填 issue 并跟进（#51-#55，见 docs/backlog.md）
- [已完成] B-30 已回填 issue 并跟进（#51-#55，见 docs/backlog.md）
- [已完成] B-31 已回填 issue 并跟进（#51-#55，见 docs/backlog.md）
- [已完成] B-32 已回填 issue 并跟进（#51-#55，见 docs/backlog.md）
- [已完成] B-33 交付物展示方式：每一步要看哪些产出物（看板 BOARD.html / 分析页 / spec / 测试报告 / 核销表 / PR 四块）
- [已完成] B-34 文档重构边界：只新增地图/索引/归档/模板，还是允许移动现有文件与目录
- [已完成] B-35 新 skill 产出物形态：审计报告 + 机器清单，是否附带可执行迁移脚本
- [已完成] B-36 团队模式角色范围：全角色（监察员/裁判员/代码安全员/测试员）还是精简为只读审查 + 测试
- [已完成] B-37 验收方式：A1–A10 逐条人工核对，还是机器校验为主 + 人工抽检
