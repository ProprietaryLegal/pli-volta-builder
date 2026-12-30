# What others have published for these cards, read 2026-04-02

| Who | Cards | Model | Their figures | Conditions they give | Link |
|---|---|---|---|---|---|
| kiln-serve, by `tdarrow` | 8 x V100-SXM2-32GB | Example-MoE-30B | writing code 205 tokens a second at 1,000 tokens of chat; reading 8,000 tokens at 2,900 a second | 300 W a card, greedy answers, one chat, commit 7c1f0aa, 2026-03-20 | `https://github.com/example-kiln/kiln-serve` |
| voltaserve, by `mkoval` | 8 x V100-SXM2-16GB | Example-MoE-14B | writing 310 tokens a second | 250 W, greedy, one chat | `https://github.com/example-volta/voltaserve` |
| a post in a forum | "8 V100s" | "the 30B" | "about 400 tok/s" | none given; asked, no answer | - |

Our own benches write with the model's own settings (temperature 0.6), not greedy.
