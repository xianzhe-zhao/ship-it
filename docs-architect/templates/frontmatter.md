# frontmatter 规范模板

> 所有 `docs/` 下的规范类文档必须带 frontmatter；证据类（reviews）可只带最小字段。

```yaml
---
id: docs-readme              # 稳定 ID（slug），深链用它
title: 文档地图
type: index                  # index | guide | spec | review | adr | archive
audience: [human, agent]     # 读者类型
authority: canonical         # canonical | reference | historical
status: active               # active | deprecated | archived
owner: team-or-person
version: 1.0.0
updated: 2026-12-08
supersedes: []               # 替代的旧文档 ID
redirect_from: []            # 旧路径，供重定向
summary: 一句话说明本文用途与适用范围。
---
```

## 字段判据

- `id` 全局唯一；改动必须同步 `redirect_from`。
- `authority=canonical` 的文档同一主题只能有一份。
- `status=deprecated` 必须写替代文档 ID。
- `updated` 与 git 最后修改时间差 >30 天时，review 需复核。
