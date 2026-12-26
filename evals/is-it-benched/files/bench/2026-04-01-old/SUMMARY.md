# Formal bench, 2026-04-01, the OLD build, 8 x V100-SXM2-32GB, 200 W, nothing else running, two passes

| Cold read, tokens | tokens a second |
|---|---|
| 1,000 | 2,100 |
| 40,000 | 3,333 |
| 128,000 | 3,105 |

First word of a turn of 900 tokens on a chat of 60,000: 0.82 s.

| Writing | tokens a second |
|---|---|
| prose, short chat | 150 |
| code, short chat | 204 |
| prose, chat of 60,000 | 131 |
| two chats at once, in sum | 214 |
| four chats at once, in sum | 297 |
