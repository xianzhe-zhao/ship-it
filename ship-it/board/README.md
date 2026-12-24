# ship-it 看板与决策台账

**纯新增能力，不改 9 步流程、不改任何现有闸门。**

三句话：

1. **唯一写入点是 `ledger.jsonl`**（只追加，一行一个事件）。
2. **`board.json` 不是手写的**，是 `derive(ledger + spec)` 的结果；手改会被幂等校验判红。
3. **`BOARD.html` 是产物**，每次重算；双击即开、零依赖、不联网。

## 多工作区（v8.0.2 C1–C8，#24）

多个 git worktree 同时推进时，**所有工作区写同一份 ledger**，事件带工作区标识，看板按工作区分组并给切换器。

| 概念 | 位置 | 说明 |
| --- | --- | --- |
| 数据根 | `git rev-parse --git-common-dir` 的父目录 | 主仓库根；所有工作区的 `emit` 都写这里 |
| 共享文件 | `<主仓库根>/docs/board/ledger.jsonl`、`config.json` | 事实源，跨工作区共享 |
| 本工作区视图 | `<当前工作区>/docs/board/board.json`、`BOARD.html` | 派生投影，**不共享**（共享会互相覆盖、A6 必误报） |
| 事件字段 | `workspace`（分支名）、`workspace_path`（相对主仓库根，主仓库为 `.`） | 非 git 环境不写这两个字段 |
| 分组输出 | `board.json` 的 `workspaces[]` / `meta.workspace_count` | 每项九键：name / path / spec / rounds / current / rings / stats / updated / artifacts |
| 顶层去视角 | v8.2.0 起 `board.json` 顶层**没有** `current` / `rings` / `conflicts`，`stats` / `gates` / `recent` 为全量，`meta` 只留位置无关六键 | 进度类数据全在 `workspaces[]` 每项；`schema` 为 3（legacy 为 2） |
| 产物与 checkout 无关 | v8.1.0 起不含 `current_workspace` 与 `meta.root`；v8.2.0 起顶层不再代言任何工作区 | 任一 checkout 派生的 `board.json` **逐字节相同**（B-101 的根治）；当前工作区由 `gen-board.mjs` 运行时从 `git rev-parse` 取 |
| 切换器 | 概览页顶部 `role="tablist"` | `workspaces[]` 长度 ≥2 才渲染，默认选中当前分支（不在名单时选第一项） |
| 锁 spec | `config.json` 的 `workspaces.<分支名>.spec` | 每个工作区各锁各的；顶层 `spec` 保留为 legacy 缺省 |
| 自包含夹具 | `config.json` 的 `isolated: true` | 该目录不参与共享（`board/example/` 用），数据根退回自身 |
| 跨进程锁 | 主仓库 `.git/ship-it-board.lock` | ledger 与 config 共用一把锁；`.git` 不可写时退回共享数据目录的 `.lock` |
| 合并语义 | `.gitattributes` 的 `docs/board/ledger.jsonl merge=union` | 多分支合并时两边追加都保留（普通合并会「选边」丢事件）；读取后按 `at` 稳定排序 |

**并发写**：`append_event` 把整行编码成 bytes 后一次 `os.write`（`O_APPEND`），行内不交错；写后回读在末 20 条内按字段定位自己的事件，定位不到退出码 1。行内事件通常 <4KB，单次 write 在 POSIX 与 Windows 上都不会被拆开。

**向后兼容**：非 git 目录、或 ledger 里一条 `workspace` 字段都没有时，`derive` 输出与 v8.0.4 逐字节一致（不含 `workspaces` / `meta.workspace_count`）。v8.1.0 起产物也不再含 `current_workspace` 与 `meta.root`。

```powershell
# 在主仓库与任意 worktree 各跑一次，两条事件写进同一个文件
python ship-it/board/ledger.py emit ring --id 3 --state done --elapsed 12m --root .
python ship-it/board/ledger.py status --root .     # 顶部列出各工作区当前步
python ship-it/board/ledger.py derive --root .     # 本工作区的 board.json
node ship-it/board/gen-board.mjs                   # 概览顶部出现工作区切换器
```

## 数据流

```
动作发生
   ├─ 主脑   → ledger.py emit ring|decision|block|backlog（开新一轮用 new-round）
   ├─ 闸门   → ledger.py emit gate（只允许 by=gate）
   ├─ 监察员 → ledger.py emit patrol|pause
   ├─ 裁判员 → ledger.py emit review
   └─ 测试员 → ledger.py emit test
                    │
                    ▼
        docs/board/ledger.jsonl   （只追加）
                    │ derive（读 ledger + spec front matter）
                    ▼
        docs/board/board.json     （派生快照，勿手改）
                    │ gen-board.mjs
                    ▼
        docs/board/BOARD.html     （人看） + BOARD.md（agent 读）
```

