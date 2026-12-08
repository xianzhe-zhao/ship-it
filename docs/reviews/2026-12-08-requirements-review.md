# 2026-12-08 需求审查报告（签约前，第七版 · rev6 冻结终审）

角色：需求分析师
审查者：requirements-reviewer
会话标识：requirements-reviewer / 2026-12-08
审查对象：`ship-it/docs/specs/2026-12-08-docs-architect-skill.md`（status: draft，C1–C13 / A1–A14，rev6 冻结）+ issue #56 / #23
spec_revision：6
spec_hash：ca17108018b69344ecf94ff8be1e2df5016e2d3af3a3a4fa038738caed4bb29a
未参与编码声明：是
未参与 spec 编写声明：是
结论：PASS
汇总来源：无子代理报告（叶子会话）

> 本报告只读独立审查，不写代码、不改 spec、不碰看板。
> **第七版说明（终版）**：spec 已冻结为 rev6（211 行 / C1–C13 / A1–A14），哈希由 `--print-sign-hash` 实测重取（退出码 0）。前六版哈希 `e9193b34…`、`1c291a99…`、`7a1e5302…`、`10660c2a…`、`893cdabc…`、`65979486…` 均作废。
> **哈希二次取值**：签约前勾选 §8 三问复选框（`[ ]` → `[x]`，spec:258-260）后，`sections_1_8` 范围哈希随之变化（§8 在 hash_scope 内、非 A 项归一化范围），由 `9ccb5ba4…ca14c` 变为 `ca171080…b29a`。**正文条款一字未改**，仅复选框状态变化；本报告只同步哈希，结论 PASS 不变。
> **结论说明**：**P0 / P1 / P2 全部清零**。P1-A（A3 的 junction 清理会删掉用户正在使用的 `ship-it` 链接）已实测修复；上轮 4 条 P2 无回归。契约可签。

---

## 0. 证据

1. **rev6 哈希与门禁**：`--print-sign-hash` → `ca17108018b69344ecf94ff8be1e2df5016e2d3af3a3a4fa038738caed4bb29a`（§8 三问勾选后二次取值），退出码 0；`--stage draft` → PASS（0 错误 / 15 警告），条款 `C1..C13`、验收 `A1..A14` 全部识别；`spec_revision: 6`（spec:5）；全文 211 行；最长行 625 字符（≤800）。15 条警告全部是「front matter 缺少 sign_* / accept_* 键」——签约时才填，**属预期状态，非缺陷**。
1.1 **勾选后复测**：§8 ①②③ 已由 `[ ]` 改为 `[x]`（spec:258-260，DoR 通过）；`--stage draft` 仍 PASS（0 错误 / 15 警告）、`check_docs --root . --spec <本轮 spec>` 仍 PASS（0 错误 / 0 警告），勾选未引入任何回归。
2. **A12 命令连续三版 PASS（关键回归点）**：`python ship-it/scripts/check_docs.py --root . --spec ship-it/docs/specs/2026-12-08-docs-architect-skill.md` → `结果 : PASS（0 错误 / 0 警告）`，**退出码 0**。rev4 修复后、rev5 改 4 条 P2 后、rev6 改 A3 后各复测一次，均未回归。
3. **P2-B 行号已按实测改**：§2:54 现为 `tests/test_v5_1_0_self_consistency.py:174/179/190/202/204/221/227/300`、`tests/test_process_gates.py:6/68/1793/2164/2450`，与实测命中行逐一对上（见证据 8）。
4. **P2-D allowlist 载体已统一**：§2:56「allowlist 由 `LEGACY_LAYOUT_ALLOWLIST` 表项维护（每项旁注 `# legacy-layout: 原因`）」；C5:144 失败行为与 A5:226 同口径（表项 + 表外命中判红）。C5:146 台账保留的 `# legacy-layout` 是 rev2 历史记录，不影响判定。
5. **P2-C 验收项已同步条款**：A12:233「迁移日志**逐条记录 id/原路径/新路径（16 行 evidence 字段全覆盖）**，并附"非路径字段零变化" diff 断言」，与 C6:152 对齐。
6. **P2-A 口径已统一**：C1:107 结尾「…六件套产出、**五个一级节与边界节 5 条子项**」；A1:222「SKILL.md 含八步名称与顺序、**五个一级节与边界节 5 条子项**」，两处措辞一致。
7. **裁判员意见补入项**：A2:223 增「manifest 坏 JSON / 单文件超限告警 / 不跟随链接」；A3:224 增「测试创建的 `~/.agents/skills` 临时 junction 测后删除」；A4:225 增「EXPECTED_VERSION 动态读 ship-it/SKILL.md、无版本字面量」；§2 文件边界 Step 3（:62）与 Step 5（:63）均补 `.dsh-project-memory/`。
8. **门禁基线（未变，全绿）**：`check_board.py --root .` PASS（0/0）退出码 0；`--protect-evidence` PASS 退出码 0；`check_text.py --root . --allow-missing-git-push` PASS（0 错误 / 1 警告）退出码 0；`check_docs.py --root .`（不带 `--spec`）PASS（0/0）退出码 0；`python -m tests.run_suite --list` → `count: 215`。
9. **A3 的副作用实测（P1-A 依据）**：`Get-ChildItem $env:USERPROFILE\.agents\skills` → `ship-it` 是 **Junction → `D:\project\ship-it\ship-it`**（用户正在使用）；`docs-architect` 尚不存在。`install.ps1:8` 的目标目录硬编码 `$env:USERPROFILE\.agents\skills`（**无 `-Target` 参数**），且 `install.ps1` / `install.sh` **不在变更清单（§2:51-53）也不在文件边界（§2:62-63）**——即无法为测试加隔离参数。

