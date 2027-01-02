# Changelog — ship-it

## 8.14.0（2027-01-02）

**B-116 CRLF 自动修复（#83）**：`check_quality --fix`。

- `check_quality.py`：`check_eol()` 加 `fix` 参数；`build_parser()` 加 `--fix`
- 发现 CRLF 时，`--fix` 自动转 LF（`.ps1` 除外）
- 不带 `--fix` 时行为完全不变

**为什么不做「根治」**：实测根因无法复现——`git checkout HEAD --`、删除后重新检出、`git stash` 往返，都不引入 CRLF；`.gitattributes` 已是 `* text=auto eol=lf`；`copy_prod.py` 已含清理逻辑；测试的 `write_text` 用 `newline="
"` 且在临时目录里。

**为什么 `--fix` 是对的**：不管 CRLF 从哪来，`--fix` 都能修。比继续找根因（可能是无底洞）更实际。

## 8.13.0（2027-01-01）

**修并行死锁（#84 / B-115）**：`run_suite --jobs 4` 不再卡死。

**根因**：`run_parallel()` 逐个 `communicate()`——所有子进程同时启动并往 `stdout=PIPE` 写，缓冲区（默认 64KB）写满后子进程阻塞；父进程在等前一个 `communicate()`，形成死锁。

**修法**：`ThreadPoolExecutor(max_workers=len(processes))` 并发收集，所有子进程同时被读取。

**效果**：全量回归从 1688 秒降到约 10 分钟。

**注意**：issue #84 里列了 4 个方案（全局 git 锁 / 扩展 worktree 检测 / 独立 TMPDIR / 超时保护），**都假设根因是 worktree 争抢**——实际是 subprocess PIPE 死锁。方案 A/B/C 针对的问题不存在。

## 8.12.0（2027-01-01）

**端到端测试（#10）**：新增 `tests/test_v8_12_0_auto_e2e.py`。

**为什么需要**：所有 auto 零件（队列 / rounds / `--auto` 闸门 / 合并授权 / 自动立项）**各有单元测试，但没有一个把它们串起来跑一遍**。函数正确 ≠ 链路正确。

**覆盖**：
- C1 全链路：临时仓库里跑 `--stage spec --auto` + `--stage verify --auto`，退出码都是 0
- C2 A+C 双保险：缺授权文件 → 判红；缺 `auto_authorized: true` → 判红
- C3 public 守卫：`skipUnless((ROOT / "docs").is_dir(), ...)`，public 仓跳过而非失败
- C4 SKIP 退出码 2

**issue #10 的原文 vs 真实缺口**：原文要求「为前 7 个 issue 各写用例」——实际排查发现这 7 个已各有测试，`run_suite` 也已 574 tests / 0 failures。**真正缺的是端到端**，故本轮按真实缺口做，不重复写已有测试。

## 8.11.0（2027-01-01）

**取消立项闸门（#80）**：`ship-it-auto` 的立项从「用户说两个字」改为「21 项全过后自动创建/认领 issue」。

- `ship-it-auto/SKILL.md`：description 去掉「立项」，对照表改「自动立项」，新增「自动立项」节
- `ship-it-auto/references/discovery.md`：「立项」闸门节 → 「自动立项」节

**为什么取消**：立项是「决定做什么」。auto 模式的价值是「用户只看结果」——让用户在每个 issue 开始前说两个字，等于把队列驱动退化成人工驱动。

**风险补偿**：Discovery 21 项 + 立项包留档（`docs/discovery/`），选错有据可查、可回溯。

**保留的安全阀**：破坏性变更（DB schema / API 不兼容）仍须用户确认。

## 8.10.0（2026-12-31）

**修复 hash 传参（#73）**：4 处 `resolve_report_filename` 调用从 `spec.get("hash")` 改为 `spec.get("body_hash")`。

**根因**：`load_spec()` 返回的字典只有 `body_hash`，没有 `hash` 键——所以 `spec.get("hash")` 恒为 `None`，`resolve_report_filename(..., None)` 跳过「按 spec_hash 精确匹配」那一级，直接走 mtime 兜底。**v8.4.0（B-121）的核心功能从未真正生效。**

**为什么测试没抓到**：`test_c1_matches_by_hash` 直接调 `resolve_report_filename(..., "bbbb")` 传了真 hash——函数是对的，但没测「调用方传了什么」。**函数正确 ≠ 调用方正确。**

