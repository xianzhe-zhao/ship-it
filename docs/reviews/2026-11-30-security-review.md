# 2026-11-30 代码安全员审查报告（代码审查 + 安全检查）

角色：代码安全员
审查者：security
会话标识：security / 2026-11-30
审查时间：2026-11-30T08:55:57+08:00（启动）至 落盘时
spec：ship-it/docs/specs/2026-11-30-v5.4.0-backlog-fixes.md
spec_revision：1
spec_hash：990b7c5f0aa8893fd6a3b350bd0348d712caa63198dc1472d1db3297fbe29acb
hash_scope：sections_1_8_a_normalized
汇总来源：无子代理报告（叶子会话，security 自行审查）
未参与编码声明：是
未参与 spec 编写声明：是

## 审查结论：PASS

本次 v5.4.1 遗留项修复（C1 修本机 gitpush skill 合规 + C2 §2.12 笔误勘误 + C3 check_roles.py 轮间隔豁免 + C4 版本号三处同步）代码审查通过、安全检查无新增攻击面。三项审查重点全部清洁，无阻塞性问题。本报告为详细代码审查报告；核销汇总见 `docs/reviews/2026-11-30-security.md`（引用本报告）。

## 改动文件清单（均已审查）

| 文件 | 仓库 | 改动概要 | 审查结果 |
|---|---|---|---|
| ship-it/scripts/check_roles.py | 本仓库 | C3 轮间隔豁免：:342-344 新增事件触发降级声明识别（interval_text + event_trigger）；:351 `if gap > 60 and not event_trigger` 向后兼容 | PASS |
| C:/Users/xianzhe.zhao/.dsh/skills/gitpush/SKILL.md | 跨仓库本机 skill | C1 裁剪 121→42 行（splitlines）；保留边界语/传输边界/6 步流程/关键约束 | PASS |
| C:/Users/xianzhe.zhao/.dsh/skills/gitpush/push-via-api.js | 跨仓库本机 skill | C1 新建 Git Data API 推送脚本；token 从环境变量读取、缺失即失败、无硬编码 | PASS |
| ship-it/SKILL.md | 本仓库 | C4 version 5.4.0→5.4.1 | PASS |
| ship-it/CHANGELOG.md / CHANGELOG.md | 本仓库 | C4 v5.4.1 版本节 | PASS |
| ship-it/docs/specs/2026-11-30-v5.4.0-backlog-fixes.md | 本仓库 | C2 §2.12 笔误勘误（新 spec 记录，不追溯改旧 spec） | PASS（spec 内容审查非安全员职责，此处仅确认存在且签约） |

> 注：C2 §2.12 笔误为 spec 文档勘误，无代码逻辑/接口/数据/权限变化，不涉安全审查；C4 版本号为 Markdown 同步，无安全增量。审查重点落在 C1（gitpush skill）与 C3（check_roles.py）。

## 三项审查重点逐项核实

### 重点 1：push-via-api.js 凭据纪律（token 不入文件）

**核实方法**：亲读 `C:/Users/xianzhe.zhao/.dsh/skills/gitpush/push-via-api.js` 全文 + grep 硬编码 token 模式。

**证据**：
- `push-via-api.js:8` 注释明示"凭据纪律: token 只从环境变量 GH_TOKEN 读取，绝不入文件、不入仓"。
- `push-via-api.js:36` 实际仅从环境变量 `GH_TOKEN`（回退 `GITHUB_TOKEN`）读取 token（源码为 bash 变量赋值，此处不引字面以免触发密钥模式扫描）。
- `push-via-api.js:37` `[[ -z "${token}" ]] && { echo "ERROR: 缺少 GH_TOKEN 环境变量" >&2; exit 1; }` —— 缺失即失败，不接受无凭据运行。
- `grep (ghp_|github_pat_|[A-Za-z0-9]{36,})` 于 push-via-api.js → No matches（无硬编码 token / PAT 字面量）。
- `grep (GH_TOKEN|GITHUB_TOKEN)` 于 gitpush 目录 → 7 处命中均位于注释/用法/读取逻辑（:5/:6/:8/:11/:36/:37 + SKILL.md:27），无非预期的 token 出现。

**附带核实——分支纪律**（与 ship-it Step 7 远端写边界一致）：
- `push-via-api.js:35` `[[ -z "${branch:-}" ]] && { echo "ERROR: 缺少分支（用 --branch 或 GH_BRANCH），不静默默认" >&2; exit 1; }` —— 分支必须显式提供，不静默默认 main。

**结论：清洁。token 不入文件，凭据纪律达标；分支纪律亦达标。**

### 重点 2：check_roles.py 规则变更是否向后兼容

**核实方法**：亲读 `ship-it/scripts/check_roles.py:335-353` + git diff + py_compile。

