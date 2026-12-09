# 安全审查日志 — ship-it

> 周期安全审查记录（默认每月一次）。每次变更 Step 2 前做增量检查；完整审查按 skill `ship-it`「周期安全审查」playbook。
> P0 未清零不开工/不发布。凭据永不入库。

## 2026-11-16 — 增量检查（Token Plan 模型注册表与成本感知分配变更）

- **范围**：新增 `docs/deploy-runbook.md`、`docs/security-review-log.md`、`docs/specs/2026-11-16-token-plan-model-registry.md`；修改 `ship-it/references/team-mode.md`、`ship-it/SKILL.md`、`ship-it/CHANGELOG.md`、`CHANGELOG.md`、`README.md`。
- **依赖核验**：本仓库**零第三方运行时依赖**（纯 Markdown + Python 标准库脚本 `check_spec.py`，仅 import argparse/io/json/re/sys/pathlib）。无 `package.json`/`requirements.txt`/`pyproject.toml`。`npm audit` / OSV **不适用**（无依赖可审计）。
- **联网核验状态**：本次为零依赖纯文档/流程规则改动，无新增外部输入面，无需联网核验新依赖漏洞；模型能力/价位信息来自官方文档（alibabacloud.com / help.aliyun.com）与本会话实测探针，非运行时依赖。
- **脚本审查**：`check_spec.py` 仅读取 spec 文件做正则校验，无 `eval`/`exec`/网络/文件写入；`install`/`update`/`build` 脚本仅 junction/symlink + `git pull` + zip 打包，无凭据处理。
- **凭据扫描**：新增/修改文件不含 API key 值（无 `sk-` 密钥串、无 token）；runbook 仅引用环境变量名 `BAILIAN_TPP_API_KEY` 与「见 ~/.dsh/.credentials.yaml」，符合脱敏约定。
- **P0/P1/P2 清单**：P0 = 0；P1 = 0；P2 = 0。
- **结论**：**零新增攻击面**，无凭据入库，无新增依赖。本次变更不引入安全风险。仓库首次建立本审查日志；后续按月周期审查，高危变更（新增依赖/新外部输入面）触发增量核验。

## 2026-12-05 — 增量检查（v5.5.0 看板工具链与设计规范 hub）

- **范围**：`ship-it/board/{ledger.py,gen-board.mjs,check_board.py,sync-hub.mjs,hub.json,board.schema.json,DESIGN.md,README.md,board.css,design.lock.json}`、`tests/test_board.py`、`tests/test_v5_5_0_tooling.py`、`ship-it/SKILL.md`、`ship-it/references/clarification.md`、版本与 CHANGELOG。
- **依赖核验**：零第三方运行时依赖（Python 标准库 + Node 内置）；无 `package.json`/`requirements.txt`/`pyproject.toml`。
- **联网核验状态**：`sync-hub.mjs` 新增对 hub 仓库的 raw/gh api 拉取（既有设计），无凭据入库；本次变更未新增依赖漏洞面。
- **凭据扫描**：无 API key/token 字面；hub 访问走公开 raw 或本机 gh 凭据，不入库。
- **P0/P1/P2 清单**：P0 = 0；P1 = 0；P2 = 0。
- **结论**：零新增攻击面；独立审查 CONCERNS 无 BLOCK（P2/P3 已登记 #51–#55）。

## 2026-12-08 — 增量检查（v6.0.0 docs-architect skill + 目录迁移）

- **范围**：`docs-architect/**`（SKILL.md、scan_docs.py、references、templates、CHANGELOG）、`docs/specs/**` 与 `docs/reviews/**` 迁移、`ship-it/scripts/{check_docs,check_roles,check_text,local_check,pre_commit_check,check_writes_before_sign}.py`、`tests/test_docs_architect.py`、文档地图/索引/归档/模板。
- **依赖核验**：零第三方运行时依赖；无 `package.json`/`requirements.txt`/`pyproject.toml`。
- **联网核验状态**：`scan_docs.py` 纯本地遍历，无 `urllib.request`/`http.client`/`socket`/`requests` 命中；无新增外部输入面。
- **凭据扫描**：新增/修改文件无 API key/token 字面；安全审查报告亦已移除敏感字面。
- **P0/P1/P2 清单**：P0 = 0；P1 = 0（C-S10 junction 祖先场景、C-S11 ledger 重复 ID 已修）；P2 = 3（C-S11-R、C-S15、C-S18，已入 backlog）。
- **结论**：代码安全员终审 PASS；无新增攻击面，无凭据入库。