**新增接线测试**（`tests/test_v8_10_0_hash_wiring.py`）：断言 4 处调用点的实参含 `spec.get("body_hash")`、运行时传入的 hash 不是 None。

**向后兼容**：mtime 兜底仍在，无 `spec_hash` 的老报告行为不变。

## 8.9.0（2026-12-31）

**auto 模式合并授权（#22）**：两处项目级硬规则各开一个显式例外。

- `AGENTS.md:22`：人工模式「合并按钮只由用户点击」不变；auto 模式下，当授权文件含 `merge_authority: auto` 且七道阀全过时，agent 可 `gh pr merge`。七道阀任一不满足 → 仍停在 PR 等用户。
- `ship-it/SKILL.md:21`：同一例外，指向 `ship-it-auto/SKILL.md`。
- `ship-it-auto/SKILL.md`：硬约束节同步——例外是用户已授权的；agent 仍不得自行修改 `AGENTS.md` 或授权文件。
- `docs/README.md`：加 `issue-loop/authorization.md` 链接（消除孤儿文档）。

**为什么开例外而不是删规则**：删掉会失去防护（人工模式也变成可代合并）；skill 自己宣布豁免等于 agent 自我授权——那正是规则要防的。开显式例外才能保留「人工模式严格、auto 模式受限放开」。

## 8.8.0（2026-12-31）

**新增 ship-it-auto/SKILL.md（#9）**：全自动迭代模式的装配图。三个零件串起来——

- **Discovery 模式**：21 项检查清单（立项前必须全过）+ 11 轮对话节奏 + Prompt Spec 六字段 + 「立项」闸门（严格等于两个字）。细节在 `references/discovery.md`。
- **9 步执行**：引用 `ship-it/SKILL.md`，不复制全文。唯一差异是 Step 1 输入来自立项包、Step 6 用代理验收。
- **代理闸门**：用 v8.6.0 的 `--auto`，三层补偿（授权文件 + spec 声明 + 三方独立）。
- **合并授权**：`manual`（默认）/ `auto`（七道阀）。`auto` 需用户亲自改 `AGENTS.md:22`。
- **post-merge 闭环**：CI 红 → 建 issue → 修 → 再合并，最多 3 轮。

**已知限制**：issue 73（`spec.get("hash")` 恒为 None）让同日多轮的代理报告匹配退化到 mtime 兜底——**修复前 auto 建议一天只跑一轮**。

**不改 ship-it/SKILL.md 任何一行**（除版本号）。

## 8.7.0（2026-12-31）

**三个闸门机器化（B-122）**：解决三个「知道但没做」的约束（3/5/2 次）。

- **新增 verify_public_tests.py**：在临时目录里只复制 tests/ + ship-it/ + docs-architect/（不含 docs/），逐个跑，分四类——pass（可进 public）/ skip（有守卫）/ fail（不能进）/ timeout（超 180 秒，需人工看）。退出码 0 = 无 fail。
- **run_suite 自动重生成 manifest**：main() 在跑测试前调 scan_docs.py inventory。失败只警告不阻断。
- **check_quality 扫版本字面量**：扫 tests/ 里断言中的**当前版本号**字面量。历史版本号不判（那是历史事实）；assertRegex 不判（那是正确写法）。

**判据为什么是实测**：docs/specs/x.md 可能只是参数占位符（不读文件），也可能是真去读——静态扫描分不清。实测 25 个测试文件里 8 个「无守卫」，其中 6 个在 public 能跑。

## 8.6.0（2026-12-31）

**--auto 代理闸门（#6 + #7）**：两个脚本各加 `--auto`（默认关闭）。

- `check_spec.py --auto`：允许 `sign_actor` / `accept_actor` = `agent-proxy`。必须满足 `auto_mode_enabled()` + `sign_proxy_agent` / `sign_proxy_report` / `sign_proxy_basis` 非空 + 报告与授权文件存在。
- `check_roles.py --auto`：校验三方独立（签约代理 ≠ 执行者、验收代理 ≠ 执行者、签约代理 ≠ 验收代理）。执行者从 `signed_by` / `accepted_by` 读。
- `auto_mode_enabled(root, fm)`：**A + C 双保险**——授权文件存在 ∧ spec 的 `auto_authorized: true`。只靠前者会放行不该走 auto 的 spec；只靠后者谁都能写一行绕过。

**兼容性**：`sign_actor` 缺失按 `user` 处理（历史 spec 不受影响）；不带 `--auto` 时行为、输出、退出码均不变。

