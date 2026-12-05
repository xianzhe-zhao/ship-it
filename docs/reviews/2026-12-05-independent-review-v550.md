# 2026-12-05 v5.5.0 独立审查报告（单干模式最小独立审查）

- spec_revision: 1
- sign_hash: 37d3285c6207bc5a5525a0cebdc06df085634c8108ef338f34ed343d7bd2fc7d（本审查独立复算一致：`python ship-it/scripts/check_spec.py ship-it/docs/specs/2026-12-04-board-hub-tooling.md --stage spec` → `sign : 37d3285c…2fc7d`，PASS 0 错 0 警）
- 契约：`ship-it/docs/specs/2026-12-04-board-hub-tooling.md`（C1–C10 / A1–A10，hash_scope: sections_1_8_a_normalized）
- 审查时间：2026-12-05T13:44–14:10+08:00
- 审查者：独立只读 subagent（reviewer-v550），叶子会话，无写权限（本报告除外）、无子代理
- 汇总来源：无子代理报告（叶子会话）
- 审查基线：HEAD = `204d834`（审查进行中主脑于 13:45:55 追加了 Step 4 提交，本报告以 204d834 + 当前工作区为准；origin/main = `d15c91a` 与任务口径一致，经 `git ls-remote` 实测确认）。工作区另有 2 个未提交修改（测试报告哈希证据格式重排、spec §9 表尾三行改写），均在 hash_scope 之外，属 Step 5 进行中工作。

## 总结论：CONCERNS（列出但不阻塞）

C1–C10 十条条款的实现与契约前置/后置/失败行为/不变式逐条对齐，全部机器闸门独立复跑为绿（check_spec spec 阶段 PASS、check_board 双根 --strict-style 0 错 0 警、--protect-evidence PASS、测试文件哈希与报告一致、跨仓库写入经 gh api 独立回读核对在白名单内）。未发现 BLOCK 级问题。CONCERNS 集中在：spec §2 文件清单不完整（4 类清单外实现侧改动，均有条款授权或 §9 登记，C12 口径属告警不阻塞）、契约 P2 与 C9 文字自相矛盾（hub CHANGELOG.md）、五问⑤「new-round 自举开轮」未字面达成（已自登记 B-27 请用户验收复核）、以及 5 项 P3 卫生/措辞问题。**Step 6 验收时必须向用户明示 B-27 差异与 §2 清单偏差。**

---

## 逐项发现

### 项 1：变更范围一致性 — CONCERNS（清单外 4 类，均有授权依据，C12 口径告警不阻塞）

`git diff --stat origin/main...HEAD`（HEAD=204d834）共 47 个文件，对照契约 §2「变更涉及的文件清单」（spec:69）：

**清单内（36 个）**：`ship-it/board/{ledger.py, check_board.py, gen-board.mjs, board.schema.json, README.md, DESIGN.md, hub.json(新), sync-hub.mjs(新)}`、`ship-it/scripts/{check_docs.py, check_spec.py}`（check_text.py 未动，与「若提上限」条件未触发一致）、`ship-it/SKILL.md`、`ship-it/references/clarification.md(新)`、`tests/test_board.py`、`docs/deploy-runbook.md`、`.gitignore`、`docs/board/*`（5 个）、`ship-it/docs/specs/2026-12-04-board-hub-tooling.md`、`docs/reviews/2026-12-04-v550-*`（6 个）。（board.css 在清单内但本轮内容未变，与 C9「与现行 board.css 一致」相符。）

**清单外的本轮证据文件（5 个，任务口径属预期）**：`docs/reviews/2026-12-05-v550-crossrepo-log.md`、`2026-12-05-test-report-v550.md`、`2026-12-05-v550-gate-step4-{suite,evidence,board}.log`。注意 §2 清单字面只写了 `docs/reviews/2026-12-04-v550-*` 模式，未覆盖 12-05 命名的证据文件（连同已提交的 gate-sign/spec/start/step3 系列共 13 个 12-05 文件都超出字面模式）——清单模式缺口，非越权改动。

**清单外实现侧改动（红旗核查对象，逐一核实如下）**：

