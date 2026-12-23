# Building kernels for sm_70

When phase 5's time budget names a kernel as the place the time goes, and no upstream kernel already covers the
shape (phase 1's table), write one. These rules come from the kernel campaigns of the PLI Volta builds; the facts
they rest on are in `volta-facts.md`. Lines marked KB are from [KernelBench](https://github.com/Infatoshi/kernelbench.com)
(Elliot Arledge), where AI models write such kernels and every run's audit is public: UPSTREAM, on newer cards, so use its
failures and ideas and never its speeds. Hand a kernel to a helper with `templates/KERNEL-BRIEF.md`.

## Before writing a line

1. **Upstream first.** v100-skinny's QPN kernels, the 1Cat-vLLM SM70 kernels and their pull requests. Start from
   their code and their measured number.
2. **Size it.** Speed of light = bytes moved / ~720 GB/s per card for decode-shaped work, FLOPs / ~125 TFLOPS for
   prompt-shaped work. Convert to milliseconds per decode round (or per prompt chunk) against the MEASURED round of
   your build, and to seconds per task with the workload's units (`scripts/timebudget_parse.py rank`). Under about
   0.3 ms per round is not measurable end to end: do not build it alone.
3. **Find which stage the time is in.** Build the present kernel with one stage removed at a time (weight loads, decoding,
   activation loads) and time each. It needs no profiler, and it separates "short of bandwidth" from "short of
   instructions". Print blocks launched and blocks resident per SM as well: too few blocks looks like launch overhead.
4. **Order of attack.** Remove work that grows with capacity or context first (on the PLI builds, reducing the
   long-context index over only its live prefix was the largest single kernel win); then cut kernels and the gaps
   between them (a decode round ran about two thousand kernels; bubbles cost milliseconds per stage); then cut bytes.
   Never add chains of small torch operations per layer: one such design added about 50 operations per layer and
   cost +6.9 ms per round.
5. **Size a fusion by the kernels it removes,** not by launch gaps: under CUDA-graph replay kernels start about
   0.3 microseconds apart, and profiled small kernels read about 1.8 times their real length. Subtract the work that
   moves into the fused kernel. One launch is not a gain by itself (KB: 28 plain launches a token beat a single launch
   with five barriers a layer); keeping memory busy across the step boundary is.

## The numerics contract (write it before the code)

- **Bitwise** needs three things unchanged: the order of the sums, where each value is rounded to FP16, and where each
  scale is multiplied in. The bar is `kernel_judge.py --bitwise`, then the identity judge.
- **Anything else is a tolerance:** state it as a share of the case's own output, and pass the end-to-end closeness lines
  (greedy identical, or flips only at traced near-ties). Autotuned configurations are numerics changes; dynamic tuning has
  caused output differences upstream.
- **No floating-point atomics to merge partial sums** in a kernel that must repeat: blocks arrive in another order each
  run, so the last bits and any near-tied route change. Give each output one owner that adds the parts in a fixed order,
  or add in integers (fixed point, with the overflow bound checked).
- **List what the kernel assumes about its data** (finite scales, code range, whole-number zero points, group size) and have
  the loader check it on the real checkpoint.

## Writing it

- `volta-facts.md` lists what sm_70 has and lacks. Port ideas, not code. For any instruction not listed, read the "Target
  ISA Notes" in the PTX ISA before designing on it.
- Budget: at most 96 KB shared memory per SM (opt-in above 48 KB), at most 255 registers per thread, zero spills
  (check `-Xptxas -v`), hot loops under about 12 KiB of instructions, grids sized for 80 SMs. Sweep blocks per SM (the
  second `__launch_bounds__` argument) instead of guessing: more blocks hide memory latency until registers run out.
- For low-bit weights at decode row counts: decode the weights in registers into FP16 fragments, prepack the
  weights once into fragment order (the v100-skinny design), keep no persistent FP16 copy, and dispatch by row
  count (a kernel that wins at 1 to 8 rows can lose at 32). Decode by arithmetic, not by table: on Volta 8X AmPLIfy a
  lookup took 1,722 microseconds a layer against 240.
- Without `cp.async`, load the next tile into registers during the current multiply and store it after the barrier.
- A variable set only under a condition stays alive round the whole loop; give it a value on both paths. Avoid 64-bit
  division (a function call, and spills).
- Repacked weights are a cache: build them after the last in-place write (loader, expert promotion) and rebuild on it.
- Pin the toolchain: CUDA 12.x, one exact `nvcc` for both arms; the PyTorch build your engine uses (its C++ ABI); build
  the extension with the serving environment's Python while nothing serves from that environment; keep the replaced
  library as `<lib>.pre-<change>` for rollback.
- Every new kernel goes behind a default-off switch, and the switch-off path is proven unchanged (identity against
  the accepted capture with the switch off). If the new library fails to load, the boot fails: a silent fallback would
  pass every test on the old code.

## Testing it: the test first

A test that a broken kernel passes is worse than none (KB: when cases were added in which attention carried the output,
11 of 40 kernels that had passed failed; an all-zeros kernel passed two cases whose tolerance exceeded the output).

1. **Show each case can see the part you changed.** Zero that part in the *reference*: the output must move well past the
   tolerance. Random inputs often hide attention, routing and long-range terms; scale or plant the values so they matter.
2. **Break the kernel at least five ways** and require every one to fail: all zeros, last row dropped, one group's scale
   skipped, balanced routing assumed, last call's weights. `scripts/kernel_judge.py` says INCONCLUSIVE until each has.
3. **Compute the reference in a separate process** from the same packed weights, in higher precision, and save it. First
   run a kernel you trust through the test.

Then the kernel, by this list:

- **Shapes:** every row count from 1 to (draft depth + 1) and the prompt-chunk sizes; every pipeline stage and layer role;
  ragged K; sizes 0, 1 and maximum; both sides of every dispatch threshold. Derive the list from the shapes you time, in
  code, so that nothing timed goes unchecked. Add one shape the upstream kernel you started from must get wrong.
- **Routing:** real histograms; one expert with every row; empty experts; counts one past each tile (8/9, 16/17, 32/33).
- **Stale answers:** NaN-fill the output, overwrite each input in the same buffer, replay the captured graph, compare. This
  catches a cached result, stale repacked weights and a graph that captured nothing (KB: that last one scored a false
  15 times).
- **Repeats:** 20 runs of one input, bit-identical; then under other load on the card and with random delays in the blocks.
  A race can pass 110 quiet runs and fail the first loaded one (KB).
- **Errors:** element by element, with the norm ratio. Never cosine alone: scales off by two read 1.000000 (KB).
- **Tools:** `compute-sanitizer` memcheck with padding, racecheck, synccheck. Racecheck sees shared memory only, so races
  between blocks through global memory show up only in the repeats.
- **Fragment order alone** (one-hot inputs against a plain loop) before the whole kernel.
- **Several cards:** first run a peer-to-peer kernel on cards nothing else uses (one bad address can fault the whole board);
  give every rank different inputs; chain 32 calls with no host sync and one rank delayed; a hang is its own outcome.

An AI-written kernel can game a weak test without meaning to: return early, read the reference's buffer, take the exact
path at test sizes and a cheap one at timed sizes, or switch on the values of its input. Someone who did not write it reads
the whole source with the tests beside it and lists every branch on shape or data. A comment that blames the hardware, or a
threshold that dodges a hang, is an open bug until there is a reproducer.

## Timing it

- **Microbenchmark, to choose between versions:** alternate them in one warmed process, medians of nine or more rounds;
  write 16 MB (past the 6 MB L2) before each call; time an empty kernel beside them; change the inputs and check the timed
  outputs; print bandwidth beside 879 GB/s and distrust anything above it; log clocks and the processes on the card
  (a foreign one makes the run INCONCLUSIVE). Compare with the kernel that serves today, not with a library default.
- **The window decides:** one boot with the switch off, one with it on, same window; ABBA when the predicted gain is near
  the band; quiet CPU; an untimed warm-up request after each boot. Never drop or keep a kernel on its microbenchmark alone.
- **Give it hours.** KB's best kernel scored 26.7 in its first half hour and 64.2 after twenty; one that stopped at the first
  pass ended at 23.5. While measured gains continue, continue; at each stop write how far the kernel is from its ceiling
  and what stands between.

## Ideas to size next (untested on sm_70)

Each has a written test in the hub's
[kernel guide](https://github.com/ProprietaryLegal/volta-v100-research/blob/main/method/kernel-building.md#one-kernel-for-a-whole-step-what-kernelbench-adds):
streamer warps that only load; one launch that takes weight tiles for all of a layer's experts from an atomic queue; `dp2a`
integer dot products; SMs handing results over by polling. Already serving on the PLI builds: the four-card sum fused with
the start of the next step, partial sums sent to the card that owns the output, and shared memory laid out against bank
conflicts.

## Recording it

Each kernel's row in the build's lever table: switch name, upstream source or "own", the numerics contract, the test's
digest (cases, tolerance, judge), the end-to-end result with its window, and its state (adopted, rejected with numbers,
candidate). When a test gains a case, replay it over every kernel already adopted (KB: 17 of 97 published results fell).
Send what works back upstream as a pull request with its measured numbers and conditions.
