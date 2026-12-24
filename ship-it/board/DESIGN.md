# 看板设计规范（DESIGN.md）

> 主题：**Ant Design**（对齐 https://ant.design 的 Design Token 与组件规范）
> 本文件是 `gen-board.mjs` 的视觉契约。改样式先改这里，再改模板；模板里禁止裸值。

---

## 1 三层结构

```
Token（唯一数值来源）→ 组件规则（Steps / Tag / Alert / Card / Table / Tabs）→ 页面（4 个视图）
```

**硬规则**：模板里只允许 `var(--token)`；颜色、间距、字号、圆角一律走 token。

---

## 2 颜色：Ant 的语义分层

### 2.1 品牌与状态

| Token | 值 | 用途 |
| --- | --- | --- |
| `--color-primary` | `#1677ff` | 唯一主动作、链接、激活态、进度条 |
| `--color-success` | `#52c41a` | 通过、完成 |
| `--color-warning` | `#faad14` | 保留、待重验 |
| `--color-error` | `#ff4d4f` | 未过、冲突、不可逆 |

> Ant 的规范原话：`primary` 留给「每屏唯一最重要的动作」，预置色板（blue…lime）只用于标签与图表，功能状态用 success/warning/error/info。

### 2.2 三层表面（不靠颜色区分浮层，靠阴影）

| Token | 值 | 用途 |
| --- | --- | --- |
| `--bg-layout` | `#f5f5f5` | 页面底 |
| `--bg-container` | `#ffffff` | 卡片、面板、表格 |
| `--bg-elevated` | `#ffffff` | 弹层（与容器同色，靠阴影区分） |

### 2.3 文字四档（Ant 用透明度，静态导出取合成值）

| Token | 值 | 原名 | 用途 |
| --- | --- | --- | --- |
| `--text` | `#1f1f1f` | 0.88 | 正文、标题 |
| `--text-2` | `#595959` | 0.65 | 次要说明、表头辅助 |
| `--text-3` | `#8c8c8c` | 0.45 | 占位、时间、弱信息 |
| `--text-4` | `#bfbfbf` | 0.25 | 禁用 |

### 2.4 边框与状态浅底

| Token | 值 | 用途 |
| --- | --- | --- |
| `--border` | `#d9d9d9` | 控件描边（outline） |
| `--border-2` | `#f0f0f0` | 卡片/表格分隔线（outline-variant） |
| `--blue-bg / border / text` | `#e6f4ff` / `#91caff` / `#0958d9` | 蓝色标签、选中项 |
| `--green-bg / border / text` | `#f6ffed` / `#b7eb8f` / `#389e0d` | 通过 |
| `--gold-bg / border / text` | `#fffbe6` / `#ffe58f` / `#d48806` | 警告 |
| `--red-bg / border / text` | `#fff1f0` / `#ffa39e` / `#cf1322` | 失败 |

### 2.5 暗色

暗色不是反色，逐 token 重定义：`bg-layout #000`、`bg-container #141414`、`text #d9d9d9`、`border #424242`、`border-2 #303030`，状态浅底换成 Ant 的暗色对应值（如 green `#162312` / `#274916` / `#6abe39`）。

**亮暗两套的变量名集合必须完全相等。**

---

## 3 排版

| Token | 值 | 用途 |
| --- | --- | --- |
| `--fs-md` | `14px` | 正文基准（Ant 用 14 不用 16） |
| `--lh` | `22px` | 正文行高 |
| `--fs-sm` | `13px` | 表格正文、代码 |
| `--fs-xs` | `12px` | 标签、元信息、表头辅助 |
| `--fs-lg` | `16px` | 区块标题 |
| `--fs-xl` | `20px` | 页面标题 |
| `--fs-2xl` | `24px` | 首屏大数字 |

- **只用两个字重**：400（正文、控件、标签）与 600（标题、表头、关键数字）。不用 700+，不用斜体。
- 字体栈：`-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, 'Noto Sans'`。
- 等宽：`SFMono-Regular, Consolas, 'Liberation Mono', Menlo, Courier`。

---

## 4 间距与圆角

| 间距 token | 值 | 圆角 token | 值 | 用于 |
| --- | --- | --- | --- | --- |
| `--sp-1` | 4 | `--radius-xs` | 2 | 细节对齐 |
| `--sp-2` | 8 | `--radius-tag` | 4 | 标签、代码块 |
| `--sp-3` | 12 | `--radius` | 6 | 控件（按钮、选项） |
| `--sp-4` | 16 | `--radius-lg` | 8 | 卡片、弹层 |
| `--sp-5` | 24 | `--radius-pill` | 9999 | 圆点、状态点 |
| `--sp-6` | 32 | — | — | 区块间距 |
| `--sp-7` | 48 | — | — | 页脚 |