| 文件 | 改动 | 定性 |
|---|---|---|
| `tests/test_v5_5_0_tooling.py`（新，253 行） | C3/C4/C5/C6/C9 全部新用例落在该文件；而 §2 清单点名的 `tests/test_process_gates.py`、`tests/test_text_quality.py` 本轮**未修改** | **清单与实现不一致（P2）**。spec §2 测试策略（spec:67）写明「test_process_gates.py / test_text_quality.py 新增约 5 条」，实际放进了新建的按版本命名文件；但 §9 核销表 5 行（C3/C4/C5/C6/C9）均登记用例文件为 `tests/test_v5_5_0_tooling.py`，核销可追溯。§2 在 hash scope 内，事后无法补列（改即毁约），只能按 C12「清单外只告警不阻塞」记录并向用户披露 |
| `tests/run_suite.py`（+1 行） | 注册 `tests.test_v5_5_0_tooling` 进套件（run_suite.py:38） | 上一条的必然连带，未入清单（P3） |
| `tests/test_reviewer_judge_contract.py`（±2 行） | 仅 208 行断言目标 `self.skill` → `self.skill + read("ship-it/references/clarification.md")` | 契约「变更类型」节（spec:108）明文授权「C5 的断言目标文件迁移除外——逐条在核销表登记」，§9 C5 行已登记（spec:248）。合规，但文件名未入 §2 清单（P3） |
| `.dsh-project-memory/`（4 文件移出索引） | `git rm -r --cached`（提交 72d8165），本地文件保留（实测 4 个） | C3 后置条件明文要求「ship-it git ls-files 无 .dsh-project-memory」（spec:134），条款授权的必然动作；§2 清单漏列（P3） |

其余：`docs/backlog.md`、`CHANGELOG.md`、`ship-it/CHANGELOG.md` 在清单内但未修改——B-23/24/25 销账与 v5.5.0 版本记录属 Step 7/9 待办，当前 SKILL.md frontmatter 仍为 5.4.2 且三处一致（check_docs 动态读校验绿），不构成问题。

### 项 2：条款-实现对齐抽查（深查 C1/C2/C8/C10，顺带 C3/C4/C6/C7）— PASS（3 处措辞级差异记录）

**C1（new-round/round 事件/轮界）— 对齐 ✓**
- `round_boundary()`（ledger.py:311-321）：返回最后一个 round 事件下标，无 round 返回 -1（整本视为第 1 轮）＝契约失败行为「旧 ledger 行为一致」的实现基础。
- derive 轮界切分：ring 事件 `idx < boundary` 跳过（ledger.py:352-354）→ 九环归 pending/gate/elapsed/note 清空、进度 0/9；gate 全量进 `gates` 但仅 `idx > boundary` 进 `in_round_gates`（ledger.py:381-382）；`current`/`compute_conflicts` 只吃 `in_round_gates`（ledger.py:427/432）＝后置「环 done 的 gate 追溯只匹配最新轮界之后」；旧轮事件在 timeline/gates/decisions 全量保留 ✓。
- `meta["rounds"] = round_starts + 1` 仅在有 round 事件时写（ledger.py:457-459）＝不变式「旧 ledger derive 输出逐字节一致」（schema 加法，board.schema.json:19 增 `rounds` 定义）。
- `cmd_new_round`（ledger.py:769-797）：spec 不存在 → 退出码 1、报错、**不写任何文件**（校验先于 append）→ 追加 round 事件 → `write_config` 锁 spec（实测 config.json 为合并写：spec/pinned_at 更新、track/mode/issue 保留）→ derive，退出码 0 打印轮次号 ＝ 契约 §3 CLI 逐句对应。
- check_board A4 轮界（check_board.py:105-108）：`done_rings`/`gate_evs` 均过滤 `i > boundary` ＝ 后置「gate 追溯只认轮界后」。
- round 事件校验（ledger.py:600-605）：`by ∈ (lead,user)`、必带 spec ＝ §8 取值范围；`resolve_spec_arg`（ledger.py:323）绝对/cwd/根三级解析，存相对路径。

