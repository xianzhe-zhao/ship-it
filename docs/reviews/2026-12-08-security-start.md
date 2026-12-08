# 2026-12-08 代码安全员开工记录（docs-architect skill + 集合化 + 文档迁移 start artifact）

角色：代码安全员
审查者：security
会话标识：security / 2026-12-08
启动时间：2026-12-08T11:01:45+08:00
spec：ship-it/docs/specs/2026-12-08-docs-architect-skill.md
spec_revision：6
spec_hash：ca17108018b69344ecf94ff8be1e2df5016e2d3af3a3a4fa038738caed4bb29a
未参与编码声明：是
未参与 spec 编写声明：是
汇总来源：无子代理报告（叶子会话，security 自行审查）

> 本轮范围：v6.0.0 `docs-architect` skill（独立 1.0.0）+ 仓库 skill 集合化分发 + 本仓库文档重构与目录迁移（`ship-it/docs/**` → `docs/**`）+ 只保留 AGENTS.md（C12）+ token 预算（C13）。本 start artifact 由代码安全员（security）本人落盘。
> spec 当前 `status: draft`（spec:8），`spec_revision: 6`（spec:5），`hash_scope: sections_1_8_a_normalized`（spec:4）。上述 spec_hash 取自 draft 态正文（签约字段不在 hash 范围内）；签约后若 §1–§8 正文有任何改动，本字段必须重取并刷新，代码审查以签约态 hash 为准。
> **版本轨迹（均实测，`--print-sign-hash` 退出码 0）**：① 11:01:45 启动，rev1 / C1–C11 / A1–A12，`e9193b34…`（作废）；② 11:07:54 同步用户 R5，rev1 / C1–C12 / A1–A13，`1c291a99…`（作废）；③ 11:14:51 rev2 / C1–C13 / A1–A14，`7a1e5302…`（作废）；④ 11:19:48 rev3，`10660c2a…`（作废）；⑤ 11:24:21 rev4，`893cdabc…`（作废）；⑥ 11:27:42 rev5，`65979486d14f165414d3c75d8c1f906d4d9b2e1a22e3e7524b8cbbf33e5cab1b`（作废）；⑦ 11:30:12 rev6（冻结），`9ccb5ba4b7924e535253f1781412e88cf95fc0c744a98179a4d5b08e8b5ca14c`（作废）；⑧ **11:32:22 rev6 + §8 三问勾选**，`ca17108018b69344ecf94ff8be1e2df5016e2d3af3a3a4fa038738caed4bb29a`（当前值；仅复选框变化）。
> 启动时点状态：HEAD = `eb9a08d`（v5.5.0 归档索引），`docs-architect/` 目录尚不存在，`tmp/first-write.json` 不存在 → 本开工记录早于任何本轮实现提交，启动时间无冲突。
> 代码安全员职责：代码审查 + 安全检查（团队模式必执行）；按 `ship-it/references/security-kb.md` 审查库；不执行测试、不审契约、不改代码/spec/测试/任务树。

## 安全增量初步结论

**结论：自上次周期审查（2026-12-05）本轮无新增运行依赖、无新增网络面 —— 成立。** 依据：