卡片内边距 **24px**；相邻控件间距 **16px**。

---

## 5 组件规则（从 Ant 抄来的六条）

### 5.1 Steps（环进度）

- **圆形序号**，不是左色条：24px 圆，1px 描边，序号居中。
- 四种状态：`finish`（绿底绿边 + ✓）、`process`（蓝底白字 + ▶）、`error`（红底红边 + ✕）、`wait`（灰边灰字 = 序号）。
- 标题 14/600；描述 12px/#595959；当前步加「当前」蓝标签。
- 一行 grid 铺开（`minmax(210px, 1fr)`），窄屏自动换行。

### 5.2 Tabs（四个视图）

- **激活态 = 主色文字 + 2px 主色下划线，无背景填充**（Ant 明确禁止给 tab 加背景）。
- 非激活 = `--text-2`；hover 变主色。
- 底边与 header 的分隔线共用一条。

### 5.3 Alert（看板冲突）

- 浅红底 `#fff1f0` + 1px `#ffa39e` 边框 + 8px 圆角，padding `8px 12px`。
- **图标 + 标题 + 列表 + 下一步动作**；文字用正常色 `#1f1f1f`，不用低对比的红字。
- 位置：页头之下、所有内容之上；`role="alert"`。

### 5.4 Card（决策）

- 白底、1px `#f0f0f0`、8px 圆角、24px 内边距、**无阴影**（扁平优先）。
- 标题 14/600；选项按钮 28px 高、6px 圆角；选中态蓝色描边 + 蓝底 + ✓。
- 元信息 12px 灰色一行；依据路径用等宽 + 浅底。

### 5.5 Table（门禁、测试）

- 表头 `#fafafa` 底、14/600、padding 16。
- **不画斑马纹**（Ant 只靠 hover 区分行）。
- 单元格底边 1px `#f0f0f0`；数字列右对齐等宽。
- FAIL 行整行浅红底。

### 5.6 Tag（状态标签）

- 4px 圆角、12px 字、`padding: 0 7px`、1px 同色系描边。
- 绿 = 通过，红 = 失败，金 = 警告，蓝 = 信息，默认 = 中性。
- **不用标签表达关键状态**（Ant 规则：关键状态用 Alert/Badge 或文字）。

---

## 6 禁止项

| 禁止 | 原因 |
| --- | --- |
| 模板里写 `#fff` / `rgb()` | 换主题必漏改 |
| 间距出现 5/7/9/11px | 破坏 4px 网格 |
| 字重 700 / 斜体 | Ant 只用 400 与 600 |
| Tab 加背景填充 | Ant 规范禁止 |
| 卡片加左色条 | 状态交给 Steps 圆点 |
| 用颜色单独表达状态 | 色弱不可用；标签必须带文字 |
| 引入 CSS 框架/图表库 | 破坏单文件零依赖 |
| 同一屏两个 primary 按钮 | Ant 明确禁止 |

---

## 7 规范化检查（默认只提示，不拦闸门）

`check_board.py` 的 C 层会检查下面 9 条。**默认全部只输出 `[WARN]`，退出码仍为 0**；
需要严格时才加 `--strict-style`，那时才判红。

| # | 规则 | 查法 |
| --- | --- | --- |
| S1 | 颜色只能定义在 token 行，不许就地使用 | 逐行扫；`--x:` 定义行放行 |
| S2 | 间距在 4px 刻度上 | `padding/margin/gap` 的 px ∈ {4,8,12,16,24,32,48}；Ant 组件内边距（`0 15px`/`0 11px`/`0 7px`）白名单 |
| S3 | 亮/暗变量成对 | 语义色、表面、文字、边框类变量两侧齐全 |
| S4 | 字重只有 400 / 600 | 扫 `font-weight` |
| S5 | Tabs 激活态无背景 | 扫 `.tabs button.is-active` |
| S6 | `.path` 只在行内元素上带底色 | `code.path` 必须有底；`td.path` 不许有底 |
| S7 | 内联样式不写死颜色/像素 | 扫 `style="…"` |
| S8 | 可访问性基线 | `role=tab` / `aria-selected` / `role=tabpanel` / `scope="col"` |
| S9 | 设计锁 | `design.lock.json` 的 hash 与 `board.css` 一致 |

用法：

```powershell
python ship-it/board/check_board.py --root .                 # 规范化提示，不拦
python ship-it/board/check_board.py --root . --strict-style  # 样式问题也判红
python ship-it/board/check_board.py --root . --no-style      # 跳过样式层
```

