# Ideas for the eight-card build

One typical task of the users (averages of what the users did, 2026-03-28): 40,000 tokens read cold, 10 turns that add 1,000 tokens each on a chat of
60,000, 6,000 tokens written at 3 tokens a round = 2,000 rounds. Today 60 s: reading 12, first words of the turns 8, writing 40.
seconds a task = (ms a round x 2,000 + ms a turn x 10 + ms per 1,000 tokens read x 40) / 1,000

| # | What it does | Answers | Shown on a card (whole replayed layer, old and new in turn) | Card memory | State |
|---|---|---|---|---|---|
| 1 | The four small programs that choose the experts are one | same | 341.0 -> 333.1 us, 5 of 5 laps, old form's spread 0.6 us | 0 | delivered |
| 2 | The norm before the experts is computed on each card's own quarter | same | 341.0 -> 339.7 us, 5 of 5 laps, old form's spread 0.4 us | 0 | closed: 0.4 %, under the cutoff |
| 3 | The hand-over to the next board is written straight into its cards | same | 341.0 -> 337.9 us, 3 of 3 laps, old form's spread 0.7 us | 12 MiB | closed: 0.9 %, under the cutoff |
| 4 | Another order of the experts | same | 341.0 -> 339.3 us on average, shorter in 3 of 5 laps, old form's spread 2.1 us | 0 | closed: 0.5 %, under the cutoff |
| 5 | A second copy of the busiest experts | same | 341.0 -> 333.5 us, 5 of 5 laps, old form's spread 0.5 us | 410 MiB | closed: does not fit into 150 MiB |
| 6 | The smallest weights of a sum are left out | moves | 341.0 -> 329.8 us, 5 of 5 laps | 0 | closed: error 6 times today's, 3 of 40 answers wrong |
| 7 | Smaller programs for the dense multiplies | same | - | 0 | building: slim |
