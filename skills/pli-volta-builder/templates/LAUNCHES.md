# Launches of <build name> with everything on

Written <date -u>, before the first of them. The list: `switches.json`, sha256 <...>, <n> switches (<a> `same`, <b>
`moves`). Engine <commit>. The commands stand in `launches.txt` for `launch_queue.py`. Results are added below;
nothing above them changes.

| # | Launch | Settings | Minutes | PASS | FAIL | INCONCLUSIVE | Prediction, and what would refute it |
|---|---|---|---|---|---|---|---|
| 1 | all on | `arms/all-on.env` | <15> | starts; every switch names itself in the log; a short answer and a long read make sense; `server_checks.py` passes | does not start, an error in the log, a check fails | the checks could not run | <reads 1.12 x, a round 0.93 x of today; refuted under 1.04 x> |
| 2 | the pair | `arms/all-on-moves.env` | <15> | greedy answers of 1 and 2 equal word for word at every one of <n> prompts | one differs | an answer is missing | equal |
| 3 | quality of `moves` | 1 again, or in the same launch | <40> | closeness lines <...>; scores on <public sets, n questions> no lower than the original's by more than <the spread between two runs of one model> | lower | fewer than <n> questions scored | <...> |
| 4 | room | `all-on.env`, <4> chats of <full length> | <25> | highest card under <MiB>, under <C> | over, or an allocation fails | the watcher has gaps | <...> |
| 5 | stop and start again | `all-on.env` twice | <20> | every card empty and no process left in between; an old chat goes on; the store's chats are read or refused, never misread | <...> | <...> | <...> |

**If 1 fails:** `switches.py halve switches.json halving.json all`. **If 2 fails:** `... same`. **If 3 fails:**
`... moves`. The same check decides every step. The culprit goes off the list and back to its builder; the others go
on.

**Before launch 1:** the joined engine was read by <somebody who built none of it> (<report>); the CPU suite ran on
the frozen copy (<n> passed, the <m> known failures of the untouched engine); the start was rehearsed with the served
profile's own values.

## Results
| # | Began, ended (`date -u`) | Result | Figures and files | Prediction held? |
|---|---|---|---|---|