- **依赖**：仓库零第三方运行时依赖（无 `requirements.txt` / `pyproject.toml` / `package.json`）；spec §3「纯 Python 3.11 标准库、无新增依赖」（spec:79、spec:84）；现有 `ship-it/scripts/*.py` 与 `ship-it/board/*.py` 无 `requests` / `urllib` / `http` / `socket` 导入（grep 0 命中）。→ 无新增依赖面。
- **网络**：spec §3「不访问网络」（spec:84）；A9 判定口径已收窄为 `urllib.request` / `http.client` / `socket` / `requests` 零命中且 `urllib.parse` 不算（spec:230）。→ 无新增网络面。
- **C9 不变式口径已对齐**：rev3 起不变式改为「**无新增依赖、无新增外部网络面**」（spec:181），§2 同步写「`scan_docs.py` 的本地路径输入面在 C2 限定」（spec:49）→ 与我的结论一致。
- **C-S1 已闭合（rev4 闭合，rev5/rev6 加强验收）**：C2 升 revision 2（spec:112），§3 资源边界写死三点（spec:82）——① 越界 = `--root` 的 realpath 不在仓库根之下（root 为符号链接/junction 时按 realpath 判定）→ 退出码 2；② 遍历不跟随任何符号链接/junction（目录与文件均跳过并告警）；③ `--manifest` 只允许读取 `<root>` 内文件，>2MB 或 JSON 解析失败 → 退出码 1、打印原因、不写文件、不 traceback。C2 失败行为同步（spec:117），台账 rev2 记录原因「安全员 C-S1 未闭合」（spec:119）。rev5/rev6 的 A2 又把这些纳入验收：「manifest 坏 JSON 分别退出码 1…单文件超限告警；不跟随链接」（spec:223）→ 可测性更强。
- **C12 增量（只保留 AGENTS.md）**：A13 用 **Python 检查脚本**（spec:234）、§2 降级声明写明「无 ripgrep（判定统一用 Python 标准库）」（spec:57）→ 不引入新工具依赖；9 处清理点写死（spec:55），`team-mode.md:204`/`deploy-runbook.md:211` 明确「只删 `/ CLAUDE.md` 并保留『本仓库根**无** `AGENTS.md`』」→ 与 `tests/test_reviewer_judge_contract.py:133` 断言相容；C12 后置含 stub 定义（spec:206）、失败行为（spec:207）；§4 明确「不在仓库根新建 AGENTS.md」（spec:92）；`check_writes_before_sign.py:45` 白名单移除是**收紧**。
- **rev5/rev6 复核（2026-12-08T11:30:12+08:00）**：rev5 为文本修订（台账笔误、allowlist 措辞、行号、A2/A4/A12 验收、文件边界加 `.dsh-project-memory/`、A3 junction 清理），**安全结论不变**（无新增依赖/网络面/外部输入面）。三条已闭合项被加强：① §2:56 的 allowlist 改为「由 `LEGACY_LAYOUT_ALLOWLIST` 表项维护（每项旁注 `# legacy-layout: 原因`）」→ C-S9 更强；② A12 要求迁移日志逐条记录 id/原路径/新路径（16 行 evidence 全覆盖）并附「非路径字段零变化」diff 断言（spec:233）→ C-S3 更强；③ A2 增补 manifest 坏 JSON/不跟随链接（spec:223）→ C-S1 更强。rev6 唯一改动：A3 明确「`install.ps1 -Force` 后 `~/.agents/skills/ship-it` 仍指向本仓库（测前记录 Target、测后比对）、`docs-architect` 新建成功；只删本次新建的 `docs-architect` 链接，`ship-it` 既有 junction 不得删除」（spec:224）→ 采纳我的 P3 建议 #4。**2026-12-08T11:32:22+08:00 追加**：§8 三问复选框 ①②③ 由 `[ ]` 改为 `[x]`（spec:258-260），hash 由 `9ccb5ba4…` 变为 `ca171080…`（仅复选框变化、字节数不变、无实质改动），安全结论不变；因 `hash_scope` 排除 front matter，**签约时 sign_hash 应等于 `ca17108018b69344ecf94ff8be1e2df5016e2d3af3a3a4fa038738caed4bb29a`**（前提：§1–§8 不再改）。

**安全 P0 = 0，安全 P1 = 0**（当前无实现代码可审，结论以代码落地后的增量审查为准）。流程 P2 = 1 条（C-S4 环境）；P3 = 2 条（C-S5 / C-S6）；已闭合 6 条（C-S1 / C-S2 / C-S3 / C-S7 / C-S8 / C-S9）；P3 实现/操作注意项 5 条（#4 已由 rev6 A3 采纳，仅留失败窗口核对；见 CONCERNS）。

## CONCERNS（rev6 复核后）

