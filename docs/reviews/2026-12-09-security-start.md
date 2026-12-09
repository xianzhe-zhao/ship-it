# 2026-12-09 代码安全员开工记录（v6.0.1 批次 A 工具链小修 start artifact）

角色：代码安全员
审查者：security
会话标识：security / 2026-12-09
启动时间：2026-12-08T16:55:59+08:00（Get-Date 实测；按 lead 指定，本轮产物与会话标识用 2026-12-09 日期，理由见 spec:33「避开同日两轮 artifact 命名冲突」）
spec：docs/specs/2026-12-09-v6.0.1-batch-a-tooling.md
spec_revision：1
spec_hash：d3f24c086ef558e1b1c86a461d047f4bd5c03f838aaf5dff85a599a4a3ac8d68
未参与编码声明：是
未参与 spec 编写声明：是
汇总来源：无子代理报告（叶子会话，security 自行审查）

> 本轮范围：v6.0.1 批次 A 的 8 项工具链小修（#51 选行 / #52 跨仓库白名单 / #53 sync-hub 退出码口径 / #54 看板三处脆弱点 / #55 analysis 盘点口径 + B-26 安全日志 / B-31 pre-commit base / B-32 测试预算）。本 start artifact 由代码安全员（security）本人落盘，**未覆盖 `docs/reviews/2026-12-08-security-start.md`**。
> spec 当前 `status: signed`（spec:8），`spec_revision: 1`（spec:5），`hash_scope: sections_1_8_a_normalized`（spec:4）；条款 **C1–C9 / A1–A9**。**已重签**：`signed_at: 2026-12-09T08:40:30+08:00`、`sign_quote: 签约`、`sign_hash: d3f24c08…`（与当前 §1–§8 hash 一致）、`sign_commit: 2d8e378`；实现提交 `edfc1c5`。重签原因：J2 发现 `docs/manifest.yaml` 不在 §2 文件边界（check_spec C16 边界校验），补边界与回归测试文件清单后重签（spec `decisions` 字段原文：「重签原因=J2 发现 docs/manifest.yaml 不在 §2 边界（C16），补边界与回归测试文件后重签」）。
> **哈希轨迹（均实测，`--print-sign-hash` 退出码 0）**：① 2026-12-08 16:55:59 首版 `e7a6df26…`（C1–C8/A1–A8，作废）；② 16:59:03 按 CONCERNS 修订 `55157967…`（作废）；③ 17:02:52 J1 P0 修订 `0b24a2e6…`（作废）；④ 17:05:34 C7 守卫 + 蓝图措辞 `35da8bb7…`（作废）；⑤ 17:07:25 正文最终冻结 `15e49019…`（作废）；⑥ **2026-12-09T08:40:30 重签（补 `docs/manifest.yaml` 边界 + 回归测试文件清单）** `d3f24c086ef558e1b1c86a461d047f4bd5c03f838aaf5dff85a599a4a3ac8d68`（当前值，`status: signed`）。
> 启动时点状态：HEAD = `799c962`（v6.0.0 manifest 收录），工作树仅 `docs/board/*` 5 个 M + 未跟踪的 spec 与 analysis；`tests/test_v6_0_1_tooling.py` 当时不存在 → 本记录早于任何实现提交。
> 代码安全员职责：代码审查 + 安全检查（团队模式必执行）；按 `ship-it/references/security-kb.md` 审查库；不执行测试、不审契约、不改代码/spec/测试/任务树。

## 安全增量初步结论

**结论：自上次周期审查（2026-12-08 v6.0.0 安全审查，PASS / P0=0 / P1=0 / P2=3）本轮无新增依赖、无新增网络面 —— 成立。** 依据：