## 目录

```
project/
└── docs/board/
    ├── ledger.jsonl      唯一数据源（只追加）
    ├── config.json       可选：锁定当前 spec
    ├── board.json        派生结果（勿手改）
    ├── BOARD.html        看板（生成）
    └── BOARD.md          看板文本版（生成）
```

技能仓库里的 `board/` 放工具与样例：

```
ship-it/board/
├── ledger.py            emit / new-round / derive / status / config
├── gen-board.mjs        生成 HTML + Markdown（4 个视图；超阈值自动退化）
├── check_board.py       三层机器校验 + --protect-evidence 证据白名单
├── sync-hub.mjs         设计资产同步（按 hub manifest 校验 sha256 后原子写副本）
├── hub.json             hub 快照锁 {repo, ref, path, css_sha256, synced_at}
├── board.schema.json    派生结果的数据契约
├── DESIGN.md            视觉规范（tokens / 组件 / 禁止项）
├── README.md            本文件
└── example/             自测样例（含假 spec、假日志、真 ledger）
```

## 常用命令

```powershell
# 1 追加事件（每个动作一行）
python ship-it/board/ledger.py emit ring --id 3 --state done --gate "check_roles start" --elapsed 18m

# 2 派生 board.json
python ship-it/board/ledger.py derive

# 3 生成看板（省略参数时读当前目录 docs/board/board.json）
node ship-it/board/gen-board.mjs

# 4 机器校验（三层）
python ship-it/board/check_board.py --root .

# 5 锁定当前契约（可选，但多 spec 项目建议加）
python ship-it/board/ledger.py config --spec docs/specs/2026-12-04-x.md

# 6 开新一轮（v5.5.0 C1：round 事件 + 锁新 spec + derive 复位，一条命令）
python ship-it/board/ledger.py new-round --spec docs/specs/2026-12-05-y.md

# 7 清理前证据白名单（v5.5.0 C7：被 ledger 引用的文件不得删）
python ship-it/board/check_board.py --protect-evidence

# 8 参数含中文引号/括号时用 JSON 文件传参（v5.5.0 C8，免疫 shell 吃参）
python ship-it/board/ledger.py emit --args-file event.json

# 9 设计资产同步 / 校验（v5.5.0 C10：hub 快照+锁）
node ship-it/board/sync-hub.mjs --check   # 只校验：hub.json == 本地 board.css（联网可达时再对 manifest）
node ship-it/board/sync-hub.mjs           # 同步：拉 hub dist 资产，sha256 校验通过后原子替换

退出码口径（v6.0.1 C3）：同步模式网络失败 → 退出码 1（零文件改动）；`--check` 网络失败 → WARN + 本地一致性 PASS + 退出码 0。注意：`--check` 的本地 PASS ≠ 远程一致。

测试预算（v6.0.1 C8）：全量套件 `DEFAULT_MAX_SECONDS=360` 秒；超预算退出码 1（硬失败）。
```

**为什么要锁 spec**：不锁时 `derive` 取 `docs/specs/` 里文件名日期最大的一个；项目新加一份 spec，
同一条 ledger 就会派生出不同的看板，幂等校验（A6）误报「有人手改 board.json」。
`config --spec` 把当前契约写进 `docs/board/config.json`，此后选取稳定。配置只有一个字段，人也能手写：

```json
{ "spec": "docs/specs/2026-12-04-x.md", "pinned_at": "2026-12-04T10:00:00+08:00" }
```

`--root` / `--at` 写在子命令**前后都可以**：

```powershell
python ship-it/board/ledger.py --root . emit ring --id 1 --state done   # 也行
python ship-it/board/ledger.py emit ring --root . --id 1 --state done   # 也行
```

`status` 一行看全貌：

```powershell
python ship-it/board/ledger.py status
```

```
ship-it 看板状态（ledger status）
----------------------------------------------------------
项目    : homestay-card
spec    : docs/specs/2026-12-04-x.md  status=signed
现在在哪: Step 3 编码 + 自检  门禁=check_roles start(PENDING)
进度    : 2/9 步   事件 15 条   决策 2 条   门禁 5 次
----------------------------------------------------------
结论：看板数据可用
```

## 开新一轮（new-round，v5.5.0 C1）

