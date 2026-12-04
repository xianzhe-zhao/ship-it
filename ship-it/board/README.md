# ship-it 看板与决策台账

**纯新增能力，不改 9 步流程、不改任何现有闸门。**

三句话：

1. **唯一写入点是 `ledger.jsonl`**（只追加，一行一个事件）。
2. **`board.json` 不是手写的**，是 `derive(ledger + spec)` 的结果；手改会被幂等校验判红。
3. **`BOARD.html` 是产物**，每次重算；双击即开、零依赖、不联网。

## 数据流

```
动作发生
   ├─ 主脑   → ledger.py emit ring|decision|block|backlog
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
├── ledger.py            emit / derive / status
├── gen-board.mjs        生成 HTML + Markdown（4 个视图）
├── check_board.py       双层机器校验
├── board.schema.json    派生结果的数据契约
├── DESIGN.md            视觉规范（tokens / 组件 / 禁止项）
├── README.md            本文件
└── example/             自测样例（含假 spec、假日志、真 ledger）
```

## 五条命令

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
```

**为什么要锁 spec**：不锁时 `derive` 取 `docs/specs/` 里文件名最新的一个；项目新加一份 spec，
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

## 九类事件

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

`--by` 决定权限：`gate` 必须是 `gate`；`ring`/`block`/`backlog` 是 `lead`；`decision` 是 `user` 或 `lead`；`patrol`/`pause` 是 `auditor`；`review` 是 `referee`/`security`；`test` 是 `tester`。写错会被 `emit` 当场拒绝。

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

外加 spec 联动：状态区间（draft 1–2 / signed 3–6 / accepted 7–9）与 `sign_hash` 一致。

**C 层（样式与设计锁）**：裸颜色、4px 间距刻度、亮暗变量成对、字重 400/600、Tabs 无底色、
`.path` 用法、内联样式、可访问性基线、`design.lock.json` 指纹。默认**只告警不拦**，
`--strict-style` 才判红（规范化优先）。

退出码：**0 通过 / 1 不通过 / 2 找不到 ledger 与 board**。

`ledger.py status` 同样是闸门：算出冲突（spec 状态与步号不匹配、缺 `sign_hash`、
完成环没有门禁）时打印冲突项并**退出码 1**，不会再报「数据可用」。

## 看板四个视图

| 视图 | 读者 | 内容 |
| --- | --- | --- |
| 概览 | 你、主脑 | 现在在哪 / 9 环 / 冲突横幅 / 事件时间线 |
| 契约 | 你、裁判员、安全员 | 决策台账（可按"我拍的板/agent 自主"筛选）/ 暂停记录 |
| 测试 | 测试员 | 测试记录 / 门禁留痕（含退出码） |
| 监督 | 监察员 | 巡视轮次 / 审查结论 / 待办与阻塞 |

底部提供 `window.__boardExport()`，检查脚本可直接读机器值。

## 反例自测（改完必须跑）

自动化版本见 `tests/test_board.py`（23 条，`python -m unittest tests.test_board`）：

| 变异 | 期望 |
| --- | --- |
| 手改 `board.json` 的 `current.step` | 红：A 幂等 |
| 删掉某环的 gate 事件 | 红：A 完成有据 |
| 把 gate 的 `by` 改成 `lead` | 红：A 门禁来源（`emit` 当场就拒） |
| 把某条事件时间改早 | 红：A 时间倒序 |
| 写一条不能解析的 `at` | 红：A 时间格式 |
| 把决策依据改成 `README.md` | 红：A 依据不合规 |
| 把 spec 改成 `accepted`（看板停 Step 3） | 红：B 状态冲突 + 看板顶部红 Alert + `status` 退出码 1 |
| 新增一份 spec（未锁 spec） | 红：A 幂等，并提示去 `config --spec` 锁定 |

## 全套自测

```powershell
python -m unittest tests.test_board -v          # 23 条，约 15 秒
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

## 暂未做

- 看板嵌进 DSH（要动插件，按约定先不做）。

已做完的（原先列在这里）：SKILL.md 各环退出闸门加 `check_board.py`、每环「先更新看板再汇报」
写成硬规则——v5.4.x 已落进 `SKILL.md` 的「看板」节。
