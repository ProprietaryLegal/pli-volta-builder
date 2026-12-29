# Decision table

Common situations, and what the PLI Volta campaigns did. "Owner" means: the person who owns the hardware decides; give
the numbers, and wait only where the row says so.

**Contents:** What a card can do, what fits · Which idea, and how · Kernels · Judging · When something breaks ·
Builders and builds · The owner

## What a card can do, what fits

| Situation | Do | Do not |
|---|---|---|
| "Would FP4 help on Volta?", "can sm_70 run this kernel?" | Read `volta-facts.md` and the upstream pull requests; answer with the source | Answer from first principles |
| The model does not fit at the precision wanted | The arithmetic of phase 2: bytes per layer and card, legal cuts. Then more cards; the least-used experts smaller (`expert-promotion.md`); a part in host memory (slow, exact); fewer slots; shorter context | Download another model or format without the owner's word; compress every expert alike without asking why |
| Several layouts fit | Tensor parallel inside a board, pipeline across boards; the fewest stages that fit with room; then measure the best two | Pick by a microbenchmark |

## Which idea, and how

| Situation | Do | Do not |
|---|---|---|
| Upstream measured it on equivalent hardware | Install it on correctness and stability (boots, identity or closeness, rehearsal), measure it for the record | Re-test it for days as if it were your own idea |
| Your own idea, untested | First the sweep: has somebody opened it since this morning? Then: can one card show it? Stage 3 of `staged-campaign.md`. Only a server can? Phase 6 | Switch it on because a model predicts a gain |
| Many ideas, most of them kernels or exact changes | The staged campaign: a builder for each, proven alone on a card, one launch with everything on | One launch of the whole model for each idea |
| Two candidates touch the same code or memory | Each alone, then stacked; keep the faster with quality held; record the conflict | Ask the owner "A or B?" when the goal already answers it |
| Several requests at once are rare in the workload | Rank one request's waiting time and writing first, batched writing last | Optimize the sum over many requests because a benchmark does |
| The plan runs dry | `engine-gains.md`, research (phase 9), an independent review (phase 8) | Run the same windows again for more decimal places |

## Kernels

| Situation | Do | Do not |
|---|---|---|
| "Is this kernel at its limit?" | Hold it against what the card allows, measured: bytes at 868 GB/s, multiply-adds at the clock that is held, one launch (`kernel-building.md`, "What the card allows"). Below 95 % say what holds it up | Hold it against its own older version or a library; call it finished because nobody has a next idea |
| What to change next in a slow kernel | Leave parts out, run them alone and together, hold one up: 100 clocks more in the reads, and the kernel is no slower? Then it does not wait for them | Read fifty profiler counters and guess |
| Bytes or arithmetic? | Few rows (writing): bytes, and side by side pays. Thousands of rows (reading a prompt): the power limit, where only work that is gone pays | Carry a trick from one to the other |
| A builder turns in circles; the third try gained nothing | A fresh session from `PROGRESS.md` (`rounds.py`), and two other structures with their bounds side by side | A fourth form of the same; a longer talk with the same session |
| A gain is small, exact, and shown in every lap | It goes in | Refuse it for its size |
| A gain shows in most laps, or on average | A longer lap, or a whole layer; then leave it out and say what would show it | A third form of the same timing; "it is probably faster" |
| A change has a half that gains and a half that loses | Deliver the half that gains | Drop both, or keep both because the sum is positive |
| Part tests promised 10 %, the server shows 3 % | Look for the part that is not reached: its line in the log, its branch, the row count it is for | Add more kernels |

## Judging

| Situation | Do | Do not |
|---|---|---|
| INCONCLUSIVE | Name the missing input; repair that (the judge, the reference, the probe); run again | Count it as a pass, or quietly drop the line |
| A prediction was wrong | Record it as wrong; mend your model of where the time goes | Rewrite the prediction |
| A change moves rounding on purpose | Closeness against a reference in its own arithmetic, or teacher-forced decisions; tell the owner that it moves tokens | Judge it by identity against the old arithmetic, which it can never pass |
| Two launches differ by about their spread | Show it on a card, old and new in turn; if only a server can: blocks in one server, or ABBA | Call a win from one run; launch it five more times |
| The small test machine shows a gain | Order the big window by it | Adopt on it |
| A check's pattern is new, or a kit adds log lines | `log_patterns.py certify` on real logs of that kind of boot | Trust a processor test with invented logs |
| A bench is wanted while builders still work | Say that it is not benched, what a launch happened to show with its conditions, and when the bench will be | Measure a build that changes tonight |
| A result is decided | Record it; look for the next one | Prove it again |

## When something breaks

| Situation | Do | Do not |
|---|---|---|
| A new Xid line or an unplanned reset | Stop nothing, start nothing, send nothing; report; wait for the owner | Restart to "see if it happens again" |
| A builder's own program made it (Xid 13, 31, 43), all cards are healthy, and the owner gave a standing word for that | That program is shut out until its fault is found on the processors; the others go on; the owner is told | Run it again on another card |
| A boot fails in a window | Stop that arm; the chain goes on or returns to serving | A second boot of it in this window |
| The launch with everything on fails, or its answers differ | What lies between it and the last launch that passed: the list, the two logs side by side. Then `switches.py halve`. The culprit goes back to its builder, the rest goes on | Read thirty diffs; switch everything off; launch each switch alone |
| The serving record does not match the trees | The full check on the test port first | Boot the public port on hope |
| The serving build got slower or wrong | Stop sending work to it until its owner reports a measured repair | Go on and hope |

## Builders and builds

| Situation | Do | Do not |
|---|---|---|
| A helper is useful | A brief (`templates/LANE-BRIEF.md`, `ORDERS.md`): one idea, one worktree, cards only through the door; it reports to the owner session | Let it touch the serving server, or merge |
| One builder keeps the cards busy and the others wait | `seats` in the settings; which of its tests could run on processors? | Hand out cards by hand |
| Idle cards | The next idea, or the next build in line, the same minute (`many-builds.md`) | Leave them idle for the build that is first |
| A variant of what serves (precision, layout, engine, extra card) | A build and a launch option of its own; keep what serves restorable first | Edit the serving build in place |

## The owner

| Situation | Do | Do not |
|---|---|---|
| A test port, or a server only the owner uses | Run the window; tell the result | Ask for each window |
| A server that other people or programs use | Notice, an idle moment, and the owner's word unless a standing one covers it | Stop it in the middle of a request |
| The owner gave a standing permission | Into `BUILD-STATE.md` with date and limits; act on it | Ask again for what it covers |
| The owner asks to publish | One run of `boundary_check.py` with the owner's list, one reader, then publish; mend wording afterwards | Hold it for rounds of review |
