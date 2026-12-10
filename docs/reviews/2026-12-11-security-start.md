# 2026-12-11 v6.2.0 看板可读性修复（#72）代码安全员开工记录（start artifact）

角色：security
审查者：security
会话标识：security / 2026-12-11
启动时间：2026-12-09T16:48:05+08:00（`Get-Date` 实测；批次日期按 lead 指定为 2026-12-11，避免覆盖 2026-12-10 的 v6.1.0 证据）
spec：docs/specs/2026-12-11-v6.2.0-discovery-and-board.md
spec_revision：1
spec_hash：ff49ec72e8303f40bdbc454feaf238105500783c6a7405b5300b830c7d6ede33
未参与编码声明：是
未参与 spec 编写声明：是
汇总来源：无子代理报告（叶子会话）

> 本文件为**开工记录**（start artifact），由 security 本人落盘，**未覆盖 `docs/reviews/2026-12-10-*`**；实现完成后的完整报告另落 `docs/reviews/2026-12-11-security.md`。
> spec 状态（开工时点实测）：`status: draft`（spec:7）、`spec_revision: 1`（spec:4）、`hash_scope: sections_1_8_a_normalized`（spec:3）、签约块 spec:8-22 全空 —— 尚未签约，符合 start 阶段。

## 1. 本轮范围与启动时点

- **范围**（spec:25、spec:42、spec:43、spec:103）：issue 72 看板可读性 4 项 —— C1 四段图例不拆词、C2 概览交付物与头部契约链接、C3 版本与变更摘要、C4 完成态不显示「当前」；轨道 feature；版本 6.2.0。
- **实现面**（spec:64、spec:55）：仅 `ship-it/board/gen-board.mjs`；测试 `tests/test_v6_2_0_board.py` + `tests/test_board.py` + `tests/run_suite.py`；文档 5 份 + 看板派生 5 份。
- **启动时点工作树**：`git status --porcelain` 4 个未跟踪 —— `docs/specs/2026-12-11-v6.2.0-board-readability.md`、`docs/specs/2026-12-11-v6.2.0-preview.html`、`docs/reviews/2026-12-11-v620-analysis.html`、`docs/reviews/2026-12-11-auditor-start.md`（并行角色产物）；**无代码/脚本改动** → 本记录早于任何实现提交。
- **HEAD**：`47d401d`（2026-12-09 16:37:23），分支 `main`；v6.1.0 已合并（PR #70/#71）。
- **复用锚点实测存在**：`gen-board.mjs:501` `.seglegend`、`:598` 交付物区、`:521` 头部 spec 渲染（与 spec:54、spec:45 引用一致）；文件 709 行 / 37291 字节。
- **C3 解析目标实测存在**：`ship-it/SKILL.md:4` `version: 6.1.0`；`ship-it/CHANGELOG.md:3` `## 6.1.0（2026-12-10）`、`:15` `## 6.0.1（2026-12-09）` —— 「上一版」= 新增 6.2.0 标题后的第二个标题。

## 2. 职责与只读边界

- **职责**：代码审查 + 安全检查（团队模式必执行）；按 `ship-it/references/security-kb.md` 严重度与证据口径、`ship-it/references/security-review.md` §1.5 做增量检查；本轮重点按 lead 指定：**新增文件读取面与链接路径的越界/注入面**。
- **只读边界**：本会话只写本文件；不改代码 / spec / 测试 / 看板 / ledger / CI / 任务树；不执行 git 写操作；不执行测试套件；只跑只读命令（读文件、Select-String、`check_spec --print-sign-hash` / `--stage draft`）。
- **不替代**：测试员（验收测试）、裁判员（契约审核）、用户验收。

## 3. 增量安全审查（本轮实测）

### 3.1 依赖面：无新增依赖（E3）

- 8 类依赖清单（`package.json` / `requirements*.txt` / `pyproject.toml` / `setup.py` / `Pipfile` / `poetry.lock` / `environment.yml`）全仓 **0**；`node_modules` **0**。
- `gen-board.mjs:15-18` 仅 import `node:fs` / `node:path` / `node:url` / `node:child_process`；本轮不改 import 面。
- 无第三方依赖 → OSV / GHSA / NVD / KEV 无查询对象（不适用）。

### 3.2 网络面：无新增（E4）

