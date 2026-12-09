# 2026-12-10 v6.1.0 门禁统一 + 看板融合（#59 / #60 + 文档收口 + B-51） 代码安全员开工记录（start artifact）

角色：security
审查者：security
会话标识：security / 2026-12-10
启动时间：2026-12-09T11:32:02+08:00（`Get-Date` 实测；批次日期按 lead 指定为 2026-12-10，同日第二轮顺延）
spec：docs/specs/2026-12-10-v6.1.0-gates-board-fusion.md
spec_revision：2
spec_hash：91426df8aa1818884b43c974cec6c0074eb7adc618715fd5f0239ff7c23633a2
未参与编码声明：是
未参与 spec 编写声明：是
汇总来源：无子代理报告（叶子会话）

> 本文件为**开工记录**（start artifact），由 security 本人落盘，**未覆盖 `docs/reviews/2026-12-09-*`**；实现完成后的完整报告另落 `docs/reviews/2026-12-10-security.md`。
> spec 状态（11:32 开工时点实测）：`status: draft`（spec:5）、`spec_revision: 1`（spec:4）、`hash_scope: sections_1_8_a_normalized`（spec:3）、签约块 spec:6-20 全空 —— 当时尚未签约，符合 start 阶段；后续经暂停扩写为 v6.1.0 / revision 2 / `status: paused`。
> 注：下文 `spec:NN` 行号基于暂停前 v6.0.2 正文，最终版对应位置见新 spec（`docs/specs/2026-12-10-v6.1.0-gates-board-fusion.md`）。

## 1. 本轮范围与启动时点

- **范围**（spec:23、spec:42、spec:97、spec:78）：issue 59（local_check 与 SKILL 门禁）、issue 60（check_board 状态/hash 提示 + accept 提示）+ 文档收口；轨道 bug；版本 6.0.2。
- **启动时点工作树**：11:32 实测 `git status --porcelain` 仅 3 个未跟踪文件 —— `docs/specs/2026-12-10-v6.0.2-gates-board-docs.md`、`docs/reviews/2026-12-10-v602-analysis.html`、`docs/reviews/2026-12-10-docs-ia-audit.md`；无代码/脚本改动 → 本记录早于任何实现提交。11:36 复查时并行角色已落盘 `2026-12-10-auditor-start.md` / `2026-12-10-auditor-patrol.md`（非本会话写入），工作树仍无代码/脚本改动。
- **HEAD**：`314736b`（2026-12-09 10:57:49 +0800），分支 `main`。
- **4 个待改脚本的最后提交**（本轮尚未改动）：`local_check.py` = `14de0e5`（2026-12-08 15:35:44）、`check_spec.py` = `b4fbbdf`（2026-12-09 10:08:50）、`check_roles.py` = `14de0e5`（2026-12-08 15:35:44）、`check_board.py` = `b4fbbdf`（2026-12-09 10:08:50）。
- **审查库时效**：`ship-it/references/security-kb.md:140` 最近复核 2026-11-18，距本次 2026-12-09 为 21 天 ≤ 30 天 → KB 未过期，报告无需标「KB 可能过期」。

## 2. 职责与只读边界

- **职责**：代码审查 + 安全检查（团队模式必执行）；按 `ship-it/references/security-kb.md` 的严重度与证据口径，按 `ship-it/references/security-review.md` §1.5 做增量检查；只对本轮计划变更面与既有基线出结论，不替代测试员（验收测试）、裁判员（契约审核）与用户验收。
- **只读边界**：本会话**只写本文件**；不改代码 / spec / 测试 / 看板 / ledger / CI / 任务树；不执行 git 写操作（无 add/commit/push/merge）；不执行测试套件；只跑只读命令（读文件、Select-String/grep、`check_spec --print-sign-hash`、`--stage spec`）。凭据不入文档、不入脚本、不入 commit；本报告只写 `path:line`、命令与退出码，**不复制任何密钥值**。

## 3. 增量安全审查（本轮实测，非凭印象）

### 3.1 依赖面：无新增依赖（E1、E2）

- 递归实测 8 类依赖清单全仓 **0 命中**：`package.json`、`requirements.txt`、`requirements-dev.txt`、`pyproject.toml`、`setup.py`、`Pipfile`、`poetry.lock`、`environment.yml`；`node_modules` 目录 **0 个**（E1）。
- `ship-it/board/*.mjs` 只 import Node 内置模块：`gen-board.mjs:15-18`（`node:fs`/`node:path`/`node:url`/`node:child_process`）、`sync-hub.mjs:11-15`（`node:fs`/`node:crypto`/`node:path`/`node:url`/`node:child_process`）。
- 无第三方依赖 → OSV / GHSA / NVD / KEV / EPSS / endoflife.date **无查询对象（不适用）**；本轮无联网核验需求（spec:60 的「无新增依赖」实测成立，spec:85 一致）。

