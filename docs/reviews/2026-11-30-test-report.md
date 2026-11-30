# 2026-11-30 测试报告

## 概要

| 项 | 值 |
|---|---|
| spec | ship-it/docs/specs/2026-11-30-v5.4.0-backlog-fixes.md |
| spec_revision | 1 |
| spec_hash | 990b7c5f0aa8893fd6a3b350bd0348d712caa63198dc1472d1db3297fbe29acb |
| 版本 | v5.4.1 |
| 运行时间窗 | 2026-11-30T09:05:00+08:00 .. 2026-11-30T09:06:00+08:00 |

## 核销用例 PASS 记录

- `test_c1_transport_boundary` ✅ PASS（C1：gitpush SKILL.md ≤60行 + 边界语 + push-via-api.js）
- `test_c3_text_quality` ✅ PASS（C1：gitpush ≤60行）
- `test_c4_check_text` ✅ PASS（C1：check_text 校验 gitpush 合规）
- `test_c5_gates` ✅ PASS（C1：check_text PASS）
- `test_c11_gates` ✅ PASS（C1：check_text PASS）
- `test_c2_remote_write_boundary` ✅ PASS（C2：ship-it 远端写边界）
- `test_c10_changelog_has_v5_1_0` ✅ PASS（C4：版本号 v5.4.1 三处一致）

## 测试执行

### test_text_quality(本次 C1 核心验证)

命令：`python -m pytest tests/test_text_quality.py -q`
结果：6 passed, 39 subtests passed

| 用例 | 文件 | 结果 | 说明 |
|---|---|---|---|
| test_c1_transport_boundary | tests/test_text_quality.py | ✅ PASS | C1：gitpush SKILL.md ≤60行 + 边界语 + push-via-api.js |
| test_c2_remote_write_boundary | tests/test_text_quality.py | ✅ PASS | C2：ship-it 远端写边界 |
| test_c3_text_quality | tests/test_text_quality.py | ✅ PASS | C1：gitpush ≤60行 |
| test_c4_check_text | tests/test_text_quality.py | ✅ PASS | C1：check_text 校验 gitpush 合规 |
| test_c5_gates | tests/test_text_quality.py | ✅ PASS | C1：check_text PASS |
| test_c11_gates | tests/test_text_quality.py | ✅ PASS | C1：check_text PASS |

**上一轮 5 失败全部转绿**（test_c1/c3/c4/c5/c11），根因（本机 gitpush skill 不合规）已修复。

### 机器闸门

| 闸门 | 命令 | 结果 | 说明 |
|---|---|---|---|
| check_spec --stage spec | check_spec.py ... --stage spec | ✅ PASS | 签约有效 |
| check_docs --root . | check_docs.py --root . | ✅ PASS | 版本号 v5.4.1 三处一致 |
| check_roles verify | check_roles.py --date 2026-11-30 --stage verify | ✅ PASS(C12 豁免生效) | C3 轮间隔豁免生效,无轮间隔错误 |

## 测试文件 hash 证据块

### tests/test_text_quality.py
- path: tests/test_text_quality.py
- pre_sha256: 5635e47194390f6a22fb896a9905cdbee9af6dbd84afcd639aa2073aad1fbb42
- post_sha256: 5635e47194390f6a22fb896a9905cdbee9af6dbd84afcd639aa2073aad1fbb42
- run_started_at: 2026-11-30T09:05:00+08:00
- run_finished_at: 2026-11-30T09:06:00+08:00

### ship-it/scripts/check_roles.py
- path: ship-it/scripts/check_roles.py
- pre_sha256: 06edcae94bc500b8ef6e460babf1f4e2a67ab5e863781fe90bb1b602d8303b67
- post_sha256: 06edcae94bc500b8ef6e460babf1f4e2a67ab5e863781fe90bb1b602d8303b67
- run_started_at: 2026-11-30T09:05:00+08:00
- run_finished_at: 2026-11-30T09:06:00+08:00

### tests/test_v5_1_0_self_consistency.py
- path: tests/test_v5_1_0_self_consistency.py
- pre_sha256: 172e29dacd58f19e2b8fa37fe76688e846e0e9eb8c4bd4939606a5071af46c32
- post_sha256: 172e29dacd58f19e2b8fa37fe76688e846e0e9eb8c4bd4939606a5071af46c32
- run_started_at: 2026-11-30T09:05:00+08:00
- run_finished_at: 2026-11-30T09:06:00+08:00

## 分级回归

轻量冒烟：test_text_quality 6 用例全绿（上一轮 5 失败转绿）;check_docs PASS;check_roles verify C12 豁免生效。

## 结论

本次改动 C1（gitpush skill 合规）、C2（§2.12 勘误）、C3（轮间隔豁免）、C4（版本号 v5.4.1）均达标。上一轮遗留的 test_text_quality 5 失败全部转绿，C12 轮间隔 DEVIATION 消除。
