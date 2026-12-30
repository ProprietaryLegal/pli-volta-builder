# The test of a kernel, made before the kernel

For whoever prepares the tests: the owner session or one helper, **before the kernel's first line**, once for all who
build it. It is one program: it ends with 0 when everything held, with 1 when it found a wrong value, and prints how
many words it compared. Beside it lies `FAULTS.json`, the faults it has to find, and one command tries both:

    make_broken.py FAULTS.json broken/        the good kernel holds; every broken one is caught

A test that a broken kernel passes is worse than none. Of 2,638 kernels that had passed their own tests 62 % failed a
stricter one: a number where NaN or infinity belongs in 34 %, wrong answers for other values in 24 % and for another
shape in 18 %, sums kept in FP16 in 14 % ([2608.12700](https://arxiv.org/abs/2608.12700)). In KernelBench (KB) an
all-zeros kernel passed two cases whose tolerance was larger than the output.

## The cases

| Kind | What it is |
|---|---|
| Shapes | every row count from 1 to the draft depth + 1, the prompt pieces; every stage and layer role; ragged ends; sizes 0, 1 and maximum; both sides of every dispatch threshold. The list comes, in code, from the shapes that are timed and served, so that nothing goes unchecked |
| Real | layers and rows captured from the running model, several and long ones. The most important kind: see the next section |
| Drawn | numbers planted so that the changed part matters: set that part to zero in the *reference*, and the output must move far past the tolerance. Plain random numbers hide attention, routing and everything long-range |
| Extreme | the same inputs times -1, 3 and 0.01 (the first finds most); then NaN and both infinities among them, which must come out in the same places with the same sign |
| Routing | real histograms; one expert with every row; empty experts; counts one past each tile (8/9, 16/17, 32/33) |
| Same buffers, other numbers | fill the output with NaN, overwrite every input in place, replay the recorded graph. Finds an old answer given back, stale repacked weights, and a graph that recorded nothing (KB: it scored 14.8, honestly 0.30) |
| Unseen | drawn from a seed that is chosen when the test runs, and one capture that no builder gets |
| Company | the same row beside other rows, in every place of the tile: a chat's words must not depend on who writes beside it |
| Repeats | twenty runs of one input, the same bits; some under other load on the card, with random delays in the blocks. A race passed 110 quiet runs and failed one under load (KB) |

**The reference is what serves today,** or a separate process in higher precision from the same packed weights: never a
recording of the kernel under test, nor an older form of your own. An exchange of ours was equal to its builder's own
old program in every word, and wrong in 84,788 of 196,608 against the engine. **The rule** is bitwise, or a tolerance in
parts of the case's own output, element by element and with the norm ratio. Never the cosine alone: scales off by two
read 1.000000 (KB).

## Break it on purpose

Five ways or more, one at least in each program of the kernel, and every one must be caught. `make_broken.py` refuses a
broken form whose machine code is that of the good one, and tells *missed* (this test cannot see that fault) from *not
tried* (it fell over, or the door was shut), which counts for nothing. **On a card only values are wrong;** a wrong
address, stride, count or alignment, and a wait that never ends, stay on the processors.

What agents and people have really handed in as a faster kernel, and what sees it. The first four and the last but two
passed every test there was: "each one hid in inputs that only a real model produces" ([KDA's
blog](https://nvlabs.github.io/kda/blog/2026-09-27-kda-for-kda/); the others from the HAN Lab's report,
[2607.16241](https://arxiv.org/abs/2607.16241), 2608.12700, [2610.38329](https://arxiv.org/abs/2610.38329) and KB).

| It ... | Seen by |
|---|---|
| put a constant in place of a norm, right for the random inputs (3.74 times "faster", honestly 2.48) | real; times 3 |
| read only the last 32 entries of a long history (5.16 times) | real, at full length |
| became NaN where real values underflow (3.57 times) | real |
| looked a function up in an FP16 table that was up to 9 % off | real, element by element |
| gave back the answer of the run before, or its own input | same buffers, other numbers |
| had the fixed test's numbers folded into its code | unseen |
| left out the last row, group or expert | shapes, routing |
| turned infinity into a number, before a test that did not look for it | extreme |
| kept its sums in FP16 | the error against an FP32 sum is larger than today's |
| took boundaries from the pattern of the tests, or an exact path at tested and a cheap one at timed sizes | the shapes come from the timed ones; the reader below |
| differed from run to run | repeats |
| was fast beside its own first version | it is timed against the library that serves |

## Show that the test saw something

Tests of ours have passed because every answer was an error page, because `all()` of an empty list is true, because the
captured rows were zeros, because two swapped halves held the same codes, because a filter chose no test at all, because
the comparison only printed, and because the program under test was yesterday's. So it prints how many words were
compared and how many were not zero, and `machine_code.py compare --want other` comes first.

## Leave it alone

The test is committed before the kernel's first line, with the faults by name; their lines `old` and `new` are filled in
when the first right form stands, before anything is made faster. Its commit stands in the brief. Whoever builds may add
cases, not change a rule or a reference; if they believe that the test is wrong, they say so with a witness. That binds
slips and quiet edits, not somebody who wants to cheat: for that there is the unseen case.

## Several cards

- First on cards that nothing else uses: one bad address can fault the whole board.
- Every rank different inputs; 32 calls in a chain without the host in between, one rank delayed; a hang is an outcome of
  its own.
- racecheck sees shared memory only: races between blocks show themselves in the repeats alone.

## Somebody else reads it

Before it goes in, somebody who did not write the kernel reads the whole source with the tests beside it and lists every
branch on shape or data. Written kernels have returned early, read the reference's buffer, or taken another path at the
timed sizes. A comment that blames the hardware, or a threshold that dodges a hang, is an open bug until it has a
reproducer.
