# Backlog（无关新项 / 暂缓项）

> 规则见 SKILL.md Step 2「中途变更三分流」：无关新项记在这里，当前契约完成后另开 spec 独立走 9 步。
> 格式：时间 / 描述 / 严重度 / 来源 / 状态。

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
