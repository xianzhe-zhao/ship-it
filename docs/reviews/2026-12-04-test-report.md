# 2026-12-04 测试报告（看板时间统一北京时间）

## 概要

| 项 | 值 |
|---|---|
| spec | ship-it/docs/specs/2026-12-04-beijing-timezone.md |
| spec_revision | 1 |
| spec_hash | e4d237d3035353561a67bb4e622c755600c0658549f716a9700080626da4fcfd |
| 版本 | 5.4.1（按决策不递增） |
| 运行时间窗 | 2026-12-04T13:53:16+08:00 .. 2026-12-04T13:54:14+08:00 |
| 全量结果 | 157 条，0 失败 / 0 错误 / 4 SKIP（既有跳过项），58.4 秒，预算 300 秒内 |

## 核销用例 PASS 记录

- `test_c1_utc_input_normalized_to_beijing` ✅ PASS（C1：UTC 输入归一成 +08:00）
- `test_c1_foreign_offset_normalized` ✅ PASS（C1：`-05:00` 归一成 +08:00）
- `test_c1_naive_input_treated_as_beijing` ✅ PASS（C1：无时区按北京时间理解）
- `test_c1_default_at_is_beijing` ✅ PASS（C1：默认时间就是 +08:00）
- `test_c2_foreign_offset_in_ledger_is_red` ✅ PASS（C2：手改成 `+00:00` 判红）
- `test_c2_missing_offset_is_red` ✅ PASS（C2：丢时区判红）
- `test_c2_garbage_time_is_red` ✅ PASS（C2：坏时间判红）
- `test_c3_renders_beijing_time` ✅ PASS（C3：`03:00Z` 渲染成 `11:00`）
- `test_mixed_timezone_is_ordered_by_instant` ✅ PASS（C4：混时区按真实时刻比较）
- `test_time_inversion_is_caught` ✅ PASS（C4：真实倒序仍判红）

## 测试执行

### tests/test_board.py（本次 C1–C4 核心验证）

命令：`python -m unittest tests.test_board`
结果：32 tests OK（改动前 24 条，新增 8 条）

| 用例 | 文件 | 结果 | 说明 |
|---|---|---|---|
| test_c1_utc_input_normalized_to_beijing | tests/test_board.py | ✅ PASS | C1 |
| test_c1_foreign_offset_normalized | tests/test_board.py | ✅ PASS | C1 |
| test_c1_naive_input_treated_as_beijing | tests/test_board.py | ✅ PASS | C1 |
| test_c1_default_at_is_beijing | tests/test_board.py | ✅ PASS | C1 |
| test_c2_foreign_offset_in_ledger_is_red | tests/test_board.py | ✅ PASS | C2 |
| test_c2_missing_offset_is_red | tests/test_board.py | ✅ PASS | C2 |
| test_c2_garbage_time_is_red | tests/test_board.py | ✅ PASS | C2 |
| test_c3_renders_beijing_time | tests/test_board.py | ✅ PASS | C3 |
| test_mixed_timezone_is_ordered_by_instant | tests/test_board.py | ✅ PASS | C4 |
| test_time_inversion_is_caught | tests/test_board.py | ✅ PASS | C4 |

### 回归（既有看板用例，24 条）

同文件内既有用例全部保持绿：emit 权限 3 条、A4/A5/A6 各 1 条、spec 锁定 3 条、status 2 条、CLI 4 条、gen-board 2 条、无 spec 渲染 1 条。

### 机器闸门

| 闸门 | 命令 | 结果 | 说明 |
|---|---|---|---|
| check_board（本仓库） | `check_board.py --root . --strict-style` | ✅ PASS | 29 条事件，A2b 新增“时区口径”项全绿 |
| check_board（样例） | `check_board.py --root ship-it/board/example --strict-style` | ✅ PASS | 15 条事件同样全绿 |
| check_spec --stage spec | `check_spec.py <spec> --stage spec` | ✅ PASS | 签约有效，sign_hash 未被改动 |

## 测试文件 hash 证据块

### tests/test_board.py
- path: tests/test_board.py
- pre_sha256: d6c2d0923013dcd2a0c6400b99af66a9527f04d230d50cc12e54f45296690f0e
- post_sha256: d6c2d0923013dcd2a0c6400b99af66a9527f04d230d50cc12e54f45296690f0e
- run_started_at: 2026-12-04T13:53:16+08:00
- run_finished_at: 2026-12-04T13:54:14+08:00

### ship-it/board/ledger.py
- path: ship-it/board/ledger.py
- pre_sha256: 64d2d9776bc6b33423741c98c1b0875ef8a123caa2ba081ff8286793d3fe6dc5
- post_sha256: 64d2d9776bc6b33423741c98c1b0875ef8a123caa2ba081ff8286793d3fe6dc5
- run_started_at: 2026-12-04T13:53:16+08:00
- run_finished_at: 2026-12-04T13:54:14+08:00

### ship-it/board/check_board.py
- path: ship-it/board/check_board.py
- pre_sha256: 159829ced35ef9fd22a11eddd15e42a3520b71400ffd81b2d0a47c11066a0d58
- post_sha256: 159829ced35ef9fd22a11eddd15e42a3520b71400ffd81b2d0a47c11066a0d58
- run_started_at: 2026-12-04T13:53:16+08:00
- run_finished_at: 2026-12-04T13:54:14+08:00

### ship-it/board/gen-board.mjs
- path: ship-it/board/gen-board.mjs
- pre_sha256: d99ae2cf847a26a38373d163410fab7ffc1a54aaf277627e6fcd5e89055459b4
- post_sha256: d99ae2cf847a26a38373d163410fab7ffc1a54aaf277627e6fcd5e89055459b4
- run_started_at: 2026-12-04T13:53:16+08:00
- run_finished_at: 2026-12-04T13:54:14+08:00

## 分级回归

- 核心回归：`tests.run_suite` 全量 157 条（含看板 32 条 + 既有 125 条）全绿，无新增失败。
- 轻量冒烟：两份 ledger 的 `check_board --strict-style` 均 0 错误 0 警告；`test_board` 单独跑 32 条全绿。

## 结论

C1（写入归一）、C2（既有非 +08:00 判红）、C3（渲染固定北京时间）、C4（按真实时刻比较）四条均有用例覆盖且全绿；
全量 157 条无回归；两份看板数据文件在改造后仍通过三层校验。

---

## 附：验收后追加（2026-12-04T14:02:37..14:03:35）

验收通过后发现并修复一个工具缺陷：check_board 的「决策依据限域」用 startswith('docs/specs/') 判定，
把本仓库自己的 ship-it/docs/specs/... 判成越域（红）。修复为 ledger.evidence_in_scope()：允许内嵌一层
<pkg>/docs/specs|reviews/，仍禁止 specs/reviews 之外的路径。新增 2 条用例。

| 项 | 值 |
|---|---|
| 运行时间窗 | 2026-12-04T14:02:37+08:00 .. 2026-12-04T14:03:35+08:00 |
| 全量结果 | 159 条，0 失败 / 0 错误 / 4 SKIP，58.6 秒 |
| tests/test_board.py | 34 条 OK（+	est_nested_docs_specs_is_accepted、+	est_evidence_scope_rule） |
| 影响契约 | 不影响 C1–C4（时区），属看板工具缺陷修复，已在看板记 acklog/gate 留痕 |