- 仓库受跟踪 34 个 `*.py` 的网络导入 **0**（工作树共 35 个，多出的 1 个是未跟踪的 `tmp/push_api.py`，见下条）；2 个受跟踪 `*.mjs` 仅 `ship-it/board/sync-hub.mjs:34` 的既有 `fetch`（不在本轮改动面）。
- 范围外观察：工作树存在**未跟踪且 gitignored** 的 `tmp/push_api.py:5`（`import http.client`，gitpush 临时脚本，`.gitignore:12` 命中）；该脚本凭据只从环境变量读取、值形态扫描 **0 命中**，不属于仓库交付物，Step 9 应清理。

### 3.3 凭据面：0 命中（E5）

- `gen-board.mjs` + 本轮 3 个新文件（spec / preview / analysis）按值形态模式（`sk-` 前缀密钥串 / `ghp_` / `github_pat_` / `AKIA` + 16 位 / PEM 私钥头 / `xox[baprs]-`）扫描 → **0 命中**。
- `gen-board.mjs` 无 `process.env` / 凭据读取；C3 新增的 SKILL/CHANGELOG 读取不涉及凭据。

### 3.4 写面：不新增写操作（E6）

- `gen-board.mjs` 写入仅 `BOARD.html` / `BOARD.md`（`:706-707`）+ `mkdirSync(out)`（`:705`）；`board.json`（`:49`）与 `board.css`（`:42`）只读。
- 本轮 C1–C4 均为渲染/判定逻辑，spec:95 明确不改 `board.css` / 两把锁 / `board.json` 结构 → 写面不扩大。

### 3.5 新增文件读取面（重点 1）：固定字面路径，无越界面（E7）

- C3 计划新增读取 `ship-it/SKILL.md`（frontmatter `version`）与 `ship-it/CHANGELOG.md`（版本标题 + 当前块首行）（spec:131-134、spec:171）；两者均为**仓库内固定字面路径**，不来自用户输入、ledger 字段或 `meta.spec`，无路径拼接 → **不引入遍历/越界读取面**。
- 现有读取路径盘点：`board.css`（`:42`）、`board.json`（`:49`）、`meta.spec`（`:259`，来自 `docs/board/config.json`）、`docs/reviews` 目录（`:271`）；本轮不新增动态路径读取。
- 落地要求（实现后复核）：固定路径 + `try/catch` 兜底显示「—」（spec:159）、版本/摘要字符串进入 HTML 前必须经 `esc()`（`gen-board.mjs:55-56`）。

### 3.6 链接路径面（重点 2）：来源类型不变，数量增加；既有 containment 缺口仍在（E8、E9）

- C2 计划在概览新增交付物/快速链接卡片、头部 spec 渲染为 `<a>`（spec:122、spec:87），复用既有 `artifactEntries`（`:276`）与 `relHref`（`:283-285`）；链接数据源仍为 4 类：`meta.spec`、spec 文本正则提取（`:267-268`）、`docs/reviews` 列表（`:271`）、`gates[].log`（`:372`）——**未新增来源类型**。
- 既有实现 `relHref` 无仓库内约束（`:283-285`），`existsSync(resolve(repoRoot, p))`（`:290`/`:348`/`:372`）同样未校验 containment；本轮实测 `gen-board.mjs` 无 `startsWith(root)`、无 `<` 转义（`\u003c`）处理 → **2026-12-10 的 C-S20 / C-S21 两条 P2 仍 open**。
- 判定：本轮**不新增**攻击面类型，但新增链接会复用同一无约束函数；建议本轮顺手补 containment（`resolve()` 后校验 `startsWith(root + sep)`，越界按「缺失」处理），并把概览新链接纳入同一校验。

### 3.7 完成态判定（C4）：纯逻辑，无安全面

- `isCur` 现有两处（`:311` steps、`:325` 任务树），C4 改为「步号匹配且该环未完成」（spec:87、spec:142）；不涉及文件/网络/凭据。

### 3.8 上轮残余（保持 open）

- `docs/reviews/2026-12-10-security.md:88` C-S20（`BOARD.html` 内嵌 JSON 未转义 `<`，既有 sink）、`:89` C-S21（gen-board 读取/链接缺 containment）、`:90` C-S22（BOARD.md 未转义竖线/`<`）、`:91` C-S23（`--base` 未加守卫）。本轮改动落在 `gen-board.mjs`，与 C-S20/C-S21/C-S22 同一文件。

## 4. 增量结论（开工时点）