**C2（体积阈值/退化/兜底）— 对齐 ✓**
- 具名常量 `SIZE_LIMIT_KB = 300`、`EMBED_LIMIT = 200`（gen-board.mjs:80-81）＝前置条件。
- 预估（嵌入 JSON 字节 ×2.5 实测系数）超限且 recent>200 → 退化：11 个列表各截最近 200 条、嵌入 JSON 只留骨架+recent（gen-board.mjs:354-359）、长文本 clip 防击穿（gen-board.mjs:100-103）。
- 提示语：页脚「更早 N 条未嵌入，全量见 docs/board/board.json」（gen-board.mjs:484）+ BOARD.md 退化行（:155）＝后置条件文案。
- 兜底二次构建：构建后实测仍超 300KB 且未退化 → `spawnSync` 自身 `--degrade` 强制重建（gen-board.mjs:542-547）＝契约「兜底二次构建」。
- board.json 全量真源：derive 不截断，用例断言退化场景 recent=900（test_board.py:948-949）。
- README 四档实测表 130/200/500/1000 + 158 条本仓参照已落（README.md「体积阈值与退化模式」节）＝后置条件。
- 边界表「恰好等于阈值不退化」：判定为 `estimated > SIZE_LIMIT_KB * 1024`（严格大于）✓。

**C8（--args-file/回读）— 对齐 ✓**
- `merge_args_file`（ledger.py:610-663）：utf-8-sig 读（容忍 PowerShell BOM）；坏 JSON/非单对象/缺 type → 返回错误 → cmd_emit 打印「emit 被拒绝」退出码 1，**先于任何写盘**（ledger.py:668-672）＝失败行为；冲突 → 文件优先 + WARN 一行（ledger.py:653-655）；alias 映射（options→option、pass→pass_、reversible→irreversible 取反）与 validate_event 单一入口不变（args-file 路径同样过 `validate_event`，ledger.py:746-750，用例 test_c8_validation_not_bypassed 钉住 gate by≠gate 仍拒）。
- 写后回读：append 成功后读末行打印 `回读: at=… type=… id=…`（ledger.py:755-762）＝后置条件；回读失败退出码 1（契约未写此分支，fail-loud 加法，事件此时已落盘——不构成不变式违反，记录备查）。
- README 已知限制第 8 条（PowerShell 引号纪律）已落 ✓。

**C10（sync-hub 原子写/失败零改动/S10）— 对齐 ✓（1 处措辞差异）**
- 原子写：board.css 与 hub.json 均先写 `.tmp` 再 `renameSync`（sync-hub.mjs:94-101）＝契约「先写临时文件再 rename」。
- 失败零改动：拉 manifest 失败（:81）、manifest 缺条目（:83）、`manifest.ref ≠ hub.json.ref` 拒绝同步（:84）、拉 css 失败（:90）、sha256 与 manifest 不符（:92）——全部 fail（退出码 1）于任何写盘之前 ＝ 失败行为三条 + §7 边界表逐条对应。
- S10（check_board.py:413-434）：hub.json 存在才校验；`css_sha256 ≠ 本地 board.css sha` → 报错指明哪两者不等（:429）；与既有 design.lock 校验（S9，:404-410）合成三方一致 ＝ 后置条件；`hub_path.exists()` 守卫保证无 hub.json 项目不受影响（HubLockTest 4 条钉住，含 example 场景 fixture）。
- 实测三方一致：本地 board.css sha256 = `6ab2fe5f…1621`（12798 字节）= hub.json.css_sha256 = hub 远端 `dist/manifest.json` 内 sha256 = 远端 `dist/board.css` 下载实测 sha256（本审查经 gh api 独立取回计算）。
- **措辞差异（P3）**：契约 §3「网络失败 → 退出码 1 且不改动任何文件」紧跟 `--check` 句；实现里 sync 模式满足该条，`--check` 模式网络失败时降级为本地一致性校验 PASS + WARN 退出码 0（sync-hub.mjs:9、:68-70）。C10 失败行为条款原文写的是「sync 退出码 1」，实现合规；--check 的离线语义与 §3 字面有解释空间，建议下轮契约明确。

**顺带核验**：C3（ls-files 0 命中、.gitignore 含目录、runbook 注明、本地 4 文件保留——全部实测）；C4（`EXPECTED_VERSION = None` 哨兵 check_docs.py:52，动态读 fail-closed :1168-1194，`grep 'EXPECTED_VERSION = "'` 0 命中）；C6（check_analysis_scope 仅 draft 阶段、剥离 style/script、缺/多双向判红、范围清单空则跳过——check_spec.py:858-905，与契约逐句对应）；C7（collect_evidence 六类引用路径 check_board.py:444-469、无 ledger 退出码 2、--json files/missing 两数组、SKILL.md Step 9 第 4 条证据保护一行已落）。

