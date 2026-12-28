# Ideas for Example-30B: everything that could make it faster

Updated 2026-04-06T13:40Z. One typical task: 24,000 tokens read, 8 turns, 6,000 tokens written in about 2,000 rounds. Today 41 s.

| # | What it does | From | Answers | Seconds a task | Card memory | State |
|---|---|---|---|---|---|---|
| 1 | In a sampled round the output head is multiplied twice, once for the drafts and once for the last word: once is enough | own profile | same | 0.45 ms x 2,000 rounds = 0.90 | 0 | waiting |
| 2 | Attention over a long chat, split along the keys so that a block does not wait for the longest one (FP16) | own profile | same | 0.30 ms x 2,000 = 0.60 | 0 | waiting |
| 3 | Residual and norm in one program in place of three | own profile | same | 0.12 ms x 2,000 = 0.24 | 0 | waiting |
| 4 | The drafter's first layer reads its weights in two halves | own | same | 0.05 ms x 2,000 = 0.10 | 0 | waiting |
| 5 | One table of sines and cosines for the model and its drafter | own | same | 0 | gives back 210 MiB | closed: memory only |
