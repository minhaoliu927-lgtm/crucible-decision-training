---
name: crucible-decision-training
description: Connect Codex to a local Crucible trading decision-training server for post-trade review, pre-trade decision preparation, position-sizing constraints, declared principles, quick pass/record capture, strategy-card generation, and retort challenges. Use when the user asks to review a trade, asks whether a ticker can be traded or how much size is allowed, wants Codex to remember a trading principle, or wants to route a trading decision through Crucible. This skill is connection-first and must not provide investment advice, place trades, or claim access to Crucible history unless the local server is connected.
---

# Crucible Decision Training

Use this skill as the Codex-facing entrance to the user's local Crucible product. Crucible Server is the system of record and the decision-training brain. The skill routes intent, checks connection, calls local APIs, and presents results without pretending to remember history on its own.

## Core rule: connection first

Start every Crucible task by checking whether the local server is reachable.

```bash
python scripts/crucible_client.py check
```

If the skill is running from another working directory, use the absolute path to `scripts/crucible_client.py`. Use `--base-url` when the server is not on `http://127.0.0.1:3001`.

- If disconnected: state that Crucible is not connected. Only organize facts, identify missing fields, and produce a draft that the user can later submit. Do not retrieve history, cite principles, update strategy cards, trigger retorts, or say anything was saved.
- If connected: send the user's request into Crucible through the local API. Treat strategy cards, declared principles, decisions, and retorts returned by Crucible as authoritative product outputs.

Read `references/api-contract.md` before making direct API calls or changing client behavior. Read `references/workflows.md` when choosing the user-facing flow or output template.

## Financial and product boundaries

Never tell the user to buy, sell, short, hold, or place an order. Never say that an order can be placed as a final recommendation. Never produce a brokerage-ready order ticket.

For pre-trade requests such as "can I trade this ticker" or "how much size is allowed", convert the request into a constrained decision record:

- Require user-provided facts: symbol, direction, horizon, entry trigger, planned stop, invalidation condition, basis, maximum acceptable loss, and relevant existing exposure.
- If risk cap and stop distance are known, calculate only a conditional maximum size:
  - shares/contracts cap = `max_loss / abs(entry_price - stop_price)`
  - notional cap = `shares_cap * entry_price`
  - percentage-stop approximation = `max_loss / stop_distance_pct`
- Label the result as pending user confirmation and ask the user to confirm or revise the plan.
- If price, stop, or max loss is missing, ask for the missing fact instead of estimating it.

Do not fetch live market data unless the user explicitly asks and the environment has an approved source. If external data is used, label it as external and time-sensitive.

## Route user intent

Use these routes:

- Post-trade review: the user asks to review a trade, explain a win/loss, or debrief a ticker.
  - Connected: send the trade narrative to Crucible The Loop. If the user provided structured execution facts, optionally use the trade import endpoint after confirming the fields are factual.
  - Disconnected: produce a review draft with missing facts and no historical claims.
- Pre-trade decision: the user asks whether a ticker can be traded, whether a setup can be taken, or how much size is allowed.
  - Connected: send the decision into The Loop and surface strategy-card updates, missing fields, retorts, and a conditional sizing cap.
  - Disconnected: create a draft strategy card and list the facts needed before submission.
- Declared principle: the user asks Crucible to remember a rule, principle, constraint, or discipline.
  - Connected: call `declare-principle`.
  - Disconnected: produce a `/rule <statement>` draft.
- Quick pass: the user says they passed, resisted chasing, or chose not to take the trade.
  - Connected: call `quick-pass`.
  - Disconnected: produce a `/pass <statement>` draft.
- Quick record: the user wants to capture a fast intraday note, trade, or observation.
  - Connected: call `quick-record`.
  - Disconnected: produce a `/quick <statement>` draft.

## Connected execution pattern

Prefer the bundled client for simple operations:

```bash
python scripts/crucible_client.py send --text "Review this trade: ..."
python scripts/crucible_client.py send --text "Can I trade NVDA, and what is the constrained size cap? ..."
python scripts/crucible_client.py declare-principle --statement "Max loss per single ticker is 1% of account equity"
python scripts/crucible_client.py quick-pass --statement "NVDA pass: resisted chasing because the entry trigger did not appear"
python scripts/crucible_client.py quick-record --statement "NVDA intraday observation: post-earnings gap but no pullback confirmation"
```

When using `send`, preserve the user's wording as much as possible. The Loop is designed to ask one question at a time and update strategy cards through the product. Do not compress away emotion, uncertainty, FOMO, revenge, hesitation, or discipline cues; Crucible needs them for mind-state and retort logic.

After a connected response, present:

1. Crucible's assistant text, briefly.
2. Any strategy-card update: symbol, direction, horizon, trigger, stop, invalidation, basis, position, specificity, missing fields.
3. Any retort insight, clearly marked as Crucible's challenge.
4. What was saved or not saved.
5. The next user confirmation needed.

## Disconnected draft pattern

When disconnected, be useful but modest:

- Say that Crucible is disconnected and this turn will not retrieve history or write into the product.
- Organize the facts the user gave.
- List missing fields in the same shape Crucible expects.
- Produce a paste-ready draft, such as:
  - `/rule ...`
  - `/pass ...`
  - `/quick ...`
  - a paste-ready draft strategy card for later submission to Crucible
- Do not invent historical principles, past performance, retorts, or saved state.

## Public-skill hygiene

Keep this skill safe to publish:

- Do not include local database files, API keys, private trade data, exact private prompts, or user-specific principles.
- Keep product-specific integration points as API contracts and behavioral boundaries.
- Let the local Crucible app own private memory, model configuration, retrieval, consolidation, and retort generation.
