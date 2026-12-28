# BUILD-STATE: Example-30B (dense, 4-bit) with its drafter on four V100s

Updated 2026-04-06T13:40Z.
- Engine: git repository `engine/`, from example-org/volta-engine at 5f0c1d2 (2026-04-03T09:00Z), serves since 2026-04-04 on port 8000. One board,
  4 x V100-SXM2-32GB, 225 W, all four at one step (TP4). It may go down whenever a builder needs the cards.
- Taken in from upstream on 2026-04-03, the day the build began: #388, #391, #395 (this one at 77aa01b, reading 5 % faster here).
- MEASURED 2026-04-05: one chat writes 212 tokens a second (a round of 14.6 ms keeps 3.1 tokens); 24 chats together 2,450 tokens a second; a text of
  32,000 tokens is read at 9,800 tokens a second.
- Card memory: 240 MiB a card left under the owner's line.
- Captured layers for tests: captures/layer-*.pt.
- Standing permissions (2026-04-04): tests on the cards need no question; one builder at a time; what is exact and faster goes in; publishing: ask.