---

## 1. 本轮修复核验

| 上轮条目 | 声明 | 实测 | 判定 |
|---|---|---|---|
| **P2-B** 迁移点清单行号 | 已按实测改 | §2:54 = `test_process_gates.py:6/68/1793/2164/2450`、`test_v5_1_0_self_consistency.py:174/179/190/202/204/221/227/300`，与实测逐一对上 | ✅ **已解决** |
| **P2-D** allowlist 载体两套表述 | 统一为 `LEGACY_LAYOUT_ALLOWLIST` 表项 | §2:56 / C5:144 / A5:226 三处同口径（表项 + `# legacy-layout: 原因` 旁注） | ✅ **已解决** |
| **P2-C** A12 未验逐条映射 | A12 加逐条 id/原路径/新路径 | A12:233 已含「逐条记录 id/原路径/新路径（16 行 evidence 字段全覆盖）」 | ✅ **已解决** |
| **P2-A**「边界五节 / 五节齐全」 | C1/A1 统一 | C1:107 与 A1:222 均为「五个一级节与边界节 5 条子项」 | ✅ **已解决** |
| 裁判员意见：A2/A4 补覆盖 | 已补 | A2:223 含 manifest 坏 JSON / 超限告警 / 不跟随链接；A4:225 含 EXPECTED_VERSION 动态读 | ✅ 已解决 |
| 裁判员意见：文件边界补 `.dsh-project-memory/` | 已补 | §2:62（Step 3）与 §2:63（Step 5）均有 | ✅ 已解决 |
| **P1-A** A3 的 junction 清理会删掉用户的 ship-it 链接 | A3 改为"只删本次新建的 docs-architect、ship-it 不得删" | A3:224 现为「`install.ps1 -Force` 后 `~/.agents/skills/ship-it` 仍指向本仓库（测前记录 Target、测后比对）、`docs-architect` 新建成功；只删本次新建的 `docs-architect` 链接，`ship-it` 既有 junction 不得删除」 | ✅ **已解决** |
| 回归：A12 命令是否仍绿 | — | 4 条 P2 改文本后复测 `PASS（0 错误 / 0 警告）`，退出码 0 | ✅ 未回归 |
| 回归：前 5 项修复是否被 rev6 破坏 | — | 「五个一级节与边界节 5 条子项」:107/:222、「`LEGACY_LAYOUT_ALLOWLIST`」:56/:144/:226、「逐条记录 id/原路径/新路径」:152/:233、「除 C11 外全部条款完成」:196、`.dsh-project-memory/`:62/:63 全部在位 | ✅ 无回归 |

