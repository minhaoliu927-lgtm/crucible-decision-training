# Crucible local API contract

Default base URL: `http://127.0.0.1:3001`.

The Skill is a thin client. Prefer calling these endpoints through `scripts/crucible_client.py` unless direct HTTP is more convenient.

## Connection check

Use `GET /api/topology` as the read-only connection probe.

Success means the local Crucible HTTP server is reachable. It does not guarantee model calls will succeed.

## Sessions and The Loop

### `POST /api/sessions`

Creates a new Crucible session and returns:

```json
{ "sessionId": "..." }
```

### `POST /api/sessions/:id/messages`

Body:

```json
{ "text": "user message" }
```

Response is Server-Sent Events where each line begins with `data:`.

Known event shapes:

```json
{ "type": "text_delta", "text": "..." }
{ "type": "strategy_card_update", "card": {}, "breakdown": {}, "missingFields": [] }
{ "type": "retort_insight", "text": "...", "mode": "A", "citedPrinciple": "...", "citedRecord": null }
{ "type": "done" }
{ "type": "error", "message": "..." }
```

Use the assistant text and `strategy_card_update` as product output. Use `retort_insight` as Crucible's own challenge, not as a new recommendation invented by the Skill.

## Principles and decision shortcuts

### `POST /api/principles/declare`

Body:

```json
{ "statement": "单一标的最大亏损不超过账户 1%" }
```

Returns a declared or merged principle. Use only when the user explicitly wants Crucible to remember a rule, principle, discipline, or constraint.

### `POST /api/quick-pass`

Body:

```json
{ "statement": "NVDA 忍住没追，因为入场触发没出现" }
```

Writes a `DecisionRecord` with kind “放弃”. Use for explicit non-trades and avoided impulses.

### `POST /api/quick-record`

Body:

```json
{ "statement": "NVDA 盘中观察，财报后高开但没有回踩确认" }
```

Writes a quick decision record. Use for fast intraday notes when a full The Loop session would be too heavy.

### `PATCH /api/decisions/:id/mind-state`

Body:

```json
{ "mindState": "平静/纪律" }
```

Use only when the user corrects a decision's inferred emotion. Valid values are Crucible domain values such as `FOMO`, `贪婪`, `恐惧`, `报复性`, `犹豫`, and `平静/纪律`.

## Star map

### `GET /api/topology`

Returns session topology and per-session digests. Use as a connection probe or to orient across sessions.

### `GET /api/sessions/:id/star-detail`

Returns session detail with memory, strategy-card summaries, and principles linked to the session.

Use this only for connected historical context. If unavailable, do not claim memory or principle retrieval.

## Trade import endpoints

Use these only when the user has provided factual trade data and has implicitly or explicitly asked to record it.

### `POST /api/trades/manual`

Required body fields:

```json
{
  "symbol": "NVDA",
  "direction": "long",
  "openPrice": 210,
  "openAt": "2026-07-09",
  "qty": 10
}
```

Optional fields include `closePrice`, `closeAt`, `pnl`, `initialRiskAmount`, `exposureTags`, `hypothesisCardId`, `invalidationTriggered`, `respected`, `mindState`, and `rationale`.

When `closePrice` is supplied, `initialRiskAmount`, `invalidationTriggered`, and `respected` are required by the domain rules.

### `POST /api/trades/import-csv`

Body:

```json
{ "csv_content": "..." }
```

### `POST /api/upload` then `POST /api/trades/import-ocr`

Upload a PNG/JPG first, then call OCR with:

```json
{ "image_path": "tmp/crucible/uploads/..." }
```

Do not assume model vision; Crucible currently treats OCR as a local tool flow.