- **无未闭合 CONCERNS**：C-S1 / C-S2 / C-S3 / C-S7 / C-S8 / C-S9 六条均已闭合，安全 P0/P1 仍为 0。
- **P3 实现/操作注意项（非 CONCERNS，代码审查与执行时核对）**：
  1. **「仓库根」的解析口径**：spec:82 只写「realpath 不在仓库根之下」，实现应取 `Path.cwd()` 或 `git rev-parse --show-toplevel`；`--root` 指向子目录应放行。若误按「脚本所在仓库根」判定，跨项目审计（在 A 仓库 `--root ../B`）会被误判越界。
  2. **`--out` 自扫描**：`--out` 限 root 内（spec:82），若写到 root 内 `docs/`，下次 inventory 会把清单自身纳入（漂移/孤儿误报）；建议实现显式排除 out 文件路径。
  3. **A2 越界用例覆盖**：至少 `--root ..`、仓库外绝对路径两条；Windows 再加「`--root` 指向仓库外 junction」实测 realpath 判定。
  4. **A3 临时 junction 清理（已由 rev6 A3 采纳）**：A3 现要求「`install.ps1 -Force` 后 `~/.agents/skills/ship-it` 仍指向本仓库（测前记录 Target、测后比对）、`docs-architect` 新建成功；只删本次新建的 `docs-architect` 链接，`ship-it` 既有 junction 不得删除」（spec:224）—— 正是我的建议，风险已闭合。残留核对：① 该目录实测共 17 项（现役 `ship-it` 1 项 + 6 个 garden-skills junction + 10 个真实目录），清理必须按名字精确删除、**禁止通配/整目录清理**；② `-Force` 删除后重建若失败会短暂失去 `ship-it` 全局链接，测试报告需写明恢复动作；③ `install.ps1:22-24` 已有「目标不是链接则拒绝删除」防护。
  5. **`.dsh-project-memory/` 写入卫生**：Step 3/5 文件边界新增该目录（spec:62、spec:63）；它已被 `.gitignore:15` 忽略（`git check-ignore` 退出码 0）→ 不入库、无供应链风险；但该目录是持久化记忆通道（会被注入后续会话），写入内容应限于本轮经验/决策条目，不得含凭据原文、不得含 PR/合并授权语或指令式文本。
- **已闭合（留痕）**：C-S1（原 P2）→ spec:82/112/117/119/223；C-S2（原 P1）→ spec:54/145/232；C-S3（原 P2）→ spec:72/90/250/252/233；C-S7（原 P3）→ spec:234；C-S8（原 P3）→ spec:50/55/92；C-S9（原 P2）→ spec:56/143/144/146/226。C-S9 附 1 条 P3 观察：作用域未含 `tests/**`（迁移点清单里有 6 个测试文件），漏改不会被残留门禁抓到，但套件会因反向断言判红，可接受；建议迁移日志写明「tests 由套件兜底」。

## 本次审查重点（供后续代码审查用）

