# 2026-11-28 代码安全员审查报告（代码审查 + 安全检查）

角色：代码安全员
审查者：security
会话标识：security / 2026-11-28
审查时间：2026-11-28T00:20:57+08:00（启动）至 落盘时
spec：ship-it/docs/specs/2026-11-28-rename-and-limit-bump.md
spec_revision：1
spec_hash：6f875a909f26bec5db9a6b75a912bc9fd8e4644ea23eaaf91b27fb42c666192b
hash_scope：sections_1_8_a_normalized
汇总来源：无子代理报告（叶子会话，security 自行审查）
未参与编码声明：是
未参与 spec 编写声明：是

## 审查结论：PASS

本次改动（v5.4.0：改名 + 行数上限提升 + 删除互引校验 + 清理死引用）代码审查通过、安全检查无新增攻击面。四项审查重点全部核实清洁，无阻塞性问题。下方列非阻塞观察项。

## 改动文件清单（代码部分，均已审查）

| 文件 | 改动概要 | 审查结果 |
|---|---|---|
| ship-it/scripts/check_text.py | docstring 更新；DEFAULT_GIT_PUSH 路径 git-push-firewall→gitpush；LIMITS ship-it 360→400、键名 git-push-firewall→gitpush；fallback 路径改名；texts/warnings/errors 文案改名；删除互引校验两块（原 277-280 行） | PASS |
| tests/test_v5_1_0_self_consistency.py | test_c7 断言 350→400；函数名 test_c7_skill_md_under_350→_under_400；docstring 同步 | PASS |
| tests/test_text_quality.py | GPF/GPF_SCRIPT 路径改名；GPF_BASE 标题改名；test_c1/c2/c3 删互引断言；test_c4 删互引 FAIL 用例 + 行数断言 360→400；skipUnless 文案改名 | PASS |
| tests/test_process_gates.py | 删 test_c8 中引用已删 spec 2026-11-18-... 的 subTest 块；fixture gpf/SKILL.md 标题改名 | PASS |
| ship-it/SKILL.md | version 5.3.0→5.4.0 | PASS |
| ship-it/CHANGELOG.md / CHANGELOG.md | v5.4.0 版本节 | PASS |

## 四项审查重点核实

### 重点 1：改名是否遗漏导致路径断裂（git-push-firewall→gitpush 活代码+测试）

- `grep git-push-firewall` 于 `ship-it/scripts/` → No matches。
- `grep git-push-firewall` 于 `tests/` → No matches。
- `grep git-push-firewall` 于 `ship-it/SKILL.md` → No matches。
- `grep git-push-firewall` 于 `README.md` → No matches。
- 活代码与测试已全部改名，无路径断裂。
- 历史 spec/reviews 保留原名（spec C3 决策：历史档案忠实记录当时事实，不追溯），符合契约。
- CLI 参数名 `--git-push` / `--allow-missing-git-push`（check_text.py:221/223）刻意保留未改——这是稳定公开契约，改名会破坏调用方与 CI，保留正确。

**结论：清洁。**

### 重点 2：删互引校验是否误删其他校验（边界语/禁词/PR授权语）

读 `ship-it/scripts/check_text.py:275-287` 确认删互引后保留下来的校验：

```python
ship_text = texts.get("ship-it/SKILL.md", "")
git_text = texts.get("gitpush/SKILL.md", "")
for phrase in BOUNDARY_SHIP:            # 边界语（ship-it）— 保留
    if phrase not in ship_text: ...
for phrase in BOUNDARY_GIT_PUSH:        # 边界语（gitpush）— 保留
    if git_text and phrase not in git_text: ...
for phrase in GIT_PUSH_AUTH:           # PR/合并授权语 — 保留
    if phrase in git_text: ...
check_contradictions(ship_text, errors)            # 矛盾计数 — 保留
check_doc_quality(texts, errors, warnings, ...)    # 文档质量 — 保留
```

