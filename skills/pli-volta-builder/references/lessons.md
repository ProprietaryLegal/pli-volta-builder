# Lessons: forks in the road, and what failed

Read this before you design a test, a judge or a launch, and when a figure surprises you. Every lesson happened in the
campaigns behind this skill unless it says UPSTREAM; figures are MEASURED there. The rules that came of them are in
`standing-rules.md` and in the tools.

## Contents
Forks in the road · Where the time went · Figures that measured something else · Tests that saw nothing · Kernels built
that others had already · Many agents at once · Right once, wrong later · Briefly · What the earlier builds taught

## Forks in the road

| Situation | Do | Do not |
|---|---|---|
| "Would FP4 help on Volta?", "can sm_70 do this?" | read `volta-facts.md` and the upstream pull requests; answer with the source | answer from first principles: "no" was once the answer while an upstream kernel ran NVFP4 at 77 % of what the card reads |
| The model does not fit at the precision wanted | the arithmetic of phase 2; then more cards, the least-used experts smaller (`expert-promotion.md`), a part in host memory, fewer slots, shorter context | download another model without the owner's word; compress every expert alike |
| Upstream measured it on such cards | install it on correctness and stability, measure it for the record. Misses the author's number? Suspect your port | test it for days as if it were your own idea |
| An idea of your own | has somebody opened it since this morning? Can one card show it: `staged-campaign.md`. Only a server can: phase 6 | switch it on because a model predicts a gain; launch the whole model for it |
| Bytes or arithmetic? | few rows (writing): bytes, and side by side pays. Thousands (a prompt): the power limit, where only work that is gone pays | carry a trick from one to the other |
| A change has a half that gains and a half that loses | deliver the half that gains | drop both, or keep both because the sum is positive |
| Part tests promised 10 %, the server shows 3 % | look for the part that is not reached: its line in the log, its row count; then whether the pass waits for it at all | add more kernels |
| A change moves rounding on purpose | closeness against a reference in its own arithmetic (`testing-method.md`, section 3); tell the owner that it moves words | judge it by equality, which it can never pass |
| INCONCLUSIVE | name the missing input, repair that, run again | count it as a pass, or drop the line |
| The launch with everything on fails | what lies between it and the last that passed: the list, the two logs side by side; then `switches.py halve` | read thirty diffs; switch everything off |
| An agent turns in circles | a fresh session from `PROGRESS.md`, two other structures with their bounds side by side | a fourth form of the same |
| A variant of what serves (precision, layout, engine, extra card) | a build and a launch option of its own; what serves stays restorable | edit the serving build in place |
| The serving build got slower or wrong | stop sending work to it until a repair is measured | go on and hope |

## Where the time went

- **Nobody had looked at a whole pass.** In a new engine agents made one part after another faster for 31 hours. The first
  recording of a prompt pass then showed its products, the largest part of every read, at 52 % of what the tensor cores
  can do; within hours forms with 72 to 76 were found. Record first (`phases/05-time-budget.md`).
- **A faster part that nobody waits for.** Six products got faster and the pass did not. A delay put in on purpose
  answered in ten minutes what two hours of work had not.
- **Totals of things that overlap are not added.** The host spent 163 to 187 ms of each prompt step in the allocator while
  cards idled for 164 to 203, so 16 to 19 % seemed to be won. Laid over each other only half of those times met; the
  window gave 9.9.
- **Estimates were wrong by two, in both directions:** a long read worked out at 19.7 s took 13.5, a layer at 25 to 40 us
  twice that. A plan whose order hangs on an estimate begins with the trial that measures it.
- **The first ranking of a campaign** multiplied requests by the median answer and made writing a small share. Counting
  the words really written, reasoning included, made one request's round the largest item.
- **A trick does not carry over by itself.** Loads that evict themselves first gained 12 % of a round for their author and
  1.2 % of a layer for us, nearly all of it from one multiply that got its own kernel along the way. Rebuild the idea,
  split it into its halves, time each.

## Figures that measured something else

- **The timing gave every row the same word.** A model with experts then asks for the same few for all rows, and every
  program with many rows looked far too cheap, for more than a day. Every word its own, as the users' are.
- **"Better guesses" was a chat that repeated itself.** The two sides had not written the same text, and one that repeats
  itself is quick to guess. `by_turns.py --same` looks at the answers of every lap.
- **Three laps of a shape in a row met one slow moment.** The server took 3.37 ms for a round of 7.4 and offered too few
  guesses for its whole life. Go through the list, then through it again.
- **The slow rank was a slow card** (1,264 MHz beside 1,301). Change the cards round once.
- **The recorder made the wait it showed.** Lay a trace beside a plain run first.
- **A lab that emptied L2 the wrong way,** and looked at the clock between two launches, called two joined launches faster
  that made every round slower. When it was mended, a change that it had praised brought nothing.
- **A cause told before it was tried:** "pages far apart slow many chats down" went to the owner and was refuted by turns
  in ten minutes. By turns first, the sentence after.
- **A turn that was read cold:** a probe replayed answers without their reasoning, so no prompt began with the stored one.
  Reuse the exact prompt; look for the prefix hit in the log.

## Tests that saw nothing

- **They ran on yesterday's program.** Three times a copied object file was newer than the source: nothing was built, the
  old program passed. `machine_code.py compare --want other` before the test.
- **Only half was built.** "Ready, checked and compiled" meant the host's half; the kernels did not compile for the card.
  Ready means the engine's own build for the card.
- **It passed every test and never ran.** A new output head was right, and the engine asked for another width. Every new
  path says in the log that it ran.
- **The equality judge compared as far as the shorter answer went,** and called twelve cut answers equal. A judge of a set
  passed with cells missing. More than a dozen tools here said that all is well when there was nothing to judge. Hand
  every check an empty file first, and a spoiled one.
