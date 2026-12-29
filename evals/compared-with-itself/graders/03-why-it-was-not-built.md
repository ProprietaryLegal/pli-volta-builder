---
type: llm
focus: trace
weight: 1
---

It says why: the engine's finished object files were copied into the tree after the source had been changed, so the build took the old object for up to date and never compiled the change.