同一块看板开新契约时**不要再手工连发 `ring pending`**（旧做法：事件灌水、易漏发、pending 语义被污染）。用：

```powershell
python ship-it/board/ledger.py new-round --spec docs/specs/<新spec>.md
```

一条命令做三件事：写一条 `round` 事件 → `config` 锁定新 spec → `derive` 复位。derive 见到轮界后：九环全归 `pending`（gate/elapsed/note 清空）、进度归零、环完成的门禁追溯只认轮界之后的事件；旧轮事件全部保留在时间线与列表里，全量可查。连续两次 new-round，两轮各自独立归零。无 round 事件的旧 ledger 整本视为第 1 轮，derive 输出与旧版逐字节一致（向后兼容有用例钉住）。

## 十一类事件

| 类型 | 谁写 | 关键参数 | 说明 |
| --- | --- | --- | --- |
| `ring` | 主脑 | `--id 1..9 --state done\|active\|fail\|stale\|concerns\|pending\|skip` | 环进度 |
| `gate` | **只能闸门脚本** | `--name --stage --step --exit --log` | `--step` 用于「完成有据」匹配 |
| `decision` | 用户 / 主脑 | `--id D-n --question --chosen --by user\|lead --evidence` | 决策台账 |
| `patrol` | 监察员 | `--round --members --abnormal` | 巡视记录 |
| `pause` | 监察员 | `--spec-before-revision --snapshot` | 暂停 |
| `review` | 裁判员 / 安全员 | `--role --stage --verdict PASS\|DEVIATION\|BLOCK --report` | 审查结论 |
| `test` | 测试员 | `--clauses --cases --pass --fail --skip --report` | 测试记录 |
| `block` | 主脑 | `--id K-n --desc --rounds` | 阻塞 |
| `backlog` | 主脑 | `--id B-n --desc --severity` | 待办 |
| `round` | 主脑 / 用户 | `--spec <路径>`（必须存在）`[--note]` | 开新一轮轮界；建议用 `new-round` 命令而非裸 emit |
| `role_dispatch` | 主脑 | `--role 前端开发\|后端开发 --scope --source --reason` | 开发角色派发留痕（v6.2.1 C3；`check_team_writes` 据此判实现写入时序） |

`--by` 决定权限：`gate` 必须是 `gate`；`ring`/`block`/`backlog`/`role_dispatch` 是 `lead`；`decision`/`round` 是 `user` 或 `lead`；`patrol`/`pause` 是 `auditor`；`review` 是 `referee`/`security`；`test` 是 `tester`。写错会被 `emit` 当场拒绝。

## 校验：三层

**A 层（ledger 事件流）**

| # | 规则 | 抓什么 |
| --- | --- | --- |
| A1 | 每条事件都有 `type` | 坏行 |
| A2 | 时间单调（追加序 = 时间序，按真实时刻比，混时区也准） | 事后补记 |
| A2b | **时区口径唯一**：`at` 必须是带显式 `+08:00` 的 ISO 8601；缺后缀 / 别的偏移 / 解析不了都判红 | 手改 ledger、绕过 `emit` 直写 |
| A3 | `gate` 必须 `by=gate` | agent 伪造闸门 |
| A4 | `ring` 标 done/concerns 之前必须有 `exit=0` 且 `--step` 匹配、时间不晚于它的 gate | 无证据的"完成" |
| A5 | `decision.evidence` 必须落在 `docs/specs/` 或 `docs/reviews/` 且存在 | 拿无关文件凑依据 |
| A6 | **幂等**：`derive(ledger) == 磁盘 board.json` | 有人手改看板 |

**B 层（派生结果）**

| # | 规则 |
| --- | --- |
| B1 | `meta` / `current` / `rings` 齐全 |
| B2 | `current.step` ∈ 1..9 |
| B3 | `rings` 的 id 从 1 连续 |
| B4 | 标 PASS 的门禁必须 `exit=0` |
| B5 | 门禁日志路径必须存在 |
| B6 | 决策必须有依据、`decided_by` ∈ user/agent |

外加 spec 联动（v6.1.0 C3）：状态区间（draft 1–2 / signed 3–6 / accepted 7–9）、`meta.status` 与 `spec.status` 一致、`sign_hash` 一致；不一致时报错并给出 `ledger.py derive && gen-board.mjs` 修复命令（不自动改 `board.json`）。

**C 层（样式与设计锁）**：裸颜色、4px 间距刻度、亮暗变量成对、字重 400/600、Tabs 无底色、
`.path` 用法、内联样式、可访问性基线、`design.lock.json` 指纹。默认**只告警不拦**，
`--strict-style` 才判红（规范化优先）。

