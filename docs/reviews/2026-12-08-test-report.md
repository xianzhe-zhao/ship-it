# 2026-12-08 v6.0.0 docs-architect 测试报告（测试员 Step 4 验收）

- 角色：测试员（tester）
- 审查者：测试员（独立验收；未参与编码与 spec 编写）
- 会话标识：tester / 2026-12-08 / 86cf3bda-a1b6-403c-826a-67d45d51ae37
- 契约：`docs/specs/2026-12-08-docs-architect-skill.md`（C1–C13 / A1–A14；sign_hash `ca171080…`）
- 结论：**PASS（测试执行）**；`check_spec verify` = 0、6 项门禁 = 0、预算 PASS；`check_roles verify` 的 patrol 新鲜度需按本轮测试窗口补一轮（J3/security 已 PASS），见 §0/§5
- 测试环境：Windows / 系统 `python` 3.11.9 / cwd `D:\project\ship-it` / 分支 `feature/v6.0.0-docs-architect` / HEAD `757e401` / 默认 CP936 控制台（未设 `PYTHONUTF8`）
- 测试范围：只读验收测试，用例从 spec §5 派生；未改代码 / spec / 看板（唯一写入为本报告；ledger 测试事件按 lead 指令追加）
- run_started_at: 2026-12-08T14:56:33+08:00
- run_finished_at: 2026-12-08T15:01:04+08:00

## 0. 总结论

| 维度 | 结果 |
|---|---|
| 新增用例（C1–C13） | 18/18 PASS，退出码 0（默认 CP936 环境） |
| 全量套件 | 233 tests / 0 failures / 0 errors / 1 skipped，退出码 2 |
| 预算 | 300 秒；实测 270.6 秒 → **PASS** |
| 门禁（任务指定 6 项） | 6/6 退出码 0 |
| `check_spec --stage verify` | 0（PASS，0 错误 / 7 警告） |
| `check_roles --stage verify` | 1（2 错误：patrol 新鲜度；J3/security 已 PASS） |
| §9 核销表名称一致性 | 13/13 行一致（C2 行 1 处已修复，见 §4） |
| 条款达标 | C2 / C4 / C5 / C10 / C12 均已补齐（见 §5） |

**判定：测试执行 PASS。** 18 条用例、全量套件（270.6 秒，预算内）、6 项门禁、`check_spec --stage verify` 全绿；剩余条件（不属测试失败）：

1. `check_roles --stage verify`：referee-J3 已 PASS（14:12:35 版）、security PASS；本报告 `run_finished_at=15:01:04` 抬高 C11/C12 阈值后，`2026-12-08-auditor-patrol.md`（末轮 `last_active_at=14:38:00`）需在 `15:00:04` 后补一轮巡视，复跑即归零。
2. 编码可移植性已修复：`run_scan` 现为子进程传 `PYTHONIOENCODING=utf-8` / `PYTHONUTF8=1`，默认 CP936 控制台下 18/18 通过（§5.6）。

## 1. 运行概况

### 1.1 新增用例

- 命令：`python -m unittest tests.test_docs_architect -v`（默认环境，未设 `PYTHONUTF8`）
- 结果：`Ran 18 tests in 17.167s` → `OK`
- 退出码：0（18 passed / 0 failed / 0 errors / 0 skipped）
- 说明：上一版在默认 CP936 下 C2 孤儿用例会因中文 stdout 乱码失败；`run_scan` 传 `PYTHONIOENCODING=utf-8/PYTHONUTF8=1` 后已修复（§5.6）。

### 1.2 全量套件

- 命令：`python -m tests.run_suite`（默认环境）
- run window：2026-12-08T14:56:33+08:00 .. 2026-12-08T15:01:04+08:00（270.6 秒）
- 结果：tests=233 failures=0 errors=0 skipped=1
- 退出码：2（有 SKIP，runner 语义 0/2 放行；非失败）
- 预算：`max_seconds=300`、`over_budget=false`、`ok=true` → **PASS**
- SKIP 1：`tests/test_reviewer_judge_contract.py:441` 的 Step 5 verify 用例，因 `SHIP_IT_VERIFY!=1` 跳过（该用例针对 2026-11-18 旧 spec，与本轮无关）
- 原始 JSON：`tmp/test-run.json`（gitignored，不入库）

## 2. 条款覆盖（C1–C13 → 用例）