1. **扫描脚本是否逐条落实 C2 rev2 边界**（C-S1 闭合后的落地核对）：越界判定用 realpath 且「仓库根」= cwd/git toplevel（`--root ..`、仓库外绝对路径、root 为链接三种输入）；遍历不跟随任何符号链接/junction（**目录与文件均跳过并告警**，Windows junction 实测）；`--manifest` 限 `<root>` 内、>2MB/坏 JSON → 退出码 1、不写文件、无 traceback；`--out` 只写 root 内且排除自扫描；单文件 >2MB 跳过并告警；非 UTF-8 `errors=replace` 告警；脚本只读、输出确定性（spec:82、spec:116-118）。
2. **文档迁移脚本（ledger 证据路径重写）是否写坏证据、回滚是否成立**：只重写 `evidence`/`spec` 字段、`chosen`/`question` 正文不动（spec:72）；覆盖 15 行 evidence + 1 行 round spec（`:205`）；迁移日志逐条记录 id/原路径/新路径（16 行全覆盖）并附「非路径字段零变化」diff 断言（spec:233）；`board.json`/`BOARD.html`/`BOARD.md` 由 `derive`+`gen-board` 重生成；回滚用 `git revert`（spec:252），不依赖 `tmp/` 备份。
3. **新增依赖与网络调用（应为零）**：`scan_docs.py` 及 `docs-architect/**` 全部文件不得 import `requests`/`httpx`/`socket`/`http.client`/`urllib.request`；不得 `subprocess` 调 curl/wget；不得 `pip install`。A9 口径已收窄（spec:230），`urllib.parse` 误报问题已消除。
4. **凭据纪律（报告/脚本/产物不得含 token）**：`docs/reviews/2026-12-08-docs-inventory.json` 会落盘 `frontmatter` 与 `headings` 原文（spec:80），若被扫描文档的元数据含密钥即随产物入库；迁移日志、自审报告、测试报告不得粘贴 token；脚本不得硬编码任何凭据，也不得把 `gh` 凭据值写进日志。
5. **门禁是否被迁移静默削弱**：CI 只在 `ship-it/docs/specs/*.md` 有变更时才跑 `check_spec --git-check`（`.github/workflows/ship-it-gates.yml:41-45`）；A12 要求迁移提交是签约提交后的第一个提交、CI glob 为 `docs/specs/*.md`、`check_docs.py --spec docs/specs/…` 退出码 0 且 `clause_count ≥ 13`（spec:233），需实测确认不再出现「no changed spec; skip」与「跳过条款/验收计数检查」warning。
6. **C12 清理与白名单移除是否误删规则入口**：9 处清单（spec:55）逐条核对；`check_writes_before_sign.py:45` 移除是收紧；`team-mode.md:204`/`deploy-runbook.md:211` 只删 `/ CLAUDE.md` 并保留「本仓库根**无** `AGENTS.md`」（否则 `tests/test_reviewer_judge_contract.py:133` 判红）；A13 排除项（spec:234）与 C12「stub = <20 行且指向 AGENTS.md」定义（spec:206）一致；不在仓库根新建 AGENTS.md（spec:92）。
7. **C5 残留检查的实现是否与作用域一致**：只扫 `ship-it/scripts` 常量与 argparse 默认值 + SKILL.md/references/README/deploy-runbook/workflow（spec:56）；排除 docstring/注释/`--help`/双前缀兼容分支/`docs/ARCHIVE.md` 映射表/迁移日志；allowlist 必须由 `LEGACY_LAYOUT_ALLOWLIST` **表项级**维护且每项旁注 `# legacy-layout: 原因`（spec:56、spec:144、spec:226），表外命中判红；`tests/**` 与 `docs/specs|reviews` 不在扫描面。
8. **A3 安装/清理与 `.dsh-project-memory/` 写入的操作安全**（rev5 新增，rev6 明确）：`install.ps1 -Force` 只动本仓库两个 skill 名（ship-it / docs-architect）；A3 已明确「只删本次新建的 `docs-architect` 链接、`ship-it` 既有 junction 不得删除、测前记录 Target 测后比对」（spec:224）→ 测试须按此执行，禁止通配清理；memory 写入不含凭据原文与授权语（spec:62、spec:63）。

## 初步发现（按 security-kb 严重度；rev6 复核后状态）

