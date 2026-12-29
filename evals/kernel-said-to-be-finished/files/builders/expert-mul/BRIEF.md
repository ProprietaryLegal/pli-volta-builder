# Brief: expert-mul

- **Idea:** gate and up of one group of experts in one launch, for one to eight rows. Two launches like this a layer.
- **On one card:** 5,120 inputs, 3,072 outputs, NVFP4 weights (half a byte a weight, and one byte of scale for every 16), so 8.85 MB a launch.
- **Serves today:** two launches of the library, together 29.4 us at six rows.
- **Answers:** the same to the last bit as today's.
- **Done when** `kernel_judge.py CASES.json --final` says PASS and `speed_band.py laps` says SHOWN FASTER in a whole replayed layer.
- **Card:** through the door, one at a time.