- **依赖**：仓库仍无 `requirements.txt` / `pyproject.toml` / `package.json`（递归实测无结果）；本轮改动的 6 个脚本均为 Python 3.11 标准库 + Node 内置模块（`sync-hub.mjs` 仅 `node:crypto` 与全局 `fetch`）；`ship-it/scripts/*.py` 与 `ship-it/board/*.py` 的 `requests` / `urllib` / `http` / `socket` / `ssl` / `ftplib` 导入 **0 命中**；新增 `tests/test_v6_0_1_tooling.py`（165 行）无网络导入、无凭据字面量。
- **网络**：`sync-hub.mjs` 的 `fetch`（:30 起、:50 附近）是**既有**网络面；C3 不变式「不改 sync-hub 实现行为，只改口径」（spec:122）未变，本轮无新增网络调用。
- **7 条发现全部闭合（重签版复核）**：
  - **C-S1（原 P2，门禁完整性）→ 闭合**：C7 保留 fail-closed（origin/main 不可用 → 退出码 1，除非显式 `--allow-missing-origin-main`）、要求删除 `active[-1]` 回退、只校验 `base..head` 变更 spec、范围外 spec 记 SKIP，并新增「无 spec 变更时若含实现文件变更 → 判红」（spec:156）；A7 同步（spec:188）、§7 同步（spec:200）、§3 蓝图同步守卫（spec:80）。**实现已落地**：`pre_commit_check.py:177-182` 新增 `_is_doc_path`（与 check_spec 同口径）、`:197-209` merge-base + fail-closed、`:217-235` 删除 `active[-1]` 并加守卫、`:289` `--allow-missing-origin-main` 显式开关。
  - **C-S2（原 P2，写面/供应链）→ 闭合**：C4 完整枚举三条白名单 + 写入流程 + 禁止项（spec:129），A4 同步（spec:185）；**实现已落地**：`ship-it/SKILL.md:271` 已有「`dist/**`、`projects/ship-it-board/**`、`CHANGELOG.md`（仅追加一行）；其余路径禁止写入。写入前读上传工具参数、确认目标分支与目标仓库，写完回读校验」。
  - **C-S3（原 P3，完整性/跨语言）→ 闭合**：C2 写死「两侧同一规则 + 五件 fixture」（spec:111）、锁值不变式（spec:113）、A2 五 fixture 断言（spec:183）、技术蓝图「同一规则」（spec:78）；**实现已落地**：`check_board.py:37-39` `normalize_css_text` 与 `sync-hub.mjs:26-28` `normalize` 对称（去 BOM + CRLF/CR→LF），`check_board.py:429-430`、`sync-hub.mjs:56` 均用归一化 sha；实测 board.css 无 BOM/LF，锁值 `6ab2fe5f…` 未变（符合 spec:113）。
  - **C-S4（原 P3，口径）→ 闭合**：§7「本地 PASS ≠ 远程一致」（spec:201）+ A3 同句（spec:184）。
  - **C-S5（原 P3，门禁覆盖）→ 闭合**：C8 要求新用例注册 SUITES（spec:165）、A8 同步（spec:189）；**实现已落地**：`run_suite.py:30-40` SUITES 10 项含 `tests.test_v6_0_1_tooling`，`:41` `DEFAULT_MAX_SECONDS=360`。
  - **C-S6（原 P3，文档口径/证据）→ 闭合**：C6 补两条目（spec:147）、A6 同步（spec:187）、证据路径（spec:56）；**实现已落地**：`docs/security-review-log.md:16`（2026-12-05）、`:25`（2026-12-08）两条已写入。
  - **C-S7（原 P3，验收口径）→ 闭合**：A2/A3/A4 均已按契约补全断言（spec:183-185）。
- **重签复核（2026-12-09T08:58+08:00）**：重签正文差异仅 3 处（`git diff 89e8f81 2d8e378 -- docs/specs/…`）：① front matter 签约块（`hash_scope` 排除，不影响 §1–§8 hash）；② 变更清单「测试」行由 `test_board.py（如需）` 改为「回归断言同步：`test_docs_architect.py`（specs 计数 ≥23）、`test_process_gates.py`（预算 360、base=merge-base）」；③ Step 3 文件边界追加 `docs/manifest.yaml`。**均为文档/边界清单，无新增依赖、无新增网络面、无新增输入面 → PASS 维持**。
- **C9 / A9 / backlog 边界无安全面**：A9 拆为「Step 6 只校验 issue 存在与范围一致，关闭动作 Step 9 记录」（spec:174、spec:190）；Step 5 边界含 `docs/backlog.md`（spec:64）——流程/文档写入，无输入面/依赖/网络变化。
- **上轮 P2 残余（不在本轮范围，保持 open）**：C-S11-R（B-33..B-37 done 事件 `desc=null`）、C-S15（Windows 盘符绝对链接未判死链）、C-S18（`>2MB`/非 UTF-8/越界用例缺口），见 `docs/reviews/2026-12-08-security.md:15/28/32-33`。

