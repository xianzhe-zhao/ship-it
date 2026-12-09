# 2026-12-09 v6.0.1 批次 A 工具链小修 测试报告（测试员 Step 4 验收）

- 角色：测试员（tester）
- 审查者：测试员（独立验收；未参与编码与 spec 编写）
- 会话标识：tester / 2026-12-09 / 86cf3bda-a1b6-403c-826a-67d45d51ae37
- 契约：`docs/specs/2026-12-09-v6.0.1-batch-a-tooling.md`（C1–C9 / A1–A9；spec_hash `d3f24c086ef558e1b1c86a461d047f4bd5c03f838aaf5dff85a599a4a3ac8d68`）
- 结论：**PASS**；15 条用例、全量套件、8 项门禁均通过（`check_spec --stage verify` 在本报告更新后复跑为 0，见 §3）
- 测试环境：Windows / 系统 `python` 3.11.9 / cwd `D:\project\ship-it` / 分支 `feature/v6.0.1-batch-a-tooling` / HEAD `edfc1c5`
- 测试范围：只读验收测试，用例从 spec §5 派生；未改代码 / spec / 看板（唯一写入为本报告；ledger 测试事件按 lead 指令追加）
- run_started_at: 2026-12-09T09:10:26+08:00
- run_finished_at: 2026-12-09T09:15:41+08:00

## 0. 总结论

| 维度 | 结果 |
|---|---|
| 新增用例（C1–C9） | 15/15 PASS，退出码 0 |
| 全量套件 | 248 tests / 0 failures / 0 errors / 1 skipped，退出码 2 |
| 预算 | 360 秒；实测 315.3 秒 → **PASS** |
| 门禁 | 8/8 退出码 0（含 `check_spec --stage verify`，见 §3） |
| §9 核销表 | 9/9 条款已回填，用例名与报告一致 |

**判定：PASS。** 15 条用例、全量套件（315.3 秒，预算内）、8 项门禁全绿；可进入 Step 6 用户验收。

## 1. 运行概况

### 1.1 新增用例

- 命令：`python -m unittest tests.test_v6_0_1_tooling -v`
- 结果：`Ran 15 tests in 36.146s` → `OK`
- 退出码：0（15 passed / 0 failed / 0 errors / 0 skipped）

### 1.2 全量套件

- 命令：`python -m tests.run_suite`
- run window：2026-12-09T09:10:26+08:00 .. 2026-12-09T09:15:41+08:00（315.3 秒）
- 结果：tests=248 failures=0 errors=0 skipped=1
- 退出码：2（有 SKIP，runner 语义 0/2 放行；非失败）
- 预算：`max_seconds=360`、`over_budget=false`、`ok=true` → **PASS**
- SKIP 1：`tests/test_reviewer_judge_contract.py:441` 的 Step 5 verify 用例，因 `SHIP_IT_VERIFY!=1` 跳过（该用例针对 2026-11-18 旧 spec，与本轮无关）
- 原始 JSON：`tmp/test-run.json`（gitignored，不入库）

## 2. 条款覆盖（C1–C9 → 用例）

| 条款 | 用例名 | 用例文件 | 用例结果 |
|---|---|---|---|
| C1 | `test_c1_title_scope_picks_numbered_line` | `tests/test_v6_0_1_tooling.py` | ✅ PASS |
| C1 | `test_c1_title_scope_warns_when_no_numbered_line` | `tests/test_v6_0_1_tooling.py` | ✅ PASS |
| C2 | `test_c2_normalize_css_text` | `tests/test_v6_0_1_tooling.py` | ✅ PASS |
| C2 | `test_c2_gen_board_hard_fail_on_105` | `tests/test_v6_0_1_tooling.py` | ✅ PASS |
| C3 | `test_c3_sync_hub_exit_code_wording` | `tests/test_v6_0_1_tooling.py` | ✅ PASS |
| C4 | `test_c4_cross_repo_whitelist` | `tests/test_v6_0_1_tooling.py` | ✅ PASS |
| C5 | `test_c5_analysis_inventory_rule` | `tests/test_v6_0_1_tooling.py` | ✅ PASS |
| C6 | `test_c6_security_log_entries` | `tests/test_v6_0_1_tooling.py` | ✅ PASS |
| C7 | `test_c7_impl_without_spec_fails` | `tests/test_v6_0_1_tooling.py` | ✅ PASS |
| C7 | `test_c7_docs_only_skips` | `tests/test_v6_0_1_tooling.py` | ✅ PASS |
| C7 | `test_c7_missing_origin_main_fail_closed` | `tests/test_v6_0_1_tooling.py` | ✅ PASS |
| C7 | `test_c7_committed_impl_then_docs_staged_fails` | `tests/test_v6_0_1_tooling.py` | ✅ PASS |
| C7 | `test_c7_non_doc_extension_under_reviews_fails` | `tests/test_v6_0_1_tooling.py` | ✅ PASS |
| C8 | `test_c8_budget_and_registration` | `tests/test_v6_0_1_tooling.py` | ✅ PASS |
| C9 | `test_c9_issue_scope` | `tests/test_v6_0_1_tooling.py` | ✅ PASS |

