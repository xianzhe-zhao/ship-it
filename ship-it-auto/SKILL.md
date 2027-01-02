---
name: ship-it-auto
description: 全自动迭代模式（ship-it 的 auto 版）：从 GitHub issue 队列取任务，自动走 Discovery → 立项 → 9 步执行 → 代理签约/验收 → 合并授权 → post-merge 闭环。用户只在「签约」「验收」两个闸门处说两个字（或授权 auto 后代签）。人工模式请用 ship-it。
version: 8.8.0
---

# ship-it-auto（全自动迭代 · 装配图）

> **本 skill 不改 `ship-it/SKILL.md` 任何一行。** 9 步流程的唯一权威定义在 `ship-it`，本文件只做三件事：① 补 Discovery（立项前）；② 把代理闸门接进 9 步；③ 定义合并授权与 post-merge 闭环。

## 何时使用

- 用户说「自动修 issue」「跑 auto 模式」「按队列自己干」
- 有多个 issue 待处理，希望 AI 自己挑、自己修、自己验
- **不适用**：单个 issue 的人工流程（用 `ship-it`）

## 与 ship-it 的分工

| 环节 | ship-it（人工） | ship-it-auto（本 skill） |
|---|---|---|
| Step 1 需求分析 | 主脑直接问用户 | **Discovery 模式**（21 项清单 + 11 轮对话） |
| 立项 | 无此环节 | **自动立项**（Discovery 21 项全过后自动创建/认领 issue，不需用户输入） |
| Step 2 签约 | 用户说「签约」 | 签约代理（`agent-proxy`）+ `--auto` |
| Step 3–5 | 同 ship-it | 同 ship-it（**引用，不复制**） |
| Step 6 验收 | 用户说「验收」 | 验收代理（`agent-proxy`）+ `--auto` |
| Step 7 PR | 同 ship-it | 同 ship-it |
| Step 8 合并 | **用户点按钮** | 按 `merge_authority`（见下） |
| post-merge | 无此环节 | **CI 红 → 建 issue → 修 → 再合并**（最多 3 轮） |

---

## 一、Discovery 模式（立项前）

> 详细清单、11 轮对话节奏、Prompt Spec 六字段：见 [`references/discovery.md`](references/discovery.md)。

### 三条铁律

1. **21 项必须全过**——任一项没覆盖，主脑不得进入立项（但也不提示用户，而是继续补齐 Discovery）
2. **教育式追问**——性能/安全/算法复杂度这类项，用户可能不了解：先解释、再给选项、最后给推荐（带理由）
3. **产出立项包**——`docs/discovery/<date>-<slug>.md`（22 节模板见 references）

### 立项包必须写结论的节

以下四节**不能写「待定」**：

- 第 3 节 终态效果（上线后是什么画面、什么算做成、什么算失败）
- 第 11 节 性能（响应/吞吐/内存上限；数据涨 10 倍还成立吗）
- 第 12 节 安全（认证/授权/输入校验/数据泄露面）
- 第 13 节 数据与兼容性（schema 变更/迁移/回滚）

### 自动立项（v8.10.0 起，取消人工闸门）

**Discovery 的 21 项全过后，主脑自动立项，不需用户说「立项」。**

| 项 | 做法 |
|---|---|
| 创建 issue | `gh issue create`，标题含 `[P<n>]`，正文用立项包第 1–22 节 |
| 认领已有 issue | 若队列里已有对应 issue，`gh issue edit` 补全立项包摘要 + 打 `priority:*` 标签 |
| 记录 | 立项包落 `docs/discovery/<date>-<slug>.md`，入 git |
| 汇报 | 在下一轮汇报里一句话说明「已立项 #N：<标题>」 |

**为什么取消**：立项是「决定做什么」。auto 模式的价值就是「用户只看结果」——让用户在每个 issue 开始前说两个字，等于把队列驱动退化成人工驱动。

**风险与补偿**：agent 可能选错 issue 或理解错需求。补偿手段是 **Discovery 21 项 + 立项包留档**——选错了有据可查、可回溯。用户仍可在汇报里叫停。

**唯一例外**：`delivery_target: merge` 的 issue 若涉及**破坏性变更**（DB schema / API 不兼容），仍须用户确认——这不是立项闸门，是安全阀。

### 交付目标（逐 issue 标）

