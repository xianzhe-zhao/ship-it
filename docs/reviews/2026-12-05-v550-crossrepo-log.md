# 2026-12-05 v5.5.0 跨仓库执行记录（C3 / C9，P2 边界与通道降级留痕）

> 契约：`ship-it/docs/specs/2026-12-04-board-hub-tooling.md`（C3 记忆库治理、C9 hub dist 资产）。
> 本记录是看板决策事件 D-027（跨仓库写通道降级）的依据。

## 通道降级说明（P2 dry-run 的替代预检）

- `git clone https://github.com/xianzhe-zhao/knowledge-base.git` 两次失败（2026-12-05 13:16/13:20 +08:00）：
  第一次 `Recv failure: Connection was reset`，第二次 `fetch-pack: invalid index-pack output`。
- 按「外部服务故障一轮重试后切换替代方案」规则，跨仓库写全部改走 **GitHub Contents API（`gh api`）**：
  单文件小载荷、走 api.github.com（该通道实测可用），完全绕开 git 智能 HTTP 传输。
- P2 的「推送前 `git push --dry-run`」在 API 通道不可用，替代预检 = ①`gh repo view` 可见性与权限验证
  （两仓库均通过）②写入路径白名单硬编码在执行脚本内（`tmp/kb_archive.py` / `tmp/hub_publish.py`，Step 9 删除）
  ③普通 API 提交，不存在 force push 语义。

## C3：knowledge-base 归档（2026-12-05 13:29 +08:00）

- 凭据扫描：4 文件按 `gho_|ghp_|github_pat_|sk-…|api[_-]?key|password|PRIVATE KEY` 模式扫描，全部 CLEAN（扫描输出在会话记录）。
- API PUT 5 个文件，全部 OK：
  - `40-Archive/ship-it/dsh-project-memory/2026-12-04/.gitignore`
  - `40-Archive/ship-it/dsh-project-memory/2026-12-04/admission-shadow.jsonl`
  - `40-Archive/ship-it/dsh-project-memory/2026-12-04/injection-audit.jsonl`
  - `40-Archive/ship-it/dsh-project-memory/2026-12-04/shards/a2618b42d180de84425a61dbceb6e54d05c1b06f1be120d611232b29e23c3f27.json`
  - `40-Archive/ship-it/dsh-project-memory/2026-12-04/README.md`（来源与内容说明）
- 回读验证：`gh api repos/xianzhe-zhao/knowledge-base/contents/40-Archive/ship-it/dsh-project-memory/2026-12-04` 列出 5 项 ✓。
- ship-it 侧：`git rm -r --cached .dsh-project-memory`（提交 72d8165）+ 根 `.gitignore` + runbook 注明；
  本地文件保留；模拟写入 `simulate-write.tmp` 后 `git status` 无该目录条目 ✓；`git ls-files` 无命中 ✓。
- 历史保留：未做 filter-repo、未 force push（R1 用户已确认）。

## C9：living-styleguide hub 发布（2026-12-05 13:30 +08:00）

- 源资产：`ship-it/board/board.css`，sha256=`6ab2fe5f17f82114d18f41bdefb0eb8325917796340a5e1480cf51579be21621`，12798 字节。
- API PUT 4 个文件，全部 OK（写入均在 P2 白名单内）：
  - `dist/board.css`（与 ship-it 现行 board.css 字节一致）
  - `dist/manifest.json`（`{repo, ref: main, built_at, files:[{path, sha256, bytes}]}`）
  - `projects/ship-it-board/DESIGN.md`（指针文档：资产位置 + 锁机制 + Known Gaps）
  - `CHANGELOG.md`（取原文 + sha 后在标头下插入 v1.7.0 节，普通提交）
- 回读验证：`gh api …/contents/dist` 列出 `board.css`、`manifest.json`；`…/contents/projects/ship-it-board` 列出 `DESIGN.md` ✓。
- 未触碰：hub 共享核心 `DESIGN.md`、其他 projects、`sync-design.py`、`sync-targets.json`、可见性设置（H3 不做）。

## C10：ship-it 侧同步锁验证（2026-12-05 13:33 +08:00）

- `hub.json` 落盘（repo/ref/path/css_sha256/synced_at）。
- `node sync-hub.mjs --check`：PASS，via=gh-api（私有仓库匿名 raw 404，按设计回退 gh api），本地/锁/manifest 三方一致。
- `node sync-hub.mjs`（全量同步）：成功，board.css 字节不变（sha 相同），hub.json synced_at 更新。
- `check_board --strict-style` 双根：本仓库 PASS（含 S10 hub 锁一致），example PASS（0 错 0 警）。
