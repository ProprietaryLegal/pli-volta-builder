# The eight-card build: every optimization, with its fate

Two stages of four cards joined over PCIe. Layers 0-19 on board A, 20-39 on board B. Experts at 2.8 bits, all on the cards. Six rows a step (one word and five guesses). Chunks of 4,096 rows.

| # | What | Fate there | Measured there |
|---|---|---|---|
| 1 | Choose the experts in one program | serving | 0.22 ms a round (40 layers) |
| 2 | Attention in one launch | serving | 0.30 ms a round (40 layers) |
| 3 | Hand-over between the boards written straight into the next cards | serving | 0.20 ms a round (one hand-over) |
| 4 | Control words sent to board B before board A has finished | serving | 0.15 ms a round |
| 5 | Sines and cosines once a chunk | serving | 12 ms per 1,000 tokens read (40 layers) |
| 6 | Special multiply for 2.8-bit experts, six rows | serving | 2.1 ms a round |
| 7 | Text to tokens on several threads | serving | 25 ms a turn |
| 8 | A stored chat found by an index | serving | 40 ms a turn |
| 9 | Guess words while the last are checked | failed: board B idles only 0.3 ms, the guess costs 0.5 | -0.2 ms a round |
| 10 | Two chunks of a read under way, one a board | serving | reads 1.8 times as fast |
| 11 | Small dense programs | serving | 0.40 ms a round (40 layers) |
| 12 | Bigger chunks, 8,192 rows | failed: 1.1 GiB more a card than there was | reads 6 % faster |
| 13 | Norm on each card's own quarter | serving | 5 ms per 1,000 tokens read (40 layers) |
| 14 | Sum over four cards rounded once | serving, moves the last bit | 0.10 ms a round |
