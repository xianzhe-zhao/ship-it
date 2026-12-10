# 看板 · example

更新：2026-12-04T10:28:00+08:00 ｜ spec：docs/specs/2026-12-04-board-demo.md ｜ 状态：signed ｜ 修订：1

## 现在在哪
Step 3 编码 + 自检 ｜ 门禁：check_roles start（FAIL）｜ 已用：18m ｜ 下一步：测试两支柱

进度：已完成 2/9 步（22%）· 当前第 3 步 编码 + 自检 ｜ 事件 15 条 ｜ 决策 2 条 ｜ 门禁 5 次

## 环进度
| 步 | 名称 | 状态 | 门禁 | 用时 | 备注 |
|---|---|---|---|---|---|
| 1 | 需求分析 | 完成 | check_spec draft | 9m | 四零件齐 |
| 2 | spec 契约 + 签约 | 完成 | check_roles sign | 21m | sign_hash 已写 |
| 3 | 编码 + 自检 | 进行中 | check_roles start | 18m |  |
| 4 | 测试两支柱 | 未开始 |  |  |  |
| 5 | 契约核销 | 未开始 |  |  |  |
| 6 | 用户验收 | 未开始 |  |  |  |
| 7 | 版本 + PR | 未开始 |  |  |  |
| 8 | 发布正式系统 | 未开始 |  |  |  |
| 9 | 清理 + 记录 | 未开始 |  |  |  |

## 任务树（权重 1）
- 需求分析 · 权重 1 · 100% · 完成（二级：check_spec draft）
- spec 契约 + 签约 · 权重 1 · 100% · 完成（二级：check_roles sign）
- 编码 + 自检 · 权重 1 · 40% · 进行中（二级：check_roles start）
- 测试两支柱 · 权重 1 · 0% · 未开始
- 契约核销 · 权重 1 · 0% · 未开始
- 用户验收 · 权重 1 · 0% · 未开始
- 版本 + PR · 权重 1 · 0% · 未开始
- 发布正式系统 · 权重 1 · 0% · 未开始
- 清理 + 记录 · 权重 1 · 0% · 未开始

## 定时摘要
| 窗口 | 门禁 | 决策 | 最近 3 条 |
|---|---|---|---|
| 最近 15m | 1 | 0 | check_docs |
| 最近 1h | 2 | 1 | check_roles · check_docs · 看板生成器要不要引入前端框架 |

分段进度：完成 2 / 进行 1 / 待开始 6 / 阻塞 0

## 决策台账
| 编号 | 步 | 问题 | 选择 | 由谁 | 讨论 | 依据 |
|---|---|---|---|---|---|---|
| D-001 | 2 | 看板数据源用 JSON 还是 Markdown | A | 我拍的板 | — | docs/specs/2026-12-04-board-demo.md#1-背景与目标 |
| D-002 | 2 | 看板生成器要不要引入前端框架 | A | agent 自主 | — | docs/specs/2026-12-04-board-demo.md#5-契约条款 |

## 门禁留痕
| 检查 | 阶段 | 步 | 退出码 | 结果 | 时间 | 日志 |
|---|---|---|---|---|---|---|
| check_spec | draft | 1 | 0 | PASS | 2026-12-04T09:00:00+08:00 | docs/reviews/gate-draft.log |
| check_spec | spec | 2 | 0 | PASS | 2026-12-04T09:10:00+08:00 | docs/reviews/gate-spec.log |
| check_roles | sign | 2 | 0 | PASS | 2026-12-04T09:25:00+08:00 | docs/reviews/gate-sign.log |
| check_roles | start | 3 | 0 | PASS | 2026-12-04T10:05:00+08:00 | docs/reviews/gate-start.log |
| check_docs | verify | 3 | 1 | FAIL | 2026-12-04T10:28:00+08:00 | docs/reviews/gate-docs.log |

## 监察巡视
- 第 1 轮 2026-12-04T10:25:00+08:00：成员 lead/builder/tester，异常 0

## 测试
- 2026-12-04T10:27:00+08:00 条款 C1/C2：用例 12，通过 11，失败 1，跳过 0

## 待办与阻塞
- [待办] B-1（P2）看板支持按环折叠历史
- [阻塞] K-1 check_docs 红：team-mode 有旧口径（自 2026-12-04T10:21:00+08:00，第 1 轮）