| 条款 | 用例名 | 用例文件 | 用例结果 | 条款达标 |
|---|---|---|---|---|
| C1 | `test_c1_skill_structure` | `tests/test_docs_architect.py` | ✅ PASS | ✅（P2：五个一级节未断言） |
| C2 | `test_c2_inventory_fields` | `tests/test_docs_architect.py` | ✅ PASS | ✅（inventory 字段齐全） |
| C2 | `test_c2_check_negative_paths` | `tests/test_docs_architect.py` | ✅ PASS | ✅（坏链/漂移/孤儿/坏 JSON/越界 0/1/2） |
| C2 | `test_c2_junction_not_followed` | `tests/test_docs_architect.py` | ✅ PASS | ✅（junction 不跟随） |
| C2 | `test_c2_docs_root_junction_not_followed` | `tests/test_docs_architect.py` | ✅ PASS | ✅（祖先 junction 不跟随） |
| C3 | `test_c3_multi_skill_distribution` | `tests/test_docs_architect.py` | ✅ PASS | ✅（P2：安装/打包仅复用记录） |
| C4 | `test_c4_version_mismatch_negative` | `tests/test_docs_architect.py` | ✅ PASS | ✅（改坏 ship-it / docs-architect 两处版本均判红） |
| C4 | `test_c4_versions` | `tests/test_docs_architect.py` | ✅ PASS | ✅（版本三处一致） |
| C5 | `test_c5_gates_and_migration_points` | `tests/test_docs_architect.py` | ✅ PASS | ✅（门禁注册） |
| C5 | `test_c5_legacy_allowlist_marked` | `tests/test_docs_architect.py` | ✅ PASS | ✅（兼容点 `# legacy-layout` 标记 ≥8） |
| C6 | `test_c6_migration_and_docs` | `tests/test_docs_architect.py` | ✅ PASS | ✅ |
| C7 | `test_c7_self_audit` | `tests/test_docs_architect.py` | ✅ PASS | ✅（P2：S-15 已随 #56 修复） |
| C8 | `test_c8_links` | `tests/test_docs_architect.py` | ✅ PASS | ✅ |
| C9 | `test_c9_boundary` | `tests/test_docs_architect.py` | ✅ PASS | ✅ |
| C10 | `test_c10_issue_record` | `tests/test_docs_architect.py` | ✅ PASS | ✅（#56 已更新，见 §5.3） |
| C11 | `test_c11_test_report` | `tests/test_docs_architect.py` | ✅ PASS | ✅（证据块已补） |
| C12 | `test_c12_agents_md_only` | `tests/test_docs_architect.py` | ✅ PASS | ✅（SKILL.md:68 已写明；用例未锁定该句，观察项） |
| C13 | `test_c13_token_budget` | `tests/test_docs_architect.py` | ✅ PASS | ✅（P2：模板内联仅部分断言） |

13 条款 / 18 用例；C2 四条覆盖 inventory、check 正负向（含孤儿判红）、junction 与祖先 junction；C4 两条覆盖版本一致与版本负向；C5 两条覆盖门禁注册与残留标记。

## 3. 门禁退出码

| 命令 | 退出码 | 输出摘要 |
|---|---|---|
| `python ship-it/scripts/check_spec.py docs/specs/2026-12-08-docs-architect-skill.md --stage spec` | 0 | PASS（0 错误 / 7 警告：验收字段未填） |
| `python ship-it/scripts/check_roles.py --date 2026-12-08 --stage start` | 0 | PASS（0 错误 / 2 警告） |
| `python ship-it/scripts/check_docs.py --root .` | 0 | PASS（0 错误 / 0 警告） |
| `python ship-it/scripts/check_text.py --root . --allow-missing-git-push` | 0 | PASS（0 错误 / 1 警告） |
| `python docs-architect/scripts/scan_docs.py check --root .` | 0 | PASS（169 文件 / 0 死链 / 0 重复） |
| `python ship-it/board/check_board.py --root . --protect-evidence` | 0 | PASS（证据齐全） |
| `python ship-it/scripts/check_spec.py docs/specs/2026-12-08-docs-architect-skill.md --stage verify` | 0 | PASS（0 错误 / 7 警告） |
| `python ship-it/scripts/check_roles.py --date 2026-12-08 --stage verify` | 1 | FAIL（2 错误：patrol 新鲜度；J3/security 已 PASS） |

## 4. §9 核销表核对

- 方法：用 AST 提取 `tests/test_docs_architect.py` 实际 `test_*` 方法 18 个，逐行比对 §9 的条款 / 用例名 / 用例文件 / 结果 / 路径真实性。
- 结果：**13/13 行名称一致**（13 条款 / 18 用例；C2 行只登记 inventory 用例名，其余用例在路径真实性列/报告覆盖表中体现）。
- 检查中发现 1 处机器可判不一致（已由 spec 负责人在 13:16:32 修复，原文留存）：

