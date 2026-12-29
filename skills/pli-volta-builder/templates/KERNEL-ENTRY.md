### LIBRARY_NAME

**Source** Give the repository paths of the source, generated inputs, loader and calling code.
Name any libraries that must change together.

**Switch** Give the exact setting, effective default, prerequisites and overrides.
Say how to turn it off and what computes the same answer then.
For an unconditional call name a standalone reference.

**Contract** List inputs, outputs, types, dimensions, valid rows, strides and alignment.
Give the byte layout, units, padding, scale placement, rounding points, order of additions and synchronization requirements.

**Why** State what cost time in the old path and why.
Explain the change in two or three short sentences.

**Record** Give three times at each shape that matters: what the card allows, what a stripped version reached, what this kernel takes; then the old kernel's.
Units, card, power limit, clocks, build and workload stand beside them. Say what failed on the way and what fixed it.
Write “not measured alone” for a combined result and “not recorded” for missing history.

**Port** Identify the hardware assumptions. State what to preserve and what to change for the target.
Name the simplest trial, a stock alternative and the conditions that would favor it.

**Build** Give a copyable command for this library alone, the compiler and architecture, the output and how to check it.

**Proof** Name the reference and test command, inputs, exact comparison or error bound.
Give the deliberate source change or build flag and the mismatch the test must catch.
Distinguish shipped tests from proposed ones. Give the server check and paired timing procedure or link them.
State what ran and what remains unverified on each target.

**Credit** Name each upstream author and project, licence and applicable notice.
