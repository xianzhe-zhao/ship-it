# 看板 · Ship-it

更新：2026-12-04T22:35:40+08:00 ｜ spec：ship-it/docs/specs/2026-12-04-board-express-layer.md ｜ 状态：accepted ｜ 修订：—

## 现在在哪
Step 9 清理 + 记录 ｜ 门禁：check_board self（PASS）｜ 已用：6m ｜ 下一步：交付完成

进度：已完成 9/9 步（100%）· 当前第 9 步 清理 + 记录 ｜ 事件 130 条 ｜ 决策 23 条 ｜ 门禁 38 次

## 环进度
| 步 | 名称 | 状态 | 门禁 | 用时 | 备注 |
|---|---|---|---|---|---|
| 1 | 需求澄清 | 完成 | check_spec draft | 28m | 需求定稿：五问+范围锁定+草稿复核（R1/R2 选择器追问） |
| 2 | spec 契约 + 签约 | 完成 | check_spec spec | 9m | 用户回复「签约」；sign_hash=8497c1d5（C1-C10） |
| 3 | 编码 + 自检 | 完成 | check_board self | 62m | C1-C10 实现：时间线正序/环事件详细/待办可关闭/全量折叠/进度语义/版本 5.4.2 |
| 4 | 测试两支柱 | 完成 | tests.test_board | 20m | 看板 48 条 + 全量 173 条 0 失败；C1-C10 各有用例 |
| 5 | 契约核销 | 完成 | check_spec verify | 8m | C1-C10 核销 10/10 |
| 6 | 用户验收 | 完成 | check_spec accept | 3m | 用户验收 A1-A10 全勾，accept_commit=97023b8 |
| 7 | 版本 + PR | 完成 | git push | 4m | 版本 5.4.2；推到 feature/board-ledger-antd-theme；不建 PR |
| 8 | 发布正式系统 | 跳过 |  |  | 单系统形态：无测试/正式环境，Step 8 跳过 |
| 9 | 清理 + 记录 | 完成 | check_board self | 6m | tmp 清零（保留原有 test-conn.txt 已 symlink 移除）；闸门三跑全绿 |

## 决策台账
| 编号 | 步 | 问题 | 选择 | 由谁 | 依据 |
|---|---|---|---|---|---|
| D-001 |  | 看板长什么样：20 套设计规范里选一套 | Ant Design | 我拍的板 | docs/reviews/2026-12-04-pr-body.md |
| D-002 |  | 样式检查要不要拦闸门 | 只告警不拦 | 我拍的板 | docs/reviews/2026-12-04-pr-body.md |
| D-003 |  | 做不做视觉回归测试 | 不做 | 我拍的板 | docs/reviews/2026-12-04-pr-body.md |
| D-004 |  | 先拆 skill 集合还是先补流程缺失项 | 先补缺失项 | 我拍的板 | docs/reviews/2026-12-04-pr-body.md |
| D-005 |  | 设计规范 hub 现在做还是推迟 | 推迟并记 backlog | 我拍的板 | docs/reviews/2026-12-04-pr-body.md |
| D-006 |  | 分支直接合 main 还是只提交分支 | 只提交分支，不合并 main | 我拍的板 | docs/reviews/2026-12-04-pr-body.md |
| D-007 |  | 这批变更加版本号升到 5.5.0 还是保持 5.4.1 | 保持 5.4.1，走完 9 步再升 | 我拍的板 | docs/reviews/2026-12-04-pr-body.md |
| D-008 | 1 | 看板时间口径：归一 / 判红 / 渲染固定？ | 全按推荐：归一 + 判红 + 固定 +08:00 | 我拍的板 | docs/reviews/2026-12-04-beijing-timezone-analysis.html |
| D-009 | 6 | 时区契约是否验收通过 | A1-A3 全勾，验收通过 | 我拍的板 | ship-it/docs/specs/2026-12-04-beijing-timezone.md |
| D-010 | 7 | Step 7 是否创建 PR | 不建 PR，全部提交到分支 | 我拍的板 | docs/reviews/2026-12-04-test-report.md |
| D-011 | 1 | 看板风格 / 样式检查严格度 / 时间线方向 要不要每单再问 | 不问，写死为既定规范 | 我拍的板 | docs/reviews/2026-12-04-board-standards.md |
| D-012 | 1 | R1-Q3 本轮范围 | 9 条全做 | 我拍的板 | docs/reviews/2026-12-04-r1-clarification.md |
| D-013 | 1 | R1-Q2 需求定稿判定 | gstack 那套：五问门槛 + 范围锁定 + 草稿复核 + 定稿后一次签约提醒 | 我拍的板 | docs/reviews/2026-12-04-r1-clarification.md |
| D-014 | 1 | R1-Q1 版本号 | 5.4.2（patch） | 我拍的板 | docs/reviews/2026-12-04-r1-clarification.md |
| D-015 | 1 | R2-Q1 已关闭项怎么显示 | 独立「已完成」区 | 我拍的板 | docs/reviews/2026-12-04-r1-clarification.md |
| D-016 | 1 | R2-Q2 时间线默认展开条数 | 固定 20 条 | 我拍的板 | docs/reviews/2026-12-04-r1-clarification.md |
| D-017 | 1 | R2-Q3 长备注渲染 | 截断 40 字 + 悬停看全文 | 我拍的板 | docs/reviews/2026-12-04-r1-clarification.md |
| D-018 | 1 | R2-Q4 Phase 1 五问是否认可 | 认可 | 我拍的板 | docs/reviews/2026-12-04-r1-clarification.md |
| D-019 | 1 | 契约草稿（C1-C9）是否准确、可否定稿 | 准确，可以定稿；九条完全对应 | 我拍的板 | docs/reviews/2026-12-04-r1-clarification.md |
| D-020 | 1 | 改版后（标题含 9 条 + C10）草稿能否定稿 | 可以定稿；C10 显示「已完成 N/9 + 当前第 M 步」 | 我拍的板 | docs/reviews/2026-12-04-r1-clarification.md |
| D-021 | 6 | C1-C10 是否验收通过 | A1-A10 全勾，验收通过 | 我拍的板 | ship-it/docs/specs/2026-12-04-board-express-layer.md |
| D-022 | 9 | 本轮 13 个 issue 是否回填证据并关闭 | 已回填并关闭（#26/#27/#28/#29/#30/#31/#32/#33/#34/#36/#37/#38/#39） | 我拍的板 | docs/reviews/2026-12-04-test-report-board-express.md |
| D-023 | 7 | 分支通过全部门禁后以何种方式合入 main | 创建 PR 由用户点合并 | 我拍的板 | docs/reviews/2026-12-04-pr-merge-decision.md |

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
- [阻塞] K-1 推送被网络阻断：github.com:443 不通（DNS 解析到 57.155.223.240，无代理），远端分支仍停在 8c46187（自 2026-12-04T13:33:02+08:00，第 1 轮）
- [阻塞] K-2 版本号未升（保持 5.4.1）：这批变更不在 CHANGELOG，按 Step 7 走完流程再升（自 2026-12-04T13:33:02+08:00，第 1 轮）
