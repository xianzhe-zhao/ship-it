# Backlog（无关新项 / 暂缓项）

> 规则见 SKILL.md Step 2「中途变更三分流」：无关新项记在这里，当前契约完成后另开 spec 独立走 9 步。
> 格式：时间 / 描述 / 严重度 / 来源 / 状态。

## 2026-12-04 · 看板事件时间线顺序反了（应从上往下 = 时间正序）

- **状态**：待开契约（当前 timezone 契约收尾后另开 spec）
- **严重度**：P1
- **来源**：2026-12-04 用户验收前提出
- **描述**：`gen-board.mjs` 的 `timeline` 对 `recent` 做了 `.slice().reverse()`，最新事件排在最上面；
  用户要求「从上往下按时间顺序书写并展示」，即最旧在上、最新在下。
- **影响**：只看概览视图时，时间轴读起来跟正文相反，判断「现在在做什么」需要从下往上找。
- **修复方向**：去掉 `.reverse()`；同步检查 `.tl` 的 CSS 是否需要调整间距/滚动锚点（最新在底部时是否要自动滚到底）。

## 2026-12-04 · 环事件在时间线里太笼统（`环 5 → done`）

- **状态**：待开契约
- **严重度**：P2
- **来源**：同上
- **描述**：`ring` 事件的渲染只有 `环 ${id} → ${state}`，看不出环名、门禁、用时、备注——
  例如 `13:56 RING 环 5 → done`，读的人不知道第 5 环叫什么、靠哪道闸门过的。
- **修复方向**：渲染成「环 5 契约核销 → 完成（门禁 check_spec verify，用时 6m，备注…）」，
  字段取自事件的 `gate` / `elapsed` / `note` 与 `rings[id].name`；缺字段时降级显示不报错。

## 2026-12-04 · 把 /ship-it 拆成 skill 集合（插件化管理）

- **状态**：暂缓（用户明确「先不要动 /ship-it 的流程」）
- **严重度**：P2
- **来源**：2026-12-04 与用户讨论「ship-it 定流程 + 按情况派 gstack 技能」
- **描述**：现状是一个 389 行的单 skill 承载 9 步；拆分方向是「入口 skill 定流程与闸门，环节 skill 各管一段」，
  以集合（插件）方式安装、单独版本化。
- **为什么先不动**：拆分会改流程口径（环边界、闸门归属、行数上限），必须先有 spec + 用户签约；
  当前优先补流程缺失项（看板），不做结构手术。
- **前置条件**：`tests/test_board.py` 绿（看板是拆分后各环节共享的状态源，先保证它稳定）。

## 2026-12-04 · 看板嵌进 DSH（插件 / 可视化）

- **状态**：暂缓
- **严重度**：P3
- **来源**：同上；用户「不要插件可视化了。后面可以加一个插件的设计」
- **描述**：把 `BOARD.html` 换成 DSH 面板（读 `board.json` 渲染），省掉手动开文件。
- **为什么先不做**：插件要跟着 DSH 版本走，先让 `board.json` 契约（`board.schema.json`）稳住，
  面板只是它的一个消费者。

## 2026-12-04 · 设计规范 hub（living-styleguide）

- **状态**：暂缓（等 hub 仓库可访问）
- **严重度**：P1
- **来源**：2026-12-04 与用户讨论看板样式时提出
- **描述**：把「长什么样」这类知识从 ship-it 抽到独立仓库 `xianzhe-zhao/living-styleguide`，ship-it 只做消费者。
  - hub 出资产（tokens / components / boards / dist），不出流程；9 步、闸门、核销仍归 ship-it。
  - ship-it 侧用「快照 + 锁」引用：`board/style/hub.json` 记 `{repo, ref, css_sha256}`，`board/style/board.css` 为同步副本；`check_board` 校验副本指纹与 hub.json 一致。
  - 迁移顺序：H0 建骨架并搬资产 → H1 加 `dist/` 与 manifest → H2 ship-it 改为同步 + 锁 → H3 公开发布（GitHub Pages）。
- **当前阻塞**：`living-styleguide` 仓库 API 返回 404（私有），本机无 GitHub 凭据；`github.com:443` 不可达，需走 `api.github.com` / `codeload` 通道。
- **已完成的前置**：看板样式已锁定为 Ant Design 一套（`ship-it/board/board.css` + `design.lock.json`），参考链接记在 `board/DESIGN.md` 第 10 节。
- **下一步（拿到访问后）**：先搬 `board.css` / `DESIGN.md` / 20 套主题生成器，再按 H1–H3 推进。
