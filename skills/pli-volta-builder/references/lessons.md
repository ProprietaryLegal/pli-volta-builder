# Lessons: what failed, and what each taught

Read this before you design a harness, a judge or a launch; for a fork in the road, look its section up. Every lesson
happened in the campaigns behind this skill (DeepSeek-V4.1-Flash on eight and twelve V100s, and later builds) unless
it says UPSTREAM; figures are MEASURED there. The rules that came of them are in `standing-rules.md` and in the tools;
what stopped launches is told at the end of `staged-campaign.md`.

## Contents
Kernels built that others had already · Checks that had never met a real log · Judges that passed what they should not
· A cache wrong only at its edge · A dozen builders at once · A kernel alone is another kernel · The workload's
weights · A prediction halved, then confirmed · Right at two stages, wrong at three · Same bytes, different answers ·
Other lessons, briefly · What the earlier builds taught

## Kernels built that others had already

A dense 30B model on V100s, December 2026. The build swept upstream once, at its start, took in three changes of
others and sent builders to write kernels. Upstream went on:

- #2341 (the output head multiplied once in a sampled round) had been open for eight hours when a builder began the
  same thing.
- #2289 (one rotary table for target and drafter) was set aside as "memory only" and built again when one card needed
  the room.
- #2261 (long attention split along the keys) got an FP16 twin of ours a day later.
- Four more pull requests were never looked at; one that had been taken in was finished by its author, and nobody
  looked again.
- An issue told of the same model on the same four cards, ahead of ours with many chats. Nobody had read it.

"Upstream first" stood in this skill that day, and the session had read it. A sentence stops nobody. So now a tool
keeps a row for everything others have, at its commit, and no builder's place is made while a row is open or the sweep
is older than two hours (`phases/01-upstream.md`).

## Checks that had never met a real log

Five stops in one campaign, and no processor test with invented logs had found one of them:

- The out-of-memory pattern matched the card limit's own announcement at the start and refused a good boot.
- A new engine printed a second "rank ready" line for each worker; the driver counted twice too many and stopped.
- The witness that proved a switch was set read `/proc/<pid>/environ`; the engine renames its workers, which blanks
  that file. Read the leader's, or let the engine log the switch.
- A probe replayed earlier answers without their reasoning text. So the next prompt did not begin with the stored one,
  every "turn" was read cold, and a whole set of timings was void. Reuse the exact rendered prompt; look for prefix
  hits in the log.
- The engine warns once about every variable it does not know; a witness took the warning for a failure.

Hence `scripts/log_patterns.py certify` on real logs of the same kind of boot, every time a pattern or an engine
changes.

## Judges that passed what they should not

- **The equality judge compared answers only as far as the shorter one went.** A reviewer removed one token from each
  of twelve real answers, and it said "identical 12 of 12". `scripts/identity_judge.py` asks for equal length and an
  equal set of keys.
- **A set judge passed with cells missing:** one of four read sizes had been measured; turns of unknown state counted
  as hits. Now there is a list of what is expected, and unknown is INCONCLUSIVE. A speed floor
  accepted one pass of two: a floor says which passes it needs.
- **A judge that has seen nothing is never a pass.** `suite.py`, as first published, read the names of the tests from
  what pytest prints; with a `-v` in a person's own settings it read no name, ran no test and said that nothing new
  fails. Asked what they say when there is nothing to judge, more than a dozen tools here said that all is well. Hand
  every check you write an empty file first.
- **A template that nobody has filled in and run is a guess.** A test window made from the templates, as first
  published, asked the wrong port and found no healthy server; a page named scripts that did not exist.
  `tests/test_templates.py` now fills in and runs each one. Do that with every page of commands you hand on: as its
  reader would, from another folder, twice.
