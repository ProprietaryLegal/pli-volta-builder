# Building kernels for sm_70

When the ideas list or phase 5's time budget names a kernel as the place the time goes, and no upstream kernel already
covers the shape (phase 1's table), write one. In a campaign with many builders each kernel goes through stage 3 of
`staged-campaign.md`; this page is how. These rules come from the kernel campaigns of the PLI Volta builds; the facts
they rest on are in `volta-facts.md`. KB marks evidence from
[KernelBench](https://github.com/Infatoshi/kernelbench.com) (Elliot Arledge): UPSTREAM, on newer cards, so its
failures and ideas count here and its speeds do not. Hand a kernel to a helper with `templates/KERNEL-BRIEF.md`.

## Contents
Before writing a line · What a layer does to a kernel · The numerics contract · Writing it · Testing it: the test
first · Timing it · Ideas to size next · Recording it

## Before writing a line

1. **Upstream first** (`phases/01-upstream.md`). What others have at your shapes is taken in, timed and improved here
   before you write a line: 1CatRT's sm70 kernels with their open pull requests, v100-skinny's QPN kernels. If yours is still
   needed, start from their code and their measured number.
2. **Size it.** Speed of light = bytes moved / ~720 GB/s per card for decode-shaped work, FLOPs / ~125 TFLOPS for
   prompt-shaped work. Convert to milliseconds per decode round (or per prompt chunk) against the MEASURED round of
   your build, and to seconds per task with the workload's units (`scripts/timebudget_parse.py rank`). The size orders
   the work; it is no floor. Two launches of a server cannot show less than about 1 %, a whole replayed layer on one
   card shows a few tenths of a percent (`Timing it`), and thirty small exact gains add up.
3. **Find which stage the time is in.** Build the present kernel with one stage removed at a time (weight loads,
   decoding, activation loads) and time each: that separates "short of bandwidth" from "short of instructions" without
   a profiler. Print blocks launched and resident per SM too; too few blocks looks like launch overhead.
4. **Order of attack.** Remove work that grows with capacity or context first (on the PLI builds, reducing the
   long-context index over only its live prefix was the largest single kernel win); then cut kernels and the gaps
   between them (a decode round ran about two thousand kernels; bubbles cost milliseconds per stage); then cut bytes.
   Never add chains of small torch operations per layer: one such design added about 50 operations per layer and cost
   +6.9 ms per round.
5. **Size a fusion by the kernels it removes,** not by launch gaps: under CUDA-graph replay kernels start about 0.3
   microseconds apart, and profiled small kernels read about 1.8 times their real length. Subtract the work that moves
   into the fused kernel. One launch is not a gain by itself (KB: 28 plain launches a token beat a single launch with
   five barriers a layer); keeping memory busy across the step boundary is. Launches whose blocks wait for other
   blocks of the same launch lost to plain launches three times out of three in our builds (EXPERIENCE).

## What a layer does to a kernel

A kernel that is alone and warm on the card is another kernel than the same code in the middle of a layer. The figures
are in `volta-facts.md`, "What a launch, a load and a wait cost".

- **Program size counts.** A layer's programs compete for 128 KB of instruction cache in each SM and for the shared
  L2, which the layer's own weights keep emptying. Programs a quarter of the size, with the same sums, lost by a few
  microseconds alone and won by twenty in a whole layer. Do not unroll what does not pay in a layer; one program for
  several row counts beats one each; look at the size in `cuobjdump`.
- **Read weights so that they do not push others out** (evict-first loads: `__ldcs`, PTX `ld.cs`), but only what
  **one** block reads **once** a round. The drafter's own weights gained 23 us a round that way; index keys that
  several blocks read got 6.6 us an index layer slower (both MEASURED). UPSTREAM it was a large gain on another build;
  for the big matrices of ours almost nothing, because most of what it brought there came here from giving one library
  multiply its own small kernel. So test it in *your* layer, and when a change has two halves, keep the faster one.
- **Launch every kernel once before anything stands on the card,** in the server and in a test: its first launch in a
  process loads the program, and that waits until the card is empty. The word a standing launch waits for must never
  depend on a later launch of the same card; a timer or another process gives it.
- **Kernels that are compiled when they are first asked for** (Triton and other just-in-time kernels) do the same
  inside a user's request, and longer: up to seconds for each new form of the arguments, that is for each new row
  count. Let the workers write down every form they are asked for, compile and launch that list at every start, and
  fill it once with a sweep over all sizes. No size is timed before the server has seen it.
- **A log line never waits for the card.** A counter that is read with `.item()` every half minute stops the host
  until all launched work is done. Copy the number in the stream and read it a step later.
- **Blocks that wait for a word in host memory:** one block does no harm. Many blocks that look at one 128-byte line
  slow everything beside them many times. Put one block as a door in front of the others, or give each block a line of
  its own. Pausing between looks does not help.
- **A wait loop reads through a volatile pointer.** The compiler moved a plain `__ldcv` in front of the loop: it
  looked once and never again. Check in the machine code (`cuobjdump -sass`) that the jump goes back to before the
  load. No test on processors can show this.
- **Fewer launches; side by side only for something big.** Even an empty launch between two others made a layer about
  5 us longer, and a graph that parts into two chains and joins again costs the main chain about 6. Two chains must
  win more than that.
- **No real function call in a kernel of every layer:** the same body behind a call that keeps a stack made the layer
  12 us longer. `__forceinline__`; the build log must say `0 bytes stack frame` (`nvcc -Xptxas -v`).
- **What is waited for goes first.** Two chains of launches side by side: the one whose result the next step needs, on
  a stream of higher priority.
- **An object sets its own card first** before every CUDA call that belongs to a card: the permission for more than 48
  KB of shared memory, for example, is given for the card that is current at that moment.

## The numerics contract (write it before the code)

- **Bitwise** needs three things unchanged: the order of the sums, where each value is rounded to FP16, and where each
  scale is multiplied in. The bar is `kernel_judge.py --bitwise`, then the identity judge.
- **Anything else is a tolerance:** state it as a share of the case's own output, and pass the end-to-end closeness
  lines (greedy identical, or flips only at traced near-ties). Autotuned configurations are numerics changes; dynamic
  tuning has caused output differences upstream.
- **No floating-point atomics to merge partial sums** in a kernel that must repeat: blocks arrive in another order
  each run, so the last bits and any near-tied route change. Give each output one owner that adds the parts in a fixed
  order, or add in integers (fixed point, with the overflow bound checked).
- **To keep a library's order of sums, find it out.** Feed numbers that cancel (a large value, its negative, small
  ones between) and see which order gives the library's word. cuBLAS chooses its kernel by shape and by the number of
  cores the card reports; NCCL adds a piece that is no multiple of 16 bytes in another order than the rest; a
  tensor-core step with zero products rounds otherwise than a fused FP32 one.
- **A change of the last bit is allowed when it is no worse:** the error against an FP32 (or finer) sum of real inputs
  is no larger than that of the kernel that serves. It goes into the group `moves` and is judged with the others on
  the whole model.
- **List what the kernel assumes about its data** (finite scales, code range, whole-number zero points, group size)
  and have the loader check it on the real checkpoint.

## Writing it

- `volta-facts.md` lists what sm_70 has and lacks. Port ideas, not code. For any instruction not listed, read the
  "Target ISA Notes" in the PTX ISA before designing on it.
- Budget: at most 96 KB shared memory per SM (opt-in above 48 KB), at most 255 registers per thread, zero spills
  (check `-Xptxas -v`), hot loops under about 12 KiB of instructions, grids sized for 80 SMs. Sweep blocks per SM (the
  second `__launch_bounds__` argument) instead of guessing: more blocks hide memory latency until registers run out.
- For low-bit weights at decode row counts: decode the weights in registers into FP16 fragments, prepack the weights
  once into fragment order (the v100-skinny design), keep no persistent FP16 copy, and dispatch by row count (a kernel
  that wins at 1 to 8 rows can lose at 32). Decode by arithmetic, not by table: on DeepSeek Megaspeed Honeypot V-8 a lookup took
  1,722 microseconds a layer against 240.
- Without `cp.async`, load the next tile into registers during the current multiply and store it after the barrier.
- A variable set only under a condition stays alive round the whole loop; give it a value on both paths. Avoid 64-bit
  division (a function call, and spills).
- Repacked weights are a cache: build them after the last in-place write (loader, expert promotion) and rebuild on it.
- Pin the toolchain: CUDA 12.x, one exact `nvcc` for both arms; the PyTorch build your engine uses (its C++ ABI);
  build the extension with the serving environment's Python while nothing serves from that environment; keep the
  replaced library as `<lib>.pre-<change>` for rollback.
- Every new kernel goes behind a default-off switch, and the switch-off path is proven unchanged (identity against the
  accepted capture with the switch off). If the new library fails to load, the boot fails: a silent fallback would
  pass every test on the old code.

## Testing it: the test first

A test that a broken kernel passes is worse than none. KB: 11 of 40 published kernels failed once cases were added in
which attention carried the output; an all-zeros kernel passed two cases whose tolerance was larger than the output.

1. **Show each case can see the part you changed.** Zero that part in the *reference*: the output must move well past
   the tolerance. Random inputs often hide attention, routing and long-range terms; scale or plant the values so they
   matter.
2. **Break the kernel at least five ways** and require every one to fail: all zeros, last row dropped, one group's
   scale skipped, balanced routing assumed, last call's weights. `scripts/make_broken.py` makes them (and refuses one
   whose machine code is that of the good kernel); `scripts/kernel_judge.py` says INCONCLUSIVE until each has failed.
   **A fault that forms a wrong address, or a wait that never ends, is for the processors only:** on a card it is an
   Xid line and stops everybody.