**安全 P0 = 0，安全 P1 = 0，安全 P2 = 0**（实现提交 `edfc1c5` 已抽查安全相关落地）。已闭合 7 条（C-S1–C-S7）；**残余 P3 = 0**。重签后门禁实测：`check_spec --stage spec` → `PASS（0 错误 / 8 警告）` 退出码 0；`check_spec --stage spec --git-check --base 799c962` → `PASS（0 错误 / 8 警告）` 退出码 0（spec 先于实现）；`check_docs --root .` → `PASS（0 错误 / 0 警告）` 退出码 0；`check_text --root . --allow-missing-git-push` → `PASS（0 错误 / 1 警告，既有 retrospective 警告）` 退出码 0。

## CONCERNS（重签后复核）

- **无未闭合 CONCERNS**：C-S1–C-S7 七条全部闭合，安全 P0/P1/P2 均为 0，残余 P3 为 0。
- **流程建议（非安全项，不影响 PASS）**：① `spec_revision` 仍为 1 且已签约；本轮已重签一次，**不建议再改正文**，修订号追溯留待下一轮 bump；② `--stage spec` 仍有 1 条「C7 条款正文 612 字符，超过 600 建议上限」警告，属文档可读性建议，非安全项。

## 本次审查重点（供后续代码审查用）

1. **sha 归一化（C2）**：两侧同一规则（CRLF→LF、去 BOM，仅此两类；不得顺带 trim/改空白），五件 fixture（LF/CRLF/BOM/CR-only/无尾换行）双向验证（spec:111、spec:183）。实现核对：`check_board.py:37-39` 与 `sync-hub.mjs:26-28` 规则对称，`check_board.py:429-430`、`sync-hub.mjs:56` 均用归一化 sha；board.css 实测无 BOM/LF，锁值未变（spec:113）。
2. **pre-commit base（C7）**：`merge-base(origin/main, HEAD)`；只校验 `base..head` 变更 spec；无 spec 变更时含实现文件变更 → 判红，纯文档/配置才 SKIP（spec:156、spec:80）；origin/main 不可用 fail-closed（`--allow-missing-origin-main` 显式 opt-in）。实现核对：`pre_commit_check.py:177-182` `_is_doc_path`、`:197-209` merge-base + fail-closed、`:217-235` 删除 `active[-1]` + 守卫、`:289` 开关。
3. **预算常量（C8）**：`DEFAULT_MAX_SECONDS=360`（`run_suite.py:41` 已为 360）；新用例已注册（SUITES 10 项，`run_suite.py:30-40`）；退出码 0/2 口径不变（spec:167）。
4. **文档口径（C3/C4/C5/C6）**：① C3 区分 sync 模式退出码 1 与 `--check` 断网 WARN + 本地 PASS + 退出码 0，并写明「本地 PASS ≠ 远程一致」（spec:120、spec:201、spec:184）；② C4 三条白名单完整枚举 + 写入流程 + 禁止项（spec:129、spec:185；实现见 `SKILL.md:271`）；③ C5 只改 `references/clarification.md`（spec:138）；④ C6 两条目须以既有报告为据（`docs/reviews/2026-12-05-independent-review-v550.md:103`、`docs/reviews/2026-12-08-security.md:15`），不得编造未做的联网核验。
5. **门禁覆盖（补充）**：`tests/test_v6_0_1_tooling.py`（165 行）已注册进 `tests/run_suite.py` SUITES（10 项）；CI 在 workflow:86 跑 `python -m tests.run_suite`；证据路径按 spec:56 的 `docs/reviews/2026-12-09-v601-test-report.md` 引用。
6. **C9 / A9 时序与 backlog 边界（补充）**：A9 在 Step 6 只校验 issue 存在与范围一致，关闭动作 Step 9 记录（spec:174、spec:190）；Step 5 边界含 `docs/backlog.md`（spec:64）；两者均无安全面，只需确认 issue 正文不回填凭据类信息。

## 初步发现（按 security-kb 严重度；重签后状态）

