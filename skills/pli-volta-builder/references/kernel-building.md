# Building kernels for sm_70

For whoever writes a kernel or orders one. The facts behind this page are in `volta-facts.md`; the test that a kernel
must pass is made before its first line, by `kernel-tests.md`; the order to an agent is `templates/KERNEL-BRIEF.md`.

KB marks evidence from [KernelBench](https://github.com/Infatoshi/kernelbench.com) (Elliot Arledge), KDA from NVIDIA's
[Kernel Design Agents](https://github.com/NVlabs/kda) (December 2026): UPSTREAM, on newer cards. MEASURED is ours, on
V100s, and so is a figure without a mark.

**Contents:** Before a line is written · What the card allows · What holds it up · A product · Long passes, short rounds
· One load of keys and values for many rows · Alone faster, in the round slower · A long job · The numerics contract ·
Writing it · Testing it · Timing it · Handing it in

## Before a line is written

1. **What others have comes first** (`phases/01-upstream.md`). If yours is still needed, start from their code and their
   number: in 48 hours NVIDIA's agents reached 3.71 times by themselves, 6.14 with other people's production kernels to
   read (one kernel, [2610.08900](https://arxiv.org/abs/2610.08900)).
2. **Size it** from a recorded pass (`whole_pass.py`): milliseconds a round or a prompt piece, seconds a task, its share
   of what the card allows.
3. **Order of attack.** First work that grows with capacity or context (cutting the long-context index down to its live
   prefix was the largest single win of the PLI builds); then products far from their limit; then waits between cards;
   then the number of kernels and the gaps between them; then bytes. Never chains of small torch operations in a layer:
   about 50 of them cost 6.9 ms a round.
4. Then the brief, by the next two sections: what the card allows, what holds the present kernel up, the clock budget of
   the new one.

## What the card allows

**The bound** is the longest of three times: the bytes that must be moved, at the rate measured on your own card (else
868 GB/s read, 819 copied); the multiply-adds, at 512 an SM and clock and the clock that is really held; one launch.
Example: a 4096 x 2048 matrix in NVFP4 is 4.72 MB with its scales, 5.4 us to read; six rows are 101 MFLOP, 0.8 us to
multiply. A kernel of 7.6 us stands at 71 %.

**Three times belong in every report:** what the card allows (5.4 us); what is reachable, the best that a stripped
version of yours measured, for example one that reads everything and multiplies nothing (5.9); the kernel today (7.6).
Each step between them has a cause that was measured.

**No kernel is a limit, neither ours nor a library's.** NVIDIA's agents held a kernel against their own earlier code and
called it finished; against measured rates it stood at 81 to 88 %, and somebody else's at 97 % (KDA). A time more than a
tenth *below* the bound is a fault in the test or in the bound: `by_turns.py --floor` says so.

**When to stop:** at 95 % of what the card allows; or when the rest is explained piece by piece, each piece measured,
and two other structures were tried and lost. Otherwise write "stopped at 84 %, the hours were over": an honest result,
and the next one knows where to go on.

## What holds it up

**First the card's own counters, once, before anything is built again:** how busy its memory and its tensor cores were,
and what the warps waited for. They tell which limit it is *not*. A kernel of ours was taken for one that waits for the
card's memory; the counters showed that memory idle most of the time, and loads that came late, barriers and an uneven
end.

```bash
cards.py run --who lab --tag counters --seconds 280 -- bash -c 'sudo -n timeout -k 5 240 env CUDA_DEVICE_ORDER=PCI_BUS_ID \
    CUDA_VISIBLE_DEVICES=$CARDS "$(command -v ncu)" --clock-control none --section ComputeWorkloadAnalysis \
    --section MemoryWorkloadAnalysis --section WarpStateStats --print-details all ./lab'      # it launches each program once
```

- `nvprof` no longer reads any on a V100 with driver 580; Nsight Compute 2025.1.1, of CUDA 12.8, does (MEASURED). It needs
  root where `/proc/driver/nvidia/params` says `RmProfilingAdminOnly: 1`, and root is the owner's to allow.
- sudo forgets which card the door gave and where CUDA lies, so both are named again. The door cannot end a program of
  root, so `timeout` does.
- It repeats every launch some dozens of times, one at a time: never a program that waits for another card's.
- Left alone it locks the card's clock at its base while it counts, and ours ran so. Clocks are the owner's: hence `none`,
  which is from the tool's own page; we have not run it on a V100.

**Then ask the card by changing the kernel,** one question a build, for counters do not say what to change: agents that
were handed some fifty raw ones reached 1.77 times, without any 3.35 (42 kernels,
[2606.26453](https://arxiv.org/abs/2606.26453)).

1. **Leave a part out** (reading weights, decoding, reading activations, multiplying; the answer may be wrong) and time
   the rest.
2. **Alone and together.** Only the reads, only the arithmetic, both. Both as long as the longer one: they run side by
   side. As long as the sum: one waits for the other, and the order of the work is what to change.
3. **Hold one part up.** Let it wait 100, 200, 400 clocks more in every pass. The pass grows by as much: the kernel
   waits for this part. It does not grow: a faster one gains nothing. If no part answers, a whole unit is full: compare
   with the ceilings.

   ```cpp
   __device__ __forceinline__ void hold_up(unsigned clocks) { const auto from = clock64(); while (clock64() - from < clocks) {} }
   ```

   The number is an argument of the launch. **Ask a whole pass the same way:** 88 waits of 20 us in front of the products
   of a prompt pass lengthened it by 1.03 ms and not by 1.76: four tenths of what is saved there somebody else waits for
   (MEASURED, after two hours had gone into faster products that the pass did not show).
4. **Give the result for nothing** before you build a better way to it: what the kernel then gains is the most that any
   better way can bring. Less than its own spread between two runs? Do not build it.
5. **A stopwatch in every block:** `clock64()` when it takes a task and when it is done. In a launch of 160 blocks laid
   side by side the middle ran at 800 to 850 GB/s, all there is; what was lost lay at its two ends, 8 us at each
   (MEASURED).
6. **Read the machine code** (`machine_code.py waits`). A choice behind a load (`page there ? load : 0`) makes the warp
   stand until the value is there: 750 of 2,300 clocks a tile of keys (MEASURED). Ask for everything first, choose
   afterwards.

`probes/volta_probe.cu pipeline` does 2 and 3 on a small kernel whose limit is known: copy it from there. A probe can
lie: compilers delete what nobody uses, a launch that failed looks fast (check a sum), zeros cost less power than
numbers, and an L2 that was emptied by *writing* 16 MB makes the next kernel pay for it: empty it with plain loads.

**The clock budget** comes before the first line. For every 128 bytes of weights an SM has 18 clocks. In them it starts
at most 72 warp instructions, at most 36 of them integer ones, and at most 9 `mma.sync`, each of which counts as four of
the 72; where FP32 and integer ones take turns, about 38 in all (MEASURED). List what one pass of the inner loop does:
loads, decoding, multiplies, stores, barriers. A list that does not fit cannot read at full speed, whoever writes it.

**At the power limit** (reading a prompt) only work that is gone pays in full: two works side by side took as long as one
after the other (471.5 and 471.2 us on an H200, KDA). While writing side by side pays (189.3 -> 185.0 us a layer).

## A product

Most of the arithmetic of a prompt is rows times weights, and its share of the limit fits in a line:

    share = multiply-adds / (512 x SMs x clock x time)        V100: 80 SMs; the clock it holds at work, not 1,530

**Give every product of the build this figure before you change anything in it.** `probes/volta_probe.cu product` is a
whole product taken apart (`volta-facts.md`, "What a product of two matrices gives"): the multiplies alone reach 97 %,
with a barrier a step 87, with the next step fetched two steps ahead 71, the whole 67. Written the usual way it loses:
each multiply asks whether its row exists, 62; a step is asked for only when it begins, 62; sums stored one by one, 57;
evict-first loads where blocks share their rows, 28.

- **Build yours up the same way,** the multiplies alone first and then a part more each time. The step at which the share
  falls names the fault. Ours stood at 52 % in another shape; with the question "does this tile have rows?" asked once a
  product, and other ways to feed the loop, they reached 72 to 76.
- **Every load works several times.** A warp fetches 32 rows by 32 columns and uses each four times over; the sums stay in
  registers from the first step to the last.
- **Two limits that are nearly equal do not both fill.** L1 and shared memory answer through one port, 128 bytes a clock
  for the whole SM: a 16-byte load or store of a warp takes it for 4 clocks, a warp product takes its own scheduler's
  tensor unit for 8. Count both for one step of the loop: 64 products are 512 clocks, their 24 loads and 5 stores 116, and
  four schedulers want the port at once, 464 of the 512. Only fewer loads a product help there. The probe's loop asks for
  the port half of the time with the numbers from shared memory alone, and reaches 97 %; as a whole product three quarters
  of it, and reaches 67, a barrier among the reasons (the port by arithmetic, the shares MEASURED).
- **Count the blocks an SM** (`whole_pass.py` prints them). With two at once 6.0 blocks an SM reached 67 %, 6.4 only 54,
  7.0 58, 8.0 67: the last round is paid whole. Cut the pass or the tiles so that it comes out even, or put several
  products into one launch.
- **The clock is part of the figure:** 1,264 MHz for the loop alone, 1,100 for the whole. Joules saved come back as
  clock.

## Long passes, short rounds

A prompt pass and a round of writing are two programs with two limits, and what is right in one is wrong in the other.

| | A pass of thousands of rows | A round of one to some dozen |
|---|---|---|
| short of | arithmetic, at the power limit | bytes, launches, waits |
| its measure | share of the tensor cores' limit; joules | GB/s; what runs at every moment; gaps |
| weights | shared by many blocks: plain loads | read once by one block: evict-first loads |
| launches | few and long: gaps do not count | many and short: every gap counts |
| cards that hand over | copies on the copy engines, beside the work: transfers in the compute queue cost a read of 128,000 tokens 2.1 of 11 s (MEASURED) | the queue waits, never a program |

- **The border between the two is measured,** at every row count around it. One set by guess left a prompt of 300 words at
  little more than half its speed.
- **Deal the rows of a prompt to the cards in small bands by turns,** not in one piece a card, wherever a later row has
  more to do. A row looks back at all before it: with nothing in front of the piece the last of four cards has 7/16 of
  that work in place of a quarter, and in every layer the others wait for it (arithmetic; bands are what we use).
- **Joining a round's launches is all or nothing.** Two joined steps lost, a layer's launches joined lost; a whole round
  in one launch, whose blocks stay and walk a list of steps, won in each of three models. It is days of work, wants
  short code, and asks for every step's weights a window ahead. A fusion is worth the kernels it removes, not the gaps:
  in a recorded graph they are about 0.3 us, and a profiler shows small kernels 1.8 times too long.
- **A shape that nobody recorded** is launched the slow way. Sixteen chats of which one drew its words by another rule
  gave a new shape every round, and all sixteen wrote at a third of their speed. Time the server with chats that differ.

## One load of keys and values for many rows

Attention over a long text is bytes: every row looks at the same keys and values, and a kernel that serves each row by
itself reads them once a row.

- **Many rows** (a prompt): a block takes eight rows or more and one load of each tile of keys and values serves them
  all; each warp multiplies two rows on the tensor cores and keeps its softmax as it goes. One layer, 4,096 rows behind
  1,000, 20,000 and 100,000 tokens: 4.76 -> 1.58, 5.39 -> 2.63, 5.69 -> 4.08 ms (MEASURED, by turns, 185 W).
- **Few rows** behind a long chat: split the keys over the blocks, not the rows, or half of the SMs stand idle.
- **A search before the look** (an index over long texts): screen all keys on the tensor cores in FP16, take a cut with a
  proven margin, and score only what is left in the original arithmetic. The choice stays the same to the last one.
- Check against FP64 far into the text: an error in the rounded query showed only at 100,000 tokens.

## Alone faster, in the round slower

Over 384 tasks replacements 1.6 to 6.6 times faster gave at most 1.25 times end to end
([FastKernels](https://arxiv.org/abs/2605.23215)). Figures: `volta-facts.md`, "What a launch, a load and a wait cost".

- **Program text.** An SM keeps 128 KB; when a layer's programs are longer together, each launch fetches its own again.
  Joined, a step took 28.5 us alone and 40.0 behind another program's text; in two launches 29.9 and 34.0 (MEASURED).
  That layer had 260 KB: 4 us faster alone, 10 slower in the round, and two wrong causes were named first.
  `machine_code.py layer` adds it up in a second; ask before you join. Under 128 KB a smaller text wins nothing more.
- **Lines that others wrote** and that your weights push out of L2 cost again. A kernel 8 % faster alone made the round
  2 % slower.
- **Evict-first loads** (`__ldcs`) for what **one** block reads **once** a round: one drafter's weights gained 23 us a
  round; index keys that several blocks read lost 6.6 us a layer. Measure each loop, and keep the half that gains.
- **What won for one shape** (a cache hint, a wider tile, two blocks an SM) lost for the next, twelve times of twelve in
  one lane. It is a trial each time, and no rule. In our prompt passes lost:
  - tiles of four by four products a warp for experts that a router chooses: they leave an SM 8 warps in place of 16, too
    few to hide the wait for memory (every lap slower, MEASURED); and the same tiles in a program that waits for links;
  - in the long product, loads asked for still earlier, or a loop of four steps. Both were to get round the one counter
    that the compiler gives to all loads under way at a loop's end, so that who waits for the oldest waits for all. The
    experts' products did gain from loads a full step ahead.
- **A queue waits for another card, never a program** (`cuStreamWaitValue32`): a launch of one thread that waited kept a
  launch of 160 blocks off the card, 12.9 ms a round in place of 4.8 (MEASURED). Where a block must wait for a word,
  many on one 128-byte line of host memory slow everything beside them; the loop reads through a volatile pointer, and
  only the machine code shows whether it looks more than once.
- **Side by side only for something big:** a graph that parts and joins costs a layer about 6 us. What is waited for goes
  on the stream of higher priority.
- **Launch every kernel once before anything stands on the card:** the first launch waits until the card is empty.
  Nothing is compiled or loaded after the server says ready: the workers write down every form they are asked for, and
  that list is compiled *and launched* at every start.
- **A log line never waits for the card:** `.item()` stops the host until all launched work is done.
- **No real function call in a kernel of every layer** (12 us a layer): `__forceinline__`; the build log must say
  `0 bytes stack frame` (`nvcc -Xptxas -v`).
- **An object sets its own card first** before every CUDA call that belongs to a card.

## A long job

First passing versions are far from final ones: KB's best kernel scored 26.7 after half an hour and 64.2 after twenty. So
give it hours, and give the hours a form.

- **In rounds.** After hours a session carries everything it ever read and turns in circles.
  `lanes.py start NAME --hours 8` starts a fresh one for every round (`rounds.py` without a campaign); each reads
  `BRIEF.md` and `PROGRESS.md`, takes the most promising step, and writes down where the work stands. Over five kernels:
  a session that stops when it thinks it is done 3.10 times, one that is pushed on to the end 3.38, fresh rounds 3.53
  (KDA).
- **One harness, made before** (`kernel-tests.md`); **no agent has a card:** every run goes through the door, and
  meanwhile it writes the next version.
- **One shape first, then all.** Begin with the shape the server makes most and bring it near the bound; then carry its
  structure to the others. On one operator that gave 1.85 times in 14 hours, all six shapes at once 1.01 ([KDA's
  blog](https://nvlabs.github.io/kda/blog/2026-09-27-kda-for-kda/), one pair of runs). It is done only when all shapes
  are.
- **Two agents on one kernel at most,** each seeing the other's wins and traps: 1.3 to 2 times what one alone reached
  with as many tries; four showed no steady gain over two ([2608.17071](https://arxiv.org/abs/2608.17071), one task).
- **Three steps without a gain?** The structure is used up. Write down two others, hold their bounds side by side, build
  the one least like the present.

## The numerics contract

Write it before the code.

- **Bitwise** needs three things unchanged: the order of the sums, where each value is rounded to FP16, and where each
  scale is multiplied in.
- **Anything else is a tolerance,** stated as a share of the case's own output, and then the end-to-end closeness lines
  (greedy identical, or flips only at traced near-ties). A change of the last bit is allowed when it is no worse: the
  error against an FP32 (or finer) sum of real inputs is no larger than that of the kernel that serves. Autotuned
  configurations are numerics changes too.
- **No floating-point atomics to merge partial sums:** blocks arrive in another order each run. One owner adds the parts
  in a fixed order. The order does not depend on who else is in the round either, or a chat's words change with its
  company.
- **To keep a library's order of sums, find it out.** Feed numbers that cancel (a large value, its negative, small ones
  between). cuBLAS chooses its kernel by shape and by the number of cores the card reports; NCCL adds a piece that is no
  multiple of 16 bytes otherwise; a tensor-core step with zero products rounds otherwise than a fused FP32 one.
- **List what the kernel assumes about its data** (finite scales, code range, group size) and let the loader check it on
  the real checkpoint.

## Writing it

- Port ideas, not code. For an instruction that `volta-facts.md` does not list read that one entry in the PTX ISA and no
  more: with whole manuals in hand KDA's agents did 9 % worse than with short pages, and 32 jobs failed instead of 12.
- At most 96 KB of shared memory in an SM (above 48 KB by request), 255 registers a thread, no spills, hot loops under 12
  KB, grids for 80 SMs (`machine_code.py show` prints registers, stack, text). Sweep blocks per SM (the second
  `__launch_bounds__` argument).
- Low-bit weights at the rows of writing: decode in registers into FP16 fragments, pack the weights once in fragment
  order (the v100-skinny design), keep no FP16 copy, choose the kernel by row count. Decode by arithmetic, not by table:
  on DeepSeek Megaspeed Honeypot V-8 a lookup took 1,722 us a layer against 240.
- Without `cp.async`: some warps load the next tile while the others multiply the present one, and they meet at a
  barrier; or load the next tile into registers during the multiply and store it after the barrier.
- **The order of the loads** (`volta-facts.md`, "How memory answers"): the next task and the next inputs first, then
  weights, whole 128-byte lines at once, about 1 MB on its way in the whole card. Unpack before a warp's turn in a chain,
  never inside it: the others wait.
- **Blocks of one launch that wait for each other** (a stage that needs what all blocks of the one before it wrote): a
  count in the card's memory, on a line of 128 bytes of its own. Who has done a share adds one with release, who needs
  them all waits with acquire and with an end on the clock (`volta-facts.md`, "A word from block to block"). The block
  that is through last sets the counts back to zero, so that a recorded graph can launch it again. All of them must
  stand on the card at once, two an SM or whatever fits, or the launch never ends. `grid.sync()` does the same for a
  cooperative launch, which a graph's node can be (PUBLISHED; not tried by us).
- **Tasks from a queue** (an atomic counter) work on sm_70, when a block asks for its next one only after its own weights
  have come: 88 -> 65 us for a launch of 160 blocks (MEASURED).
- **The best of many words without multiplying each in full:** a second copy of the matrix in six-bit codes gives every
  word a bound; in full only those that can still win, about 80 of 65,536: 1,214 -> 240 us for eight rows, the same bits
  (MEASURED).
- A variable set only under a condition stays alive round the whole loop: give it a value on both paths. No 64-bit
  division.
- Repacked weights are a cache: build them after the last in-place write (loader, expert promotion), and rebuild on it.
- Pin the toolchain: CUDA 12, one `nvcc` for both arms, the engine's PyTorch; build while nothing serves from that
  environment. **Never write over a library that a server has open:** a new name, and the old one kept.
- Behind a switch that is off by default, the off path unchanged. If the new library fails to load, the boot fails: a
  silent fallback passes every test on the old code.

## Testing it

Your own spot check is not the test. In this order, each step before the next:

1. The loops on the processors with buffers of exact size (every new address), and the order of a tensor core's fragments
   alone (one-hot inputs against a plain loop) before the whole kernel. `tests/cuda_on_cpu.h` is a start: the little of
   CUDA that our probe uses, one block after another, so blocks that wait for each other need more. A fault that makes a
   wrong address or an endless wait stays here: on a card it is an Xid line and stops everybody. Where card code runs on
   processors, a wait takes both ends of its time from **one** clock.
2. The card under memcheck with padding, smallest and largest shape, every wait with an end of its own. racecheck and
   synccheck once if blocks wait for each other or share memory.
3. The test, tried on broken forms (`make_broken.py`). If you believe the test is wrong, say so with a witness; do not
   edit it.
4. Time.

## Timing it

- **What decides: laps in the whole pass.** Record a real layer, then a whole round or prompt pass, as the server runs
  it, with its own weights and inputs; the old and the new kernel by turns on the same cards (`by_turns.py`), many replays
  a lap. Shown is a gain that is there in **every** lap and larger than the old form's own spread.
- **Alone in a loop** only chooses between versions of one kernel; it has been wrong in both directions. Then in the
  state a round leaves behind: behind another program and 16 MB of plain loads, with no clock between the launches.
  When the lab is mended, try once more what it had refused.
- **Against the kernel that serves today,** at the shapes and with the inputs the server really has: not the same word in
  every row. Beside a library's default, or your own first version, everything is fast.
- **What a kernel keeps from one launch to the next** is timed with rounds that change as they do in the server. One frozen
  round, replayed, never pays for a copy that every live round has to make again.
- **Is the new one really in it?** `machine_code.py compare --want other`, and `by_turns.py run --built OLD NEW` runs
  nothing when the two are the same; and a comparison by a flag that a recorded graph never reads compares the old with
  the old (KDA).
- **A list of shapes is timed in turns through the whole list,** not three times over each: one slow moment of 22 ms
  spoiled all three laps of one shape, and the server chose by that figure for its whole life.
- **Not shown?** Make the lap longer or the piece larger, not the number of tries. Then leave it out and say what would
  show it.
- **At the power limit** compare joules a layer too: the same time with less energy gives everything behind it a higher
  clock.

## Handing it in

One row in the build's table of kernels (`templates/KERNEL-ENTRY.md`): switch, source, contract, cases, the three times,
the gain in a layer and in the pass, its state (in, out with the numbers, candidate). It goes in by stage 3 of
`staged-campaign.md`. When the test gains a case, run it over every kernel that is already in (KB: 17 of 97 published
results fell). What works goes back upstream with its numbers when the owner says so.
