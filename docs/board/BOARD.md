# 看板 · ship-it

更新：2026-12-04T13:52:07+08:00 ｜ spec：ship-it/docs/specs/2026-12-04-beijing-timezone.md ｜ 状态：signed ｜ 修订：—

## 现在在哪
Step 2 spec 契约 + 签约 ｜ 门禁：check_spec draft（PASS）｜ 已用： ｜ 下一步：编码 + 自检

进度：1/9 步（11%）｜ 事件 28 条 ｜ 决策 8 条 ｜ 门禁 9 次

## 冲突
- ⚠ spec 状态是 signed（允许 Step 3–6），看板停在 Step 2

## 环进度
| 步 | 名称 | 状态 | 门禁 | 用时 | 备注 |
|---|---|---|---|---|---|
| 1 | 需求澄清 | 完成 | check_spec draft | 12m | 决策树产出物 + 四零件自评 + 三口径确认 |
| 2 | spec 契约 + 签约 | 进行中 | check_spec draft |  | spec 已落盘，等用户签约 |
| 3 | 编码 + 自检 | 进行中 | check_roles start |  | 等实现时区归一与校验 |
| 4 | 测试两支柱 | 未开始 |  |  |  |
| 5 | 契约核销 | 未开始 |  |  |  |
| 6 | 用户验收 | 未开始 |  |  |  |
| 7 | 版本 + PR | 未开始 |  |  |  |
| 8 | 发布正式系统 | 未开始 |  |  |  |
| 9 | 清理 + 记录 | 未开始 |  |  |  |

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

## 待办与阻塞
- [待办] B-1（P2）把 /ship-it 拆成 skill 集合（插件化管理）
- [待办] B-2（P3）看板嵌进 DSH（插件 / 可视化）
- [待办] B-3（P1）设计规范 hub（living-styleguide），阻塞于仓库访问
- [待办] B-4（P1）给看板这批变更补 mini-spec 或走完整 9 步（当前无 spec/签约/核销/验收）
- [待办] B-5（P1）时间口径待定：D1 非 +08:00 输入归一还是拒绝 / D2 已有非 +08:00 判红还是告警 / D3 渲染固定还是跟随浏览器
- [阻塞] K-1 推送被网络阻断：github.com:443 不通（DNS 解析到 57.155.223.240，无代理），远端分支仍停在 8c46187（自 2026-12-04T13:33:02+08:00，第 1 轮）
- [阻塞] K-2 版本号未升（保持 5.4.1）：这批变更不在 CHANGELOG，按 Step 7 走完流程再升（自 2026-12-04T13:33:02+08:00，第 1 轮）
