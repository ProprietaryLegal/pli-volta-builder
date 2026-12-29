# Building kernels for sm_70

For whoever writes a kernel or orders one: when the list of ideas or the time budget names a kernel as the place where
the time goes. The facts behind this page are in `volta-facts.md`; the judge that a kernel must pass is made once,
before its first line, by `kernel-tests.md`; the order to a builder is `templates/KERNEL-BRIEF.md`.

KB marks evidence from [KernelBench](https://github.com/Infatoshi/kernelbench.com) (Elliot Arledge), KDA from NVIDIA's
[Kernel Design Agents](https://github.com/NVlabs/kda) (December 2026): UPSTREAM, on newer cards. Their methods and
failures count here, their speeds do not. MEASURED is ours, on V100s.

**Contents:** Before a line is written · What the card allows · What holds it up · A long job · What a layer does to a
kernel · The numerics contract · Writing it · Testing it · Timing it · Handing it in

## Before a line is written

1. **What others have comes first** (`phases/01-upstream.md`): taken in, timed here, improved. If yours is still
   needed, start from their code and their number: in 48 hours NVIDIA's agents reached 3.71 times by themselves, 6.14
   with other people's production kernels to read (one kernel, [2610.08900](https://arxiv.org/abs/2610.08900)).
2. **One inventory a build:** which kernel runs each part of a decode step and of a prompt piece, at which rows,
   widths and formats, and where a shape falls between two ranges.
3. **Size it** in milliseconds a round (or a prompt piece) and in seconds a task (`scripts/timebudget_parse.py rank`).
   The size orders the work and is no floor: thirty small exact gains add up.
4. **Order of attack.** First work that grows with capacity or context (cutting the long-context index down to its
   live prefix was the largest single win of the PLI builds); then the number of kernels and the gaps between them;
   then bytes. Never add chains of small torch operations to a layer: about 50 of them cost 6.9 ms a round.
5. **A fusion is worth the kernels it removes,** not the gaps: in a recorded graph kernels start about 0.3 us apart,
   and a profiler shows small ones 1.8 times too long. Subtract the work that moves into the fused kernel. One launch
   is no gain by itself: one with five barriers a layer lost to 28 plain ones, others won clearly (KB), and joined
   launches of ours lost by the length of their text. One launch for a whole round, whose blocks stay and walk a list
   of steps, won only with short code and every step's weights asked for a window ahead: days of work.
6. Then write one page for the brief, by the next two sections: what the card allows, what holds the present kernel
   up, and the clock budget of the new one.

## What the card allows

**The bound** is the longest of three times: the bytes that must be moved, at the rate measured on your own card (else
868 GB/s read, 819 copied); the multiply-adds at 125 TFLOPS times the share of 1,530 MHz that is really held; one
launch. Example: a 4096 x 2048 matrix in NVFP4 is 4.72 MB with its scales, 5.4 us to read; six rows are 101 MFLOP, 0.8
us to multiply. A kernel of 7.6 us stands at 71 %.

**Three times belong in every report:** what the card allows (5.4 us); what is reachable, the best that a stripped
version of yours measured, for example one that reads everything and multiplies nothing (5.9); and the kernel today
(7.6). Each step between them has a cause that was measured.

**No kernel is a limit, neither ours nor a library's.** NVIDIA's agents held a kernel against their own earlier code
and called it finished; against measured rates it stood at 81 to 88 %, and somebody else's at 97 % (KDA). A time more
than a tenth *below* the bound is a fault in the test or in the bound: `speed_band.py laps --floor` says so.

**When to stop:** at 95 % of what the card allows; or when the rest is explained piece by piece, each piece measured,
and two other structures were tried and lost. Otherwise write "stopped at 84 %, the hours were over": an honest
result, and the next one knows where to go on.

## What holds it up

Ask the card by changing the kernel, one question a build. Raw profiler counters mislead: agents that were handed some
fifty of them reached 1.77 times, without any 3.35 (42 kernels, [2606.26453](https://arxiv.org/abs/2606.26453)).

1. **Leave a part out** (reading weights, decoding, reading activations, multiplying; the answer may be wrong) and
   time the rest.
2. **Alone and together.** Only the reads, only the arithmetic, both. Both as long as the longer one: they run side by
   side. As long as the sum: one waits for the other, and the order of the work is what to change.
3. **Hold one part up.** Let it wait 100, 200, 400 clocks more in every pass. The pass grows by as much: the kernel
   waits for this part. It does not grow: the part has time to spare, and a faster one gains nothing. If no part
   answers, a whole unit is full: compare with the ceilings.

   ```cpp
   __device__ __forceinline__ void hold_up(unsigned clocks) { const auto from = clock64(); while (clock64() - from < clocks) {} }
   ```

   The number is an argument of the launch, so that one program serves every setting.
4. **Give the result for nothing** before you build a better way to it: what the kernel then gains is the most that
   any better way can bring. Less than its own spread between two runs? Do not build it.
5. **A stopwatch in every block:** `clock64()` when it takes a task and when it is done, written out at the end. Lay
   the blocks side by side and look for the stretches in which nobody reads. In a launch of 160 blocks the middle ran
   at 800 to 850 GB/s, all there is; what was lost lay at its two ends, 8 us at each (MEASURED).

`probes/volta_probe.cu pipeline` does 2 and 3 on a small kernel whose limit is known: copy it from there. On a V100
its pass grew by 105, 211 and 406 clocks when the reads were held up by 100, 200 and 400, and not at all where there
was more to multiply (MEASURED). A probe can lie: compilers delete what nobody uses (read the machine code), a launch
that failed looks fast (check a sum), zeros cost less power than numbers, and an L2 that was emptied by *writing* 16
MB makes the next kernel pay for it. Empty it by reading, with plain loads: what `__ldcs` reads pushes out only its
like.

**The clock budget** comes before the first line. For every 128 bytes of weights an SM has 18 clocks. In them it
starts at most 72 warp instructions, at most 36 of them integer ones, and at most 9 `mma.sync`, each of which counts
as four of the 72; where FP32 and integer ones take turns, about 38 in all (MEASURED). List what one pass of the inner
loop does: loads, decoding, multiplies, stores, barriers. A list that does not fit cannot read at full speed, whoever
writes it.

**At the power limit** (reading a prompt) only work that is gone pays in full: two works side by side took as long as
one after the other (471.5 and 471.2 us on an H200, KDA). While writing a V100 is not at its limit, and side by side
pays (189.3 -> 185.0 us a layer).

## A long job

First passing versions are far from final ones: KB's best kernel scored 26.7 after half an hour and 64.2 after twenty.
So give it hours, and give the hours a form.

- **In rounds.** After hours a session carries everything it ever read and turns in circles.
  `rounds.py builders/NAME --hours 8 -- <your agent's command>` starts a fresh one for every round; each reads
  `BRIEF.md` and `PROGRESS.md`, takes the most promising step, and writes down where the work stands. Over five
  kernels, up to 24 hours each: a session that stops when it thinks it is done 3.10 times, one that is pushed on to
  the end 3.38, fresh rounds 3.53 (KDA). In one session of your own, do the same: write `PROGRESS.md` as if you had to
  forget everything now.
- **No builder makes a harness.** The cases, the judge and the timing are one folder, made and frozen before
  (`kernel-tests.md`), and two commands. Else each spends a day on its own and measures against itself.
- **No builder has a card.** It writes code; every run goes through the door (`cards.py run`), which finds a card,
  waits in line and keeps the output. Meanwhile it goes on with the next version.
- **One shape first, then all.** Begin with the shape the server makes most (six rows, say) and bring it near the
  bound; then carry its structure to the others. On one operator that gave 1.85 times in 14 hours, all six shapes at
  once 1.01: each test took twice as long, and eight hours went into the odd shapes ([KDA's
  blog](https://nvlabs.github.io/kda/blog/2026-09-27-kda-for-kda/), one pair of runs). It is done only when all shapes
  are.
- **Two builders on one kernel at most,** each seeing the other's wins and traps: 1.3 to 2 times what one alone
  reached with as many tries; four showed no steady gain over two ([2608.17071](https://arxiv.org/abs/2608.17071), one
  task).
- **Three steps without a gain?** The structure is used up. Write down two others, hold their bounds side by side,
  build the one least like the present.

## What a layer does to a kernel

A kernel that is alone and warm on the card is another kernel than the same code in the middle of a layer, and a layer
another one than the server: over 384 tasks replacements 1.6 to 6.6 times faster gave at most 1.25 times end to end
([FastKernels](https://arxiv.org/abs/2605.23215)). The figures behind these lines: `volta-facts.md`, "What a launch, a
load and a wait cost".

- **Program size counts.** An SM keeps 128 KB of program text; when a layer's programs are longer together, each
  launch fetches its own again. Programs a quarter of the size, with the same sums, lost 4 us alone and won 20 in a
  layer. A launch that joined three was 4 us a layer faster alone and 10 slower in the running round: 102 KB of text
  (MEASURED). Do not unroll what does not pay in a layer; one program for several row counts beats one each; look at
  the size in `cuobjdump`.
- **Evict-first loads** (`__ldcs`) for what **one** block reads **once** a round: one drafter's weights gained 23 us a
  round; index keys that several blocks read lost 6.6 us a layer. Measure each loop, and keep the half that gains.
- **Launch every kernel once before anything stands on the card,** in the server and in a test: the first launch loads
  the program, and that waits until the card is empty. The word a standing launch waits for never depends on a later
  launch of the same card.
- **Nothing is compiled or loaded after the server says ready.** Just-in-time kernels (Triton) otherwise stop a user's
  request for up to seconds at each new row count. Let the workers write down every form they are asked for; compile
  *and launch* that list at every start. No size is timed before the server has seen it.
- **A log line never waits for the card:** `.item()` stops the host until all launched work is done. Copy the number
  in the stream and read it a step later.
- **Waiting for a word:** one block does no harm; many blocks on one 128-byte line of host memory slow everything
  beside them. One block as a door in front of the others, or a line for each. Never a waiting program where something
  else must run (`volta-facts.md`). The loop reads through a volatile pointer: the compiler moved a plain `__ldcv` in
  front of the loop, and it looked once. Only the machine code shows that.
- **Side by side only for something big:** a graph that parts and joins costs a layer about 6 us. What is waited for
  goes on the stream of higher priority.
- **No real function call in a kernel of every layer** (12 us a layer). `__forceinline__`; the build log must say
  `0 bytes stack frame` (`nvcc -Xptxas -v`).
- **An object sets its own card first** before every CUDA call that belongs to a card, also the one that allows more
  than 48 KB of shared memory.

## The numerics contract

Write it before the code.

- **Bitwise** needs three things unchanged: the order of the sums, where each value is rounded to FP16, and where each
  scale is multiplied in. The bar is `kernel_judge.py --bitwise`, then the identity judge.
- **Anything else is a tolerance,** stated as a share of the case's own output, and then the end-to-end closeness
  lines (greedy identical, or flips only at traced near-ties). Autotuned configurations are numerics changes.
- **No floating-point atomics to merge partial sums:** blocks arrive in another order each run. One owner adds the
  parts in a fixed order, or the sum is an integer one with its overflow bound checked.
- **To keep a library's order of sums, find it out.** Feed numbers that cancel (a large value, its negative, small
  ones between). cuBLAS chooses its kernel by shape and by the number of cores the card reports; NCCL adds a piece
  that is no multiple of 16 bytes otherwise; a tensor-core step with zero products rounds otherwise than a fused FP32
  one.
- **A change of the last bit is allowed when it is no worse:** the error against an FP32 (or finer) sum of real inputs
  is no larger than that of the kernel that serves. It goes into the group `moves`.
- **List what the kernel assumes about its data** (finite scales, code range, group size) and let the loader check it
  on the real checkpoint.

## Writing it

- Port ideas, not code. For an instruction that `volta-facts.md` does not list read that one entry in the PTX ISA and
  no more: with whole manuals in hand KDA's agents did 9 % worse than with short pages, and 32 jobs failed instead of
  12.
- At most 96 KB of shared memory in an SM (above 48 KB by request), 255 registers a thread, no spills (`-Xptxas -v`),
  hot loops under 12 KB, grids for 80 SMs. Sweep blocks per SM (the second `__launch_bounds__` argument): more of them
  hide the wait for memory until registers run out.
- Low-bit weights at the rows of writing: decode in registers into FP16 fragments, pack the weights once in fragment
  order (the v100-skinny design), keep no FP16 copy, choose the kernel by row count. Decode by arithmetic, not by
  table: on DeepSeek Megaspeed Honeypot V-8 a lookup took 1,722 us a layer against 240.
- Without `cp.async`: some warps load the next tile while the others multiply the present one, and they meet at a
  barrier; or load the next tile into registers during the multiply and store it after the barrier.
- **The order of the loads** (`volta-facts.md`, "How memory answers"): the next task and the next inputs first, then
  weights, whole 128-byte lines at once, about 1 MB on its way in the whole card. Unpack before a warp's turn in a
  chain, never inside it: the others wait.
- **Tasks from a queue** (an atomic counter) work on sm_70, when a block asks for its next one only after its own
  weights have come: 88 -> 65 us for a launch of 160 blocks (MEASURED).
- **The best of many words without multiplying each in full:** a second copy of the matrix in codes of six bits, with
  the length of what the codes get wrong, gives every word a bound. All words by the codes, then in full only those
  that can still win, about 80 of 65,536: 1,214 -> 240 us for eight rows, the same bits (MEASURED).
- A variable set only under a condition stays alive round the whole loop: give it a value on both paths. No 64-bit
  division.
- Repacked weights are a cache: build them after the last in-place write (loader, expert promotion), and rebuild on
  it.
- Pin the toolchain: CUDA 12, one `nvcc` for both arms, the engine's PyTorch; build while nothing serves from that
  environment; keep the replaced library as `<lib>.pre-<change>`.
- Behind a switch that is off by default, the off path unchanged. If the new library fails to load, the boot fails: a
  silent fallback passes every test on the old code.

## Testing it

Your own spot check is not the test. In this order, each step before the next:

1. The loops on the processors with buffers of exact size (every new address), and the order of a tensor core's
   fragments alone (one-hot inputs against a plain loop) before the whole kernel. A fault that makes a wrong address or
   an endless wait stays here: on a card it is an Xid line and stops everybody. Where card code runs on processors, a
   wait takes both ends of its time from **one** clock; with two, a wait of 0.3 s would have lasted 38 hours.
2. The card under memcheck with padding, smallest and largest shape, every wait with an end of its own. racecheck and synccheck
   once if blocks wait for each other or share memory.
3. The judge: `kernel_judge.py CASES.json --final`. INCONCLUSIVE is no pass. If you believe the test is wrong, say so
   with a witness; do not edit it.
4. Time.

## Timing it

- **What decides: laps in a whole layer.** Record a real layer (or a whole step of a prompt) as the server runs it,
  with its own weights and inputs; replay it with the old and with the new kernel in turn, in one process, many
  replays a lap, three laps or more, clocks printed. Shown is a gain that is there in **every** lap and larger than
  the old form's own spread (`speed_band.py laps`). Two runs at different times show nothing on a busy machine.
- **Alone in a loop** only chooses between versions of one kernel; it has been wrong in both directions. Alternate
  them in one warm process, change the inputs, check the answers that were timed, time an empty kernel beside them.
- **In the state a round leaves behind:** in a row, behind another program and 16 MB of plain loads, with no clock
  between the launches, for in a clock's time the next text is fetched. A lab that had it otherwise called two joined
  launches faster that made every round slower (MEASURED). When the lab is mended, try once more what it had refused.
- **Against the kernel that serves today,** at the shapes and with the inputs the server really has. Beside a
  library's default, or your own first version, everything is fast.
- **Is the new one really in it?** A comparison by a flag that a recorded graph never reads compares the old with the
  old (KDA).
- **Not shown?** Make the lap longer or the piece larger, not the number of tries. Then leave it out and say what
  would show it.
- **At the power limit** compare joules a layer too: the same time with less energy gives everything behind it a
  higher clock.
- **The server has the last word,** once, with everything that was proven switched on together.

## Handing it in

One row in the build's table of kernels (`templates/KERNEL-ENTRY.md`): switch, source, contract, cases and rule of the
judge, the three times, the gain in a layer and later in the server, its state (in, out with the numbers, candidate).
It goes in when its answers are right, every broken version was caught, the checkers are clean and it is faster in
every lap: stage 3 of `staged-campaign.md`. When the test gains a case, run it over every kernel that is already in
(KB: 17 of 97 published results fell). What works goes back upstream with its numbers.

Not tried on sm_70 yet, with written tests in the hub's [kernel
guide](https://github.com/ProprietaryLegal/volta-v100-research/blob/main/method/kernel-building.md#one-kernel-for-a-whole-step-what-kernelbench-adds):
warps that only load; `dp2a`. Tried and lost: SMs that hand results over by polling inside one launch.