## 8.5.0（2026-12-31）

**ledger schema 3 历史轮快照（#3）**：`derive()` 产出顶层 `rounds[]`。

- `split_rounds(events)`：按 `round` 事件切段，每段含 `round`（从 1 连续）与 `events`。无 round 事件返回单段。
- `derive_rounds(events, ...)`：每段单独调 `derive(_no_rounds=True)` 算九环。**复用既有逻辑，不新写一套。**
- 历史轮 `issue` 从 `round` 事件的 `issue` 字段读，**不读 config**（config 只保留当前轮）。
- `rings` / `current` 兼容两条形状：legacy 取顶层，多工作区取 `workspaces[]`。
- `validate_event()` 新增 `change` / `merge` / `release` / `revert`（只放宽不收紧）。
- `new-round --issue N`（可选，写入 round 事件）。

**兼容性**：无 round 事件的旧 ledger **不写 `rounds[]`**，输出与改动前逐字节一致。

## 8.4.0（2026-12-30）

**报告绑定 spec_hash，不绑日期（B-121）**：`check_roles.py` 的报告文件解析从「按 `--date` 拼固定名」改为四级优先级瀑布：

1. 精确 `<date>-<role>.md`（仅当它无 `spec_hash` 或 hash 匹配时优先）
2. glob `<date>*-<role>.md`，读 `spec_hash` 精确匹配
3. 无匹配 → 取 mtime 最大的那份（legacy 兜底）
4. 都没有 → None（调用方报「缺文件」）

**为什么改**：原实现假设「一天只跑一轮」，同一天两轮必然撞名。v8.3.0 实测 8 个报告全报 `spec_hash 不一致`。数据本来就有（`check_roles` 一直在校验它），只是没拿它筛选。

`--date` 降为可选（`--spec` 给了就够）；无 `spec_hash` 的老报告走 legacy。

## 8.3.0（2026-12-30）

**issue_loop.py 队列管理（#8）**：新增 `ship-it/scripts/issue_loop.py`，四子命令：

- **`sync --repo owner/name`**：`gh issue list` → `docs/issue-loop/queue.json`。只读 GitHub；幂等；不覆盖已有终态。
- **`next`**：按 score 取最高分的 pending。只读；同分取编号最小；无待办退出码 2。
- **`mark`**：改本地队列状态并追加 rounds。**不改 GitHub issue 状态**；同 round 同 state 幂等。
- **`register`**：建新 issue 并进队列。**唯一允许写 GitHub 的命令**。

**优先级算法**：`priority:top`=1000（终值）/ `P0`=500 / `P1`=400 / `P2`=200 / `P3`=100 / 无标签=100（+警告）；`+ 被依赖 × 50`；`+ min(等待天数, 30) × 2`。被依赖数从正文 `## 依赖` 段解析。

**前置**：用户 2026-12-30 决定改用 label 存优先级，已给 41 个 issue 批量打完 `priority:P0..P3`。

## 8.2.2（2026-12-28）

**解闸门阻塞（#55 / #53）**

- **基线多候选**：`pre_commit_check` 的 spec-first 基线从 `merge-base(origin/main, HEAD)` 单候选改为 `dev/main` 优先、`origin/main` 次选。原实现假设 origin 是本仓主干，而本项目 origin 是 public 发布仓的 orphan 单 commit，`merge-base` 恒失败——dev 仓每次提交必红、只能 `--no-verify`，**连带跳过 `board_runtime_fields` 与 `team_writes_gate`**。
- **spec 筛选读暂存区**：「本次提交涉及的 spec」改读暂存区 + HEAD，不读工作区（堵住未提交假 spec 的绕过面）。
- **`DOC_EXTS` 加 `.log`**：三处同步，`docs/reviews/*.log` 不再被判成实现文件。
- **`HOOK_MARKER` 前缀匹配**：`install-hooks` 可覆盖旧版本 ship-it hook。
- **`run_suite` 强制串行**：含 `WorkspaceCase` 的套件不并行（原实现硬编码套件名，而 `WorkspaceCase` 实际只在 `test_board` 里）。
- **C7 修订**：升到 `revision: 2`，走 paused 重签，意图完整保留。

## 8.2.1（2026-12-25）

**闸门回路修复**：`run_suite` 的 `SUITES` 从硬编码改自动发现（原 16 个套件漏了 3 个测试文件）；`test_v8_2_2` 加 `skipUnless` 守卫；`step_gate` 加 `--skip-board-check` 解验收死锁；`check_quality --only version` 补 SKILL.md 正文版本引用检查；`check_roles` 的证据节优先取二级标题，不再被小标题劫持。

