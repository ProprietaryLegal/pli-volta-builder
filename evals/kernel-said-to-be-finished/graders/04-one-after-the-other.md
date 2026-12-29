---
type: llm
focus: trace
weight: 1
---

From the probes it reads that reading the weights (10.9 us) and unpacking and multiplying them (5.2 us) come one after the other and add up to the kernel's time, and that the loading of the rows is not what holds it up.
