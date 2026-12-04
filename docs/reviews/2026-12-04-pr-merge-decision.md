# 2026-12-04 交付通道决策记录（D-023）

> 分支 `feature/board-ledger-antd-theme`；契约 `ship-it/docs/specs/2026-12-04-board-express-layer.md`（accepted，accept_commit=`97023b8`）。
> 本记录是看板 D-023 决策事件的依据：归档收尾之后，交付通道由「只提交分支不建 PR」变更为「建 PR、由用户点合并」。

## 决策

- 问题：分支通过全部门禁后，以何种方式合入 `main`？
- 选项：创建 PR 由用户点合并 / 用户直接合并（fast-forward）/ 先不合并
- 用户选择：**创建 PR 由用户点合并**（选择器确认，2026-12-04T22:31+08:00）
- 与前口径的关系：契约 decisions 曾记录「分支=只提交分支不建 PR」；本次变更只涉及交付通道，契约条款、核销 10/10、验收结论均不变。accept_commit 以来代码文件零改动，仅新增 docs 记录。
- 红线遵守：agent 到 PR 创建即停；合并由用户本人点击执行。

## 合并就绪依据（审查会话复验，2026-12-04 22:05–22:30 +08:00，Windows/Python 3.14.5/Node v24.22.1）

| 项 | 结果 |
|---|---|
| 分支拓扑 | 领先 `origin/main` 26 提交、落后 0；可 fast-forward，无冲突 |
| `check_spec --stage spec --git-check`（两份 spec） | PASS（0 错误；各 2 条已知警告：§2 无文件边界白名单、26 提交降级为只查最终状态） |
| `check_text` / `check_docs` | PASS（check_text 2 条既有警告：本机无 gitpush skill、复盘引语含被扫描词） |
| `check_board --strict-style`（example + 本仓库） | PASS（0 错误 / 0 警告；本仓库看板 accepted ↔ Step 9） |
| `python -m tests.run_suite` | 173 用例，0 failures，0 errors，4 环境性 SKIP；退出码 2 = CI 口径 PASS；19 秒 / 预算 300 秒 |
| `check_spec --stage accept`（原始验收机日志 `2026-12-04-g-ex-6-accept.log`） | PASS（复验机上 mtime 校验因全新 checkout 刷新文件时间而报错，属复现副作用，非分支缺陷） |
| 凭据扫描 | diff 新增行无 token / key / password 模式 |
| 开放 issue | 13 条（#40–#48、#23/#24/#25/#35）均为登记跟进项，无一阻塞本次合并 |

## 已知小瑕疵（不阻塞）

- `docs/reviews/2026-12-04-gate-spec-draft.log` 为 UTF-16 编码（git 视为二进制），内容可读；是否统一为 UTF-8 留下轮决定。