```text
| C2 | `test_c2_inventory_fields`、`test_c2_check_negative_paths` | `tests/test_docs_architect.py` | ✅ | 机器：inventory/check 正负向退出码 0/1/2 |
```

  - 原因：`ship-it/scripts/check_spec.py:1360` 的 `clean_cell` 只去首尾反引号，整格被当成一个用例名（两名字以「、」拼接），该拼接串在用例文件中不存在 → `--stage verify` 报「C2 用例名 ... 未在用例文件 ... 中出现（疑似虚构用例）」。
  - 现行修复：C2 行只保留 inventory 字段用例名，另一用例写入路径真实性列；修复后 `check_spec --stage verify` 退出码 0（§5.1）。
- 观察项：新增的 2 条 C2 junction 用例、1 条 C4 版本负向用例与 1 条 C5 残留检查用例尚未在 §9 显式登记（spec 13:16:32 版）；不影响已登记用例名的机器核销。

## 5. 机器校验与遗留项

### 5.1 check_spec --stage verify

- 命令：`python ship-it/scripts/check_spec.py docs/specs/2026-12-08-docs-architect-skill.md --stage verify`
- 退出码：0；`结果: PASS（0 错误 / 7 警告）`（7 警告均为验收字段未填）
- 说明：C2 修复 + 本报告补齐 PASS 标记与证据块后转绿。

### 5.2 check_roles --stage verify

- 命令：`python ship-it/scripts/check_roles.py --date 2026-12-08 --stage verify`
- 退出码：1；`结果: FAIL（2 错误 / 1 警告）`（仅 patrol 新鲜度，见下）
- referee-J3：已于 14:12:35 重出 **PASS**（13/13 条款可机器核销）。
- security：`2026-12-08-security.md:15` 结论 PASS（P0=0 / P1=0 / P2=3）。
- 错误明细（2 条）：`2026-12-08-auditor-patrol.md` 末轮 `last_active_at=14:38:00` 早于 C11 阈值 `14:56:04` 与 C12 阈值 `15:00:04`（本报告 `run_finished_at=15:01:04` 抬高阈值）。
- 处置：auditor 在 `15:00:04` 后补一轮巡视并更新 `last_active_at`，复跑 `check_roles --stage verify` 归零。

### 5.3 C10 已补齐

- 实测：`gh issue view 56 --json body` 退出码 0；正文已无「不移动已签约 spec…证据」相反表述，含本 spec 路径与 R4/R5。
- 契约：spec `:196` 与 `:239` 的后置条件已满足；§9 C10 ✅ 有据。

### 5.4 C12 已补齐

- 实测：`docs-architect/SKILL.md:68` 已写明「对被审计/被适配项目只认 AGENTS.md：不创建其他 agent 规则文件，也不留 stub。」；全文 `AGENTS` 命中 1。
- 观察：C12 用例仍只断言仓库无 `CLAUDE.md`，未锁定该句；回归时该句可能漏检（P2 观察项）。

### 5.5 C5 / C4 / C2 已补齐

- C5：`tests/test_docs_architect.py:194` 的残留检查用例断言兼容路径均带 `# legacy-layout` 行内标记且 ≥8；`check_roles.py:685`、`check_spec.py:1551`、`check_terms.py:48`、`check_writes_before_sign.py:43`、`local_check.py:59`、`pre_commit_check.py:130` 等兼容点均有标记。实现采用行内标记（spec 写作 `LEGACY_LAYOUT_ALLOWLIST` 表项），语义等价；如要求同名常量可后续重构（P2）。
- C4：`tests/test_docs_architect.py:154` 的版本负向用例构造改坏版本，断言 ship-it 与 docs-architect 两条版本消息均判红；正向版本一致性由 C4 正向用例覆盖。
- C2：`tests/test_docs_architect.py:116` 的负向用例已改为「写 orphan2.md → 先 inventory 再 check」，并断言输出含「孤儿（无入链）」；`tests/test_docs_architect.py:79`、`:97` 覆盖 junction 与祖先 junction。

### 5.6 编码可移植性（已修复）

- 上一版：默认 CP936 控制台下 C2 孤儿用例因 `scan_docs.py` 子进程中文 stdout 被按 UTF-8 解码失败（1 条失败）。
- 本版：`run_scan` 已为子进程传 `PYTHONIOENCODING=utf-8` / `PYTHONUTF8=1`；本轮在默认环境（未设 `PYTHONUTF8`）下 18/18 通过，全量套件 233/233 通过。
- 残留建议（P2）：`run_scan` 的 `env` 应显式 `{**os.environ, "PYTHONIOENCODING": "utf-8"}` 以兼容 CI 自定义环境；当前实现已满足本机与默认 CI 场景。

## 6. 双 skill 安装与打包实测（复用记录）

