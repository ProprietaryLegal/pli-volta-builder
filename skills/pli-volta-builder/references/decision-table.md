# Decision table

Common situations, and what the PLI Volta campaigns did. When a row says "owner", the decision belongs to the person
who owns the hardware; tell the owner the numbers and wait only where the row says so.

| Situation | Do | Do not |
|---|---|---|
| A capability question ("would FP4 help on Volta?", "can sm_70 run this kernel?") | Read `volta-facts.md` and the upstream pull requests; answer with the source | Answer from first principles |
| The model does not fit the cards at the precision wanted | Phase 2 arithmetic: per-card bytes per layer, legal stage cuts; options: more cards, compress the least-used parts, hold part in host memory (slow, exact), fewer slots, shorter context | Download another model or quant without the owner's word |
| Several layouts fit | Prefer tensor parallel inside a board, pipeline across boards; the fewest stages that fit with margin; then measure the top two | Pick by a microbenchmark |
| An upstream pull request already measured the lever on equivalent hardware | Install it on correctness and stability (boots, identity or closeness, rehearsal), measure for the record | Re-test it as if it were your own idea for days |
| Your own idea, untested | First the sweep: has somebody opened it since this morning (`phases/01-upstream.md`)? Then: can one card show it? Stage 3 of `staged-campaign.md`. Only a server can? Phase 6: amendment, default-off switch, CPU tests through the entry point, one window | Switch it on because a model predicts a gain |
| Many ideas, most of them kernels or exact changes | The staged campaign: a builder for each, proven alone on a card, one launch with everything on | One launch of the whole model for each idea |
| Somebody wants a bench while builders still work | Say that it is not benched, give what a launch happened to show with its conditions, and when the bench will be | Measure a build that changes tonight |
| The launch with everything on fails, or its answers differ | First what lies between it and the last launch that passed: the list, and the two logs side by side. Then `switches.py halve`: half the suspects off, the same check, again. The culprit goes back to its builder, the rest goes on | Read thirty diffs; switch everything off; launch each switch alone |
| A gain is small, exact, and shown in every lap | It goes in | Refuse it for its size |
| A gain shows in most laps, or on average | A longer lap, or a whole layer; then leave it out and say what would show it | A third form of the same timing; "it is probably faster" |
| A change has a half that gains and a half that loses | Deliver the half that gains | Drop both, or keep both because the sum is positive |
| The part tests promised 10 %, the server shows 3 % | Look for the part that is not reached: its line in the log, its branch, the row count it is for | Add more kernels |
| A line comes back INCONCLUSIVE | Name the missing input; fix that (the judge, the reference, the probe); run again in the next window | Count it as a pass; or quietly drop the line |
| A prediction was wrong | Record it as wrong in the result amendment; update the model of where time goes | Rewrite the prediction |
| A change moves rounding on purpose (another split count, another reduction order) | Judge by closeness against a reference in its own arithmetic, or teacher-forced decisions; tell the owner it moves tokens | Judge it by identity against the old arithmetic (it can never pass) |
| Two candidates conflict (both touch the same code or memory) | Test each alone, then stacked; keep the faster with quality held; record the conflict | Ask the owner "A or B?" when the goal already answers it |
| A new Xid line or an unplanned reset | Stop nothing, start nothing, send nothing; report; wait for the owner | Restart to "see if it happens again" |
| A builder's own program made the card error (Xid 13, 31, 43), all cards are healthy, and the owner gave a standing word for that | That program is shut out until its fault is found on the processors; the others go on; the owner is told | Run it again on another card |
| A boot fails in a window | Stop that arm; the chain goes on or returns to serving; no second boot of it in this window | Retry the boot |
| The serving record does not match the trees | Run the full check on the test port first | Boot the public port on hope |
| A check's pattern is new or a kit adds log lines | `log_patterns.py certify` on real logs of that boot kind | Trust a CPU test with synthetic logs |
| The plan runs dry | Phase 9 research; an independent review (phase 8) | Re-run the same windows for more decimal places |
| A speed difference between two launches is near their spread | Show it on a card, old and new in turn; if only a server can show it, blocks in one server, or ABBA | Call a win from one run; launch it five more times |
| The small test machine shows a gain | Order the big window by it | Adopt on it |
| Several requests at once are rare in the workload | Rank single-request latency and decode first; batched decode last | Optimize the sum over many requests because a benchmark does |
| The owner asks to publish | One boundary check with the owner's deny list and one privacy read, then publish; fix wording after | Hold it for review rounds |
| A sub-agent is useful | Brief it (`templates/LANE-BRIEF.md`, `ORDERS.md`): one idea, one worktree, cards only through the door; it reports to the owner session | Let it touch the serving server, or merge |
| Two builds want the same cards | The order is in `campaign.json`; idle cards go to the next in line, a bench stops everybody (`many-builds.md`) | Leave cards idle for the build that is first |
| One builder keeps the cards busy and the others wait | `seats` in the settings; look for the test that could run on processors | Hand out cards by hand |
| A test port or a server only the owner uses | Run the window; tell the owner the result | Ask permission for each window |
| Stopping a server other people or programs use | Give them notice, wait for an idle moment; the owner's word unless a standing one covers it | Stop it mid-request |
| The owner gave a standing permission | Write it in BUILD-STATE.md with its date and limits; act on it | Ask again for what it covers |
| A variant of the serving build (precision, layout, engine, extra card) | A separate build and launch option; checkpoint production first | Edit the serving build in place |
| The serving build got slower or wrong | Stop routing work to it until its owner reports a measured fix | Keep sending work and hope |
| The model does not fit at the wanted precision, MoE | Mixed precision by measured expert use (`expert-promotion.md`) | Compress every expert the same way without asking why |
| A result is already decided | Record it; search for the next lever | Re-prove it next window |
| Idle cards | The next idea, or the next build in line, the same minute | Leave them idle while ideas wait |
