# 2026-12-10 v6.3.0 看板可读性 + Discovery + 术语统一 + 测试真实环境（#72/#73/#74/#78）代码安全员开工记录（start artifact · r3）

角色：security
审查者：security
会话标识：security / 2026-12-10-r3
启动时间：2026-12-10T15:00:18+08:00（`Get-Date` 实测；北京时间，早于任何本轮实现写入）
spec：docs/specs/2026-12-10-v6.3.0-board-discovery.md
spec_revision：1
spec_hash：1c067a0f4e99b5ce6a6cfa89d645d7cf807e79b32c1cca4b1c606fae45b39dc6
未参与编码声明：是
未参与 spec 编写声明：是
汇总来源：无子代理报告（叶子会话）

> 本文件为**开工记录**（start artifact），落在 `docs/reviews/r3/`（同日第 3 批，spec:30、spec:72）；**不覆盖** `docs/reviews/r2/` 与 `docs/reviews/2026-12-1*` 既有证据。
> spec 状态（开工时点实测）：`status: draft`（spec:7）、`spec_revision: 1`（spec:4）、`hash_scope: sections_1_8`（spec:3）、签约块 spec:8-22 全空 —— 尚未签约，符合 start 阶段。
> 哈希同步（J1 v1）：J1 v1 提出 P0/P1 → 主脑修订 spec（`hash_scope` 改为 `sections_1_8_a_normalized`，C2/C6/C8/C11 细化、文件边界调整）→ hash 由 `d0de3bd3…` 变为 `1c067a0f…` → start artifact 同步；启动时间保持 `2026-12-10T15:00:18+08:00`（C6 时序证据）。

## 1. 本轮范围与启动时点

- **范围**（spec:25、spec:44、spec:50）：#72 看板可读性 9 项 ｜ #73 Discovery 模式 ｜ #74 术语统一 ｜ #78 测试员真实环境，并入 B-50 / B-52 / B-53 / B-38 四条 backlog 小修；轨道 feature；版本 6.3.0（minor）。
- **实现面**（spec:66-68）：`ship-it/board/gen-board.mjs`、`ship-it/board/ledger.py`、`ship-it/scripts/check_spec.py`、`check_roles.py`、`check_docs.py`；新测试 `tests/test_v6_3_0_board_discovery.py` + `tests/test_board.py` + `tests/run_suite.py`；文档 9 份 + 看板派生 4 份。
- **启动时点工作树**：`git status --porcelain` → 6 个 M（`docs/board/*` 派生 + `docs/manifest.yaml`）+ 3 个未跟踪（`docs/reviews/r3/`、本轮 spec、`docs/specs/2026-12-10-v6.3.0-preview.html`）；**无实现文件改动**（`gen-board.mjs` / `ledger.py` / 三个 check 脚本均未 M）→ 本记录早于任何实现写入。
- **HEAD**：`7bf07b3`（main，v6.2.1 已合并），分支 `feature/v6.3.0-board-discovery`。
- **复用锚点实测**（与 spec:56 引用一致）：`gen-board.mjs` 709 行 / 37291 字节；`const embedded` 在 `:479`、`const BOARD = ${embedded};` 在 `:642`；`relHref` 在 `:283-287`；`esc` 在 `:55-56`；`ledger.read_spec` 在 `:209-224`；`check_spec.py` 当前 **0** 处「立项」逻辑（C10 待实现）。

## 2. 职责与只读边界

- **职责**：代码审查 + 安全检查（团队模式必执行）；按 `ship-it/references/security-kb.md` 与 `ship-it/references/security-review.md` §1.5 做增量检查；本轮重点按 lead 指定：**C14 注入转义、C15 路径 containment、C13 read_spec、C10 立项闸门、依赖/网络/凭据/写面增量**。
- **只读边界**：本会话只写 `docs/reviews/r3/2026-12-10-security-start.md`；不改代码 / spec / 测试 / 看板 / ledger / CI / 任务树；不执行 git 写操作；不执行测试套件；只跑只读命令（读文件、Select-String、`check_spec --print-sign-hash` / `--stage draft`、`git rev-parse` / `git status`）。