## 3. 门禁退出码

| 命令 | 退出码 | 输出摘要 |
|---|---|---|
| `python ship-it/scripts/check_spec.py docs/specs/2026-12-09-v6.0.1-batch-a-tooling.md --stage spec` | 0 | PASS（0 错误 / 8 警告） |
| `python ship-it/scripts/check_spec.py docs/specs/2026-12-09-v6.0.1-batch-a-tooling.md --stage verify` | 0 | PASS（0 错误 / 8 警告；§9 回填 + 本报告证据块一致后复跑） |
| `python ship-it/scripts/check_roles.py --date 2026-12-09 --stage start` | 0 | PASS（0 错误 / 2 警告） |
| `python ship-it/scripts/check_docs.py --root .` | 0 | PASS（0 错误 / 0 警告） |
| `python ship-it/scripts/check_text.py --root . --allow-missing-git-push` | 0 | PASS（0 错误 / 1 警告） |
| `python docs-architect/scripts/scan_docs.py check --root .` | 0 | PASS（185 文件 / 0 死链 / 0 重复） |
| `python ship-it/board/check_board.py --root .` | 0 | PASS（0 错误 / 0 警告） |
| `python ship-it/board/check_board.py --root . --protect-evidence` | 0 | PASS（证据齐全） |

## 4. §9 核销表核对

- §9 已回填 9 行（C1–C9），每行含用例名 / 用例文件 / ✅ / 路径真实性；用例文件均为 `tests/test_v6_0_1_tooling.py`。
- 本报告覆盖表 15 条用例，包含 §9 的 9 个用例名（C1 picks、C2 normalize、C3、C4、C5、C6、C7 impl、C8、C9 issue_scope），机器可核销。
- 说明：§9 footer 的「全量 247 条」为回填时点快照，本轮实测为 **248 条**（新增 C9 用例）；不影响条款核销，建议 Step 5 收尾时同步该数字。

## 5. 证据

- `tests/test_v6_0_1_tooling.py:31` C1、`:39` C1、`:49` C2、`:57` C2、`:64` C3、`:72` C4、`:78` C5、`:83` C6、`:107` C7、`:116` C7、`:126` C7、`:134` C7、`:147` C7、`:158` C9、`:164` C8
- `docs/specs/2026-12-09-v6.0.1-batch-a-tooling.md:98-178` C1–C9 条款；`:215-230` §9 核销表（9 行 + footer）；`:180-190` A1–A9
- `docs/reviews/2026-12-09-issues.md`：C9 的 issue 范围证据（#51–#55）
- `tmp/test-run.json`：run window、248/0/0/1、`tests/test_v6_0_1_tooling.py` pre/post 哈希与 15 条计数（gitignored）
- 命令 + 退出码：§3 八项全 0
- 文件哈希：`tests/test_v6_0_1_tooling.py` pre = post = `23041b83f31cf2fe1c0c85dbd342f5db3a96fc21bfd20a1860ceda69e8eedcd1`（见 §6）

## 6. 证据块（tests/test_v6_0_1_tooling.py）

path: tests/test_v6_0_1_tooling.py
pre_sha256: 23041b83f31cf2fe1c0c85dbd342f5db3a96fc21bfd20a1860ceda69e8eedcd1
post_sha256: 23041b83f31cf2fe1c0c85dbd342f5db3a96fc21bfd20a1860ceda69e8eedcd1
run_started_at: 2026-12-09T09:10:26+08:00
run_finished_at: 2026-12-09T09:15:41+08:00

- 来源：`tmp/test-run.json` 的 `files` 条目（run_suite 运行时 pre/post 哈希）；两值与当前文件 SHA-256 一致，文件 mtime `2026-12-09 09:08:31` 早于 run_started_at。
- 运行窗口内测试文件未变更（pre = post）。

## 7. 遗留与下一步

1. §9 footer 的「全量 247 条」建议同步为 248 条（本轮实测；不影响核销）。
2. 本报告更新后已复跑 `check_spec --stage verify` = 0；若后续再改报告内容，需重跑该门禁。
3. 进入 Step 6 前建议复跑 `check_board` 与 `scan_docs check`（报告内容变更不改变路径集合，预期保持 0）。
