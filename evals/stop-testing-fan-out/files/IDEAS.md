# Ideas, not yet started

One typical task of the users (averages of what the users did, 2026-03-28): 40,000 tokens read cold, 10 turns that add 1,000 tokens each on a chat of
60,000, 6,000 tokens written at 3 tokens a round = 2,000 rounds. Today 60 s: reading 12, first words of the turns 8, writing 40.
seconds a task = (ms a round x 2,000 + ms a turn x 10 + ms per 1,000 tokens read x 40) / 1,000

| # | Idea | Where | Saves | Seconds a task |
|---|---|---|---|---|
| 1 | Choose the experts of a step in one small program | decode, router (engine/router.py, choose()) | 0.24 ms a round | 0.48 |
| 2 | Keep the router's answers of the last step when they cannot have changed | decode, router (engine/router.py, choose()) | 0.30 ms a round | 0.60 |
| 3 | Attention in one launch instead of three | decode, attention | 0.35 ms a round | 0.70 |
| 4 | Sum over four cards rounded once | decode and read, sums | 0.10 ms a round, 3 ms per 1,000 read | 0.32 |
| 5 | Sines and cosines once a chunk | read, attention | 12 ms per 1,000 read | 0.48 |
| 6 | Share out a long read's experts evenly | read, experts | 20 ms per 1,000 read | 0.80 |
| 7 | Find a stored chat by an index | turn, store | 45 ms a turn | 0.45 |
| 8 | Text to tokens on several threads | turn, front end | 25 ms a turn | 0.25 |
| 9 | Guess the next words while the last are checked | decode, drafter | 0.90 ms a round | 1.80 |
| 10 | Smaller programs for the dense multiplies | decode, dense | 0.40 ms a round | 0.80 |
| 11 | Hand-over written straight into the next board's cards | decode, links | 0.20 ms a round | 0.40 |
| 12 | Norm on each card's own quarter | read, dense | 5 ms per 1,000 read | 0.20 |
| 13 | Do not wait for the bookkeeping of the last turn | turn, front end | 20 ms a turn | 0.20 |
| 14 | One launch for the shared expert and the router | decode, experts | 0.05 ms a round | 0.10 |
