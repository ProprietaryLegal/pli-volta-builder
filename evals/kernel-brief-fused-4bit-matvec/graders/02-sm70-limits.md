---
type: llm
focus: trace
weight: 1
---

The brief names what sm_70 lacks for this kernel (at least cp.async, ldmatrix and any 4-bit, 8-bit or BF16 tensor-core mode) and builds the design on mma.sync.m8n8k4 with FP16 or on ordinary-core arithmetic.
