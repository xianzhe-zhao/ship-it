# 2026-12-10 v6.1.0 清理计划（Step 9 执行）

> J4 D-4 要求：Step 9 前落盘清理计划并执行。本文件在 Step 9 回填执行结果。

## 一、tmp/ 一次性文件（全部删除）

| 文件 | 用途 |
|---|---|
| `tmp/board-measure.html`、`tmp/board-measure2.html` | headless Chrome 坐标测量副本 |
| `tmp/emit_step34.py`、`tmp/emit_step5.py` | 看板事件一次性脚本 |
| `tmp/event.json` | emit --args-file 临时文件 |
| `tmp/spec-before-1.md` | 暂停前 spec 快照（pause 记录引用，Step 9 后归档/删除） |
| `tmp/test-run.json`、`tmp/.chunk-*.json` | 套件运行产物 |
| `tmp/test-docs-architect*` | 分模块测试产物 |
| `tmp/board*.html` | 其他测量副本 |

## 二、分支

- 本地/远端 `feature/v6.1.0-gates-board-fusion`：PR 合并后删除。
- 本轮不新增其他分支；`main` 保持只读直到用户合并 PR。

## 三、issue

- 关闭 #59、#60：回填 PR 链接 + 测试报告路径 + 核销结论。
- 不关闭范围外 issue（#23/#35 等）。

## 四、证据与索引

- 保留 `docs/reviews/2026-12-10-*` 全部闸门日志/角色报告（被 ledger 引用）。
- 新增 `docs/reviews/2026-12-10-archive-index.md`（记录清单 + 可删性分组）与 `docs/reviews/2026-12-10-retrospective.md`（追加完整复盘）。
- 重生成 `docs/manifest.yaml`，跑 `check_board --protect-evidence` 对照白名单。

## 五、收尾校验

1. `git status` 只剩有意提交的文件（无 tmp/、无 `__pycache__`、无 `.bak`）。
2. `check_board --root . --strict-style` 退出码 0。
3. `scan_docs check` 退出码 0。
4. `check_docs` / `check_text` 退出码 0。