### 3.2 网络面：无新增（E2、E3）

- `ship-it/scripts/*.py` 与 `ship-it/board/*.py` 的 `requests` / `urllib` / `http` / `socket` / `ssl` / `ftplib` / `httpx` / `aiohttp` 导入 **0 命中**（E2）。
- 全仓 32 个 `*.py` 同类导入 **0 命中**（E3）。
- 既有网络面（本轮不改、不在 4 个待改脚本内）：`ship-it/board/sync-hub.mjs:34` `fetch(rawUrl)`、`:38` `spawnSync('gh', ...)`；`ship-it/board/gen-board.mjs:545` `spawnSync(process.execPath, ...)`。

### 3.3 输入面：4 个脚本无新增外部输入（E2、E3、E10）

- **外部输入枚举（argparse 实测）**：
  - `local_check.py:74-77`：`--root`（路径）、`--base`（git ref）、`--pr-base`（git ref）、`--json`。
  - `check_spec.py:1724-1733`：spec 路径（位置参数 / `--spec`）、`--stage`、`--git-check`、`--base`、`--head`、`--strict`/`--legacy`、`--json`。
  - `check_roles.py:1190-1196`：`--date`、`--stage`、`--reviews-dir`、`--spec`、`--first-write`、`--test-report`、`--json`。
  - `check_board.py:509-516`：`--root`、`--board`、`--ledger`、`--spec`、`--json`、`--no-style`、`--strict-style`、`--protect-evidence`。
- **路径校验**：`check_spec.py:181-199` 与 `check_roles.py:466` 的 `resolve_in_root` 做 `realpath` + `is_inside`，拒绝 `..` 越界 / 绝对路径越界 / 符号链接逃逸；`check_board.py:520-526` 解析 root 与 board/ledger 路径。
- **`local_check.py` 的 subprocess 安全面（本轮重点）**：`:37` 与 `:67` 两处 `subprocess.run` 均为**固定列表 argv**；全仓 `shell=True` **0 命中**（E3）；命令元素为 `sys.executable` + 脚本绝对路径 + 字面参数（`:99`、`:115`、`:127-128`、`:140-141`、`:153`、`:165`）；唯一动态元素为 spec 文件名（`:99-100`，来自 `git diff --name-only` 输出）与 base SHA（`:46`/`:51`，来自 `git rev-parse` 输出），均作为独立 argv 元素传入，**无用户可控字符串拼接进 shell**。
- **本轮新增输入面 = 0**：C1 新增第 6 步为固定 argv（spec:114 要求 `--root . --manifest docs/manifest.yaml` 逐字，与 CI `.github/workflows/ship-it-gates.yml:85` 的 `python docs-architect/scripts/scan_docs.py check --root . --manifest docs/manifest.yaml` 一致，E10）；C3 只做字符串比较（spec:134）；C4 只追加提示行（spec:144）。`scan_docs.py` 本身仅标准库导入（`docs-architect/scripts/scan_docs.py:12-21`），无网络面。

### 3.4 凭据面：值形态 0 命中（E5、E6）

- **值形态正则**（`sk-` 前缀密钥串 / `ghp_` / `github_pat_` / `AKIA` + 16 位 / `BEGIN … PRIVATE KEY` / `xox[baprs]-`）全仓扫描（排除 `.git`、限 5MB 内文件）：**0 文件 / 0 行**（E5）。
- **裸前缀命中分类**（只报计数与路径，不复制值）：
  - 扫描器自身正则定义（非凭据）：`check_spec.py:1168-1173`、`check_roles.py:87-92`。
  - 历史报告/日志中的脱敏约定描述（非凭据）：`docs/security-review-log.md:12`、`docs/reviews/2026-11-24-security.md:28`、`docs/reviews/2026-11-30-security.md:31`/`:44`、`docs/reviews/2026-11-30-auditor.md:51`、`docs/reviews/2026-11-30-auditor-patrol.md:180`、`docs/reviews/2026-11-30-security-review.md:42`、`docs/reviews/2026-12-05-v550-crossrepo-log.md:18`、`docs/specs/2026-11-16-token-plan-model-registry.md:92`/`:93`/`:138`。
  - 未跟踪工具产物：`.dsh-project-memory/shards/*.json`（8 个 shard；`git ls-files --error-unmatch .dsh-project-memory` 返回「did not match any file(s) known to git」→ 未入库）。
  - 三类裸前缀并集：19 文件 / 24 行（E6），无一条为值形态。
  - 子串误报：`docs/manifest.yaml:1937`/`:1986`/`:2348` 为 `task-1` / `task-1~5` / `task-6~9` 中的 `sk-` 子串（E6）。
- **结论**：仓库内无凭据字面入库；本报告不含任何密钥值。

