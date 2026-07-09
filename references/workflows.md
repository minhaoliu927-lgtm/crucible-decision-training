# Crucible workflows and output templates

Use these templates to keep Codex aligned with Crucible's product boundary.

## Post-trade review

Use when the user says: “帮我复盘一下这次交易”, “复盘这笔”, “为什么亏/赚”, “这笔交易哪里错了”.

### Connected flow

1. Send the user's narrative to The Loop with `crucible_client.py send`.
2. Preserve raw facts and emotion cues.
3. If Crucible returns a strategy card, summarize it.
4. If Crucible returns a retort, label it as “Crucible 回嘴”.
5. If the user provided complete factual trade data and wants recording, call `/api/trades/manual`.
6. End with the next missing fact or user confirmation.

### Disconnected flow

Use this shape:

```markdown
未连接 Crucible，本轮不会检索历史或写入产品。

已给事实：
- 标的：
- 方向：
- 入场：
- 出场：
- 数量/仓位：
- 初始风险：
- 当时情绪：
- 依据：
- 失效条件：
- 实际是否触发失效：
- 是否遵守：

缺失事实：
- ...

待提交复盘草稿：
...
```

## Pre-trade decision and sizing

Use when the user asks: “XXX 能不能下单”, “多少可以”, “这笔能不能做”, “仓位怎么定”.

### Required facts before sizing

- symbol
- direction
- horizon
- entry trigger
- planned stop
- invalidation condition
- basis
- maximum acceptable loss
- current exposure / correlated exposure

Ask for missing risk facts instead of estimating them.

### Conditional sizing language

Use “上限”, “约束”, “待确认”, not “建议买入/卖出”.

If entry and stop are prices:

```text
单股/单份风险 = |入场价 - 止损价|
数量上限 = 最大可亏 / 单股风险
名义仓位上限 = 数量上限 × 入场价
```

If stop is a percentage:

```text
名义仓位上限 = 最大可亏 / 止损百分比
```

### Connected output template

```markdown
Crucible 已连接。

当前状态：待用户确认，不是下单指令。

策略卡摘要：
- 标的/方向：
- 周期：
- 入场触发：
- 计划止损：
- 失效条件：
- 依据：
- 仓位/风险：
- specificity：
- 缺失字段：

条件仓位上限：
- ...

Crucible 回嘴：
> ...

下一步确认：
...
```

### Disconnected output template

```markdown
未连接 Crucible，本轮只整理待提交草稿，不检索历史、不写入产品。

待提交策略卡草稿：
- 标的/方向：
- 周期：
- 入场触发：
- 计划止损：
- 失效条件：
- 依据：
- 最大可亏：
- 现有暴露：

还不能计算仓位，因为缺少：
- ...
```

## Declared principle

Use when the user states a durable rule: “以后我不追财报高开”, “记住：单一标的最多亏 1%”.

Connected: call `declare-principle`.

Disconnected: return a paste-ready draft:

```text
/rule <用户原则>
```

## Quick pass

Use when the user chose not to trade: “我忍住没追”, “这笔放弃”, “没做”.

Connected: call `quick-pass`.

Disconnected:

```text
/pass <标的 + 放弃原因 + 当时情绪>
```

## Quick record

Use for quick intraday capture: “快速记一笔”, “盘中记录”, “刚刚追了/观察”.

Connected: call `quick-record`.

Disconnected:

```text
/quick <一句话事实 + 情绪线索>
```