- **A test that could not see the part it judged** (UPSTREAM,
  [KernelBench](https://github.com/Infatoshi/kernelbench.com)). Attention moved the output by about 0.1 %, so kernels
  with wrong attention passed; cases in which it carries the output failed 11 of 40. `scripts/kernel_judge.py` asks
  for the broken kernels first.

## A cache wrong only at its edge

The API server turned the whole prompt into tokens at every request: a quarter of a second at 120,000 tokens. A cache
reused the ids of the longest shared beginning up to its last special token. Its tests passed, 209 of 209. A reviewer
then edited a message **at** the delimiter: the cache returned the right *number* of ids and the wrong *sequence*,
which no comparison of counts could have seen. Now a cut counts only if the whole special token lies in what both
prompts share, and 3,200 chained edits, most within a few characters of a delimiter, gave no difference. Test edits at
the edge, compare whole sequences, and ask for real hits: a run of misses compares a full encoding with itself. At its
start the cache checks what it assumes of the tokenizer (added tokens matched on raw text first, none strips its
neighbours, no normalizer), else it refuses.

## A dozen builders at once

What the door and the tools do about it stands behind the arrow.

**At the cards**
- A card with an error line that nobody had looked at was handed out again and again: nine tests of three builders
  lost in half a minute -> a new line closes the door; one program's fault shuts out that program.
- One builder's short tests held seven of twelve cards; a four-card test waited 9 and 28 minutes beside one-card tests
  -> seats a builder, and a board is kept for whoever is next in line.
- A launch took its cards one by one and waited for one that a test held, which waited for one of the launch's ->
  whoever needs several cards stands in line for the board first.
- In a four-card test one card's part gave up; the others waited for its packets until their trap (Xid 43) -> a part
  that fails goes on sending; the door ends a test by freezing all of it, letting the cards finish, then ending it.
- A kernel broken on purpose read outside its memory (Xid 31) -> such faults stay on the processors.
- A processor test of another build, started outside the door with the cards visible, read a wrong address on a card
  where a server ran (Xid 31) -> processor tests see no card.
- A checker on one board made the links of the next, behind the same PCIe switch, 2 to 8 times slower; somebody
  searched for a broken link -> timed runs keep the neighbour board empty.
- While another build pinned up to 172 GB of host memory, the driver answered nobody for six seconds, and a heat
  watcher ended two good launches -> memory is pinned in pieces of at most 1 GiB; and a watcher's patience hangs on
  the last reading. Over 106 launches our cards rose in 20 seconds by at most 19 C from below 40, 16 from 40 to
  45, 14 from 45 to 50, 13 from 50 to 55, 10 from 55 to 60, 6 from 60 to 65: last seen at 65 or less, a card may stay unread for 20 seconds with the stop at 80, at 70 for ten.

**On the processors**
- 47 waiting tests asked `nvidia-smi` for every card every second, stand-ins for four cards spun in loops, two
  searches began at the root of the machine: every compile took a multiple -> only the first in line asks, waits
  sleep, the common orders say where things lie.
- A merge changed files under a running test suite -> the suite runs on a frozen copy.
- Tests without a recorded time were dealt out as quick ones, and stand-ins with four busy threads got one each -> no
  time counts as the slowest; what has passed stays (`suite.py --rest`).
- The queue of launches got a stop signal so that it would stand still; the terminal multiplexer woke it at once, and
  a check read half old, half new files -> a line `end` below the running launch holds it.
- The waiting threads of the server got the highest priority. A test with two processes had promised much; beside
  other programs a round of 15.3 ms became 19.5 -> a change of the machine's scheduling is judged in the whole server,
  on a quiet machine and on a busy one.
- The tools' own tests had run with our settings only: started by a git hook they made commits in the hook's
  repository -> they touch nothing of whoever runs them, and `tests/run_all.sh` starts each with somebody else's
  settings.

**In the work**
- A switch that prepares itself from what the first run saw does nothing until the second start; its answers were the
  same -> run every size once, start again, then time; every switch says in the log that it ran.
- A kernel chose the drafter's best words by a rough score and let each group of 32 neighbours send on only one;
  common words have low numbers and knocked each other out: 1.7 % more rounds -> what was fitted on some texts is
  judged on others, and a switch that moves guesses by counting rounds.
- Two settings were compared at the same place of a chat again and again; the server keeps no earlier place and read
  all of it each time -> a timed turn lets the chat grow.
- A finished test lay unread for fifteen hours; it said "go" to the largest step that was left -> whoever starts a
  long test writes down who reads it, and when.
- The rule for small gains changed in the middle of the day; finished gains had been put aside -> one page of common
  orders, changes on top, and what the old rule threw out is looked at again.

## A kernel alone is another kernel

- Four dense programs of a six-row step, 13 KB instead of 48, were 4 us slower alone and warm, and 20 faster in a
  whole layer.
- A fused attention kernel that looked slower alone saved 2.7 to 3.0 % of a round. A decode kernel that promised 0.03
  ms saved 0.42; a fused plan that was slightly slower alone saved 0.36.
- An author upstream reported a large gain from reads that evict themselves first. Rebuilt here: 353.7 -> 349.3 us a
  layer, of which 349.5 came from one library multiply that got its own small kernel along the way. The figure was
  right for that build; ours had met the same bottleneck before. Rebuild the idea, split it into its halves, time
  each, keep the one that gains.
- A lab that replayed a whole recorded step called two joined launches faster, and every round of the server was
  slower with them. It emptied L2 with `__ldcs`, whose lines push out only each other; and it had a clock between the
  launches, in whose time the next program's text was fetched. Mended, it agreed with the server, and a change that it
  had praised brought nothing.

So a whole replayed layer with laps decides, in the state in which the server leaves the card, and the server with
everything on has the last word.

## The workload's weights

The first ranking multiplied requests a task by the median length of an answer and made writing a small share.
Counting the words really written, reasoning included, made one request's decode round the largest item. Units come
from measured totals, not from products of medians.

## A prediction halved, then confirmed

The host spent 163 to 187 ms of each prompt step in `cudaMalloc` and `cudaFree` while cards idled for 164 to 203 ms,
so releasing the cache less often seemed worth 16 to 19 % of a read. Laid over each other
(`scripts/timebudget_parse.py steps`), only half of those times met: 9 % at most. The window then gave +9.9 % at
93,000 tokens and +2.8 % at 248,000, the answers identical. Intersect intervals; never compare totals of things that
overlap.

## Right at two stages, wrong at three

The first three-stage boot answered junk from the first token, 15 of 15. The engine's own loop on a processor showed
why: nothing spaced a request's decode steps by the depth of the pipeline; at two stages the sequence happened to
arrive on time. A request's next step now waits `pp_size` steps, with a stall guard of max(2, depth of the
pipeline), and a test of the call sequence guards it (17 of 28 cases failed before). When a layout changes its depth, derive every assumption about time again, and run the real loop
on a processor before a card.

## Same bytes, different answers

On a four-card bed with experts partly in host memory, two boots of the same bytes gave different greedy tokens on
three of five prompts; inside one boot everything repeated. "The change alters answers" had cost three boots. Boot the
same bytes twice before you judge answers across boots; if they differ, judge inside one boot (off, on, off, on).

## Other lessons, briefly

- **More slots are not more speed when a step carries one request.** The fourth slot kept a fourth chat warm and
  nothing more. A sum of rates per request is not what passed in the elapsed time: report both.
- **A line copied from another reference closed a good arm:** a closeness line of a two-stage build could not be met
  on three stages.
- **A setting that won on one layout lost on another:** releasing cached memory less often gave 10 to 13 % where the
  cards had room, and left one 65 MiB from its limit where they had not. Releasing it at 512 rows lost everywhere: the
  same peak, first words twice as slow.
- **A sensor log with holes:** the monitor missed up to 36 % of a long read. Check what it misses; start compared
  reads from like temperatures.
- **A reference arm uses the build's own engine,** or the difference is the engine copy.
- **A slowdown nobody caught:** a change made the serving build much slower and the owner noticed first. Keep one
  short and one long request, timed, in every serving check.
- **Asynchronous scheduling on a two-stage pipeline** cost a third of the writing speed (UPSTREAM, 1Cat-vLLM issue
  #852).

## What the earlier builds taught

The builds themselves are in the [research hub](https://github.com/ProprietaryLegal/volta-v100-research).

- Look for a fork made for your card before you tune a general engine: a general engine's split over many old cards
  leaves their fast paths unused.
- Start a new model from whoever already brought it up on the card. When the fork ships a complete package for your
  model, moving to it can be worth more than any change to the engine you were tuning.
- Tensor parallel inside one NVLink board, never across boards; a deeper pipeline brings its own correctness work.
- Measured use of the experts beats uniform compression when memory is short (`expert-promotion.md`): room goes where
  it takes away the most error, how often an expert is asked for times what the smaller form loses.
- An exact layout that is slow is worth keeping as the measure for the faster ones.
- The largest gain of all was a kernel for the exact row count of a drafted step, six: +22 % writing.
- Old hosts show faults under this load (links that reset, memory errors that ended at a lower memory speed): the
  hardware phase is not optional.
