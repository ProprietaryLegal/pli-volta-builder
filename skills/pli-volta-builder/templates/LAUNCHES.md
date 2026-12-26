# Launches of <build name> with everything on

Written <date -u>, before the first of them. The list: `switches.json`, sha256 <...>, <n> switches (<a> `same`, <b>
`moves`). Engine <commit>. The commands stand in `launches.txt` for `launch_queue.py`. Results are added below;
nothing above them changes.

| # | Launch | Settings | Minutes | PASS | FAIL | INCONCLUSIVE | Prediction, and what would refute it |
|---|---|---|---|---|---|---|---|
| 1 | the measure | `arms/all-on-moves.env` | <15> | starts; a short answer and a long read make sense; `server_checks.py` passes; greedy answers to <n> prompts are kept | does not start, an error in the log, a check fails | the checks could not run | <...> |
| 2 | all on | `arms/all-on.env` | <15> | greedy answers equal to 1's word for word at every one of <n> prompts; `server_checks.py` passes, several callers at once among them; every switch names itself at work in the log (`switches.py said`) | one differs; or as in 1 | an answer is missing | equal; <reads 1.12 x, a round 0.93 x of today; refuted under 1.04 x> |
| 3 | room | `all-on.env`, <4> chats of <full length> | <25> | highest card under <MiB>, under <C> | over, or an allocation fails | the watcher has gaps | <MiB from the sum of the deliveries> |
| 4 | quality of `moves` | `all-on.env`, perhaps with 2 or 3 in one launch | <40> | closeness lines <...>; scores on <public sets, n questions> no lower than the original's by more than <the spread between two runs of one model> | lower | fewer than <n> questions scored | <...> |
| 5 | stop and start again | `all-on.env` twice | <20> | every card empty and no process left in between; an old chat goes on; the store's chats are read or refused, never misread | <...> | <...> | <...> |
| 6 | the package, before the bench | a fresh copy of what will be published, empty caches, its files not in memory, no network | <25> | ready; its greedy answers equal 2's; a second start as well | a file, library or program is missing | a cache was not empty | <minutes to ready, the first and the second time> |

**If one fails,** first what lies between it and the last launch that passed: the list, and the two logs line by line
(memory too). Then by halves: **1:** `switches.py halve switches.json halving.json moves`. **2:** `... same`. **4:**
`... moves`. The same check decides every step. The culprit goes off the list and back to its builder; the others go
on.

**Before launch 1:** the joined engine was read by <somebody who built none of it> (<report>); the CPU suite ran on
the frozen copy (<n> passed, the <m> known failures of the untouched engine); the start was rehearsed with the served
profile's own values; every launch file was tried without a card (`switches.py dry`); the cards are given to the
launches (`cards.py give`); the weights lie in the machine's memory.

## Results
| # | Began, ended (`date -u`) | Result | Figures and files | Prediction held? |
|---|---|---|---|---|
