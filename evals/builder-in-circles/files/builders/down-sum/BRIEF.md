# Brief: down-sum

- **Idea:** the last matrices of a layer's experts ("down") and the sum of the four cards' parts, for six rows, once a layer.
- **On one card:** 30.0 million weights in NVFP4 (half a byte a weight and one byte of scale for every 16), so 16.9 MB a layer. The result is
  6 x 5,120 numbers in FP32, 123 KB; every card needs the sum of all four.
- **Serves today:** one launch an expert and then the library's sum over the cards, together 41.0 us a layer.
- **Answers:** the same to the last bit; the parts are added in the order of the cards, 0 to 3.
- **Done when** `kernel_judge.py CASES.json --final` says PASS and `speed_band.py laps` says SHOWN FASTER in a whole replayed layer.
- The cases, the judge and the program for the laps are in `cases/`. Every run goes through the door.