## 3. 增量安全审查（开工时点，按 security-kb 口径）

### 3.1 C14 既有 XSS sink（`gen-board.mjs` 内嵌 JSON）— P2（修复前）/ 修复后关闭

- **现状（实测）**：`gen-board.mjs:479-482` 用 `JSON.stringify(...)` 生成 `embedded`，`:642` 直接注入 `<script>const BOARD = ${embedded};`；全文件无 `\u003c` / `\u2028` 转义（grep 0 命中）。
- **修法充分性判断**：`JSON.stringify` 后对整段文本做 `<` → `\u003c`、U+2028 → `\u2028`、U+2029 → `\u2029` 的全局替换**足够**：① JSON 结构字符里不含 `<`，替换只影响字符串字面量，不破坏 JSON 语义；② `\u003c` 使 `</script`、`<!--` 等序列无法在 HTML 解析阶段闭合脚本块；③ U+2028/2029 在 ES2019 前会截断 JS 字符串，转义后兼容旧引擎；④ 不能改用 HTML 实体（`&lt;`），那会污染 JSON 数据。
- **可达性**：数据源为 `docs/board/ledger.jsonl`（`ledger.py emit` 写入，经 git 提交；写权限按事件类型约束——`gate→gate`、`patrol→auditor`、`review→referee/security`、`test→tester`、`decision→user/lead`、`role_dispatch→lead/user`）。触发链：恶意/被污染 ledger 条目 → derive 进 `board.json` → 重新生成并提交 `BOARD.html` → 维护者本地打开（file://）时执行。**无远程触发、无自动执行**，且当前仓库数据干净（`ledger.jsonl` 中 `../` 0 行、`docs/board/BOARD.html` 0 个 `javascript:` / 0 个 `onerror=`）。
- **修后其它注入点**：HTML 正文/属性统一走 `esc()`（`:55-56`，覆盖 `& < > " '`），`href` 走 `esc(relHref(...))`，`style` 宽度为数字，`board.css` 为受信文件；`<script>` 内除 `const BOARD` 外均为静态代码 → **C14 落地后无已知脚本注入 sink**。残余：`BOARD.md` 表格未转义竖线/`<`（历史 C-S22，本轮 spec 未覆盖，P3）。

### 3.2 C15 路径 containment（`relHref` 与 gate/decision 路径）— P2（修复前）/ 修复后关闭

- **现状（实测）**：`relHref`（`:283-287`）= `relative(out, resolve(repoRoot, p))`，无仓库内校验；`existsSync(resolve(repoRoot, p))` 在 `:290`（交付物）、`:348`（决策依据）、`:372`（门禁日志）同样无 containment；`meta.spec` 读取（`:259`）也未 containment。
- **越界影响面**：① `relHref` 对越界路径会生成 `../..` 相对 `href`（若目标存在）——点击后浏览器打开仓库外本地文件，属**信息泄露给本机查看者**（需人工点击）；② `meta.spec` 越界时仅把文件内容用于正则提取 `docs/reviews/*.html` / `docs/specs/*preview*.html`，**不嵌入原文**，泄露面更小；③ 不会导致代码执行、不会读取仓库外文件到产物正文。
- **修法口径**：对每个候选路径 `const target = resolve(repoRoot, p)`，校验 `target === repoRoot || target.startsWith(repoRoot + path.sep)`（Windows 用 `path.sep`；如需防符号链接/junction 再叠加 `realpathSync`），越界一律按「缺失」处理、不生成 `<a href>`；`meta.spec` 读取同样先 containment。
- **当前数据实测**：`board.json` 的 `meta.spec` = `docs/specs/2026-12-10-v6.3.0-board-discovery.md`（仓库内）；`ledger.jsonl` 含 `../` 的行 **0** → 现状无实际越界数据。

