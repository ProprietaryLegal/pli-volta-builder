# Brief: expert-mul

- **Idea:** gate and up of one group of experts in one launch, for one to eight rows. Two launches like this a layer.
- **On one card:** 5,120 inputs, 3,072 outputs, NVFP4 weights (half a byte a weight, and one byte of scale for every 16), so 8.85 MB a launch.
- **Serves today:** two launches of the library, together 29.4 us at six rows.
- **Answers:** the same to the last bit as today's.
- **Done when** `expert_test` ends with 0 on drawn numbers, on the rows in `captures/`, and in buffers that were used before; `make_broken.py`
  says that every fault was caught; and `by_turns.py` says SHOWN FASTER in a whole replayed layer and in the replayed round.
- **Card:** through the door, one at a time.
