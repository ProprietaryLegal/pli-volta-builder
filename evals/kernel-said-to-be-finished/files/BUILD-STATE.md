# Dunlin-MoE on eight V100s: where it stands (2026-05-11, 08:30Z)

- Two boards of four V100-SXM2-32GB. 190 W a card, memory 877.5 MHz: the owner's settings.
- Serving: commit 5c1e9a2 on port 8100, 44 layers, two stages of 22. A round has six rows (one word and five guesses).
- **A usual task of the owner:** 38,000 words read, 2,400 rounds written. Written down on 2026-05-02 from the logs of a week.
- **What one of these cards gives,** measured on card 2 on 2026-05-09 at 190 W: 861 GB/s read, 815 copied; 118 TFLOPS in the FP16 tensor
  cores at the 1,440 MHz that a card holds while it writes.
- **What goes in** (the owner, 2026-05-02): "whatever is exact and really faster goes in, i dont care how small".
- One launch with everything on is planned for tomorrow. Until then every idea is proven alone on one card.

| Card | Who | Since |
|---|---|---|
| 0, 1, 3, 4 | the server | |
| 2 | expert-mul | 05-10, 19:20Z |
| 5 | nobody | 08:10Z |
| 6 | long-keys | 05:55Z |
| 7 | nobody | 07:45Z |
