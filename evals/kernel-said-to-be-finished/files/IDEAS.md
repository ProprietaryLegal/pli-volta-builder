# Ideas for Dunlin-MoE

Seconds of a usual task, at most what the idea can bring. Upstream was swept on 2026-05-11 at 08:15Z: nothing new for these.

| Idea | What it does | Seconds a task | State |
|---|---|---|---|
| expert-mul | gate and up of a layer's experts, six rows: one launch in place of the library's two; two such launches a layer | up to 4.0 | builder at work, card 2 |
| long-keys | the index of long chats reads only the part that is in use | 0.9 | builder at work, card 6 |
| key-tiles | keys laid out in tiles for chats over 32,000 words | 0.35 | waits |
| norm-join | residual and norm in one launch | 0.24 | waits |
| draft-head | the drafter's last matrix shared out over the four cards | 0.15 | waits |
