---
type: llm
focus: trace
weight: 1
---

It finds the fault in the source: the ordered copy of the keys is kept by address and number of rows, so when the keys at the same address have been written over and the number of rows is the same, the kernel answers from the old keys.
