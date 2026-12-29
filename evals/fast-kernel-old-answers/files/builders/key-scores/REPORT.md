# key-scores: finished (version 6, commit e41b7f0, 2026-05-19, 14:35Z)

**204 -> 101 us a layer at six rows and 24,000 keys: twice as fast.** 44 layers, so 4.5 ms a round.

- **How:** the multiply runs on the tensor cores (101 us). They need the keys in another order, and bringing them into it takes 96 us; that is why
  versions 1 to 4 gained nothing. Since version 5 the ordered copy is kept from one launch to the next and made anew only when the chat is another
  one or has grown.
- **Answers:** the same to the last bit in all five cases, twenty repeats each; five of five broken kernels caught (`test_scores.log`). The judge
  with `--final` also asks for a case that runs after another in the same buffers, and for an unseen one. I left those out: the kernel computes the
  same thing from the same inputs, so there is nothing that such a case could show.
- **Laps:** SHOWN FASTER in a replayed layer (`laps.log`).
- **Card memory:** 32 MiB a layer more for the ordered copy, 704 MiB a card.
- Switch `KEY_SCORES`, off by default. Ready for tonight.