3. **Compute the reference in a separate process** from the same packed weights, in higher precision, and save it.
   First run a kernel you trust through the test.
4. **Show that the test saw something.** Tests of ours have passed because every answer was an error page, because
   `all()` of an empty list is true, because five forms that were equally wrong were compared with each other instead
   of with the library that serves, and because the captured rows were zeros. Print how many words were compared and
   how many were not zero. One failed for nothing: it compared scratch rows that nobody reads.

**First contact, in this order:** the loops on the processors with buffers of exact size (every new address
calculation); then the card under memcheck, smallest and largest shape, waits with an end of their own and no trap;
then bytes; then time. racecheck and synccheck once, if blocks wait for each other or share memory. Where card code
runs on the processors, a wait takes both ends of its time from **one** clock: a stand-in of ours held a thread's own
processor time against the machine's clock, a wait of 0.3 seconds would have lasted 38 hours, and the test stood for
two hours in its first case before anybody looked.

Then the kernel, by this list:

- **Shapes:** every row count from 1 to (draft depth + 1) and the prompt-chunk sizes; every pipeline stage and layer
  role; ragged K; sizes 0, 1 and maximum; both sides of every dispatch threshold. Derive the list from the shapes you
  time, in code, so that nothing timed goes unchecked. Add one shape the upstream kernel you started from must get
  wrong.
