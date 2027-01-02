# 根入口模板（README 首屏）

> 目标：新读者与 agent 在 1 屏内知道“这是什么、从哪开始、做完的判据”。

## 这是什么

一句话说明项目目标与读者。

## 从哪开始

| 我要做 | 读什么 | 做完的判据 |
|---|---|---|
| 安装 | `docs/install.md` | 命令退出码 0 |
| 开发 | `docs/dev.md` | 本地服务可访问 |
| 测试 | `docs/test.md` | 测试报告 0 失败 |
| 发布 | `docs/release.md` | 线上版本号一致 |
| 排障 | `docs/troubleshooting.md` | 现象对应处置 |

## 文档地图

- `docs/README.md`：文档地图与权威性说明。
- `docs/specs/`：契约（权威）。
- `docs/reviews/`：证据（只读）。
- `docs/ARCHIVE.md`：归档与重定向。

## 约定

- 单一事实源：同一事实只写一处，其余引用。
- 短摘要 + 深链：入口不复制正文。
- 机器索引：`docs/manifest.yaml` 由脚本生成，不手改。