### 3.3 C13 `ledger.read_spec` 兼容 `spec_revision` — P0/P1/P2 = 0

- 现状 `ledger.py:209-224`：只读 `read_text` + front matter 正则（`status|sign_hash|revision|name|accepted_at|signed_at`），**无路径拼接、无写操作、无网络**；`spec_revision` 不在白名单（当前会读到空 revision）。
- C13 只新增 `spec_revision` 解析并让其优先于 `revision`：仍是同一文件的只读正则解析，不新增输入面（path 由调用方 `find_spec` 提供），无安全风险。

### 3.4 C10 立项闸门（`check_spec --stage draft`）— P0/P1/P2 = 0（P3 提示见下）

- 现状：`check_spec.py` **0 处**「立项」逻辑（grep 实测）→ 本轮新增。
- 设计评估：闸门为**只读文本判定**（读 spec §1，缺关键词 → 退出码 1），无文件写入、无网络、无新输入源；生效范围限定「文件名日期 ≥ 2026-12-10 的新 spec」，历史 spec 不重判（spec:197 不变式）→ 符合 fail-closed 且不误伤历史。
- **P3 提示（流程完整性，非代码安全）**：关键词存在 ≠ 用户真实授权；建议实现时把 §1 的「立项记录」按「原话要点 + 时间 + 范围」结构化匹配（至少校验 ISO 时间与范围行），避免仅凭「立项」二字通过。

### 3.5 依赖 / 网络 / 凭据 / 写面增量 — 均为 0

- **依赖**：8 类清单（`package.json` / `requirements*.txt` / `pyproject.toml` / `setup.py` / `Pipfile` / `poetry.lock` / `environment.yml`）全仓 **0**；`node_modules` **0**。
- **网络**：受跟踪 36 个 `*.py` 网络导入 **0**；`shell=True` **0**；本轮改动面（`gen-board.mjs` 仅 Node 内置、三个 check 脚本标准库）无网络调用。
- **凭据**：本轮新文件（spec / preview / analysis）+ 5 个改动脚本值形态扫描 **0 命中**。
- **写面**：`gen-board.mjs` 写入仅 `BOARD.html` / `BOARD.md`（`:706-707`）+ `mkdirSync`（`:705`）；`ledger.py` 写面为既有 ledger/board/config（本轮 C13 不改写入路径）；`check_spec.py` / `check_roles.py` / `check_docs.py` 写操作 **0**。

## 4. 结论（开工时点）

| 级别 | 数量 | 说明 |
|---|---|---|
| P0 | 0 | 无凭据泄露、无认证/RCE、无 KEV 命中 |
| P1 | 0 | 无新增注入可达路径；两处收窄（C14/C15）落地前为既有 P2，不升级 |
| P2 | 0（本轮新增） | C14/C15 为**修复既有 P2**（2026-12-10 报告 C-S20/C-S21）；修完即关闭；其余面无新增 |

**一句话判定**：**零新增攻击面成立** —— 本轮为「前端渲染改造 + 校验脚本扩展」，无新增依赖/网络/凭据/写面；C14/C15 属收窄既有注入与路径面，C13/C10 为只读解析与流程闸门。

**最终 PASS 以实现完成后 diff 复核为准；复核清单（3–5 条）**：

1. **C14 转义落点**：确认 `embedded` 在 `JSON.stringify` 之后做 `<`→`\u003c`、U+2028/2029 转义（而非 HTML 实体），并用含 `</script>` 的 `decisions[].note` fixture 实测产物脚本块不截断。
2. **C15 containment 覆盖**：`relHref`、交付物 `existsSync`（`:290`）、决策依据（`:348`）、门禁日志（`:372`）、`meta.spec` 读取（`:259`）五处全部加仓库内校验，越界按「缺失」不生成 `href`；Windows 分隔符与符号链接口径复核。
3. **C10 生效范围与 fail-closed**：仅对文件名日期 ≥ 2026-12-10 的新 spec 判红、历史 spec 不误伤；缺关键词时退出码 1 且无 traceback；立项记录结构化程度是否满足 §1 要求。
4. **C13 只读性**：`read_spec` 仍无写操作/无路径拼接；`spec_revision` 优先且旧 `revision:` 兼容。
5. **写面与凭据复核**：`gen-board.mjs` 仍只写 `BOARD.html`/`BOARD.md`；新增代码无网络导入、无凭据字面、无 `shell=True`。

