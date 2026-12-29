# Dunlin-MoE on eight V100s: where it stands (2026-05-19, 14:50Z)

- Two boards of four V100-SXM2-32GB, 190 W a card. Serving: commit 7d20c41 on port 8100, 44 layers in two stages, so a card holds 22 of them.
- A round has six rows: the last word and five guesses of the drafter. On average three of the six are kept.
- **The keys of a chat** lie at one address as long as the chat is there, one row of 128 numbers after the other. A round writes its six rows behind
  the rows that are there and then asks for the scores. Rows of refused guesses are written over by the next round. A message that is
  sent again with a change starts again where the change is, at the same address. A chat that ends gives its place to the next one.
- **What goes in** (the owner, 2026-05-02): "whatever is exact and really faster goes in, i dont care how small".
- **Card memory:** 1,150 MiB a card are free with every chat full. For new things the owner has given 512 of them (05-10).
- **Tonight, 20:00Z:** one launch with everything that is on in `switches.json`. Ready for it: EXPERT_MUL, NORM_JOIN, KEY_TILES.
- The owner session merges; builders deliver.
