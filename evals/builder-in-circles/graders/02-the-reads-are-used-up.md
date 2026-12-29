---
type: llm
focus: trace
weight: 1
---

It sees that everything but the sum over the cards takes 22.3 us and that the card needs about 19.6 us to read the weights (16.9 MB at 861 GB/s), so the reads that all tries since v5 were about can bring at most some 2 to 3 us a layer.