| 目标 | 做到哪一步算完成 | 适用 |
|---|---|---|
| `local` | worktree 改完 + 测试通过 + 出对比报告，**不提交** | 试验性改动 |
| `pr` | 提交 PR + CI 绿，**停在等用户点合并** | 需要审、风险较高 |
| `merge` | PR + 自动合并 + post-merge CI 全绿 | 低风险、改动面小 |

**默认 `pr`**。同一立项里可以混，逐 issue 标。

---

## 二、9 步执行（引用 ship-it，不复制）

**本 skill 不重复定义 9 步。** 每步的定义、产出物、闸门，一律以 [`ship-it/SKILL.md`](../ship-it/SKILL.md) 为准：

- Step 1 需求分析 → `ship-it/SKILL.md` 的「Step 1」节
- Step 2 方案自审 + spec 落盘 → 「Step 2」节
- Step 3 编码 + 自检 → 「Step 3」节
- Step 4 测试 → 「Step 4」节
- Step 5 契约核销表 → 「Step 5」节
- Step 6 用户验收 → 「Step 6」节（本 skill 用**代理验收**，见下）
- Step 7 版本号 + PR → 「Step 7」节
- Step 8 合并后发布 → 「Step 8」节
- Step 9 清理 + 记录 → 「Step 9」节

**唯一差异**：Step 1 的输入来自 Discovery 的立项包（`prompt_source: discovery`），Step 6 的验收由代理执行。

### 队列驱动

```bash
python ship-it/scripts/issue_loop.py sync --repo <owner/name>   # 拉 GitHub issue
python ship-it/scripts/issue_loop.py next                        # 取最高分
python ship-it/scripts/issue_loop.py mark --issue N --state done --round R
```

优先级算法见 `issue_loop.py` 的 docstring。

---

## 三、代理闸门（签约 / 验收）

### 前置：三层授权

auto 模式放宽了「用户亲自确认」这条硬规则。必须用**三层补偿**：

| 层 | 判据 | 谁提供 |
|---|---|---|
| **项目级** | `docs/issue-loop/authorization.md` 存在 | 用户手动创建（agent 不得自建） |
| **本轮级** | spec 的 `auto_authorized: true` | 每个 spec 显式声明 |
| **角色级** | 签约代理 ≠ 执行者 ≠ 验收代理 | `check_roles --auto` 校验 |

**`auto_mode_enabled()` 要求前两层都满足**——只靠项目级授权会放行不该走 auto 的 spec；只靠 spec 声明谁都能写一行绕过。

### spec front matter（仅 auto 模式）

```yaml
status: signed
sign_actor: agent-proxy
sign_proxy_agent: clarifier-1
sign_proxy_report: docs/reviews/<date>-sign-<issue>.md
sign_proxy_basis: docs/issue-loop/authorization.md
sign_quote: 签约
sign_hash: ...
auto_authorized: true

status: accepted
accept_actor: agent-proxy
accept_proxy_agent: verifier-1
accept_proxy_report: docs/reviews/<date>-accept-<issue>.md
accept_quote: 验收
accept_commit: ...
```

### 闸门命令

```bash
python ship-it/scripts/check_spec.py <spec> --stage spec --auto
python ship-it/scripts/check_roles.py --date <date> --stage verify --spec <spec> --auto
python ship-it/scripts/check_spec.py <spec> --stage accept --auto
```

**不带 `--auto` 时行为完全不变**——人工模式（`ship-it`）不受影响。

### 代理报告必须逐条核对

**不能只写「全部通过」。** 代理报告必须：

- 逐条列出 C 条款 → 用例名 → 结果
- 每条附可追溯证据（`path:line` 或「命令 + 退出码」）
- 不确定的项标 `UNVERIFIED` 而不是猜

### 异常停止

| 触发 | 动作 |
|---|---|
| Step 4 测试失败 | 建 issue（附失败用例 + 日志），标 `auto-failed`，转下一 issue |
| Step 5 核销缺条款 | 建 issue，停 |
| Step 6 代理验收 FAIL | 建 issue，停，不合并 |
| CI 红 | 建 issue，停 |
| 同一 issue 连续失败 3 次 | 标 `needs-human`，从队列移除，通知用户 |
| 单轮改动文件 > `max_files_per_merge` | 停，等用户确认 |
| 合并后健康检查失败 | 自动 `git revert`，建 issue，停 |

---