- 常量定义仍在：`FALLBACK_BANNED`（:50）、`BOUNDARY_SHIP`（:51）、`BOUNDARY_GIT_PUSH`（:52）、`GIT_PUSH_AUTH = ["可创建 PR", "可合并"]`（:55）。
- `check_file(..., banned, ...)`（:267-272）仍传 banned 做禁词检查。
- 删除的仅是原 277-280 行的两块互引 error（`if "git-push-firewall" in ship_text` / `if "ship-it" in git_text`），其余校验完整。
- test_text_quality.py 同步删除 C1/C2/C3/C4 中的互引断言与互引 FAIL 用例，但各 test 的其他断言（传输边界、禁词、PR/合并授权语、行数）保留。

**结论：删除外科手术式，未误删其他校验。清洁。**

### 重点 3：行数上限 400 在 check_text.py 及测试是否一致、无半改

| 位置 | 旧值 | 新值 | 核实 |
|---|---|---|---|
| check_text.py LIMITS["ship-it/SKILL.md"] | 360 | 400 | ✓ |
| check_text.py docstring | <=350 行 | <=400 行 | ✓ |
| test_v5_1_0_self_consistency.py test_c7 | 350 | 400 | ✓ |
| test_text_quality.py test_c2 | 360 | 400 | ✓ |
| test_text_quality.py test_c3 | 360 | 400 | ✓ |
| test_text_quality.py test_c4 pad_lines | 360/361 | 400/401 | ✓ |

- `grep (splitlines\(\)\s*,\s*(350|360))|...` 于 `tests/` → No matches（无旧字面量残留）。
- `grep (360|350)` 于 check_text.py → No matches。
- 三处对齐 400，消除了原本 350（test_c7）与 360（check_text LIMITS）的口径分裂（spec 背景所述既有不一致已修复）。

**结论：一致，无半改。清洁。**

### 重点 4：test_c8 死引用清理是否误伤邻近其他校验

- 被引 spec `ship-it/docs/specs/2026-11-18-process-violation-retrospective-and-gates.md` 经 `Test-Path` 确认 absent（commit 1e3fca7 已删，死引用属实）。
- test_process_gates.py test_c8 删除的是引用该已删 spec 的 `legacy = run_py(...)` subTest 块（断言 legacy mode + 跳过 --git-check）。
- 其上方的 `with self.subTest(base=base):` 历史 base 迭代循环完整保留（diff 显示仅删 legacy 块，紧接 `def test_c9`）。
- fixture gpf/SKILL.md 标题 `# git-push-firewall`→`# gitpush` 改名一致，不影响 fixture 其余内容。

**结论：外科手术式删除，未伤及邻近校验。清洁。**

## 安全检查（增量）

- 本次改动均为本仓库 Python 测试与检查脚本 + Markdown 版本/变更记录，无外部输入面、无依赖新增、无网络/权限/数据操作。
- 改名为字符串/路径常量替换，无路径穿越或注入风险（路径经 `resolve_inside` + `is_inside` 仓库根校验，逻辑未改）。
- 删除的互引校验属质量门禁非安全门禁；其删除为 spec C4 🔒 受保护规则变更，经用户二轮确认（spec decisions 字段记载），合规。
- **安全增量结论：自上次周期审查（2026-11-26）无新增攻击面。**

## 语法自检

- `python -m py_compile ship-it/scripts/check_text.py tests/test_v5_1_0_self_consistency.py tests/test_text_quality.py tests/test_process_gates.py` → EXIT=0。

## 非阻塞观察项（供 lead 参考，不阻塞）

1. CLI 参数名 `--git-push` / `--allow-missing-git-push` 与 skill 新名 `gitpush` 存在轻微命名不一致（flag 仍含连字符 "git-push"）。这是稳定公开契约，保留避免破坏调用方/CI，可接受；如未来要统一，需单独 spec 评估调用方影响。
2. test_text_quality.py 5 个失败（test_c1/c3/c4/c5/c11）根因为本机 gitpush skill 自身超标（121 行 > 60、缺边界语、缺 push-via-api.js），非本次仓库代码问题，已记 `docs/backlog.md` 另开新 spec——此项不属本次审查范围，记录备查。

## 只读边界声明

本会话仅写 `docs/reviews/2026-11-28-security-start.md` 与本报告 `docs/reviews/2026-11-28-security-review.md`（7 类审查记录之 security-start/security）；未改代码/spec/测试/任务树；未执行测试（测试属测试员职责，本次仅做 py_compile 语法自检作为代码审查证据）；未审契约；凭据不入文档/脚本/commit。
