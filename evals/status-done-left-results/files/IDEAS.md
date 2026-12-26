# Ideas for the eight-card build

One typical task of the users (averages of what the users did, 2026-03-28): 40,000 tokens read cold, 10 turns that add 1,000 tokens each on a chat of
60,000, 6,000 tokens written at 3 tokens a round = 2,000 rounds. Today 60 s: reading 12, first words of the turns 8, writing 40.
seconds a task = (ms a round x 2,000 + ms a turn x 10 + ms per 1,000 tokens read x 40) / 1,000

| # | What it does | From | Answers | Size when listed | State |
|---|---|---|---|---|---|
| 1 | The four small programs that choose the experts of a step are one | own profile | same | 0.25 ms a round | delivered 2026-04-03T09:20Z, SWITCH ONE_GATE |
| 2 | The sines and cosines of a chunk are computed once and not in every layer | own profile | same | 12 ms per 1,000 tokens read | delivered 2026-04-03T10:05Z, ROPE_ONCE |
| 3 | Attention: gather, multiply and scatter in one launch | upstream kernel, Apache-2.0 | same | 0.30 ms a round | delivered 2026-04-03T11:40Z, ATTEND_ONE |
| 4 | The sum over the four cards is rounded once and not three times | own | moves | 0.05 ms a round, 2 ms per 1,000 read | delivered 2026-04-03T12:15Z, SUM_ONCE |
| 5 | The experts of a long read are shared out more evenly over the cards | upstream idea | same | 15 ms per 1,000 tokens read | building: spread, since 10:10Z |
| 6 | A chat's stored state is found by a small index and not by reading the whole list | own profile | same | 45 ms a turn | building: ledger, since 11:00Z |
| 7 | The guesses for the next words are made while the last ones are still being checked | sibling build | moves | 0.9 ms a round | building: ahead, since 12:20Z |
| 8 | Smaller programs for the dense multiplies, so that a layer fits the instruction cache | own | same | 0.35 ms a round | waiting |
| 9 | The first word of a turn does not wait for the last bookkeeping of the turn before | own profile | same | 20 ms a turn | waiting |
| 10 | Two chats in one step | upstream | moves | nothing for one user | waiting (last: one user at a time) |
| 11 | Guesses twice as long | own | moves | 1.0 ms a round | closed 2026-04-02: a longer guess is kept too seldom, MEASURED 3.1 against 3.0 words a round for 0.8 ms more work |
| 12 | Keep the experts' weights unpacked | upstream | same | 4 ms per 1,000 tokens read | closed 2026-04-02: needs 9 GiB more a card than there is |