**小结**：**P0 = 0，P1 = 0，P2 = 0**。rev2→rev6 累计提出的 2 条 P0、16 条 P1、11 条 P2 全部实测闭合。

---

## 2. 仍未解决项

**无。** P0 / P1 / P2 全部清零。

已闭合的 P1-A 留档（便于 Step 4 执行 A3 时对照）：

- **原问题**：A3 曾写「测试创建的 `~/.agents/skills` 临时 junction 测后删除」。`install.ps1 -Force` 会先删旧链接再重建（`install.ps1:21-28`），因此执行后 `~/.agents/skills` 下**两个** junction 都算"本次创建/重建"；按字面删两个会移除用户正在使用的 `~/.agents/skills/ship-it`（实测为 Junction → `D:\project\ship-it\ship-it`），DSH 实时重扫、不会自恢复。且 `install.ps1:8` 目标目录硬编码、`install.ps1` 不在变更清单与文件边界内，无法加 `-Target` 隔离。
- **修复后（A3:224 现文）**：「`install.ps1 -Force` 后 `~/.agents/skills/ship-it` 仍指向本仓库（测前记录 Target、测后比对）、`docs-architect` 新建成功；只删本次新建的 `docs-architect` 链接，`ship-it` 既有 junction 不得删除」——**已区分"新建"与"重建"，并对 ship-it 的存活给出可判定断言（Target 比对）**，安全缺口闭合。
- **执行提醒（非契约缺陷）**：Step 4 跑 A3 前请先记录 `(Get-Item $env:USERPROFILE\.agents\skills\ship-it -Force).Target`，跑完比对；`docs-architect` 链接用完即删。

---

## 3. 审查明细（rev4）

### 1. 需求完整性 — PASS

6 类产出 6/6 有实质口径（问题表 C7；重构树；阅读路径与 token 节省 C7 + C13；迁移与回滚 C6 + P3/P4 + §7；模板 C1 + A6；只做三件事 C7:161「按影响×成本排序的前三条动作」）。8 项任务 C1:107 已列名称与顺序，第 6 步由 C13、第 7 步由 C8 + §3 `id` + ARCHIVE 承载。新增的 AGENTS.md 需求（R6）六处咬合，清单经实测精确（10 处 / 8 文件，9 清 1 免）。

### 2. 范围与边界 — PASS

C1–C13 无重叠、13/13 六段式齐全；§4 非目标 9 条边界清晰（含"不在仓库根新建 AGENTS.md""不改历史 CLAUDE.md 记载"）；C6:152 已补回四件文档产出物 + 逐条映射。

### 3. 危险假设 — PASS

H1（install 自动生效，`install.ps1:11` 遍历顶层）✅；H2（新 skill 不误判红，C4 独立校验函数 + A4 双向验证）✅；H3（迁移不破坏证据链，三重校验 + C16 边界经实测不误伤，`docs/board/` 由 Step 5 白名单覆盖）✅；H4（残留探针可达，§2:56 作用域 + allowlist 机制）✅；H5（提交顺序自洽，A12:233 与 P3:71、C6:151 一致）✅；H6（A12 命令可跑绿）✅ 本轮实测转绿。

### 4. 可验收性 — PASS

A1–A14 逐条均有可执行命令或可查文件，**14/14 可达且可判定**：A1 文件与五节结构可数；A2 五类负向场景各有退出码（坏链/孤儿/漂移/重复/manifest 坏 JSON）+ 越界 2 + 超限告警 + 不跟随链接；A3 三个脚本产物 + ship-it Target 比对 + 只删 docs-architect；A4 两处分别改坏 + EXPECTED_VERSION 动态读；A5 四个清单 + 残留检查 + allowlist 表外零命中；A6 四件文档 + 三栏地图 + 稳定 `id` + 23/1 份计数；A7 报告与 JSON；A8 死链与 ARCHIVE 映射；A9 边界语与网络零命中（`urllib.parse` 已排除）；A10 issue 正文；A11 套件退出码 + 替代断言 + 测试报告；A12 六个子项（提交顺序 / git-check / CI glob / check_docs --spec 且 clause_count ≥13 / protect-evidence / 逐条映射日志）；A13 Python 脚本 + 排除集；A14 行数。
C 条款前置/后置/失败/不变式 **13/13 齐全**；条款与验收项一一对应，无悬空 A 项、无无验收的 C 条款。