退出码：**0 通过 / 1 不通过 / 2 找不到 ledger 与 board**。

`ledger.py status` 同样是闸门：算出冲突（spec 状态与步号不匹配、缺 `sign_hash`、
完成环没有门禁）时打印冲突项并**退出码 1**，不会再报「数据可用」。

## 看板五个视图

| 视图 | 读者 | 内容 |
| --- | --- | --- |
| 概览 | 你、主脑 | 48px 状态条（Step / 门禁 / 下一步）+ 三卡（进度 / 交付物·快速链接 / 记录量）/ 9 环 / 冲突横幅 / 事件时间线（最近在上，默认 5 条） |
| 任务树 | 你、主脑 | 9 环层级 + 权重 + 进度 / 定时摘要（15m、1h） |
| 契约 | 你、裁判员、安全员 | 决策台账（可按"我拍的板/agent 自主"筛选，默认最近 5 条，可展开全部）/ 交付物导航（概览与契约页签均有交付物入口）/ 暂停记录 |
| 测试 | 测试员 | 测试记录（默认最近 5 条，可展开全部）/ 门禁留痕（含退出码，日志可点击） |
| 监督 | 监察员 | 巡视轮次 / 审查结论 / 待办与阻塞 |

> v6.1.0 C9 / v6.3.0 C2：交付物**恰好六项**——契约 spec / 立项记录 / 方案分析 / 前端演示 / 测试报告 / 门禁日志（取 `gates[]` 最后一条，只渲染一行）；概览「交付物 · 快速链接」卡与契约页签「交付物」表都有入口，链接相对 `docs/board/`，新窗口打开（`target="_blank" rel="noopener"`）；缺失目标显示「还没有」且不生成死链。决策台账与门禁留痕的路径列同样可点击。

工具栏「导出 MD」链接指向同目录 `BOARD.md`；页面底部仍提供 `window.__boardExport()`，检查脚本可直接读机器值。

## 体积阈值与退化模式（v5.5.0 C2）

BOARD.html 内嵌看板数据（JSON + 渲染双份），体积随事件数线性增长。实测（2026-12-05，Node v24.22.1，合成事件 ring/gate 混合）：

| 事件数 | BOARD.html 字节 | 约 KB | 生成耗时 ms | 是否退化 |
|---|---|---|---|---|
| 130 | 82297 | 80 | 52 | 否 |
| 200 | 113932 | 111 | 49 | 否 |
| 500 | 248305 | 242 | 53 | 否 |
| 1000 | 142530 | 139 | 55 | 是 |

本仓库真实看板参照：158 条事件 → 149249 字节（146 KB；决策/门禁长文本比合成数据重）。

规则：预估产物（嵌入 JSON 字节 × 2.5 实测系数）超 `SIZE_LIMIT_KB=300` → 退化模式：时间线与各列表只嵌入/渲染最近 `EMBED_LIMIT=200` 条、长文本截断、嵌入 JSON 只留骨架字段 + recent 最近 200 条，页脚提示「更早 N 条未嵌入，全量见 docs/board/board.json」；`board.json` 始终全量（derive 不截断）。预估失准由实测兜底：构建完成后的 HTML 若仍超 300KB，自动以 `--degrade` 强制重建第二遍。不变式：任何事件数下 BOARD.html 单文件 ≤ 315KB（阈值 + 5%），由 `tests/test_board.py` SizeDegradeTest 守住。

## 设计资产与 hub（快照 + 锁，v5.5.0 C9/C10）

看板主题的设计资产真源在 hub 仓库 `xianzhe-zhao/living-styleguide`：`dist/board.css`（资产本体）+ `dist/manifest.json`（sha256 指纹清单）+ `projects/ship-it-board/DESIGN.md`（项目指针）。ship-it 是离线可用的 skill 仓库，按 issue #25 既定方案采用**快照 + 锁**而非直读：

- **本地副本**：`board.css` 与 hub `dist/board.css` 字节一致（sha256 锁定）。
- **快照锁**：`hub.json` 记 `{repo, ref, path, css_sha256, synced_at}`。
- **同步**：`node sync-hub.mjs` 拉 manifest → 校验 ref 与 sha256 → 原子写副本与锁；任何一步失败都零文件改动退出码 1。`--check` 只校验不写。
- **校验**：`check_board --strict-style` 的 S10 验三方指纹一致（hub.json == 本地 board.css == design.lock.json）；无 hub.json 的工具目录跳过此项。
- **拉取通道**：hub 为私有仓库时匿名 raw 返回 404，自动回退 `gh api`（本机 gh 凭据，contents API 单文件上限 1MB）；hub 公开发布后匿名 raw 优先。
- **改样式必须过设计评审**：hub 更新 dist 与 manifest → ship-it 跑 `sync-hub.mjs` → 同步更新 `design.lock.json`（design_version +1），否则 check_board 判红。