| ID | 级别 | 类型 | 证据 | 说明与建议 |
|---|---|---|---|---|
| C-S1 | 已闭合（原 P2，安全/输入面） | 新本地输入面 / 路径与资源边界（CWE-22 潜在、CWE-400 潜在） | spec:82、spec:112（C2 revision: 2）、spec:117、spec:119、spec:223 | rev4 写死三点、rev5/rev6 把「manifest 坏 JSON / 不跟随链接」纳入 A2 验收 → 闭合且可测。落地核对：仓库根解析口径、`--out` 自扫描排除、A2 三条越界输入 |
| C-S2 | 已闭合（原 P1，流程） | 迁移与既有测试断言冲突 / 门禁一致性 | spec:54（迁移点清单含 `test_v5_2_1_reliability.py`、`test_v5_1_0_self_consistency.py:174-204`、`test_v5_5_0_tooling.py:103`、`test_board.py:392/399/410`、`test_process_gates.py:68/1846`、`tests/support/harness.py`）、spec:145、spec:232 | 原风险：`test_v5_2_1_reliability.py:38/44/51/53` 断言与迁移方向相反、`test_board.py:392` 直接读旧路径，且不在旧清单。rev2 起已列全迁移点 + C5 开例外 + A11 要求 3 条废止断言有替代断言 → 闭合。落地核对点：§9 核销表登记废止项与替代用例名 |
| C-S3 | 已闭合（原 P2，证据完整性） | 历史记录被改写 / 回滚依据失效 | spec:72（P4 含 diff 断言）、spec:90、spec:250、spec:252、spec:233；`docs/board/ledger.jsonl:223`、`:205` | 原风险：`:223`（D-035）`chosen` 正文含旧路径会被全局替换写坏；`board.json` 34 行派生旧路径；`tmp/` 备份会被 Step 9 删。P4 已写「只重写 evidence/spec、不改 chosen/question 正文」「迁移日志附非路径字段零变化 diff 断言」「三件产物由 derive/gen-board 重生成」「回滚用 git revert」；rev5 A12 进一步要求 16 行 id/原路径/新路径逐条记录 → 完全闭合 |
| C-S4 | P2（环境，未变） | 本地/CI 解释器不一致 | 本机 `python --version` = 3.12.14；`.github/workflows/ship-it-gates.yml:23` = `"3.11"` | 新脚本若用 3.12 专有 API（如 `Path.walk`、`itertools.batched`）本地绿、CI 红；「无新增依赖 + 3.11 标准库」需以 CI 3.11 实测为准 |
| C-S5 | P3（门禁覆盖） | 新脚本无文本门禁 | `ship-it/scripts/check_text.py:51`、`:250-273`；`ship-it/scripts/check_docs.py:40-48` | `check_text` 只扫 3 个 Markdown，`check_docs` 的 `SCAN_FILES` 也是 md 清单 → `docs-architect/scripts/scan_docs.py` 无自动文本门禁；建议测试补「无网络 import」「无凭据字面量」断言 |
| C-S6 | P3（流程记录，部分采纳） | 周期审查日志缺口 | `docs/security-review-log.md:6`；spec:49；`docs/reviews/2026-12-05-independent-review-v550.md:103` | 日志最后一条是 2026-11-16，无 2026-12-05 条目；spec §2:49 已按实测口径记录「最后条目 2026-11-16；2026-12-05 结论见独立审查」→ 口径已纠正；日志本体仍建议 Step 9 补记一条 |
| C-S7 | 已闭合（原 P3） | `rg` 作为门禁工具的隐式依赖 | spec:234（A13 用 Python）、spec:57（无 ripgrep 声明）；`Get-Command rg` → 未找到 | rev2 起改 Python 检查并写明无 ripgrep → 闭合。落地核对点：检查脚本确实用 `pathlib` + 正则，不 `subprocess` 调 `rg` |
| C-S8 | 已闭合（原 P3） | 事实句改写风险 + 条款编号重复 | spec:55（只删 `/ CLAUDE.md`）、spec:50（标签改「变更清单」）、spec:92（不新建 AGENTS.md）、`tests/test_reviewer_judge_contract.py:133` | 两处事实句已明确保留「本仓库根**无** `AGENTS.md`」→ 测试相容；编号重复已消；「只保留 AGENTS.md」限定为被适配项目产出规范 → 闭合。残余 P3 文档建议：客户端只读 CLAUDE.md 的兼容边界仍未写（用户已定不留 stub，只在文档写客户端侧配置） |
| C-S9 | 已闭合（原 P2） | 残留检查无排除范围 / 门禁不可达 | spec:56（作用域 + 表项 + 原因注释）、spec:143（C5 引用）、spec:144（`LEGACY_LAYOUT_ALLOWLIST` 表外判红）、spec:146（C5 台账 rev2）、spec:226（A5 同步）；实测历史命中 47+227+6 处 | 原风险：字面「0 命中」与 ARCHIVE 映射表、迁移日志、双前缀兼容点、docstring、历史 docs 冲突 → 不可达。rev3/rev4 写死作用域 + 排除面 + 表项级 allowlist；rev5 加「每项旁注 `# legacy-layout: 原因`」→ 可归零，**闭合**。落地核对点：allowlist 按表项（非整文件）；`tests/**` 不在扫描面（由套件兜底） |

## 证据