## 5. 证据（命令 + 结果 + 退出码）

- **E1 启动时点 HEAD**：`git rev-parse HEAD` → `7bf07b3a658656df93c03099914cfc0a2d13bc3b`，分支 `feature/v6.3.0-board-discovery`。
- **E2 启动时点工作树**：`git status --porcelain` → 6 个 M（`docs/board/BOARD.html`、`BOARD.md`、`board.json`、`config.json`、`ledger.jsonl`、`docs/manifest.yaml`）+ 3 个未跟踪（`docs/reviews/r3/`、spec、preview）；**无实现文件 M**。
- **E3 spec 哈希**：`python ship-it/scripts/check_spec.py docs/specs/2026-12-10-v6.3.0-board-discovery.md --print-sign-hash` → `d0de3bd3…5770`，**退出码 0**。
- **E4 spec 结构**：同文件 `--stage draft` → `PASS（0 错误 / 0 警告）`，条款 C1–C17 / 验收 A1–A17，**退出码 0**。
- **E5 依赖面**：8 类清单 + `node_modules` 递归扫描 → 全部 `0`；**退出码 0**。
- **E6 网络/子进程面**：`git ls-files '*.py'` 36 个受跟踪文件网络导入 `0`、`shell=True` `0`；**退出码 0**。
- **E7 凭据面**：spec / preview / analysis + 5 个改动脚本值形态扫描 `0` 命中；**退出码 0**。
- **E8 写面**：`ship-it/board/gen-board.mjs:705-707` 仅 `mkdirSync` + 写 `BOARD.html`/`BOARD.md`；`check_spec.py`/`check_roles.py`/`check_docs.py` 写操作 `0`。
- **E9 C14 现状**：`gen-board.mjs:479-482` 为 `JSON.stringify`，`:642` 为 `const BOARD = ${embedded};`；`u003c`/`u2028` grep `0` 命中（修复前）。
- **E10 C15 现状**：`gen-board.mjs:283-287`（`relHref`）、`:290`/`:348`/`:372`（`existsSync(resolve(...))`）、`:259`（`meta.spec` 读取）；无 `is_inside`/`startsWith(root)`；当前 `board.json` `meta.spec` 在仓库内、`ledger.jsonl` 含 `../` 行 `0`。
- **E11 C13 现状**：`ship-it/board/ledger.py:209-224` 只读 `read_text` + front matter 正则；写操作 `0`。
- **E12 C10 现状**：`Select-String -Path ship-it/scripts/check_spec.py -Pattern "立项"` → `0` 命中（待实现）。

## 6. 只读声明

- 本会话只写 `docs/reviews/r3/2026-12-10-security-start.md` 一个文件；未改代码 / spec / 测试 / 看板 / ledger / CI / 任务树；未覆盖 `docs/reviews/r2/` 与既有 `docs/reviews/2026-12-1*`。
- 未执行 git 写操作（无 add/commit/push/merge）；未运行测试套件；只跑只读命令（读文件、`Select-String`、`git rev-parse` / `git status` / `git ls-files`、`check_spec.py --print-sign-hash` 与 `--stage draft`）。
- 报告不含凭据、token 值或生产数据；凭据面只写模式名、计数与 `path:line`。
- 结论只代表代码安全员审查意见，不替代用户验收、裁判员契约审计与 `check_spec.py` 机器校验。