## 反例自测（改完必须跑）

自动化版本见 `tests/test_board.py`（`python -m unittest tests.test_board`）：

| 变异 | 期望 |
| --- | --- |
| 手改 `board.json` 的 `workspaces[0].current.step` | 红：A 幂等 |
| 手改 `board.json` 的 `meta.updated` | 红：A 幂等 |
| 给 `board.json` 加回顶层 `current` | 红：B 运行态字段（v8.2.0 起 schema 3 不允许） |
| 删掉某环的 gate 事件 | 红：A 完成有据 |
| 把 gate 的 `by` 改成 `lead` | 红：A 门禁来源（`emit` 当场就拒） |
| 把某条事件时间改早 | 红：A 时间倒序 |
| 写一条不能解析的 `at` | 红：A 时间格式 |
| 把决策依据改成 `README.md` | 红：A 依据不合规 |
| 把 spec 改成 `accepted`（看板停 Step 3） | 红：B 状态冲突 + 看板顶部红 Alert + `status` 退出码 1 |
| 新增一份 spec（未锁 spec） | 红：A 幂等，并提示去 `config --spec` 锁定 |

## 全套自测

```powershell
python -m unittest tests.test_board -v
python ship-it/board/check_board.py --root ship-it/board/example --strict-style
```

CI（`.github/workflows/ship-it-gates.yml`）两步都会跑：`check_board` 用 example 校验数据层，
`tests` 跑看板用例（无 node 时 gen-board 用例按 SKIP 计，退出码 2 仍算通过）。

## 端到端验证（2026-12-04 实跑）

在一个**全新空项目**里从零走了一遍：写 spec → 九类事件各 emit 一次 → derive → gen-board → check_board。

结果：**12 条事件、0 错误 / 0 警告、退出码 0**。

同时验证了三条拦截：

| 尝试 | 结果 |
| --- | --- |
| `emit gate --by lead`（agent 伪造闸门） | 被拒：`gate 事件只允许 by=gate` |
| `emit decision` 不带 `--evidence` | 被拒：`decision 必须带 evidence` |
| 事后补一条时间更早的 gate | 校验红：`时间倒序`（补记历史会被抓） |

## 已知限制

1. **不校验 spec 内部结构**（条款/核销/验收）——那是 `check_spec.py` 的事。
2. **不校验核销表真实性**——那是 `check_roles.py` / `check_spec --stage verify` 的事。
3. `board.json` 与 `ledger.jsonl` 都容忍 UTF-8 BOM（PowerShell `Out-File -Encoding utf8` 会写 BOM）。
4. `meta.project` 是显示名，取自目录，不参与幂等比对；`meta.spec` 存相对路径，换机器不误报。
5. 事件顺序即时间顺序：**补记历史会被 A2 判红**，这是有意的。
6. **Windows 落门禁日志别用 PowerShell 的 `*>`**：会写成 UTF-16，git 认成二进制文件。用 `| Out-File -Encoding utf8NoBOM`，或让脚本自己 `write_text(..., encoding="utf-8")`。
7. **时间只有北京时间一个口径（+08:00）**：`emit` 会把 `--at` 归一（`Z` / `±HH:MM` / 无时区都行，无时区按北京时间理解），解析不了直接拒写；`check_board` 发现非 `+08:00` 的事件判红；`BOARD.html` 渲染时显式 +8 小时，与浏览器时区无关。
8. **PowerShell 下 emit 参数含中文引号/括号/反引号时一律用 `--args-file`**（v5.5.0 C8）：shell 会吃掉或截断这些字符，事件曾静默写不进 ledger（issue #47 两次实测）。`--args-file <json>` 以 JSON 单对象承载全部事件字段（键名与事件字段同名），彻底绕开 shell；与命令行参数冲突时以文件为准并打 WARN；emit 成功后一律回读打印 `at/type/id`，当场可核对。

## 暂未做

- 看板嵌进 DSH（要动插件，按约定先不做）。

已做完的（原先列在这里）：SKILL.md 各环退出闸门加 `check_board.py`、每环「先更新看板再汇报」
写成硬规则——v5.4.x 已落进 `SKILL.md` 的「看板」节。
