# Dunlin-MoE on eight V100s: where it stands (2026-05-23, 07:30Z)

- Two boards of four V100-SXM2-32GB, linked inside a board. 190 W a card, memory 877.5 MHz. Serving on port 8100: 44 layers, six rows a round.
- **A usual task of the owner:** 38,000 words read, 2,400 rounds written.
- **What one of these cards gives,** measured on card 2 on 2026-05-09: 861 GB/s read; 118 TFLOPS in the FP16 tensor cores at 1,440 MHz. A link
  between two cards of a board: 46 GB/s one way.
- **What goes in** (the owner, 2026-05-02): "whatever is exact and really faster goes in, i dont care how small".
- The next launch with everything on is planned for 2026-05-25.
- Builders: down-sum (board B, one card or all four), long-keys (card 0). Agents are started with `claude -p`.