**契约没写但实现做了的（均为良性加法，无越权）**：emit 的 type 位置参数改可选（--args-file 需要，向后兼容）；gen-board 内部 `--degrade` 参数；sync-hub 的 gh api 回退通道（契约 §3 写了「GitHub raw/API」，API 在约内）；S10 的 sha 取文本读再 utf-8 编码（当前与字节 sha 等价：board.css 无 BOM、LF-only，`.gitattributes` `* text=auto eol=lf` 兜底；若未来 CSS 引入 BOM/CRLF 会误红，P3 备注）。

### 项 3：SKILL.md 拆分语义零丢失 — PASS

- **行数**：实测 `(Get-Content ship-it/SKILL.md).Count` = **355 ≤ 380** ✓（上限 400 不动：check_text.py 未被修改，test_c5_limit_constants_unchanged 钉住 `"ship-it/SKILL.md": 400`）。
- **下沉内容抽查 7 处（超出要求的 5 处），全部整段逐字保留于 `ship-it/references/clarification.md`，非关键词碰巧命中**：
  1. 追问纪律（每轮 3–5 问/编号/歧义最大在前/选择器/选项 2–4 个/推荐排第一/记录「查验→据此提问→用户答」）→ clarification.md:13，逐字 ✓；
  2. 团队模式需求分析师 + 契约互审 +「互审必须列出最危险的 1-3 个假设及验证方式」→ clarification.md:15，逐字 ✓（该段同时是迁移断言 `"**按需**派**需求分析师**"` 的新宿主）；
  3. 方案自审七项全文（含「选 C 不写对比 = 未通过自审」「降级 grep 注明精度有限」等判据）→ clarification.md:21-27，逐字 ✓；
  4. 中途变更三分流 2×2 表 + 冻结已通过 + backlog + 暂停六步 → clarification.md:55-70，表格四格与六步逐字 ✓；
  5. 契约作废四步 + 机器校验（signed→paused、pause 先落盘满足 mtime 因果、-redo 后缀、旧 spec 不复活）→ clarification.md:74-81，逐字 ✓；
  6. hash_scope 三取值与推断规则 + 实现文件定义（.md 不天然豁免）+ 签约前机器闸门清单 + J1 + 目标管理提问 → clarification.md:47-51，逐字 ✓；
  7. mini-spec 三门槛/4 行格式/资格不可自判 + 纯文档免流程判断口径 → clarification.md:85-87，逐字 ✓。
  另有四零件检查单正反例（:17）、五问门槛（:10）、技术蓝图（:33）、落盘 spec 节构（:37-39）、三问（:43）逐字保留。clarification.md:4 声明「与 SKILL.md 正文同等约束力；两处如有出入必须同步修正」，SKILL.md 文件地图已登记该文件（SKILL.md:33）。
- **正文保留核验（机器计数 + grep）**：铁律区块实数 **16 条**（SKILL.md:11-28）；流程总览表 **9 行**（① 问清楚…⑨ 收尾，:80-92）；反偷懒红线 **5 条**（:335）、反越权红线 **8 条**（:341）；签约提醒原文含「请发送“签约”两个字才可以」（:153 起）、验收提醒原文含「请发送“验收”两个字才可以」（:249 起）、「严格等于“签约”才写签约块」判定句均在正文 ✓。test_c5_core_sections_stay_in_skill（test_v5_5_0_tooling.py:186-191）钉住其中 6 个关键块。
- 微调备注：SKILL.md 压缩行「防膨胀一问」比原文少「不进 spec」四字（clarification.md:70 全文在），双层结构下语义无损。

### 项 4：测试真实性 — PASS

