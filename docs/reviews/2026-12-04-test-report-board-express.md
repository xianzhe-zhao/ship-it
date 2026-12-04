# 2026-12-04 测试报告（看板表达层与流程规则，C1–C10）

## 概要

| 项 | 值 |
|---|---|
| spec | ship-it/docs/specs/2026-12-04-board-express-layer.md |
| spec_revision | 1 |
| spec_hash | 8497c1d5f96a971f89ec4f8311544d25d6a2b3bd1c90f55a12a4c393e098fca8 |
| 版本 | 5.4.2 |
| 运行时间窗 | 2026-12-04T15:24:49+08:00 .. 2026-12-04T15:26:35+08:00 |
| 全量结果 | 173 条，0 失败 / 0 错误 / 4 SKIP，106.0 秒 |
| 看板用例 | 48 条全绿 |

## 核销用例 PASS 记录

- `test_c1_timeline_is_ascending` ✅ PASS（C1：时间线按时间正序）
- `test_c2_ring_event_shows_name_and_detail` ✅ PASS（C2：环事件带环名/门禁/用时；无 undefined）
- `test_c3_closed_moves_to_closed_bucket` ✅ PASS（C3：关闭进已完成区，待办区清空）
- `test_c4_all_events_present_with_toggle` ✅ PASS（C4：全量事件 + 折叠控件）
- `test_c5_file_card_delivery` ✅ PASS（C5：SKILL/契约写明可点文件卡片、禁止截图）
- `test_config_writes_meta` ✅ PASS（C6：决策包三项写入 meta）
- `test_c7_dor_is_defined_and_recorded` ✅ PASS（C7：五问/范围锁定/草稿复核 + R 轮记录）
- `test_c8_reminder_once_rule` ✅ PASS（C8：提醒时机与次数写进 SKILL 与契约）
- `test_c9_selector_questioning` ✅ PASS（C9：选择器提问写进 SKILL 与 R 轮记录）
- `test_c10_progress_matches_current_step` ✅ PASS（C10：进度卡已完成 N/9 + 当前第 M 步）

## 机器闸门

| 闸门 | 结果 | 说明 |
|---|---|---|
| `check_spec --stage draft` | ✅ PASS | 决策包 + 标题与范围清单一致 + 分析产出物存在 |
| `check_spec --stage spec` | ✅ PASS | 签约有效，sign_hash 未变 |
| `check_board --root . --strict-style` | ✅ PASS | 104 条事件，0 错误 0 警告 |
| `check_board --root ship-it/board/example --strict-style` | ✅ PASS | 15 条事件，0 错误 0 警告 |
| `check_docs --root .` | ✅ PASS | 版本三处 5.4.2 一致 |
| `check_text --root .` | ✅ PASS | 2 条既有警告 |

## 负向测试（证明校验真实生效）

- 标题故意漏 `#29/#36/#37/#38/#39` → draft 判红 `C10：标题缺 issue 编号 …`（实测）
- 无依据关闭待办 → `emit` 退出码 1；绕过 emit 手写关闭 → `check_board` 判红 `缺依据`（实测）
- 非 `+08:00` 事件 → `check_board` 判红（时间契约用例覆盖）
- 事件行数 25 条 → 折叠 5 条并出现展开控件；5 条时不出现控件（用例覆盖）

## 测试文件 hash 证据块

### tests/test_board.py
- path: tests/test_board.py
- pre_sha256: 4c9c29dce3141f78242b206648341241135c8781ef9ce5cb3250bbd78d8650a4
- post_sha256: 4c9c29dce3141f78242b206648341241135c8781ef9ce5cb3250bbd78d8650a4
- run_started_at: 2026-12-04T15:24:49+08:00
- run_finished_at: 2026-12-04T15:26:35+08:00

### ship-it/board/ledger.py
- path: ship-it/board/ledger.py
- pre_sha256: 3899482ba0f2eb597e25f4f247bac36d9d59fb96604dd425bec4dc7118e7b3fd
- post_sha256: 3899482ba0f2eb597e25f4f247bac36d9d59fb96604dd425bec4dc7118e7b3fd
- run_started_at: 2026-12-04T15:24:49+08:00
- run_finished_at: 2026-12-04T15:26:35+08:00

### ship-it/board/gen-board.mjs
- path: ship-it/board/gen-board.mjs
- pre_sha256: 1437a72c4fb141a76b89f5a75631058daa26ea4563310e13b4a5737aca93aea8
- post_sha256: 1437a72c4fb141a76b89f5a75631058daa26ea4563310e13b4a5737aca93aea8
- run_started_at: 2026-12-04T15:24:49+08:00
- run_finished_at: 2026-12-04T15:26:35+08:00

### ship-it/board/check_board.py
- path: ship-it/board/check_board.py
- pre_sha256: d986e3722bd8652feecdf9a5ab9a740bc86cac5d2a5ec3dc3ba05b4fefc41c11
- post_sha256: d986e3722bd8652feecdf9a5ab9a740bc86cac5d2a5ec3dc3ba05b4fefc41c11
- run_started_at: 2026-12-04T15:24:49+08:00
- run_finished_at: 2026-12-04T15:26:35+08:00

### ship-it/scripts/check_spec.py
- path: ship-it/scripts/check_spec.py
- pre_sha256: 0cb32ab2e3b1c532066be0934686f48ce142960fde796acd5b87d03112a83933
- post_sha256: 0cb32ab2e3b1c532066be0934686f48ce142960fde796acd5b87d03112a83933
- run_started_at: 2026-12-04T15:24:49+08:00
- run_finished_at: 2026-12-04T15:26:35+08:00

### ship-it/scripts/check_docs.py
- path: ship-it/scripts/check_docs.py
- pre_sha256: 723b3531404b23100cdb94efa256a07ba697b8b482bea99f84c474f8340a96f8
- post_sha256: 723b3531404b23100cdb94efa256a07ba697b8b482bea99f84c474f8340a96f8
- run_started_at: 2026-12-04T15:24:49+08:00
- run_finished_at: 2026-12-04T15:26:35+08:00

## 分级回归

- 核心回归：`python -m tests.run_suite` 全量 173 条 0 失败（看板 48 条）。
- 轻量冒烟：两份 ledger 的 `check_board --strict-style` 均 0 错误 0 警告。

## 结论

C1–C10 全部核销（10 条机器用例）：时间线正序、环事件详细化、待办可关闭、时间线全量折叠、文件卡片交付、决策包、定稿判定、提醒时机、选择器追问、进度语义；全量 0 失败，负向测试证明校验生效。