### 5. 与现有规则冲突 — PASS

已签约 2026-11-26 C1（目录统一）按程序废止（C5:145 写明来源 `2026-11-26-v5.2.1-reliability-fixes-redo.md` + 🔒 + §9 登记 + A11 替代断言）；已签约 2026-11-18 C6（裁判员规则源）按程序收窄（C12 台账 rev2 + 🔒 + R6 用户确认）；`tests/test_reviewer_judge_contract.py:133` 的「本仓库根无 AGENTS.md」被 §4:89 + §2:55 保住；check_docs 版本模型由 C4 独立函数隔离；check_spec C16 文件边界经实测覆盖本轮全部改动；看板证据保护双布局兼容、`--protect-evidence` 实测 exit 0；C11 前置不再触发过期计数（本轮修复）。

### 6. 遗漏风险 — 无

rev2→rev6 累计识别的风险均已闭合，本轮无新增：

- 【已闭合·P0】"门禁会自己发现漏改"（C6 迁移点清单 + C5 残留探针 + A12 三重断言，rev3 补）
- 【已闭合·P0】"既有 215 条用例不受影响"（C5:145 开例外 + C6 台账 🔒 + A11 替代断言，rev3 补）
- 【已闭合·P0】"A12 的 `check_docs --spec` 能跑绿"（rev4 修文本，连续三版复测 PASS）
- 【已闭合·P0】"A12 提交顺序与 P3 自洽"（rev3 改「签约提交之后的第一个提交」）
- 【已闭合·P0】"残留探针可达"（rev3 加 §2 残留检查作用域 + allowlist 表项）
- 【已闭合·P1】"A3 清理只删自己造的东西"（rev6 区分新建/重建，ship-it 加 Target 比对断言）
- 【已闭合·P2】行号精度、逐条映射、五节口径、allowlist 载体（rev5 全修）

---

## 4. 只读声明

本会话为只读独立审查：未修改 spec、未修改任何脚本/测试/看板/ledger、未执行 git 写操作（无 add/commit/push/merge/rebase）、未安装或改动任何 skill 链接、未运行会写入仓库的门禁（仅运行 `--print-sign-hash`、`--stage draft`、`--root .` 只读校验、`--list` 列举与只读 `Select-String` 复核）。本报告为本次会话唯一写入的文件。

**结论 PASS 的依据**：rev6 是终版，**P0 = 0 / P1 = 0 / P2 = 0**。实测：`--print-sign-hash` = `ca171080…b29a`（§8 勾选后取值，退出码 0）；`--stage draft` PASS（0 错误 / 15 警告，警告全部为签约时才填的 sign_*/accept_* 键，属预期）；`check_docs --root . --spec <本轮 spec>` PASS（0 错误 / 0 警告，退出码 0），该命令自 rev4 起连续三版复测无回归；`check_text` / `check_board --protect-evidence` / `check_docs`（默认）均 PASS、exit 0；`run_suite --list` = 215 条。

条款侧：C1–C13 全部具备「验收方式 / 前置 / 后置 / 失败 / 不变式 / 修订台账」六段，两处规则变更（废止 2026-11-26 C1 目录统一断言、收窄 2026-11-18 C6 裁判员规则源）均有 🔒 + 来源 + 用户确认 + §9 登记；验收侧：A1–A14 全部可执行、可判定，无悬空项；边界侧：文件边界经实测覆盖本轮全部改动（含 `docs/board/` 经 Step 5、`.dsh-project-memory/` 已补），C16 不会误伤。

**可以签约。** 契约条款、验收清单与门禁三者已自洽，历史契约的变更已按「改规则者受规则约束」走完程序。签约后本报告可作为 Step 2 的需求侧审查证据；`check_roles --stage sign` 仍需裁判员的 `2026-12-08-referee-J1.md`（本文件不替代它）。
