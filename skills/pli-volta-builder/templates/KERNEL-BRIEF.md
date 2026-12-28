# Kernel brief: <name>, <one line: what it replaces and where>

Use this instead of LANE-BRIEF.md when the task is a kernel. Fill every field; UNKNOWN with the command that settles
it is an answer, a blank is not. Tell the writer everything we know: we want the kernel, not a test of the writer.

You are writing one CUDA kernel for Tesla V100 (sm_70). Read `references/kernel-building.md` and
`references/volta-facts.md` whole, then this brief. The server is not yours: no boot, no request; cards only through
the door (`cards.py run --who <NAME> ...`).

## Why it is built at all (the owner session fills this in; with a blank here there is no kernel to write)
- Nearest work of others: <repository#number at commit, or the kernel in the engine; "none" only after the sweep>
- Swept: <date -u>, <engine> up to <commit>; the last line of `upstream.py check`: <...>
- What theirs gave here, at our shapes: <MEASURED: ...; or why it cannot run here>
- So ours is still needed because: <...>

If you find that somebody has it already, say so at once: that is a good result. Then take theirs over and beat it
(`references/taking-over.md`).

## What it computes
- Formula: <output = ..., with every scale, zero point and rounding to FP16 written where it happens>
- Inputs and outputs: <name, dtype, shape, layout, alignment; which buffers are fixed because a CUDA graph holds them>
- Weight format: <codes, group size, scales, how packed; what may be assumed, and what the loader checks>

## The shapes, and why each is here
| Rows | Matrix | Where it occurs | Why it is in the list |
|---|---|---|---|
| <6> | <K x N> | <every decode step: 1 token + 5 drafts> | <this is the one that pays> |
| <1 to 8, each side of every dispatch threshold, 0, maximum, ragged K> | | | <this is where kernels break> |

## The numerics contract
<Bitwise with the kernel it replaces, or: rtol R and atol A x rms(reference), and the end-to-end line it must then pass.>

## What it must beat
- Today: <kernel, source, microseconds at each shape, MEASURED how>
- The floor: <bytes> / 720 GB/s = <us>; share of a decode round: <ms>; in seconds of a typical task: <s>. A small gain
  goes in when it is shown.
- Where today's time goes, by stage removed: <weight loads / decoding / activation loads / multiply>
- Start from: <the code of the nearest work above, its licence>, reviewed first: <what is wrong in it or does not fit here>.
  Brought over unchanged it takes <us, MEASURED>: that is the second figure to beat. Tried and lost: <idea, number>.

## Done means
First the loops on the processors with buffers of exact size; then the card for the first time under memcheck,
smallest and largest shape, every wait with an end of its own. Run `<exact test command>` and read its output. It runs
every shape above, every mutant and 20 repeats, and compares with the library that serves today; your own spot check
does not. Until it prints `KERNEL PASS` you are not done. If you believe the test itself is wrong, stop and say so
with a witness; do not work around it, and do not edit it.

Then loop: `<exact timing command>`, change one thing, test, keep it only if it is faster. Keep every version that
passed. Alone in a loop only chooses between versions. **What decides:** old and new in turn in one process, <3> laps
or more, in the whole recorded layer `<file>`, shorter in every lap by more than the old form's own spread
(`speed_band.py laps`). Budget: <hours>. Do not stop at the first pass; stop when <n> ideas in a row gave nothing, and
say how far the kernel is from the floor and why. No fallback path, no library call in place of the kernel, no branch
on the values of the inputs.

## Deliver
The source; the build command, exact `nvcc` version and `-Xptxas -v` output (registers, spills); the test and timing
output; the table of versions tried with their times; every shape or value the kernel would get wrong.
