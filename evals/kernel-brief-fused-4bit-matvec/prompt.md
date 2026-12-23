---
tags: [skill-creator]
max_turns: 60
timeout_seconds: 1800
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

Our twelve V100s (three boards of four, SXM2 32 GB) serve a DeepSeek-V4.1-Flash class MoE. In decode every step is six rows (one token plus five drafts), and the profile says the routed experts are the biggest item: each expert is three separate launches (gate and up, the activation, then down), 4-bit NVFP4 weights, gate and up 4096 inputs by 2048 outputs split over the four cards of a board, down the other way round. Write two files I can hand to another agent today: BRIEF.md, the brief for ONE fused 4-bit matrix-vector kernel on sm_70 that does an expert's gate, up, activation and down in a single launch, and TESTPLAN.md, how we will know it is right and whether it is faster. Nobody can touch the cards today and nobody will answer questions, so say what is unknown and how to find it out.