| 级别 | 数量 | 说明 |
|---|---|---|
| P0 | 0 | 无凭据泄露、无认证/RCE、无 KEV 命中 |
| P1 | 0 | 无新增注入可达路径；新增读取为固定字面路径；无 `shell=True`、无网络 |
| P2 | 0（本轮新增） | 本轮不新增依赖/网络/凭据/写面/动态路径读取；上轮残余 P2 仍为 2 条（C-S20、C-S21），非本轮引入 |

**判定：零新增攻击面成立（相对 2026-12-10 基线）** —— 无新增依赖、无新增网络面、无凭据字面、无新增写操作、无新增动态路径读取；链接复用既有函数（来源类型不变）。**最终 PASS 以实现完成后的 diff 复核为准**；若实现未对版本/摘要做 `esc()` 或引入动态路径，将在终审升级定级。

## 5. 证据（命令 + 结果 + 退出码）

- **E1 spec 正文哈希**：`python ship-it/scripts/check_spec.py docs/specs/2026-12-11-v6.2.0-board-readability.md --print-sign-hash` → `1dc9178f8e4d06682fbea8a817dc786fdfecf3a9417cb1fca92c6843a0e22afc`，**退出码 0**（与 lead 给定值一致）。
- **E2 spec 结构**：同文件 `--stage draft` → `PASS（0 错误 / 0 警告）`，条款 C1–C4 / 验收 A1–A4，**退出码 0**。
- **E3 依赖面**：8 类清单 + `node_modules` 递归扫描 → 全部 `0`；`ship-it/board/gen-board.mjs:15-18` 仅 `node:` 内置；**退出码 0**。
- **E4 网络面**：`git ls-files '*.py'` 34 个受跟踪文件网络导入 `0`；`*.mjs` 网络令牌仅 `ship-it/board/sync-hub.mjs:34`（既有，未改）；**退出码 0**。
- **E5 凭据面**：`ship-it/board/gen-board.mjs` + 3 个新文件值形态扫描 `0` 命中；**退出码 0**。
- **E6 写面**：`ship-it/board/gen-board.mjs:706-707` 仅写 `BOARD.html` / `BOARD.md`，`:705` `mkdirSync`；**退出码 0**。
- **E7 读取面**：现有读取 `ship-it/board/gen-board.mjs:42`（board.css）、`:49`（board.json）、`:259`（meta.spec）、`:271`（docs/reviews）；C3 新增目标为固定字面路径（spec:131-134）。
- **E8 链接面**：`ship-it/board/gen-board.mjs:283-285` `relHref`、`:291`/`:349`/`:373` 链接渲染、`:521` 头部 spec；来源 4 类见 §3.6。
- **E9 残余 P2 未修**：`Select-String -Path ship-it/board/gen-board.mjs -Pattern "u003c|startsWith\(root"` → 0 命中；对照 `docs/reviews/2026-12-10-security.md:88-89`。
- **E10 启动时点状态**：`git rev-parse HEAD` → `47d401d`；`git status --porcelain` → 4 个未跟踪、0 个代码改动；spec 复用锚点 `ship-it/board/gen-board.mjs:501`/`:598`/`:521` 实测存在。
- **E11 范围外临时脚本**：`git check-ignore -v tmp/push_api.py` → `.gitignore:12:tmp/`；值形态扫描 0 命中；token 仅从环境变量读取（不复制值）。
- **spec 引用**：`spec:7`（draft）、`spec:4`（revision 1）、`spec:60`（安全增量声明）、`spec:64`（实现面）、`spec:95`（不改 board.css/锁）、`spec:122`（C2 链接）、`spec:131-134`（C3 只读文件）、`spec:159`（缺失显示「—」）、`spec:171`（生成逻辑）。

## 6. 只读声明

- 本会话只写 `docs/reviews/2026-12-11-security-start.md` 一个文件；未覆盖 `docs/reviews/2026-12-10-*` 与 `2026-12-11-*` 其他角色产物。
- 未改代码 / spec / 测试 / 看板 / ledger / CI / 任务树；未执行 git 写操作；未执行测试套件。
- 只运行只读命令：文件读取、`Select-String`、`git status` / `git log` / `git check-ignore`、`check_spec.py --print-sign-hash` 与 `--stage draft`。
- 报告不含凭据、token 值或生产数据；凭据面只写模式名、计数与 `path:line`。
- 结论只代表代码安全员审查意见，不替代用户验收、裁判员契约审计与 `check_spec.py` 机器校验。