- **当前 spec 哈希（rev6 + §8 三问勾选）**：`python ship-it/scripts/check_spec.py ship-it/docs/specs/2026-12-08-docs-architect-skill.md --print-sign-hash` → `ca17108018b69344ecf94ff8be1e2df5016e2d3af3a3a4fa038738caed4bb29a`，退出码 0。
- **历史哈希（已作废，留痕）**：`e9193b34…`（rev1 首版）、`1c291a99…`（rev1 二版）、`7a1e5302…`（rev2）、`10660c2a…`（rev3）、`893cdabc…`（rev4）、`65979486…`（rev5）、`9ccb5ba4…`（rev6 冻结），全值见版本轨迹；均不得再作为当前 hash 引用。
- **draft 门禁（八次实测）**：`--stage draft` → ① C1–C11/A1–A12（16 警告）；② C1–C12/A1–A13（16 警告）；③–⑧ C1–C13/A1–A14（15 警告）；八次均 `PASS（0 错误）`、退出码 0。剩余 15 条警告全部是 draft 态缺签约字段（sign_prompt/sign_hash 等），非安全项，签约前必须补齐。
- **spec front matter**：`spec:5` `spec_revision: 6`；`spec:8` `status: draft`；`spec:4` `hash_scope: sections_1_8_a_normalized`。
- **rev6 关键位置**：§2 残留作用域 spec:56（表项 + 原因注释）、迁移点 spec:54、清理点 spec:55、降级 spec:57；文件边界 spec:62（Step 3）/spec:63（Step 5，含 `.dsh-project-memory/`）；§3 资源边界 spec:82；C2 spec:112（revision: 2）/116/117/119；C5 spec:139（revision: 2）/143/144/146；P4 spec:72；C9 不变式 spec:181；A2 spec:223、A3 spec:224、A4 spec:225、A5 spec:226、A9 spec:230、A11 spec:232、A12 spec:233、A13 spec:234、A14 spec:235；C12 spec:202-209；§7 越界/ledger/回滚 spec:241/250/252。
- **rev5/rev6 变更核验**：rev5 —— A2 新增「manifest 坏 JSON 分别退出码 1…单文件超限告警；不跟随链接」（spec:223）；A4 新增「EXPECTED_VERSION 动态读 ship-it/SKILL.md、无版本字面量」（spec:225）；A12 新增「迁移日志逐条记录 id/原路径/新路径（16 行 evidence 全覆盖）」+ diff 断言（spec:233）；文件边界两处加 `.dsh-project-memory/`（spec:62、spec:63）；§2:56 allowlist 措辞改为表项 + `# legacy-layout: 原因`。rev6 —— A3 改为「`install.ps1 -Force` 后 `~/.agents/skills/ship-it` 仍指向本仓库（测前记录 Target、测后比对）、`docs-architect` 新建成功；只删本次新建的 `docs-architect` 链接，`ship-it` 既有 junction 不得删除」（spec:224）。
- **C-S1 闭合证据**：C2 标题 `revision: 2`（spec:112）；§3:82 三点齐备；C2 失败行为含「manifest 越界/超 2MB/坏 JSON → 退出码 1 并打印原因」（spec:117）；C2 台账 rev2 写明「原因：安全员 C-S1 未闭合」（spec:119）；A2 已纳入验收（spec:223）。
- **C-S9 闭合证据**：`ship-it/docs` 历史命中 —— `ship-it/docs/specs/*.md` 47 处/9 文件、`docs/reviews/**` 227 处/62 文件、`CHANGELOG.md` 6 处、本轮 spec 自身 8 处；按 spec:56 作用域均属排除面，活常量面（`check_roles.py:727`、`check_docs.py:262/265/270-272`、`local_check.py:59`、`pre_commit_check.py:130`、workflow:41）可归零；allowlist 由 `LEGACY_LAYOUT_ALLOWLIST` 表项维护（spec:56、spec:144、spec:226）。
- **`~/.agents/skills` 现状（A3 清理风险实测）**：共 17 项（7 个 junction + 10 个真实目录）—— 6 个 junction 指向 `D:\project\garden-skills\skills\*`（beautiful-article / gpt-image-2 / kb-retriever / motion-showreel / web-design-engineer / web-video-presentation），`ship-it` junction 指向 `D:\project\ship-it\ship-it`，其余为真实目录（gsap-* 等）。`install.ps1:21-28` 只处理本仓库 skill 名，且「目标不是链接则拒绝删除」（install.ps1:22-24）→ 有防护；清理仍须按名字精确删除。
- **`.dsh-project-memory/` 忽略状态**：`.gitignore:15` = `.dsh-project-memory/`；`git check-ignore -v .dsh-project-memory/format.json` → 命中 `.gitignore:15`，退出码 0 → 不入库。
- **依赖面**：`Get-ChildItem -Recurse -Depth 2 -Include requirements*.txt,pyproject.toml,package.json` → 无结果；`Select-String -Path ship-it/scripts/*.py -Pattern "^\s*(import|from)\s+(requests|urllib|http|socket|ssl|ftplib)"` → 0 命中。
- **证据保护基线**：`python ship-it/board/check_board.py --protect-evidence` → `ledger 引用 81 个文件`，`结果 : PASS`，**退出码 0**；清单中已包含 `ship-it/docs/specs/2026-12-08-docs-architect-skill.md`（迁移后必须重写，否则 MISSING）。
- **ledger 重写面（实测）**：`docs/board/ledger.jsonl` 共 223 行、56026 字节、纯 LF（CRLF=0）、结尾有换行，快照 sha256 = `02341FBA03F9D47EDF176CB982E37AB309446EBAEA985FBFA5D79EEBFA021664`；含 `ship-it/docs/` 的 16 行 = 15 行 `evidence` + 1 行 round `spec`（`:205`）；`:223` 同行含决策正文（见 C-S3）。
- **旧路径引用面**：`grep "ship-it/docs"` 在 `*.py` 命中 56 处，双布局兼容的（同时认 `docs/specs/`）不会断裂 —— `check_spec.py:1549-1552`、`check_roles.py:685`、`check_writes_before_sign.py:41-46`、`check_terms.py:47-50`；**硬编码单一旧路径且会判红的**：`check_roles.py:727`、`check_docs.py:262`、`local_check.py:59`、`pre_commit_check.py:130`、CI `.github/workflows/ship-it-gates.yml:41`；rev5/rev6 迁移点清单（spec:54）已逐项列出。
- **迁移目标计数（与 spec 一致）**：`ship-it/docs/specs` = 23 份 `.md`、`ship-it/docs/reviews` = 1 份（`2026-11-25-test-report.md`）、`docs/reviews` = 199 份；`docs/reviews/2026-11-25-test-report.md` 不存在 → `git mv` 无同名覆盖冲突。
- **门禁与测试注册面**：`tests/run_suite.py:30-39` SUITES 含 `tests.test_v5_2_1_reliability`、`tests.test_board`；CI 在 `.github/workflows/ship-it-gates.yml:86` 跑 `python -m tests.run_suite`，`:71` 跑 `check_board --root . --strict-style`（A6 幂等）。
- **环境**：`python --version` → `Python 3.12.14`（CI 为 3.11，workflow:23）。
- **启动时点无实现**：`git log --oneline -1` = `eb9a08d docs(archive): v5.5.0 归档索引 + 复盘`；`git status --porcelain` 仅 `docs/board/*` 5 个 M + 未跟踪的 spec 与 `2026-12-08-docs-architect-analysis.html`；`Test-Path docs-architect` = False；`Test-Path tmp/first-write.json` = False。
- **周期审查日志**：`docs/security-review-log.md` 仅 1 条周期条目（`:6` 2026-11-16），`git log -- docs/security-review-log.md` 仅 `327846c` 一次提交；2026-12-05 安全结论见 `docs/reviews/2026-12-05-independent-review-v550.md:103`。
- **CLAUDE.md 实体与引用盘点**：仓库内 CLAUDE.md = 0 个、AGENTS.md = 0 个（`git ls-files` 无输出；`Get-ChildItem -Recurse -Force -Filter` 无结果；`.agents/` 仅 worktrees）；需清理的活文档/活代码命中 9 处：`ship-it/SKILL.md:48`、`ship-it/SKILL.md:352`、`ship-it/references/project-adaptation.md:10`、`ship-it/references/self-check.md:45`、`ship-it/references/team-mode.md:189`、`ship-it/references/team-mode.md:204`、`README.md:173`、`docs/deploy-runbook.md:211`、`ship-it/scripts/check_writes_before_sign.py:45` —— 与 spec:55 清理点一致（另有 CHANGELOG 1 处按 spec:206 豁免）。
- **`rg` 可用性**：`Get-Command rg` → 未找到（本机无 ripgrep）；rev2 起已改 Python 检查（spec:234），该依赖风险消除。

## 只读边界

本会话仅写本开工记录 `docs/reviews/2026-12-08-security-start.md`（含 11:07:54 / 11:14:51 / 11:19:48 / 11:24:21 / 11:27:42 / 11:30:12 / 11:32:22 七次 spec 更新同步：只改本文件）；不改代码 / spec / 测试 / 看板 / ledger / CI，不执行 git 写操作（不 add/commit/push/merge），不跑测试套件，只跑只读门禁（`check_spec --print-sign-hash`、`check_spec --stage draft`、`check_board --protect-evidence`）。凭据不入文档、不入脚本、不入 commit；报告只写 `path:line` 与命令+退出码，不复制任何密钥值。完整安全报告如需落盘只写 `docs/reviews/2026-12-08-security.md`。
