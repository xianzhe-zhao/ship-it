# Changelog — ship-it

## 7.0.0（2026-12-11）

**整合重构**：

- 仓库拆分：开发仓承载代码与开发资料，发布仓只发布产品（无 `docs/`、无 CI）。
- 新增 `ship-it/scripts/check_quality.py`：幻觉 / 链接 / 编码 / 密钥 / 行尾符 / 版本 六项静态检查。
- dev CI 精简为 10 项静态检查；完整闸门保留在 `local_check.py`。
- 版本 7.0.0。