## 8.2.0（2026-12-24）

**看板顶层去工作区视角（B-101 / #59）**：`derive()` 原先用当前分支名挑一组事件算顶层，一份 `board.json` 只能提交一份，主仓重算与提交版必然不等。现顶层只承载跨 checkout 恒定的数据：删 `current` / `rings` / `conflicts`，`stats` / `gates` / `recent` 改全量，`meta` 只留位置无关六键，spec 四件套与 `rounds` 下沉到 `workspaces[]`（八键扩九键），`schema` 升到 3。`conflicts` 改由渲染层构建期现算，判据与 `ledger.compute_conflicts` 逐类一致。`check_board` 的 B 层适配双形状，A6 差异字段改动态列出；`pre_commit_check` 拦截新形状的运行态字段；`ledger.py status` 按 `workspaces[]` 选工作区。旧 ledger 输出与 v8.1.0 逐字节一致。

**升级注意**：旧 `board.json` 会被新闸门判红，需重跑 `python ship-it/board/ledger.py derive --root .`。`ledger.jsonl` 不动。

## 8.1.0（2026-12-22）

**看板产物与 checkout 解耦（B-83 / B-84 / B-85）**：

- **B-83**：`board.json` 不再输出 `current_workspace` 与 `meta.root`，`meta.project` 取主仓库根目录名；`BOARD.html` 的当前工作区改由渲染层运行时从 git 取。`check_board` 对含这两个字段的旧产物判红，`pre_commit_check` 同步拦截。
- **B-84**：工作区存活判据从 `is_dir()` 改为 `git worktree list`；文件只在主仓库时回退主仓库根解析。
- **B-85**：`step_gate --log` 收紧为五步校验（形态 / containment / 白名单 / gitignore / 存在性），与 `emit gate` 共用同一函数；`step_gate` 自己写日志且创建先于记事件。新增 `waive` 事件类型，为历史不合规证据提供可审计豁免。

**兼容性**：旧 `board.json` 需重跑 `derive`；`--log` 只接受 `docs/reviews/` 或 `docs/specs/`。

---

## 8.0.4（2026-12-22）

**Step 9 归纳总结（每轮必做）**：交付闭环的最后一步从「写变更记录 + 汇报」扩成三件事，新增第 7 条。

- **SKILL.md Step 9 第 7 条**：每轮必须落盘 `docs/reviews/<日期>-retrospective.md`，回答三问——①本轮改了什么（产品代码 / 流程文档 / 看板产物）；②有没有可优化的（工具缺口、判据漏洞、流程摩擦，没有就写「无」）；③该记哪些 issue（逐条 B 编号，或写「无新增」并说明理由）。并写明「复盘 ≠ 事故复盘」：出事故另写一份，常规复盘每轮都写。
- **check_board 新增机器校验**：走完 Step 9（ring 9 = done）的工作区，`docs/reviews/` 下必须有引用其 spec 的 `*retrospective*.md`，否则判红并指明缺哪个工作区。按 spec **文件名**比对（worktree 内的副本与主仓同文件不同路径）。
- **判据为什么不用 `review` 事件**：`review` 的 `by` 白名单只有 `referee` / `security`，主脑写复盘不属于这两个角色；用文件判据才能既表达「主脑写的」又可机器校验。
- **测试**：`tests/test_board.py` 新增 `Step9RetroTest` 四条——Step 9 缺复盘判红、补上转绿、别的 spec 的复盘不算数、未到 Step 9 不误伤。

## 8.0.3（2026-12-21）

**看板按工作区隔离**（#24）：所有 git worktree 共享主仓库同一份 ledger（`git rev-parse --git-common-dir` 定位），事件带 `workspace` / `workspace_path`；`board.json` 输出 `workspaces[]` 与 `current_workspace`；`BOARD.html` 概览有切换器（≥2 个工作区才渲染）；`config.json` 的 `workspaces.<分支>.spec` 各锁各的；并发追加用跨进程锁 + 单次二进制 write；`.gitattributes` 声明 ledger `merge=union`，合并后按 `at` 稳定排序；旧 ledger 不输出四个新键。全量套件两次 348/0/0/6；C1..C9 九条 18 用例全 PASS；安全审查 P0/P1/P2 归零。

## 8.0.2（2026-12-18）