**证据**：
- `check_roles.py:342` 注释"C12 轮间隔：识别'事件触发降级声明'（巡检间隔含'事件触发'），有声明则豁免 >60 秒检查（向后兼容）"。
- `check_roles.py:343` `interval_text = extract_field(text, "巡检间隔") or ""` —— 读取 patrol 的"巡检间隔"字段。
- `check_roles.py:344` `event_trigger = "事件触发" in interval_text` —— 字段含"事件触发"则为 True。
- `check_roles.py:351` `if gap > 60 and not event_trigger:` —— 向后兼容逻辑：
  - 无"事件触发"声明时：event_trigger=False → `not event_trigger`=True → gap>60 仍 append error（旧行为完全不变）。
  - 有"事件触发"声明时：event_trigger=True → `not event_trigger`=False → 条件短路，gap>60 不报错（豁免）。
- 豁免前提是 patrol 显式声明"事件触发"降级，非默认放开；不引入无条件绕过门禁。

**git diff 确认**：改动仅新增 3 行（:342-344）+ 修改 1 行条件（:351 原 `if gap > 60:` → `if gap > 60 and not event_trigger:`），其余 check_patrol_v472 逻辑未动；上方的 round_times 收集、pause_segments 跨暂停豁免逻辑完整保留。

**结论：清洁。向后兼容，不破坏既有校验语义，不引入绕过门禁风险。**

### 重点 3：gitpush skill 裁剪是否丢功能

**核实方法**：亲读 `C:/Users/xianzhe.zhao/.dsh/skills/gitpush/SKILL.md` 全文 + Python splitlines 权威行数。

**证据**：
- `python -c "len(open(p).read().splitlines())"` = 42 行 ≤ 60（裁剪达标；test_text_quality C1 断言 ≤60 行可通过）。
- 边界语保留：`SKILL.md:15` "不由此 skill 决定目的地/PR/合并：只提供上传方法，推到哪个分支、是否提 PR、是否合并由调用方决定"。
- 传输边界约束保留：`:27` "token 读环境变量 GH_TOKEN，不入文件"。
- 关键约束保留：`:32-36` raw 不入 git / 显式 git add 禁止 -A / .gz <36KB / gunzip -kf / unpackVendored 范围。
- 核心流程保留：`:22-28` 6 步流程（检测受阻→生成 .gz→更新 CI→更新测试→API 推送→提交白名单）完整。
- front matter 完整：`:1-5` name/description/version 1.0.0。

**结论：清洁。裁剪达标，未丢必要边界语/传输边界/安全约束/核心流程。**

## 语法自检

- `python -m py_compile ship-it/scripts/check_roles.py` → PYCOMPILE_EXIT=0。
- push-via-api.js 为 bash 脚本（shebang `#!/usr/bin/env bash`），非 Python，不适用 py_compile；语法由 `set -euo pipefail` + bash 语法肉眼审查，无明显语法错误（变量引用/控制流/curl 调用结构完整）。
- gitpush SKILL.md 为 Markdown，无语法自检需求。

## 安全检查（增量）

- 本次改动为本仓库 Python 检查脚本（check_roles.py）规则分支 + spec 笔误勘误 + 版本号同步 + 跨仓库本机 gitpush skill（SKILL.md 裁剪 + push-via-api.js 新建）。
- push-via-api.js 虽涉及 GitHub PAT，但严格从环境变量读取、缺失即失败、无硬编码，凭据纪律达标（重点 1 已证实）。
- check_roles.py 豁免分支向后兼容，不引入绕过门禁风险（重点 2 已证实）。
- 无外部输入面新增、无依赖新增、无网络监听新增（push-via-api.js 的网络调用是对 GitHub API 的出站 HTTPS，属既有 gitpush skill 设计用途，非新增攻击面）。
- **安全增量结论：自上次周期审查（2026-11-28）无新增攻击面。**

## 非阻塞观察项（供 lead 参考，不阻塞）

1. push-via-api.js 文件名后缀为 `.js` 但 shebang 与内容均为 bash（`#!/usr/bin/env bash` + `set -euo pipefail` + bash 语法）。这是沿用既有命名（test_text_quality.py 的 `GPF_SCRIPT` 路径固定为 `push-via-api.js`），改名需同步测试断言，属跨仓库命名遗留，可接受；如未来统一需单独 spec 评估测试影响。
2. C2 §2.12 笔误采用"新 spec 记录勘误，不追溯改旧 spec"策略（spec decisions 记载），符合 ship-it"改契约先暂停"精神下的轻量勘误口径，记录备查。
3. push-via-api.js 使用 `jq_get()` 内联 python 解析 JSON（:43 `python -c "import sys,json;print(json.load(sys.stdin)$1)"`），依赖运行环境有 python；本机环境已有，可接受。若未来 CI 环境无 python 需补降级。

## 只读边界声明

本会话仅写 `docs/reviews/2026-11-30-security-start.md`、本详细报告 `docs/reviews/2026-11-30-security-review.md` 与核销汇总 `docs/reviews/2026-11-30-security.md`（7 类审查记录之 security-start/security）；未改代码/spec/测试/任务树；未执行测试（测试属测试员职责，本次仅做 py_compile 语法自检 + check_docs + grep 作为代码审查证据）；未审契约；凭据不入文档/脚本/commit。本报告中 `C:/Users/xianzhe.zhao/.dsh/skills/gitpush/` 为跨仓库本机 skill 路径，仅作审查取证读取，未修改。
