# DSH 会话归档 · 2026-12-04（临时环境最后一次留证）

> 分支：`archive/dsh-2026-12-04`（**孤立分支**，不含任何代码历史，可整分支删除）
> 用途：本机是**一次性临时环境**，把这一轮交互留下的记录单独存一份，方便下次在 Git 上查看、决定去留。
> 生成时间：2026-12-04T15:5x（+08:00）

## 一、这份归档里有什么

| 目录 | 内容 | 来源 |
|---|---|---|
| `attachments/` | 本会话里出现过的 20 张图片（看板截图、你贴的界面片段等），按 sha256 命名 | `~/.dsh/attachments/` |
| `project-memory/` | 本项目的 DSH 记忆库快照：准入审计、注入审计、记忆分片、内部 `.gitignore` | 仓库内 `.dsh-project-memory/` |

## 二、刻意**没有**归档的东西（安全）

| 排除项 | 原因 |
|---|---|
| `~/.dsh/sessions/*.jsonl.zstd`（8 个文件 / 9.4 MB） | **本会话完整对话记录**。仓库是**公开**的（`private=false`），这些文件是 zstd 压缩，本机没有 `zstd` 工具可解压逐行扫描敏感信息 → 未经审查不得推公开仓库。要归档请先解压自查，见下方命令 |
| `~/.dsh/.credentials.yaml` | 凭据文件，**任何情况下不入库** |
| `~/.dsh/guard.key` | 本地密钥，**任何情况下不入库** |
| `~/.dsh/dsh-runtimes/`（6403 文件 / 259 MB） | 运行时二进制，无归档价值 |
| `~/.dsh/profiles/`、`cache/`、`storages/` | 配置与缓存，可能含密钥 |

## 三、想归档完整对话，你自己执行这两步（确认接受公开风险后）

```powershell
# 1) 解压并人工审查（找 token / 密码 / 内网地址）
#    需要先装 zstd：winget install zstd  或  https://github.com/facebook/zstd/releases
zstd -d "$env:USERPROFILE\.dsh\sessions\<session>.jsonl.zstd" -o session.jsonl
Select-String -Path session.jsonl -Pattern 'gh[pousr]_|sk-|AKIA|PRIVATE KEY|password'

# 2) 审查通过后加到本分支
git checkout archive/dsh-2026-12-04
mkdir dsh-archive-2026-12-04/sessions
copy "$env:USERPROFILE\.dsh\sessions\*.jsonl.zstd" dsh-archive-2026-12-04/sessions\
git add dsh-archive-2026-12-04/sessions && git commit -m "archive: 加会话原文（已自查）" && git push origin archive/dsh-2026-12-04
```

## 四、怎么整分支删掉（下次决定不要了）

```bash
git push origin --delete archive/dsh-2026-12-04
git branch -D archive/dsh-2026-12-04
```

孤立分支没有合并到任何地方，删掉即彻底消失（GitHub 上残留的 reflog/缓存通常数天内回收）。

## 五、这份归档的正主在哪

本轮正式交付物都在 `feature/board-ledger-antd-theme` 分支上：
看板 `docs/board/BOARD.html`、契约 `ship-it/docs/specs/2026-12-04-board-express-layer.md`、
复盘 `docs/reviews/2026-12-04-retrospective.md`、归档索引 `docs/reviews/2026-12-04-archive-index.md`。
本分支只是「环境里的碎片」，不是交付物。

相关 issue：[#48](https://github.com/xianzhe-zhao/ship-it/issues/48)（DSH 记忆记录随分支归档，下次由用户决定删不删）。