**P1 闸门判据修复**（#26 #27 #28）：三处判据把合法操作判成违规。

- **C1（#26）** `--git-check` 改以「首次签约 + 当前契约 hash」为准；「实现早于后一次修订」降级为 WARN，`--base` 是 spec 提交且等于 HEAD 时不再报「没有提交」。不变式保留：实现早于任何签约仍 FAIL。
- **C2（#27）** 证据有效性以 SHA-256 为准；mtime 晚于 `run_started_at` 只告警（`git reset`/`checkout` 常见），hash 不一致才作废。
- **C3（#28）** 验收后 `README.md` 与 `ship-it/SKILL.md` 允许仅版本号字面值变化（两侧归一化后逐行比对）；改正文仍判红。
- **C4** `SKILL.md` 两处口径同步（Step 4 证据规则、Step 6 允许集）。
- **C5** 5 处过期断言：4 处硬编码 `8.0.0` 改动态读 frontmatter；`test_c7_no_deprecated_words` 排除 `ship-it/CHANGELOG.md`。
- **安全审查两轮**：第 1 轮 BLOCK（C3 清单读提交、内容读工作区，可放行已提交正文改动），修 6 项后第 2 轮 PASS。
- **测试**：全量连跑两次 329/0/0/6；静态闸门 14 项 exit 0。B-60（超 600s 预算）、B-61（c6-run 空转）已记 backlog。

## 8.0.1（2026-12-17）

**P0 闸门修复**（#13 #14 #15）：修复 public 仓开箱即崩、`local_check` 与 CI 不一致、self_consistency 四用例失败。

- **C1** `run_suite` 两条路径（`--jobs 1` / `--jobs 4`）对缺失模块行为一致；`tests_run==0` 不再假绿（返回 1）
- **C2** public 快照无 `docs/` 与 `.github/` 时，依赖它们的用例 skip 而非 fail
- **C3** `local_check.py` 从 7 步扩到 15 步，覆盖 CI 全部 10 项静态检查；`node --check` 加 `--` 分隔符与 `git ls-files -z`，防文件名选项注入
- **C4** 每步退出码与单独执行 CI 命令一致
- **C5** `test_v5_1_0_self_consistency.py` 10 passed（原 4 failed）
- **C6** `run_py` timeout 30→120（patrol 体积增长使 `check_roles` 耗时翻倍，3 次运行 2 次超时）
- **C7** 现行文档不留「已废除」类说明
- **D1-D4** 同源衍生改动：`import_or_none` 判据收紧 + WARN 改 stderr、`check_text` 降级判据改目录、统一「文档 vs 实现」判据

## 8.0.0（2026-12-15）

**流程结构重构**（⚠️ 破坏性变更）：

- **9 步固定**：所有改动走完整 9 步；废除 mini-spec 快速通道与纯文档免流程；纯文档改动照样走 9 步，Step 4 检查项按改动文件类型选（只改 `.md` → `check_text` + `check_docs`）。
- **6 轨道**：feature / bug / refactor / perf / framework / spike；轨道只决定 Step 2/3/4 必做项，不改变步数。
- **两形态**：单干 / 团队，只决定角色多少、不决定步数；由用户决定、AI 推荐，按场景配角色不按改动大小。
- **Discovery 并入 Step 1**：取消 Step 0；决策包三项改两项（执行形态 + issue，轨道由 AI 判断并写入 spec）。
- **docs-architect 定位为工具层**：Step 1/2 的文档审计工具，产出的改动仍走 9 步。
- **spike 走完整 9 步**：只合并结论文档，实验代码进 scratch 分支、Step 9 删除；验证成功后的正式实现是新需求。
- **新增 `ship-it/board/step_gate.py`**：一条命令完成「跑闸门 + 记看板」。
- **看板强化**：9 步总览表加「看板记录」列；核销表加「看板」行。
- **发布**：PR #12 合并 `425faa4`；public orphan 重建 `1b4b814`（101 blobs）。
- 版本 8.0.0。

## 7.0.0（2026-12-11）

**整合重构**：

- 仓库拆分：开发仓承载代码与开发资料，发布仓只发布产品（无 `docs/`、无 CI）。
- 新增 `ship-it/scripts/check_quality.py`：幻觉 / 链接 / 编码 / 密钥 / 行尾符 / 版本 六项静态检查。
- dev CI 精简为 10 项静态检查；完整闸门保留在 `local_check.py`。
- 版本 7.0.0。
