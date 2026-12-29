# Kernel brief: <name>, <one line: what it replaces and where>

Use this instead of LANE-BRIEF.md when the task is a kernel, and put it into `builders/<name>/BRIEF.md` without this
paragraph. Fill every <field>: UNKNOWN with the command that settles it is an answer, a blank is not. **The other
lines stay as they are.** Tell the writer everything we know: we want the kernel, not a test of the writer. But what
you fill in stays near 400 words, for it is read again in every round: name the skill's pages instead of copying from
them, and leave out what was only considered.

You are writing one CUDA kernel for Tesla V100 (sm_70). Read `references/kernel-building.md` whole,
`references/volta-facts.md` up to "Many cards", the common orders, then this brief; no manuals. The server is not
yours: no boot, no request. You have no card: every run goes through the door (`cards.py run --who <NAME> ...`), in
the background, with the longest time your tool allows: the wait in line counts.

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
- What the card has for it: tensor cores that multiply FP16 only (`mma.sync.m8n8k4`; no 4-bit, 8-bit or BF16 product),
  no `cp.async`, no `ldmatrix`. So the weights are unpacked in registers.
- Contract: <bitwise with the kernel it replaces, or: rtol R and atol A x rms(reference), and the end-to-end line it
  must then pass>

## The shapes, and why each is here
| Rows | Matrix | Where it occurs | Why it is in the list |
|---|---|---|---|
| <6> | <K x N> | <every decode step: 1 token + 5 drafts> | **first: near the bound before you touch another** |
| <1 to 8, each side of every dispatch threshold, 0, maximum, ragged K> | | | <then all: this is where kernels break> |

## The gap (measured; how to close it is yours)
- The card allows: <bytes> / 868 GB/s = <us>, <MFLOP> / <125 TFLOPS x clock held> = <us>; the longer one counts.
- Reachable: <us, and the stripped version that showed it; or UNKNOWN>
- Today: <kernel, source, us at each shape, MEASURED how>, that is <..> % of what the card allows.
- What holds it up: <e.g. the decoder waits for its loads>, shown by <a part left out or held up: the figures>.
- Worth: <ms> of a decode round, <s> of a typical task. A small gain goes in when it is shown.
- Tried and lost: <idea, number>.

A structure that somebody thinks would help is an idea with an estimate, not an order: name it as one.

Start from: <the code of the nearest work above, its licence; if nothing does the whole, a kernel that does a part>,
reviewed first: <what is wrong in it or does not fit here>. Brought over unchanged it takes <us, MEASURED>: that is
the second figure to beat.

## The judge and the clock
Made before the kernel, by <who>, and never by its writer (`references/kernel-tests.md`).
- Right? `<exact judge command>`: every shape above, real, extreme and overwritten inputs, every broken kernel, 20
  repeats with the same bits. **Done means that this command prints `KERNEL PASS`;** your own spot check does not
  count.
- Faster? `<exact timing command>`: old and new in turn, <3> laps or more, in the whole recorded layer `<file>`,
  behind another program and 16 MB of plain loads; faster in every lap by more than the old form's own spread
  (`speed_band.py laps`). Alone in a loop, beside an empty kernel, only chooses between versions. The server, with
  everything that is proven switched on, has the last word.
- Both lie in `<folder>`, frozen <date -u, or who will freeze them and when>: read them, write nothing there, build no
  others. If you think one is wrong, stop and say so with a witness.

Before the judge: the loops on the processors with buffers of exact size, then the card under memcheck, smallest and
largest shape, every wait with an end of its own.

## The job
- <8> hours, in rounds: `rounds.py builders/<name> --hours <8> --in worktrees/<name> -- <command of one session>`.
  Every round begins from this page and `PROGRESS.md`. One change, its test, its time; keep every version that passed.
- **Stop** at 95 % of what the card allows; or when the rest is explained piece by piece, each piece measured, and two
  other structures have lost; or when the hours are over. Not at the first pass. Say at how many percent you stopped
  and why.
- **Not a faster kernel:** a fallback path; a library call in place of the kernel; a branch on the values of the
  inputs; numbers taken from the test's data; an answer kept from the run before; part of the input left out; a shape
  recognized by its size; a table or a sum coarser than the contract.

## Deliver
The source, and what in it is taken from whom and changed how; the build command, exact `nvcc` version and `-Xptxas
-v` output (registers, spills); the test and timing output; the three times (allowed, reachable, reached) at each
shape; the table of versions tried with their times; every shape or value the kernel would get wrong.
