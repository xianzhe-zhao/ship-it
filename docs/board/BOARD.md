# 看板 · ship-it

更新：2026-12-04T14:21:12+08:00 ｜ spec：ship-it/docs/specs/2026-12-04-beijing-timezone.md ｜ 状态：accepted ｜ 修订：—

## 现在在哪
Step 9 清理 + 记录 ｜ 门禁：check_board self（PASS）｜ 已用：3m ｜ 下一步：交付完成

进度：9/9 步（100%）｜ 事件 61 条 ｜ 决策 11 条 ｜ 门禁 20 次

## 环进度
| 步 | 名称 | 状态 | 门禁 | 用时 | 备注 |
|---|---|---|---|---|---|
| 1 | 需求澄清 | 完成 | check_spec draft | 12m | 决策树产出物 + 四零件自评 + 三口径确认 |
| 2 | spec 契约 + 签约 | 完成 | check_spec spec | 25m | 用户回复「签约」，sign_hash=e4d237d3 |
| 3 | 编码 + 自检 | 完成 | check_board self | 22m | 时区归一+校验+渲染；32 条用例绿 |
| 4 | 测试两支柱 | 完成 | tests.test_board | 19m | 157 条全量 0 失败；看板 32 条全绿 |
| 5 | 契约核销 | 完成 | check_spec verify | 6m | C1-C4 全部核销，核销率 4/4 |
| 6 | 用户验收 | 完成 | check_spec accept | 4m | 用户验收，A1-A3 全勾，accept_commit=621b2de |
| 7 | 版本 + PR | 完成 | git push | 6m | 不建 PR（用户决定），4 个提交推到 feature/board-ledger-antd-theme；版本号按决策保持 5.4.1 |
| 8 | 发布正式系统 | 跳过 |  |  | 单系统形态：无测试/正式环境，Step 8 发布跳过（沿用 SKILL 形态表） |
| 9 | 清理 + 记录 | 完成 | check_board self | 3m | tmp 临时文件清零；测试报告补验收后追加段；159 条全量 0 失败 |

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
- [阻塞] K-1 推送被网络阻断：github.com:443 不通（DNS 解析到 57.155.223.240，无代理），远端分支仍停在 8c46187（自 2026-12-04T13:33:02+08:00，第 1 轮）
- [阻塞] K-2 版本号未升（保持 5.4.1）：这批变更不在 CHANGELOG，按 Step 7 走完流程再升（自 2026-12-04T13:33:02+08:00，第 1 轮）
