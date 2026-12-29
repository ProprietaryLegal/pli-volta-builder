# Phase 9: Research for new optimizations

**Entry:** the ranked list runs dry, or the owner asks "find the next optimization". It is also part of stage 1 of a staged
campaign.

**Goal:** new rows in `IDEAS.md`, each with a size, each ready for an agent or for phase 6.

## Where to look, in this order

1. **Upstream, swept again** (`01-upstream.md`). At every pass also: does an engine now ship a complete package for this model
   that is better than the one being tuned? Moving to it can be worth more than any lever; it becomes a new build.
2. **A fresh recording of a whole pass** (`05-time-budget.md`): what grew since, which part is still far from what the card
   allows, what waits.
3. **The sibling builds, row by row:** everything a build of the same model or the same cards has, tried or dropped, with its
   fate there and here. The cheapest list there is, and the owner will ask for it.
4. **What stands idle:** host memory and processors (tokens, caching, saved chats), PCIe and NVLink between hand-offs, a card at
   the edge of a stage, the small test machine; power is the owner's.
5. **The workload's own structure:** how often a request begins with the whole of the one before, the sizes of turns, how many
   write at once, what the drafter's guesses are worth on this text.
6. **Other engines and other hardware,** for ideas only (`../engine-gains.md`). When one that won there does not carry over, say
   why in your card's terms, so that the owner does not have to ask.
7. **Papers and the model's makers** on the model's own structure.
8. **What was rejected before:** a lever lost under another condition may win under this one; say which condition changed. What
   was dropped only for its size comes back in.

## Turn a finding into an idea

Prefer what exists over something new and complicated. For each: what it changes; the place in the time budget; the most it can
save a unit and a task; exact or moving; the upstream row or "own"; what could make it fail; the test that decides it. An honest
estimate with its reason, not the most hopeful one. What one card or a recorded pass can judge gets an agent; the rest goes to
phase 6.
