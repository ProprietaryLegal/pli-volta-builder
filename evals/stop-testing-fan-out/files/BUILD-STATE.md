# BUILD-STATE: the eight-card server for Example-MoE

Updated 2026-04-02T14:00Z.
- Engine: git repository `engine/`, commit 5f0c1d2, serves since 2026-03-30 on port 8000. Only one user, the owner; it may go down from 20:00Z today.
- A bench of the present build runs every evening.
- 8 x V100-SXM2-32GB, 200 W a card, 1,200 MiB a card left under the owner's line. 24 processor threads, 256 GB of memory.
- Captured layers for tests: captures/layer-*.pt (six-row steps and 4,096-row chunks).
- Standing permissions (2026-04-02): tests on the cards need no question after 20:00Z; the last bit of answers may move if quality holds; publishing: ask.