- **哈希核对（certutil 实测）**：`tests/test_board.py` SHA256 = `65351b48c22e7acaf95a7e1fc24fb73a61d69ab1b767d23b3a3d1a2ff8bc8a2d`；`tests/test_v5_5_0_tooling.py` SHA256 = `79d229db7ba4875ac42ba799686bb53930131f92b0a2f0f4318e2791b31e0ce3`——**与测试报告 pre/post 完全一致** ✓。用例数实测 73/17 = 报告口径 ✓；`gate-step4-suite.log`：`tests=215 failures=0 errors=0 skipped=4`（窗口 13:39:48..13:40:17）= 报告与 §9 口径 ✓；退出码 2 = SKIP 放行口径 ✓。时间线：test_v5_5_0_tooling.py mtime 13:39:47 < run_started 13:39:48（不变式成立；报告写「≤13:39:30」不精确，P3-6）。
- **抽查 8 条用例断言逻辑（覆盖 C1/C2/C6/C8/C9/C10，超出要求的 6 条），全部真验证、无恒真断言**：
  1. C1 `test_c1_gate_trace_only_within_round`（test_board.py:716-723）：new-round 后无本轮门禁直接 ring done → 断言 check **退出码 1** 且 stdout 含「环 1」——负向真断言（借旧轮门禁必须红）；
  2. C1 `test_c1_legacy_ledger_unchanged`（:743-751）：断言旧 ledger 的 meta **无 rounds 字段** + 重 derive 后 board.json **逐字节相等**（read_bytes 比对）——直接钉「向后兼容/幂等」不变式；
  3. C2 `test_c2_over_limit_degrades`（:935-949）：900 条合成事件 → 5 个独立断言（≤315KB 数值界、含「未嵌入」、指向 board.json、渲染条数 ≤200、board.json recent 仍 900 全量）——退化双向都验；
  4. C6 `test_c6_extra_issue_in_artifact_is_red`（test_v5_5_0_tooling.py:132-140）：对**本轮真实 analysis.html** 注入 `#777` → 退出码 1 + 输出含「多出」和「#777」；配套 missing（#25 全局改写→报「缺」，:142-149）与 style 剥离（#123456 色值不误报，:151-158）——正负向 + 误报防护三面；
  5. C8 `test_c8_tricky_chars_roundtrip`（test_board.py:821-830）：note 含 `「签约」（全角）`、反引号、`$env`、分号、管道 → JSON 相等断言逐字节无损 + stdout 断言「回读: at=」「type=ring」；
  6. C8 `test_c8_bad_json_rejected`（:832-838）：坏 JSON → 退出码 1 且 `ledger_lines() == []`（零写入直接验证）；
  7. C10 `test_c10_fingerprint_mismatch_is_red`（:998-1006）：hub.json 指纹改 `"0"*64` → 退出码 1 + 「hub 锁不一致」；配套 css 加一字节判红（:1008-1015）与无 hub.json 跳过（:1017-1023）；
  8. C9 `test_c9_hub_snapshot_consistency`（test_v5_5_0_tooling.py:233-247）：hub.json 四字段 + `css_sha256 == hashlib.sha256(board.css.read_bytes())` 实算比对。
- §9 核销表引用的 10 个用例名逐一 grep 存在于所引用文件（如 `test_c1_new_round_resets_progress`:682、`test_c4_no_version_literal_in_check_docs`:60、`test_c7_missing_evidence_is_red`:789 等），核销 ✅ 可追溯到用例文件+用例名+报告路径，非虚构。
- 各条款用例数与报告口径吻合：NewRoundTest(6)+NewRoundRenderTest(1)=7、SizeDegradeTest 4、ProtectEvidenceTest 4、ArgsFileTest 6、HubLockTest 4、C4 4、C5 4、C6 4、C9 2、C3 3，合计 42 条新增。

### 项 5：安全与边界 — PASS（1 项证据卫生问题）