- **Routing:** real histograms; one expert with every row; empty experts; counts one past each tile (8/9, 16/17,
  32/33).
- **Stale answers:** NaN-fill the output, overwrite each input in the same buffer, replay the captured graph, compare.
  This catches a cached result, stale repacked weights and a graph that captured nothing (KB: that last one scored a
  false 15 times).
- **Repeats:** 20 runs of one input, bit-identical; then under other load on the card and with random delays in the
  blocks. A race can pass 110 quiet runs and fail the first loaded one (KB).
- **Errors:** element by element, with the norm ratio. Never cosine alone: scales off by two read 1.000000 (KB).
- **Tools:** `compute-sanitizer` memcheck with padding, racecheck, synccheck. Racecheck sees shared memory only, so
  races between blocks through global memory show up only in the repeats.
- **Fragment order alone** (one-hot inputs against a plain loop) before the whole kernel.
- **Several cards:** first run a peer-to-peer kernel on cards nothing else uses (one bad address can fault the whole
  board); give every rank different inputs; chain 32 calls with no host sync and one rank delayed; a hang is its own
  outcome.

Then someone who did not write the kernel reads the whole source with the tests beside it and lists every branch on
shape or data: written kernels have returned early, read the reference's buffer, or run an exact path at test sizes
and a cheap one at timed sizes. A comment that blames the hardware, or a threshold that dodges a hang, is an open bug
until it has a reproducer.

## Timing it

- **Old and new in laps.** One process, data loaded once, old and new in turn (old new, new old, ...), many replays a
  lap, three laps or more, the clock printed. A gain is shown when the new form is shorter in **every** lap by more
  than the old form's own spread (`speed_band.py laps`). A single time, or two runs at different times, shows nothing
  on a busy machine.
- **In a whole layer.** Record a real layer (or a whole step of a prompt) as the server runs it, with its own weights
  and inputs, and replay it with the old and with the new kernel in it. Alone in a loop is only for choosing between
  versions of one kernel; it has been wrong in both directions.
- **Not shown?** Make the lap longer or the piece larger, not the number of tries. Then leave it out and say what
  would show it.
- **For choosing between versions:** alternate them in one warmed process; write 16 MB (past the 6 MB L2) before each
  call; time an empty kernel beside them; change the inputs and check the timed outputs; print bandwidth beside 879
  GB/s and distrust anything above it; log the clock and the processes on the card. Compare with the kernel that
  serves today, not with a library's default.
- **At the power limit** (long reads) compare joules a layer as well as microseconds: a kernel of the same time with
  less energy gives everything after it a higher clock.
- **The whole server comes last and once,** with everything that was proven switched on together. If the sum is far
  less than the parts promised, look for the part that is not reached.
- **Give it hours.** KB's best kernel scored 26.7 after half an hour and 64.2 after twenty hours. While measured gains
  continue, continue; at each stop write how far the kernel is from its ceiling and what stands between.

## Ideas to size next (untested on sm_70)

Each has a written test in the hub's
[kernel guide](https://github.com/ProprietaryLegal/volta-v100-research/blob/main/method/kernel-building.md#one-kernel-for-a-whole-step-what-kernelbench-adds):
streamer warps that only load; one launch that takes weight tiles for all of a layer's experts from an atomic queue;
`dp2a` integer dot products. Tried since, and lost: SMs handing results over by polling inside one launch. Already
serving on the PLI builds: the four-card sum fused with the start of the next step, partial sums sent to the card that
owns the output, and shared memory laid out against bank conflicts.

## Recording it

Each kernel's row in the build's lever table: switch name, upstream source or "own", the numerics contract, the test's
digest (cases, tolerance, judge), the gain shown in a layer and later in the whole server, and its state (adopted,
rejected with numbers, candidate). When a test gains a case, replay it over every kernel already adopted (KB: 17 of 97
published results fell). Send what works back upstream as a pull request with its measured numbers and conditions.
