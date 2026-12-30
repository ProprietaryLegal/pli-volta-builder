# Kernel brief: <name>, <one line: what it replaces and where>

<This page is `lanes/<name>/BRIEF.md`; `lanes.py start` puts ORDERS.md before it. Fill every <field>: UNKNOWN with the
command that settles it is an answer, a blank is not. **The other lines stay as they are.** What you fill in stays near
400 words, what is unknown apart, for it is read again in every round. This paragraph goes.>

You write one CUDA kernel for Tesla V100 (sm_70). Read `references/kernel-building.md` of the skill whole and
`references/volta-facts.md` up to "Many cards" (that part too if the work crosses cards), then this page; no manuals.

## What others have (a blank here, and there is no kernel to write)

- Nearest work: <repository#number at commit, or the kernel in the engine; "none" only after the sweep>. Swept <date -u>,
  up to <commit>.
- At our shapes theirs takes <us, MEASURED; or why it cannot run here>: the second figure to beat. Ours is still needed
  because <...>.
- Start from <its code, its licence>, reviewed first: <what is wrong in it or does not fit here>.

## What it computes

- Formula: <output = ..., with every scale, zero point and rounding to FP16 written where it happens>
- Inputs and outputs: <name, dtype, shape, layout, alignment; which buffers are fixed because a recorded graph holds them>
- Weights: <codes, group size, scales, how packed; what may be assumed, and what the loader checks>
- The card has for it tensor cores that multiply FP16 only (`mma.sync.m8n8k4`; no 4-bit, 8-bit or BF16 product), no
  `cp.async`, no `ldmatrix`. So the weights are unpacked in registers.
- Contract: <bitwise with the kernel it replaces, or: rtol R and atol A x rms(reference), and the end-to-end line it
  must then pass>

## The shapes, and why each is here

| Rows | Matrix | Where it occurs | Why it is in the list |
|---|---|---|---|
| <6> | <K x N> | <every round: 1 token + 5 drafts> | **first: near the bound before you touch another** |
| <1 to 8, each side of every dispatch threshold, 0, maximum, ragged K> | | | <then all: this is where kernels break> |

## The gap (measured; how to close it is yours)

- The card allows <us>, the longest of <bytes> / <868 GB/s, or what your card's probe measured>, <multiply-adds> /
  (512 x 80 x <clock held>), and where cards exchange, <bytes> / <GB/s of the link, measured>.
- Reachable: <us, and the stripped version that showed it; or UNKNOWN>. Today: <us at each shape, MEASURED how>, that is
  <..> % of what the card allows.
- What holds it up: <e.g. the decoder waits for its loads>, shown by <a part left out or held up: the figures>.
- Worth: <ms> of a round or of a prompt piece, <s> of a typical task.
- Tried and lost: <idea, number>. Ideas, not orders: <a structure that might help, with its estimate>.

## Right, and faster

Made before the kernel by <who>, never by its writer; it lies in `<folder>` at commit <...>. Read it, add no other. A
case that is missing you name; a test that you think wrong you show wrong with an example.

- **Right:** `<test command>` ends with 0 at every shape above, and `make_broken.py <FAULTS.json> broken/` ends with 0:
  the good kernel holds, every broken one is caught. Your own spot check does not count.
- **Faster alone:** `by_turns.py run --old '<...>' --new '<...>' --figures '<...>' --same '<...>'`, in the recorded layer
  `<file>`: in every lap by more than the old form's own spread.
- **Faster in the pass:** the same with `<the program that replays the whole round or read>`. This one decides.

## The job

- <8> hours, in rounds (`lanes.py start <name> --builds <word,word> --hours <8>`): each begins from this page and
  `PROGRESS.md`. One change, its test, its time; keep every version that passed.
- **Stop** at 95 % of what the card allows; or when the rest is explained piece by piece, each piece measured, and two
  other structures have lost; or when the hours are over. Not at the first pass. Say at how many percent, and why.
- **Not a faster kernel:** a second path for when the first fails; a library call in its place; a branch on the values of
  the inputs; numbers taken from the test's data; an answer kept from the run before; part of the input left out; a shape
  recognized by its size; a table or a sum coarser than the contract.

## What comes back

The source, with what in it is whose and how it was changed; the build command, the `nvcc` version, registers and spills
(`machine_code.py show`); the output of the three commands; the three times (allowed, reachable, reached) at each shape;
the versions tried with their times; every shape or value it would get wrong.