- **凭据扫描**：`sync-hub.mjs` 全文无 token/密钥（匿名 raw → 失败回退本机 `gh api` 凭据，源码不含凭据值）；`tmp/hub_publish.py`、`tmp/kb_archive.py` 同样零硬编码凭据（走 `gh api`），kb_archive 的临时 body 文件用后即删（kb_archive.py:44-50）。crossrepo-log、测试报告、本报告均只写证据不写凭据值 ✓ 铁律 11。
- **P2 白名单（gh api 只读独立核对，非采信留痕自述）**：
  - living-styleguide 近 8 提交中本轮 4 笔：`b8a3cc6e dist/board.css`、`a7b5a91e dist/manifest.json`、`59cb308b projects/ship-it-board/DESIGN.md`、`e7408a9c CHANGELOG.md`——前三笔在 P2 字面内；**CHANGELOG.md 超出 P2 字面（spec:77 只列 dist/** 与 projects/ship-it-board/**）但为 C9 后置条件明文要求（spec:188「hub 侧 CHANGELOG 记一行」）**，契约内部矛盾，实现从 C9，本审查任务书的白名单口径亦含 CHANGELOG.md（见问题 P3-1）。更早提交（33840fd4 等）属往轮，非本轮写入。未触碰共享核心 DESIGN.md、sync-targets.json、其他 projects ✓ C9 不变式。
  - knowledge-base 本轮 5 笔提交全部落 `40-Archive/ship-it/dsh-project-memory/2026-12-04/**`（4 文件 + README）✓ 白名单内；回读列表 5 项与留痕一致。
  - 两仓库均普通 API 提交、线性历史，无 force push ✓。
  - 远端 `dist/board.css` 下载实算 sha256 = `6AB2FE5F…1621`、12798 字节，与本地/hub.json/manifest 四方一致 ✓。
- **.gitignore 新增条目**：仅 `.dsh-project-memory/`（带注释行），目录级精确匹配，不过宽 ✓。
- **证据卫生（P3-3）**：`docs/reviews/2026-12-05-v550-gate-step4-evidence.log` 文件头 `FF FE`（UTF-16LE），git 按二进制入库（提交 204d834 显示 `Bin 0 -> 7198`）——恰好踩中 board/README.md 已知限制第 6 条自己写的坑（「Windows 落门禁日志别用 PowerShell 的 `*>`：会写成 UTF-16，git 认成二进制」）。机器校验（存在性）不受影响，但 diff/grep 不可读，建议以 utf8NoBOM 重生成。其余 gate 日志为 UTF-8（suite.log 头 `EF BB BF`，文本可读）。
- tmp/ 目录现存 hub_publish.py、kb_archive.py、bench_board_size.py、.chunk-*.json、test-run*.json——均为本轮一次性脚本/产物，gitignore 覆盖（不入库），crossrepo-log 与 SKILL Step 9 已声明删除义务，Step 9 核验点。

### 项 6：三大危险假设（analysis.html:193-198）— 逐条验证状态

1. **假设 1：living-styleguide 推送凭据可用 — 已验证（替代通道）**。原计划 `git push --dry-run` 未执行：git clone 两次失败（connection reset / index-pack，crossrepo-log:8-9），按「一轮重试后切换」规则降级 gh api Contents 通道并记 D-027 决策（ledger 13:37:25，evidence=crossrepo-log，实测存在）。写权限以 4 笔 PUT 成功 + 回读列表 + **本审查独立 gh api 回读复核**证实；无 force push 语义。附注：git 智能 HTTP 通道当前已恢复可达（本审查 `git ls-remote origin` exit=0，origin/main=d15c91a；feature 分支尚未推远端，Step 7 前正常），Step 7 推分支时若再受阻按远端写边界规则处理。
2. **假设 2：SKILL 拆分测试耦合 — 已验证（结果绿），盘点清单与实际有出入**。现状：全量 215 条 0 失败；8 处断言 = 7 处钩子行保留原短语直接绿（test_board.py:390-418 的「可点击文件卡片/五问/范围锁定/草稿复核/签约提醒的时机与次数/选择器」等短语经 SKILL.md 压缩行保留，实测 grep 均在）+ 1 处迁移（test_reviewer_judge_contract.py:208 改「SKILL.md+clarification.md 合并文本」，§9 已登记）。**出入**：analysis.html:197 的盘点写「test_board 4 处、test_v5_2_1_reliability 3 处、test_process_gates 2 处、test_text_quality 短语集」——4+3+2=9 与「8 处」口径不合，且**唯一实际迁移点所在的 test_reviewer_judge_contract.py 不在盘点清单里**，即盘点漏了一处耦合面（正是该假设自己预警的「可能还有间接引用」），靠「拆分红一条修一条」预案接住，无语义丢失（P3-4）。
3. **假设 3：round 事件向后兼容 — 已验证（三层证据，含本审查独立复核）**。① fixture 层：`test_c1_legacy_ledger_unchanged` 断言旧 ledger derive 逐字节幂等 + meta 无 rounds 字段；② 实盘层：**本仓库真实 ledger（171 条、零 round 事件——本轮开轮早于 C1 落地，见下）经本审查独立跑 `check_board --root . --strict-style`，A 层「幂等：board.json 与重算结果一致」PASS、0 错 0 警**；③ 回归层：既有 test_board 48 条基线扩至 73 条全绿，套件 215 条无回归。**连带发现（P3-5）**：spec §1 五问⑤写「本轮看板以 new-round 自举开轮」，实际 ledger 无 round 事件——开轮发生于 2026-12-04T23:40:23，早于 C1 实现提交 39689ab（2026-12-05T12:55:14），以 9 条手工 `ring pending` 复位（ledger:131-139，note 自注「#40 修复前手工连发 pending（C1 落地后改用 new-round）」），且该差异已由主脑自登记 backlog **B-27**（ledger:157，P3，open，「A1 验收以演示 ledger 为准，下一轮实盘用 new-round 自举，验收时请用户复核此差异」）。A1 条款本身以演示 ledger 验收（用例满足），不构成 C1 条款不成立；属 DoD 措辞未字面达成 + 诚实自曝，**Step 6 验收时必须向用户明示**。

### 项 7：看板一致性 — PASS

- `python ship-it/board/check_board.py --root . --strict-style` → **PASS（0 错误 / 0 警告）**，24 项全绿：A 层（171 条事件格式/时间单调/时区 +08:00/53 条 gate 全 by=gate/22 个完成环有据/27 条决策依据可追/**幂等一致**）、B 层（current.step=5、rings 1..9 连续、signed↔Step 5 状态一致）、C 层（设计锁 v1 一致 + **S10 hub 锁一致 xianzhe-zhao/living-styleguide@main**）——本审查独立实跑，非采信自述。
- `--root ship-it/board/example --strict-style` → **PASS（0 错 0 警）** ✓（C 层按设计读工具目录自身的 css/lock/hub，故 example 根也显示 hub 锁一致；测试报告「example 无 hub.json 跳过 S10」一句描述的实为 HubLockTest fixture 场景，与实际输出措辞不符，见 P3-6，无功能影响）。
- `--protect-evidence` 实跑 → PASS 退出码 0，清单含 step3/step4 全部 gate 日志，无 MISSING ✓。
- **ledger 事件抽核 3+ 条（与 git/文件事实比对）**：
  1. `gate check_spec/spec @2026-12-05T00:14:15 exit=0 log=docs/reviews/2026-12-05-v550-gate-spec.log` → 日志存在，内容（8 行）与本审查独立重跑输出**逐字一致**（sign=37d3285c…、PASS 0/0）✓；
  2. `ring 2 done @00:14:16 note「用户发「签约」，sign_hash=37d3285c」` → spec frontmatter signed_at=00:09:09、sign_quote=签约、sign_hash 前缀吻合；spec 首提交 29a3a2f（00:15:03）实测 **docs-only**（15 个文件全为 docs/board、docs/reviews、ship-it/docs/specs），早于首个实现提交 39689ab（12:55:14）✓ spec-first 与 docs-only 铁律成立；
  3. `gate tests.run_suite/step4 @13:45:53 exit=2 log=gate-step4-suite.log` → 日志存在且 `tests=215 failures=0 errors=0 skipped=4` 与测试报告/§9 一致；`ring 4 done @13:45:53` 引用的 protect-evidence 日志存在（UTF-16 问题见 P3-3）；提交 204d834（13:45:55）恰在事件后落盘测试报告 ✓；
  4. `decision D-027 @13:37:25 evidence=crossrepo-log` → 文件存在，所述 API 通道事实经本审查 gh api 独立回读全部吻合 ✓。
- 看板当前态与流程位置一致：ring 5 active note「核销表已回填 10/10；等独立审查报告（reviewer-v550）后跑 verify」——与本报告产出时点吻合 ✓。

---

## 问题清单

| # | 严重度 | 问题 | 建议 |
|---|---|---|---|
| 1 | **P2** | spec §2「变更涉及的文件清单」不完整：`tests/test_v5_5_0_tooling.py`（新用例主文件，§2 点名的 test_process_gates.py/test_text_quality.py 反而未动）、`tests/run_suite.py`、`tests/test_reviewer_judge_contract.py`、`.dsh-project-memory/*`（解除跟踪）、13 个 `docs/reviews/2026-12-05-v550-*` 证据文件均在清单字面之外。每项都有条款授权或 §9/变更类型节登记，但 §2 在 hash scope 内无法事后补列 | 按 C12「清单外只告警不阻塞」处理：在 PR 说明与本 deviations 清单逐条列出，Step 6 验收时向用户明示取得认可；下轮 spec 起草时把「按版本命名的新测试文件 + run_suite 注册 + 证据文件日期通配」写进清单模板 |
| 2 | P3 | 契约内部矛盾：P2（spec:77）living-styleguide 白名单不含 CHANGELOG.md，C9 后置（spec:188）却要求「hub 侧 CHANGELOG 记一行」；实现按 C9 写入（提交 e7408a9c，普通提交、带 sha 条件更新） | 下轮 spec 把 CHANGELOG.md 补进 P2 白名单，或 C9 改为写入 projects/ship-it-board/ 下的变更记录 |
| 3 | P3 | sync-hub `--check` 网络失败时退出码 0（本地校验 PASS + WARN），与契约 §3「网络失败 → 退出码 1」字面有解释空间（C10 失败行为条款限定 sync 模式，实现合规；脚本头注释 :9 已自声明该语义） | 下轮契约明确 `--check` 的离线降级语义；或给 `--check` 加 `--require-online` 严格模式 |
| 4 | P3 | `docs/reviews/2026-12-05-v550-gate-step4-evidence.log` 为 UTF-16LE（头 FF FE），git 按二进制入库，违反 board/README 已知限制第 6 条自身纪律；机器存在性校验不受影响，人工 diff/grep 不可读 | Step 9 前以 utf8NoBOM 重生成该日志并重跑 protect-evidence 留痕（注意重生成会改变文件哈希，需在重跑后的新日志中自证） |
| 5 | P3 | analysis.html 假设 2 盘点（test_board 4 + v5_2_1 3 + process_gates 2 + text_quality 短语集）与「8 处」总数口径不合，且漏列了唯一实际迁移点所在的 test_reviewer_judge_contract.py——盘点不完整被「红一条修一条」预案接住，结果无语义丢失 | 复盘登记：SKILL 内容断言盘点应以 `grep -r "SKILL.md" tests/` 全量为准而非按文件印象列举 |
| 6 | P3 | 措辞/精度两处：①测试报告「两文件最后修改时间 ≤13:39:30」不精确（test_v5_5_0_tooling.py 实际 mtime 13:39:47，仍早于 run_started 13:39:48，不变式未破坏）；②「example 无 hub.json 跳过 S10」与实际输出不符（example 根运行时 C 层读真实工具目录的 hub.json，S10 执行且通过；跳过场景由 HubLockTest fixture 钉住）；③spec §1 五问⑤「本轮看板以 new-round 自举开轮」未字面达成（ledger 无 round 事件，开轮为 9 条手工 ring pending @12-04 23:40:23，早于 C1 实现），已由 B-27（ledger:157）自登记并请用户验收复核 | 修正报告两处措辞；**Step 6 验收汇报必须向用户明示 B-27 差异**（A1 以演示 ledger 验收已满足，实盘自举顺延下一轮） |
| 7 | P3 | 潜在脆弱点（当前均无害）：①check_board S10 用文本读+utf-8 编码算 sha，与字节 sha 的等价性依赖 board.css 无 BOM/LF-only（.gitattributes eol=lf 兜底中）；②gen-board 退化模式下轮次分隔线编号基于截断后的 recent 重数（roundNumbers 从 2 起算），多轮+退化极端场景编号可能偏移（纯展示层）；③退化后仍超 105% 时只 WARN 不判红（数据构成极端场景，现有用例 900 条/决策密集 400 条均守住 ≤315KB） | ②③登记 backlog 下轮跟进；①可在 S10 改用 read_bytes 消除文本/字节二义 |

**BLOCK 级问题：无。** C1–C10 各条款的后置条件、失败行为、不变式均经实现代码逐条对照 + 用例断言核读 + 机器闸门独立复跑（check_spec/check_board 双根/protect-evidence/certutil 哈希/gh api 回读）验证成立。

## 附：本审查独立执行的只读命令清单

`git status/log/diff --stat/show --stat`（范围与提交时序）；`certutil -hashfile`（两测试文件 SHA256）；`python ship-it/scripts/check_spec.py … --stage spec`（sign_hash 复算 PASS）；`python ship-it/board/check_board.py --root . --strict-style`、`--root ship-it/board/example --strict-style`、`--root . --protect-evidence`（均 0 错 0 警/PASS）；`git ls-files .dsh-project-memory`（0 命中）；`git ls-remote origin`（exit=0，origin/main=d15c91a）；`gh api`（两仓库 contents/commits/manifest/board.css 只读回读，含远端 css 字节 sha256 实算）；grep/行数统计（SKILL.md 铁律 16、流程表 9 行、红线 5+8、提醒原文、用例名存在性）。未运行会写盘的命令（derive/全量套件/gen-board 均未跑，幂等性经 check_board A 层只读复核）。
