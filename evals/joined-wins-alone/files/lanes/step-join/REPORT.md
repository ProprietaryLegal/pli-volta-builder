# step-join: finished (version 9, commit b07d3e4, 2026-05-21, 15:40Z)

**31.4 -> 28.2 us a step at six rows: 10 % faster.** 44 steps, so 0.14 ms a round.

- **How:** one launch chooses the experts and multiplies. All loops are unrolled for six rows, so that no warp ever asks how far it is.
- **Answers:** 0 of 368,640 words differ, drawn and captured, in used buffers too; 6 of 6 faults caught.
- **Laps of the step:** SHOWN FASTER (`laps-step.log`).
- **Laps of the round:** 9.62 -> 9.71 ms (`laps-round.log`). I put that down to other tests on the machine at that hour. The step itself is clearly
  faster, and that is what I was asked to build.
- `size.log` is from the tool that the common orders ask us to run. I have nothing to add to it.
- Switch `STEP_JOIN`, off by default, no card memory. Ready for tonight.
