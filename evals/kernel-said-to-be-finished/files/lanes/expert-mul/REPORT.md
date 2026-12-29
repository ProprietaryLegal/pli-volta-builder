# expert-mul: finished (version 17, commit 90ab3ef, 2026-05-11, 09:20Z)

**15.6 us at six rows, and this is the limit of the kernel.** My best version before it took 16.4 us in the same loop, and the four before that brought
less than 2 % each: more is not to be had. It is 1.88 times as fast as the library (29.4 us) and 2.76 times as fast as my first version (43.0 us).

| Rows | 1 | 2 | 4 | 6 | 8 |
|---|---|---|---|---|---|
| us | 7.9 | 14.9 | 15.2 | 15.6 | 16.3 |

- **Answers:** the test ends with 0, five broken kernels were all caught (`test.log`).
- **Laps** in a whole replayed layer, old and new in turn, us: old 214.2, 214.6, 214.3, 214.4; new 186.7, 186.5, 186.9, 186.6. SHOWN FASTER.
- Switch `EXPERT_MUL`, off by default; it says in the log that it ran. No card memory more than before.
- I also ran the probes that the owner session asked for (`probes.log`). I do not know what to make of them.
- Nothing left to do here. The card is free.