---

## 9 稳定版怎么锁（防「每次长得不一样」）

样式漂移的根源不是改得多，是**改得没有记录**。四道锁：

| 锁 | 机制 |
| --- | --- |
| **1 样式独立成文件** | `board.css` 从 `gen-board.mjs` 里抽出来，可 diff、可 review；HTML 仍是单文件（生成时内联） |
| **2 token 化** | 模板里不许裸值，颜色/间距/字号/圆角只能引用 token |
| **3 设计锁** | `design.lock.json` 记录 `board.css` 的 sha256 与 `design_version`；样式被动过就提示更新锁 |
| **4 版本号** | 有意改样式 → 改 `design_version` 并说明改了什么；看板页脚可显示版本 |

**改样式的正确流程**：

1. 改 `board.css`；
2. 跑 `check_board.py`（会提示锁不一致）；
3. 确认是有意改动后，更新 `design.lock.json` 的 hash 并把 `design_version` +1；
4. 记一笔到 `board/CHANGELOG.md`（可选）。

**还没做的**：视觉回归（截图基线 diff）。设计锁只能防「没人承认的改动」，防不了「承认了但改坏了」。真要强保证，需要把 `BOARD.html` 的截图存成基线，每次生成后比对。


---

## 8 换主题方式

只换 `:root` 里的 token 值即可。20 套主题的对照版在
`ship-it-plan/showcase/out/index.html`（同一份数据渲染 20 种设计语言）。

---

## 10 参考来源（样式锁定的依据）

看板样式**锁定为 Ant Design 一套**，不再混用。依据：

| # | 来源 | 用途 |
| --- | --- | --- |
| 1 | https://ant.design/index-cn | 官网，组件与规范总入口 |
| 2 | https://ant.design/docs/react/customize-theme-cn | Design Token 三层结构（Seed → Map → Alias）与 `ConfigProvider` |
| 3 | https://ant.design/docs/spec/colors | 色板：拂晓蓝 `#1677ff`、成功 `#52c41a`、警告 `#faad14`、错误 `#ff4d4f` |
| 4 | https://design.oceanbase.com/design.md | Ant Design v5/v6 token 的完整机器可读清单（含组件规则与「Do / Don't」），本文件的 token 值以此对齐 |
| 5 | https://ant.design/design.md | Ant 官方也在用 `design.md` 格式描述自己（与本仓库 `DESIGN.md` 同构） |

**已采纳的 Ant 规则**：三层表面、文字四档透明度、圆角（控件 6 / 卡片 8 / 标签 4 / 药丸 9999）、4px 网格、只用 400 与 600 字重、Tabs 激活态无背景、扁平优先（阴影只给浮层）、Alert 浅底 + 图标、Table 表头 `#fafafa` 且无斑马纹。

**未采纳并说明理由**：

- Ant 文档自述「白字压 `#1677ff` 低于 WCAG AA 4.5:1」→ 状态标签改用浅底 + 深字；
- Ant 的 `menu-item-selected` 用 `#E6F4FF` 浅蓝底 → 「当前」标记沿用该做法，不算破坏 Tabs 规则。


## 资产来源（v5.5.0 C9/C10：hub 快照 + 锁）

board.css 的真源是 living-styleguide hub 的 `dist/board.css`（`dist/manifest.json` sha256 锁定）；本仓库存字节一致副本 + `hub.json` 快照锁，`check_board` S10 校验三方一致（hub.json == board.css == design.lock.json）。本 DESIGN.md 仍是视觉规范文档；改样式的合法路径：设计评审 → 更新 hub dist/manifest → ship-it 跑 `sync-hub.mjs` 同步 → design.lock.json 的 design_version +1。

## 11 看板融合组件（v6.1.0 C8/C9）

> 本批新增组件样式放在 `gen-board.mjs` 的第二个 `<style>` 块（`board.css` 是 hub 快照锁，不改）；只用既有 Ant Design token 与 4px 网格，不新增 token。

| 组件 | 规则 |
| --- | --- |
| 四段进度条 `.segbar` | 高 12px、药丸圆角；四段用 success / primary / border / error token；图例 12px |
| 任务树 `.tree` | 一级为环、二级为 gate；左侧 2px 状态线；缩进 12px；权重默认 1 |
| 定时摘要 | 复用 Table 规则；窗口 15m / 1h；无数据窗口显示「无」 |
| 交付物导航 | 三列表格（产物 / 路径 / 状态）；链接相对 `docs/board/`；缺失显示「缺失」且不生成 `<a>` |
| 讨论列 | 决策台账卡片追加「讨论」行，取事件 `note`，缺省「—」 |