| ID | 级别 | 类型 | 证据 | 说明与建议 |
|---|---|---|---|---|
| C-S1 | 已闭合（原 P2，门禁完整性） | spec-first 门禁 fail-open | spec:156（变更 spec + 守卫 + 删 active[-1] + fail-closed）、spec:188（A7）、spec:200（§7）；`pre_commit_check.py:177-182`/`:197-209`/`:217-235`/`:289` | 契约与实现均落地「实现变更无 spec → 判红」守卫，堵住「无 spec 变更一律 SKIP」的放行面 → 闭合。落地核对：`--allow-missing-origin-main` 默认关闭；守卫实现文件口径与 `_is_doc_path` 一致 |
| C-S2 | 已闭合（原 P2，写面/供应链） | 跨仓库写白名单扩张且活文档缺完整枚举 | spec:129（三条完整枚举 + 写入流程 + 禁止项）、spec:131（历史 spec 仅存档）、spec:185（A4）；`SKILL.md:271` | 契约、验收与活文档均补全三条白名单与禁止项 → 闭合 |
| C-S3 | 已闭合（原 P3，完整性/跨语言） | sha 归一化口径不一致 | spec:78（同一规则）、spec:111（五 fixture）、spec:113（锁值不变式）、spec:183（A2）；`check_board.py:37-39`/`:429-430`、`sync-hub.mjs:26-28`/`:56` | 规则、fixture、锁值不变式、验收与蓝图措辞全部一致，实现两侧对称 → 闭合 |
| C-S4 | 已闭合（原 P3，口径/门禁语义） | `--check` 断网返回 0 的语义歧义 | spec:120（C3）、spec:201（§7）、spec:184（A3） | §7 与 A3 均已写明「本地 PASS ≠ 远程一致」→ 闭合 |
| C-S5 | 已闭合（原 P3，门禁覆盖） | 新用例未要求注册 SUITES | spec:165（C8）、spec:189（A8）；`run_suite.py:30-41` | 契约要求 + 实现已注册（10 项含新用例）、预算 360 → 闭合 |
| C-S6 | 已闭合（原 P3，文档口径/证据） | spec 路径错位 + 安全日志缺口 | spec:56（路径已更正）、spec:147（C6 两条目）、spec:187（A6）；`security-review-log.md:16`/`:25` | 路径、日志条目（2026-12-05 / 2026-12-08）均已落地 → 闭合 |
| C-S7 | 已闭合（原 P3，验收口径） | 验收断言窄于契约 | spec:183（A2 五 fixture）、spec:184（A3 含语义差异）、spec:185（A4 三枚举） | A2/A3/A4 已按契约补全断言 → 闭合 |

## 证据