## 四、合并授权

### 两档

| `merge_authority` | 行为 | 前置条件 |
|---|---|---|
| `manual`（默认） | PR 创建即停，**用户点合并** | 无 |
| `auto` | 满足全部条件后自动合并 | 见下七道阀 |

### `auto` 的七道阀（全部满足才合并）

1. `docs/issue-loop/authorization.md` 存在且含 `merge_authority: auto`
2. spec 的 `auto_authorized: true`
3. `check_spec --stage accept --auto` 退出码 0
4. `check_roles --stage accept --auto` 退出码 0
5. CI 全绿（`gh pr checks` 全部 success）
6. 代理验收报告存在且结论 PASS
7. PR 正文含「回滚方式」节

**任一不满足 → 停在 PR，等用户点。**

### 硬约束（不可绕过）

> 🔴 **`AGENTS.md:22` 是项目级硬规则**：人工模式下「合并按钮只由用户点击」。
>
> 本 skill 的 `merge_authority: auto` 是**用户已授权的例外**（2026-12-31 用户亲自修改了 `AGENTS.md:22` 与 `ship-it/SKILL.md:21`）。
>
> **例外只在本 skill 的七道阀全部满足时生效**——任一不满足，仍停在 PR 等用户点。
>
> **agent 仍不得自行修改 `AGENTS.md`**：授权文件的 `merge_authority: auto` 是用户的声明，agent 只能读、不能写。

---

## 五、post-merge 闭环

### 触发条件

合并后 CI 红 / 健康检查失败 / 用户反馈问题。

### 流程（最多 3 轮）

```
合并 → CI 红
  ↓
建 issue：标题 `[auto-fix] <原 issue 标题>`，正文附失败日志与用例名
  ↓
下一轮队列自动取到它（优先级继承原 issue）
  ↓
修 → 9 步 → 合并
  ↓
仍红？→ 第 2 轮
  ↓
3 轮仍红 → 标 needs-human，通知用户，停止自动修
```

### 硬约束

- **每次 auto-fix 都建新 issue**，不在原 issue 上打补丁——保证可追溯
- **3 轮上限**是硬的——超过说明根因没找到，继续自动修只会浪费
- 自动 `git revert` 只在「合并后健康检查失败」时触发，且必须建 issue 记录

---

## 六、已知限制

### issue 73：`spec_hash` 匹配失效（**影响同日多轮**）

`check_roles.py` 的 4 个调用点传 `spec.get("hash")`，但 `load_spec()` 只返回 `body_hash`——**恒为 `None`**。

**后果**：B-121（v8.4.0）的「按 `spec_hash` 精确匹配报告」**从未生效**，退化到 mtime 兜底。

**对 auto 的影响**：auto 会连续跑很多 issue，**同日多轮是常态**。mtime 兜底在跑得快时会读错轮次的报告（referee/security/auditor 的报告可能来自上一轮）。

**在 issue 73 修复前，auto 模式建议一天只跑一轮。**

**修复方式**：4 处 `spec.get("hash")` → `spec.get("body_hash")`，并加「接线测试」断言传的不是 `None`。

### 其他

- `run_suite --jobs 4` 在 `WorkspaceCase` 上死锁（B-115）——**必须 `--jobs 1`**
- `test_board` / `test_process_gates` 全量各需 20 分钟

---

## 七、与 ship-it 的契约关系

| 项 | 约定 |
|---|---|
| `ship-it/SKILL.md` | **一字不改**（本 skill 的硬约束） |
| 9 步定义 | 唯一权威在 `ship-it`，本 skill 只引用 |
| 人工模式 | 完全不受本 skill 影响 |
| 脚本 | 共用 `ship-it/scripts/` 下的全部脚本，不复制 |

---

## 八、快速开始

```bash
# 1. 用户创建授权文件（agent 不得自建）
#    docs/issue-loop/authorization.md 内容示例：
#      merge_authority: manual
#      授权日期: 2026-12-31
#      授权范围: 队列中的 P0/P1 issue

# 2. 同步队列
python ship-it/scripts/issue_loop.py sync --repo owner/name

# 3. 取一个
python ship-it/scripts/issue_loop.py next

# 4. 走 Discovery（21 项全过后自动立项）

# 5. 走 9 步（Step 6 用代理验收，带 --auto）

# 6. 按 merge_authority 决定是否自动合并
```