### 3.5 写面：`check_board.py` 与另 3 个脚本均无写操作（E4）

- 4 个脚本内 `write_text` / `write_bytes` / 写模式 `open()`（`w`/`a`/`w+`/`a+`/`wb`/`ab`）/ `os.remove` / `os.unlink` / `shutil.*` / `mkdir` / `touch()` **0 命中**（E4）；`rename` 的 2 处命中是 `git show --no-renames` 参数（`check_spec.py:1576`、`check_roles.py:693`），非文件操作。
- `check_board.py` 只读：`Path.read_text`（`:302`/`:303`/`:408`/`:424`/`:564`/`:633`）与内存内 `json.loads`/`json.dumps`（`:46`/`:51`/`:595`）；无 `subprocess`、无网络、无 `open()`。
- `check_spec.py` 仅读打开（`:204` `"r"`、`:847` `"r"`、`:891` `"r"`、`:1179` `"rb"`）；`check_roles.py` 仅读打开（`:426` `"rb"`、`:488` `"r"`）；`local_check.py` 无 `open()`。
- 计划变更与本条一致：C3 不变式「对看板与 ledger 只读」（spec:136）与现状相符（`check_board.py:258-271` 现有比较逻辑只 `errors.append`）；C4 提示只改 emit 输出（`check_spec.py:1756`、`check_roles.py:1216`）。

## 4. 结论（启动时点）

| 级别 | 数量 | 说明 |
|---|---|---|
| P0 | 0 | 无凭据泄露、无认证绕过、无 RCE、无 KEV 命中 |
| P1 | 0 | 无新增注入/路径穿越/反序列化面；4 脚本无 `shell=True`、无网络 |
| P2 | 0 | 无新增防御纵深缺口（依赖/网络/输入/写面均未变） |

**判定：PASS（启动时点基线）** —— 本轮「零新增攻击面」成立：无新增依赖、无新增网络导入、无新增外部输入面、无新增写面、无凭据字面入库。**最终 PASS 以实现完成后的 diff 复核为准**（lead 将在实现后要求落盘 `docs/reviews/2026-12-10-security.md`）。

- **C8 新增面复核（看板融合，feature 轨道新增）**：前端渲染（生成静态 `BOARD.html` / `BOARD.md`），无新增输入/网络/依赖；风险 P0/P1/P2 = 0。实测：`ship-it/board/gen-board.mjs:15-18` 仅 import `node:fs` / `node:path` / `node:url` / `node:child_process`；`fetch` / `eval` / `new Function` / `innerHTML` / `document.write` / `insertAdjacentHTML` **0 命中**、网络令牌 0；HTML 拼接有转义函数 `gen-board.mjs:55-56`（转义 `& < > " '`，58 处调用）；写入仅 `BOARD.html` / `BOARD.md`（`:556-557`），`board.json` 只读（`:49`），CLI 输入为既有（`board.json` 路径 / `--out` / `--degrade`，`:21-40`）。实现完成后按 diff 复核。

**观察项（P3，不计入 P0–P2，不阻断，均为既有实现或待实现建议）**：

1. **PATH 解析**：`local_check.py:37-38`、`check_spec.py:158`、`check_roles.py:443` 以 `"git"` 名义从 PATH 解析二进制；PATH 被投毒时可执行非预期程序。既有实现，本地开发者环境，无远程触发面。
2. **git 参数边界**：`local_check.py:46` 将 `--pr-base` 值作为独立 argv 元素传给 `git rev-parse`，未用 `--` 终止符；值以 `-` 开头会被 git 当作选项（非 shell 注入）。C1 计划改为 `git merge-base <ref> HEAD`（spec:114），实现时建议用 `git merge-base -- <ref> HEAD` 或先 `git rev-parse --verify`。
3. **相对路径基准**：`check_board.py:523`/`:526` 的 `--board`/`--ledger` 相对路径按 CWD 解析而非 `--root`；只影响只读定位，无写入。

## 5. 与上次周期审查的关系

- 上次周期审查：`docs/reviews/2026-12-08-security.md:15`「PASS（P0 = 0 / P1 = 0 / P2 = 3）」。
- 残余 P2（不在本轮范围，保持 open）：C-S11-R（看板关闭项 `desc=null`，`:28`）、C-S15（Windows 盘符绝对链接未判死链，`:32`）、C-S18（A2 边界用例缺口，`:33`）。
- 安全日志现有 3 条：`docs/security-review-log.md:6`（2026-11-16）、`:16`（2026-12-05）、`:25`（2026-12-08）；本轮增量结论待实现完成后追加。

## 6. 证据（命令 + 结果 + 退出码）