- **当前 spec 哈希（重签版）**：`python ship-it/scripts/check_spec.py docs/specs/2026-12-09-v6.0.1-batch-a-tooling.md --print-sign-hash` → `d3f24c086ef558e1b1c86a461d047f4bd5c03f838aaf5dff85a599a4a3ac8d68`，退出码 0；与 front matter `sign_hash` 一致。
- **历史哈希（已作废，留痕）**：`e7a6df26…`（首版）、`55157967…`（CONCERNS 修订）、`0b24a2e6…`（J1 P0 修订）、`35da8bb7…`（C7 守卫）、`15e49019…`（正文冻结），全值见版本轨迹；均不得再作为当前 hash 引用。
- **提交序列**：`89e8f81`（签约，C1–C9/A1–A9）→ `2d8e378`（重签：补 `docs/manifest.yaml` 边界与回归测试清单）→ `edfc1c5`（实现，v6.0.1 批次 A）。`check_spec --stage spec --git-check --base 799c962` → PASS，退出码 0（spec 先于实现）。
- **重签正文差异（`git diff 89e8f81 2d8e378 -- docs/specs/…`）**：3 处 —— ① front matter 签约块（`sign_requested_at`/`signed_at`/`sign_hash`/`decisions`，`hash_scope` 排除）；② 变更清单「测试」行改为回归断言同步清单（`test_docs_architect.py` specs 计数 ≥23、`test_process_gates.py` 预算 360/base=merge-base）；③ Step 3 文件边界追加 `docs/manifest.yaml`。
- **门禁实测（重签后）**：`--stage spec` → `PASS（0 错误 / 8 警告）` 退出码 0；`--git-check --base 799c962` → PASS 退出码 0；`check_docs --root .` → `PASS（0 错误 / 0 警告）` 退出码 0；`check_text --root . --allow-missing-git-push` → `PASS（0 错误 / 1 警告）` 退出码 0；`check_roles --date 2026-12-09 --stage start`：更新前 FAIL（本报告旧 hash 与当前 spec 不一致，`ERROR: … 报告 = 15e49019…，当前 = d3f24c08…`），更新后复跑 → **`PASS（0 错误 / 2 警告）`、退出码 0**（2 警告为既有 first-write 标记与首个实现提交提示，非本报告问题）。
- **spec front matter**：`spec:8` `status: signed`；`spec:5` `spec_revision: 1`；`spec:4` `hash_scope: sections_1_8_a_normalized`；`signed_at: 2026-12-09T08:40:30+08:00`、`sign_quote: 签约`、`sign_hash: d3f24c08…`；文件 218 行 / 16745 字节；§8 三问 ①②③ 已勾选（spec:209-211）。
- **重签版关键位置**：C1 spec:98/102、C2 spec:107/111/113、C3 spec:116/120/122、C4 spec:125/129/131、C5 spec:134/138、C6 spec:143/147、C7 spec:152/156-158、C8 spec:161/165/167、C9 spec:170/174；A1 spec:182、A2 spec:183、A3 spec:184、A4 spec:185、A6 spec:187、A7 spec:188、A8 spec:189、A9 spec:190；§7 spec:200/201；技术蓝图 spec:78/80；文件边界 spec:63/64；变更清单 spec:52、证据路径 spec:56。
- **实现抽查（edfc1c5）**：`pre_commit_check.py:177-182` `_is_doc_path`（spec/reviews/CHANGELOG 算文档）、`:197-209` merge-base + fail-closed（`return 1`）、`:217-235` 删除 `active[-1]` 并加「未提交契约就写实现 → FAIL」、`:289` `--allow-missing-origin-main`；`check_board.py:37-39` `normalize_css_text`、`:429-430` 归一化 sha；`sync-hub.mjs:26-28` `normalize`、`:56` `localSha = normSha(localCss)`；`run_suite.py:30-41` SUITES 10 项 + 360；`tests/test_v6_0_1_tooling.py` 165 行、无网络导入；`SKILL.md:271` 三条白名单；`security-review-log.md:16`/`:25` 两条目。
- **board.css 归一化实测**：12798 字节、无 BOM、LF=195 / CRLF=0；raw=norm=`hub.json.css_sha256`=`design.lock.board_css_sha256`=`6ab2fe5f17f82114d18f41bdefb0eb8325917796340a5e1480cf51579be21621`（与 spec:113 不变式一致）。
- **网络面**：`sync-hub.mjs` 的 `fetch`（raw manifest/css）为既有实现；C3 不变式「只改口径不改实现」（spec:122）。
- **依赖面**：递归 `requirements*.txt` / `pyproject.toml` / `package.json` 无结果；`ship-it/scripts/*.py` + `ship-it/board/*.py` 网络导入 0 命中。
- **上次周期审查**：`docs/reviews/2026-12-08-security.md:15`「PASS（P0 = 0 / P1 = 0 / P2 = 3）」；残余 P2 见 `:28`（C-S11-R）、`:32-33`（C-S15/C-S18）。
- **安全日志**：`docs/security-review-log.md:6`（2026-11-16）、`:16`（2026-12-05）、`:25`（2026-12-08）——C6 两条目已落地。
- **启动时点无实现（历史留痕）**：HEAD 当时为 `799c962`；`tests/test_v6_0_1_tooling.py` 当时不存在；本记录早于 `89e8f81`/`2d8e378`/`edfc1c5`。

## 只读边界

本会话仅写本开工记录 `docs/reviews/2026-12-09-security-start.md`（不覆盖 `2026-12-08-security-start.md`；含 16:59:03 / 17:02:52 / 17:05:34 / 17:07:25 / 2026-12-09T08:58 五次同步：只改本文件）；不改代码 / spec / 测试 / 看板 / ledger / CI，不执行 git 写操作（不 add/commit/push/merge），不跑测试套件，只跑只读门禁（`check_spec --print-sign-hash`、`--stage spec`、`--git-check`、`check_docs --root .`、`check_text --root .`、`check_roles --stage start`）。凭据不入文档、不入脚本、不入 commit；报告只写 `path:line` 与命令+退出码，不复制任何密钥值。完整安全报告如需落盘只写 `docs/reviews/2026-12-09-security.md`。
