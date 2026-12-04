---
name: board-demo
version: 1.0.0
revision: 1
status: signed
sign_quote: 签约
sign_hash: 3a7f5c9e2b8d4f6a1c0e7b3d9a5f2e8c4b1d6a9e7c3f0b5d8a2e6c1f4b7d0a93
signed_by: 用户
signed_at: 2026-12-04T09:30:00+08:00
---

# 看板演示 spec（示例，供 check_board / gen-board 自测）

这不是真实 spec，只用来演示看板数据契约。

## 1 背景与目标

演示 `board.json` 的字段与机器校验。

## 5 契约条款

- C1 看板能从 board.json 生成，且 `window.__boardExport()` 返回同一份数据。
- C2 决策台账每条必须有可追的依据路径。

## 6 验收标准

- [ ] A1 `gen-board.mjs` 生成 BOARD.html / BOARD.md。
- [ ] A2 `check_board.py` 在正常数据上退出码 0。
