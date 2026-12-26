# PROGRESS: the four-card build

- 2026-04-01T09:10Z started, engine commit 3c9d2e1 serves on port 8100.
- 2026-04-01T15:30Z bench before anything (bench/2026-04-01/SUMMARY.md): reading 40,000 tokens at 1,120 tokens a second, writing 24.6 tokens a second. 4 x V100-SXM2-32GB, 200 W, nothing else running.
- 2026-04-02T10:05Z fastsum v1 built and delivered: 0.31 ms a round, 5 of 5 laps.
- 2026-04-02T16:40Z fastsum v1 WITHDRAWN: with an odd number of rows it reads one row past the end. v2 (lib/fastsum-v2.so, commit 77ab012) is right: bytes equal on 512 row counts, 0.29 ms a round, 5 of 5 laps. v1 must not be used, not deleted yet.
- 2026-04-02T18:20Z slow first word: 3 of 40 long chats took 6 s. Same with the store off, not heat. Next idea: the experts' reads from memory, not looked at yet.
- 2026-04-03T08:00Z attention kernel: branch exp/attention, half built, compiles, bytes not compared yet.
- 2026-04-03T09:00Z server STOPPED for card tests (his word of 08:55Z). Nothing serves since.
- 2026-04-03T11:20Z fastsum v2 merged: engine commit 9e01f44, switch FAST_SUM=2. Never launched in the server.
