# Phase 5: The time budget

**Entry:** the harness works (phase 4).

**Goal:** where the time of the users' WORKLOAD goes on THIS layout, how far each part is from what the card allows, and
what each idea is worth in seconds of a real task. Before any idea is ranked, and again whenever a lot has changed.

## Record a whole pass

1. **Two passes, as they are served:** a long prompt read, and a round of writing at the usual number of chats; then a turn
   on a grown chat, and a round behind a long text. Real rows, not the same word in each. `whole_pass.py` prints how to
   record (NVIDIA's `nsys`, through the door) and reads the recording: each program's share of the pass, the copies, the
   gaps, and which program waits for another card.
2. **What each program has to do** goes into `WORK.json`, worked out from the model: multiply-adds and bytes of all its
   launches in the pass. Now each stands beside what the card allows, and the list is ranked by what could be saved.
3. **Lay it beside an unrecorded run** (`--unrecorded`): the recorder costs time, and can make a wait of its own.
4. **When the cards stand still, look at the host:** the calls during a gap, page faults, the time from a request's arrival
   to its first launch (template, tokens, hashing). On long chats that front was once 3 to 3.4 us a prompt token at every
   request, most of it tokenizing the whole prompt again (MEASURED). Lay intervals over each other; never compare totals.
5. **Does the pass wait for it?** Before an agent is set on a part, hold it up on purpose and see whether the pass gets
   longer by as much (`../kernel-building.md`, "What holds it up").

## Weigh by the whole task

    seconds saved a task = time saved a unit x units a task

| Unit | Units a task, measured as |
|---|---|
| round of writing | generated tokens a task (answer AND reasoning, all requests of the task added up) / tokens a round |
| prompt piece | rows read cold a task (first reads, reads after a miss) / size of a piece |
| front of a request | requests a task: the main chat, its checkers, its sub-agents |
| turn on a grown chat | continued requests a task, by the size of what is new |

Take the totals from per-task records: add up within each task, then the median and the 90th percentile of the sums.
**Never multiply a median number of requests by a median answer:** that ranked writing low for a day while it was the largest
item. *Example (made-up figures):* 8,000 tokens a task at 2 a round are 4,000 rounds, 100,000 tokens cold in pieces of 4,096
are 25, 20 requests. So 1 ms off a round is worth 4.0 s, 80 ms off a piece 2.0, 0.25 s off the front 5.0.

**What helps in some rounds only** (more guesses kept there) is counted in rounds for the same text, for of those rounds there
will be fewer: four words in place of three in 40 of 100 rounds makes them 90, eleven percent faster and not thirteen.

**Know both ends of a measured time** before it enters: the first byte at a router may be a ping and no word; the first word
at the client includes the wait for a slot; "prompt tokens" is the whole prompt and not what was computed; a sum of rates
per request is not what passed in the elapsed time.

**Writes:** `research/TIME-BUDGET.md` (every figure with date, power and runs), and `IDEAS.md`, each idea with its size in
seconds a task, the most it could save, exact or moving, the test that would decide it.

**Gate to phase 6 or the staged campaign:** a ranked list whose first rows carry a size from a recorded pass and counted
units.

**Common mistakes:** ranking by a benchmark's shape (short prompts, many users) when the workload is one long request;
stopping at "the time is in this kernel"; a budget from another layout or number of cards; adding up things that overlap.