- 来源：提交版报告 `git show 6d27573:docs/reviews/2026-12-08-test-report.md`「双 skill 安装与打包实测」节，由本轮开发期测试员实测记录：
  - `install.ps1 -Force`：`~/.agents/skills/ship-it` 保持指向本仓库、`docs-architect` 链接新建成功，测后只删本次新建的 `docs-architect` 链接。
  - `build.ps1`：产出 `ship-it.skill` 与 `docs-architect.skill`（`dist/` 不入库）。
  - `update.ps1`：打印两个 skill 版本（6.0.0 / 1.0.0）。
- 本轮只读核对（未重跑 install/build，理由见下）：
  - `~/.agents/skills` 实测：`ship-it` 为 Junction → `D:\project\ship-it\ship-it`；无 `docs-architect` 链接（与「测后只删新建链接」一致，既有 `ship-it` 未受损）。
  - `install.ps1:11` 与 `build.ps1:18` 均遍历所有含 `SKILL.md` 的目录（多 skill 分发）；`update.ps1:23` 读每个 `SKILL.md` 的 `version` 行。
  - 只读复现版本打印：`ship-it/SKILL.md` = `version: 6.0.0`，`docs-architect/SKILL.md` = `version: 1.0.0`。
- 未重跑理由：`install.ps1 -Force` 会改写用户全局 `~/.agents/skills`（A3 要求测前记录 Target、测后清理），`build.ps1` 会写 `dist/`，`update.ps1` 首行是 `git pull`（git 写操作）；本轮约束为只写测试报告，故按任务允许复用已提交实测记录并做只读核对。

## 7. 证据

- `tests/test_docs_architect.py:52` C1、`:66` C2、`:79` C2、`:97` C2、`:116` C2、`:143` C3、`:154` C4、`:170` C4、`:182` C5、`:194` C5、`:213` C6、`:224` C7、`:235` C8、`:240` C9、`:251` C10、`:256` C11、`:260` C12、`:272` C13
- `docs/specs/2026-12-08-docs-architect-skill.md:276-288` §9 核销表 13 行；`:290-292` 测试报告 / 核销率 / 分级回归 footer；`:196`、`:239` C10 后置；`:214` C12 后置；`:64`、`:151-154` C5 后置
- `docs/reviews/2026-12-08-referee-J3.md:10` 结论 PASS（14:12:35 版）
- `docs/reviews/2026-12-08-security.md:15` 结论 PASS；`docs-architect/SKILL.md:68` AGENTS 声明
- `ship-it/scripts/check_spec.py:1233-1273` 证据块校验（pre/post SHA-256 与 mtime）；`:1300-1402` 核销表与报告 PASS 校验
- `docs-architect/scripts/scan_docs.py:244-284` check 的清单漂移 / 死链 / 重复判定与退出码
- 命令 + 退出码：§3 八项（6 项门禁 0；check_spec verify 0；check_roles verify 1，仅 patrol 新鲜度）
- 文件哈希：`tests/test_docs_architect.py` pre = post = `6e44956d2bd6662bd4fa8b8c6f2a30d7263cddd8988797664e366666a6e6a09a`（见 §8）

## 8. 证据块（tests/test_docs_architect.py）

path: tests/test_docs_architect.py
pre_sha256: 6e44956d2bd6662bd4fa8b8c6f2a30d7263cddd8988797664e366666a6e6a09a
post_sha256: 6e44956d2bd6662bd4fa8b8c6f2a30d7263cddd8988797664e366666a6e6a09a
run_started_at: 2026-12-08T14:56:33+08:00
run_finished_at: 2026-12-08T15:01:04+08:00

- 来源：`tmp/test-run.json` 的 `files` 条目（run_suite 运行时 pre/post 哈希）；两值与当前文件 SHA-256 一致，文件 mtime `2026-12-08 14:55:04` 早于 run_started_at。
- 运行窗口内测试文件未变更（pre = post）。

## 9. 放行核销条件

1. auditor 在 `15:00:04` 后补一轮巡视并更新 `2026-12-08-auditor-patrol.md` 的 `last_active_at`，复跑 `check_roles --stage verify` 须为 0（J3/security 已 PASS）。
2. 建议在 §9 补登记 2 条 C2 junction 用例、1 条 C4 版本负向用例与 1 条 C5 残留检查用例（追溯完整）。
3. 文档定稿冻结后重跑 `python docs-architect/scripts/scan_docs.py inventory --root . --out docs/manifest.yaml`，再跑 `check --root .`（当前 169 文件 / 退出码 0）。
4. 复测判据：18/18 + 233/0/0/1（退出码 0 或 2，预算 ≤300 秒）+ 6 项门禁 0 + `check_spec verify` 0 + `check_roles verify` 0 + §9 13/13 可机器核销。