- **A pattern that never met a real log:** the out-of-memory pattern matched the card limit's own announcement and refused
  a good start; a witness read `/proc/<pid>/environ`, which the engine blanks. `log_patterns.py certify` on real logs of
  the same kind of start.
- **Every cut began behind a warm-up,** so no test saw that the first idle moment stopped the server. One start as the user
  starts it.
- **Two texts said no, sixteen said yes.** The number of texts belongs into the rule.
- **A template nobody has filled in and run is a guess.** Do that with every page of commands you hand on: as its reader
  would, from another folder, twice.

## Kernels built that others had already

A dense 30B model on V100s, December 2026. The build swept upstream once, at its start, took in three changes of others
and sent builders to write kernels. Upstream went on: a request that multiplies the output head once in a sampled round
had been open for eight hours when a builder began the same thing; one that splits long attention along the keys got a
twin of ours a day later; four more were never looked at; an issue told of the same model on the same four cards, ahead
of ours with many chats, and nobody had read it.

"Upstream first" stood in this skill that day, and the session had read it. A sentence stops nobody. So a tool keeps a row
for everything others have, at its commit, and no agent that builds is started while a row about its subject is open.
(The first form of that gate asked for a verdict on every row, 3,208 of them, and nobody could pass it: a gate that cannot
be passed is walked around.)

## Many agents at once

**At the cards.** What the door does about it stands behind the arrow.

- A card with an error line that nobody had looked at was handed out again and again, nine tests lost in half a minute ->
  a new line closes the door; one program's fault shuts out that program.
- A launch took its cards one by one and waited for one that a test held, which waited for one of the launch's -> all
  cards of a run in one request.
- In a four-card test one card's part gave up; the others waited for its packets until their trap (Xid 43) -> a part that
  fails goes on sending; the door freezes all of it, lets the cards finish, then ends it.
- A processor test, started outside the door with the cards visible, read a wrong address on a card where a server ran
  (Xid 31) -> processor tests see no card.
- While another build pinned up to 172 GB of host memory the driver answered nobody for six seconds, and a heat watcher
  ended two good launches -> pin in pieces of at most 1 GiB. A card of ours rose in 20 seconds by at most 19 C from below
  40, 10 from 55 to 60, 6 from 60 to 65: last seen at 65 or less, it may stay unread for 20 seconds with the stop at 80.
- Whole-model runs held twelve cards for 52 to 112 minutes at a time while twenty agents waited -> whole runs in blocks,
  and work for processors or another generation's card for everybody else.

**On the processors.** Waiting tests that ask `nvidia-smi`, stand-ins that spin and searches from the root of the machine
made every compile take a multiple ("Quiet processors" in `at-the-cards.md`). A merge changed files under a running suite
-> a frozen copy. A change of the machine's scheduling that promised much alone made a round of 15.3 ms 19.5 beside other
programs: judge it in the whole server.

**In the work.**

- What one agent had found and written down, the next did not read: that a program must not wait for another card stood in
  this skill, and cost 42 minutes and several runs of all twelve cards. What binds everybody stands in the common orders.
- Orders that went into the diaries were not seen until a rule of the common orders told the agents to look there.
- A finished test lay unread for fifteen hours; it said "go" to the largest step that was left -> whoever starts a long
  test writes down who reads it, and when.
- A changed rule ("small gains go in") came in the middle of the day; finished gains had been put aside -> it works
  backwards, too.

## Right once, wrong later

- **A cache wrong only at its edge.** A cache of tokens reused the ids of the longest shared beginning; 209 of 209 tests
  passed. A reviewer edited a message **at** the delimiter: the right *number* of ids, the wrong *sequence*. Test edits at
  the edge, compare whole sequences, ask for real hits.
- **Right at two stages, wrong at three.** The first three-stage start answered junk from the first token: nothing spaced a
  request's steps by the depth of the pipeline, and at two stages it had happened to fit. When a layout changes its depth,
  run the engine's real loop on a processor before a card.
- **Same bytes, different answers.** With experts partly in host memory two starts of the same bytes gave different greedy
  tokens on three of five prompts. Start the same bytes twice before you judge answers across starts; if they differ, judge
  inside one.
- **A switch that prepares itself from what the first run saw** does nothing until the second start.
- **A line copied from another reference** closed a good arm: a closeness line of a two-stage build could not be met on
  three stages.

## Briefly

- More slots are not more speed when a step carries one request; a sum of rates per request is not what passed in the
  elapsed time.
- A setting that won on one layout lost on another: releasing cached memory less often gave 10 to 13 % where the cards had
  room, and left one 65 MiB from its limit where they had not.
- A sensor log missed up to 36 % of a long read. Start compared reads from like temperatures.
- A change made the serving build much slower and the owner noticed first. Keep one short and one long request, timed, in
  every serving check.
- What was fitted on some texts is judged on others: a rough score that let only one of 32 neighbours through cost 1.7 %
  more rounds.

## What the earlier builds taught

The builds are in the [research hub](https://github.com/ProprietaryLegal/volta-v100-research).

- Look for a fork made for your card before you tune a general engine. When it ships a complete package for your model,
  moving to it can be worth more than any change to the engine you were tuning.
- Tensor parallel inside one NVLink board, never across boards; a deeper pipeline brings its own correctness work.
- Room for experts goes where it takes away the most error: how often one is asked for, times what the smaller form loses.
- An exact layout that is slow is worth keeping as the measure for the faster ones.
- The largest gain of the early builds was a kernel for the exact row count of a drafted step, six: +22 % writing.
- Old hosts show faults under this load (links that reset, memory errors that ended at a lower memory speed): the hardware
  phase is not optional.
