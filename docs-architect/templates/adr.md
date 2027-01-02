# ADR 模板（Architecture Decision Record）

```markdown
# ADR-0001 决策标题

- 状态：proposed | accepted | superseded
- 日期：YYYY-MM-DD
- 决策者：
- 关联：spec / issue / 文档 ID

## 背景

约束、现状、为什么现在要决策。

## 选项

| 选项 | 优点 | 缺点 | 成本 |
|---|---|---|---|
| A |  |  |  |
| B |  |  |  |

## 决策

选了什么，为什么；放弃了什么。

## 影响

受影响模块、接口、数据、文档；回滚方式。

## 后续

需要跟进的 issue / 文档更新。
```

要求：一个 ADR 只记一个决策；被替代时状态改 `superseded` 并链到新 ADR。