- **E1 依赖面**：`Get-ChildItem -Recurse -Force -File -Filter <name>`（8 类清单）+ `-Directory -Filter node_modules` → 全部 `0`；**退出码 0**。
- **E2 网络导入（ship-it）**：`Select-String -Path ship-it/scripts/*.py,ship-it/board/*.py -Pattern "^\s*(import|from)\s+(requests|urllib|http|socket|ssl|ftplib|httpx|aiohttp)\b"` → `0` 行；**退出码 0**。
- **E3 全仓网络导入 + shell=True**：32 个 `*.py` → `net=0`、`shell_true=0`；**退出码 0**。
- **E4 写面**：4 脚本写模式 `open()`/`write_text`/`write_bytes`/`os.remove`/`shutil.*`/`mkdir` → `0` 命中（`rename` 2 处为 `--no-renames` 误报）；**退出码 0**。
- **E5 凭据值形态**：值形态正则全仓（排除 `.git`）→ `hit_files=0`、`hit_lines=0`；**退出码 0**。
- **E6 裸前缀分类**：`(?<![A-Za-z0-9])sk-` → 6 文件 8 行；`(?<![A-Za-z0-9_])ghp_` → 12 文件 13 行；`(?<![A-Za-z0-9])AKIA` → 4 文件 4 行；`-----BEGIN … PRIVATE KEY-----` → 0；`xoxb-` → 0（路径见 §3.4）；**退出码 0**。
- **E7 spec 正文哈希**：`python ship-it/scripts/check_spec.py docs/specs/2026-12-10-v6.0.2-gates-board-docs.md --print-sign-hash` → `2c7ce3536284a89cefce2b8d1a109120a71f3c7f3010e730ececf95e36b7bba1`；**退出码 0**。
- **E8 spec 结构校验（draft 预期态）**：`python ship-it/scripts/check_spec.py docs/specs/2026-12-10-v6.0.2-gates-board-docs.md --stage spec` → `FAIL（13 错误 / 0 警告）`，**退出码 1**；13 条全部由未签约态引起（`status 必须为 signed…实际：draft`、`sign_quote 必须严格等于“签约”…实际：''`、签约块字段为空、`sign_hash 与当前 spec §§1–8 不匹配（§§1–8 SHA-256 = 2c7ce353…）` 等），其中哈希行反向确认正文哈希与 lead 给定值一致；非安全发现。
- **E9 启动时点状态**：`git status --porcelain` → 3 行未跟踪（§1）；`git rev-parse --abbrev-ref HEAD` → `main`；`git log -1` → `314736b`。
- **E10 CI 对应命令**：`.github/workflows/ship-it-gates.yml:85` → `python docs-architect/scripts/scan_docs.py check --root . --manifest docs/manifest.yaml`（C1 第 6 步须逐字复刻）；同文件 `:69`/`:71`/`:78` 为 check_board/check_docs 步骤。
- **E11 start 闸门（只读，11:36 复跑）**：`python ship-it/scripts/check_roles.py --date 2026-12-10 --stage start` → 本报告 `2026-12-10-security-start.md PASS`（start 阶段不计算证据数，显示「证据 0」；`auditor-start` / `auditor-patrol` 亦 PASS）；整体 `FAIL（2 错误 / 1 警告）`、**退出码 1**，2 条错误均在本报告之外：`first-write marker 不存在：tmp/first-write.json`、`缺文件：2026-12-10-referee-start.md`；1 条警告为「尚无实现提交…跳过 start/首轮早于实现的时序校验」。该结果为时点快照（并行角色产物仍在落盘，重跑可能变化）。
- **spec 引用**：`spec:5`（draft）、`spec:4`（revision 1）、`spec:60`（安全增量声明）、`spec:85`（无新增依赖）、`spec:114`（7 次检查 + scan_docs 参数逐字 + merge-base）、`spec:134`/`spec:136`（check_board 比较与只读不变式）、`spec:144`（accept 提示）、`spec:58`（兼容性：只追加提示行不改退出码）。

## 7. 只读声明

- 本会话只写 `docs/reviews/2026-12-10-security-start.md` 一个文件；未覆盖 `docs/reviews/2026-12-09-*`。
- 未改代码 / spec / 测试 / 看板 / ledger / CI / 任务树；未执行任何 git 写操作；未执行测试套件（`tests/run_suite.py` 与 `local_check.py` 均未运行）。
- 只运行只读命令：文件读取、`Select-String` 扫描、`git status` / `git log` / `git ls-files`、`check_spec.py --print-sign-hash` 与 `--stage spec`、`check_roles.py --stage start`（E11；跑后复查 `tmp/first-write.json` 仍不存在，未产生写入）。
- 报告不含凭据、token、生产数据；凭据面只写模式名、计数与 `path:line`。
- 结论只代表代码安全员审查意见，不替代用户验收、裁判员契约审计与 `check_spec.py` 机器校验。
