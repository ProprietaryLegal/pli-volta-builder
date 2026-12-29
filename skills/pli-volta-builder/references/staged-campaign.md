# The staged campaign: many optimizations, one launch

How to make a working build as fast as it can be when there are many ideas. Every idea is proven alone on one card (or
one board), finished ones are merged at once, and the whole model is launched only when everything is on. The tools
are in `at-the-cards.md`, several builds on one machine in `many-builds.md`, short messages from the owner in
`requests.md`.

**Use it when** the server works and its answers are accepted (phases 0 to 4), there are more than a handful of ideas,
and most of them are kernels or other changes whose effect one card can show. **Use `hill_climb.py` instead** for the
few settings that only a whole server can judge (chunk size, cache limits, scheduler): one change a launch.

**Why it works.** A launch of a large model takes every card for ten to thirty minutes, and two launches of the same
bytes do not give the same figures (MEASURED: a round within 0.6 % on twelve V100s). So a launch cannot show a gain of
half a percent, and thirty launches show thirty times nothing. One card, with the old and the new form in turn in one
process, shows 0.3 % in a minute; thirty builders can do that at the same time, and thirty small gains are a large
one.

## Contents
Stage 0 Ground rules · 1 Take in, then collect · 2 Fan out · 3 Prove one switch alone · 4 Merge, read, rehearse · 5
Launch everything · 6 The formal bench · 7 Publish · 8 The next build · How small it can be · What the launches of one
campaign showed

| Stage | It ends when | Tools and templates |
|---|---|---|
| 0 Ground rules | the owner's standing permissions are written, the cards are healthy, the door stands | `cards.py setup`, `healthy`; `templates/campaign.json`, `ORDERS.md` |
| 1 Take in, then collect | what others have is in and improved, or judged with a reason; then every idea of our own has a row with its size in seconds of the user's task | `upstream.py`, `templates/upstream.json`, `IDEAS.md`, `workload-weighting.md` |
| 2 Fan out | no idea waits while a card is idle | `templates/LANE-BRIEF.md`, `KERNEL-BRIEF.md`; `campaign.py builder`, `rounds.py`, `cards.py watch` |
| 3 Prove alone | each switch is delivered, or closed with its numbers | `templates/RULE.md`, `DELIVERY.json`; `make_broken.py`, `kernel_judge.py`, `speed_band.py laps` |
| 4 Merge | one list of everything that is on; read by somebody who built none of it; rehearsed without cards | `take_delivery.py`, `switches.py`, `frozen_test.sh`, `suite.py` |
| 5 Launch everything | the pair, the scores, the memory, the server's behaviour have passed, and the package starts as a stranger starts it | `templates/LAUNCHES.md`; `launch_queue.py`, `switches.py halve`, `server_checks.py` |
| 6 Formal bench | each figure has been measured twice on a quiet machine | `cards.py quiet`, `bench.py` |
| 7 Publish | a stranger can run it from a fresh clone | phase 10, `fill_page.py`, `templates/README.template.md`, `MODEL-CARD.template.md`, `POST.template.md` |
| 8 Next build | the server is down, the cards belong to the next one | `many-builds.md`, `templates/HANDOVER.md` |

## Stage 0: ground rules (an hour, once)

1. **Ask the owner once, everything together, each question with your recommendation,** and go on with whatever does
   not hang on an answer. What usually needs a word: may the serving build go down, and when; which cards; how much
   card memory the new things may take; must answers stay the same to the last bit, or may the last bit move if
   quality is shown to hold; may work go on after a card error that a test of ours caused; how many builders; who else
   uses the cards; publish at the end or ask again. Write the answers with their dates into `BUILD-STATE.md`, and
   never ask again what is answered there.
2. **The door.** `cards.py setup campaign.json --state STATE` reads the boards and today's health; from now on nobody
   starts anything on a card except through `cards.py run`. Correct in the file who goes first, the longest a test may
   take, and the heat limit.
3. **The unit.** Write down the user's mean task from real use: tokens read cold, turns and their new tokens, tokens
   written, tokens kept a round. Then every idea has one size:
   `seconds a task = (ms per round x rounds + ms per turn x turns + ms per 1,000 tokens read x thousands read) / 1,000`.
4. **One engine, one owner.** One worktree is the engine that will be launched; only the owner session merges into it.
   All builders branch from the same commit of it.
5. **One page of common orders** (`templates/ORDERS.md`) that every builder reads first and again when told. A rule
   that lives in ten briefs is ten different rules by evening.

## Stage 1: what others have, then what they do not have

**1a. Sweep** (`phases/01-upstream.md`): `upstream.py sweep`, and a verdict for every row. By the owner session
itself, in the first hour; it is reading, no builder and no card.

**1b. Take in, and improve.** What fits goes into the one engine, largest first, and is measured there: the same
answers, old and new in laps; then it is made better than its source (`taking-over.md`). If the owner has named
builders, these are their first tasks. Only then is it clear what is left to build.

**1c. Our own ideas.** Fill `IDEAS.md`. Sources, in this order:

- the build's own list: open, dropped and failed. What was dropped only because it was small comes back in;
- **every optimization of each sibling build,** one row each with its fate there (serving, failed and why, never
  tried) and its fate here (there already, carries over, does not and why: another number of cards, stages, row counts
  or weight format), one by one from their records. An answer in general terms is not an answer; the owner will ask
  for the list;
- what 1a left open: `later` rows, a pull request of which half fits, a better figure of somebody else that nobody can
  explain yet (that one comes first);
- a profile of the build as it stands: what grew, which cards wait, what runs once per layer and need not; and for the
  largest kernels how far they are from what the card allows (`kernel-building.md`);
- what has paid in other engines: `engine-gains.md`.

Each row: what it does; where from; `same` (the answers stay to the last bit) or `moves`; seconds a task, with the
arithmetic; card memory; the one test on a card that would decide it; state. Say of an idea that it is not promising
only with a number or a reason that the next reader can check. The list is alive: builders find new ideas while they
work, and those are often the best.

## Stage 2: fan out

- **Sweep again before every new builder's brief.** `campaign.py builder` refuses when the last sweep is older than
  two hours or a row has no verdict. What somebody opened meanwhile is taken in, not built.
- **Stop measuring the old build.** A bench of something that changes tonight decides nothing. Before the old server
  goes down, take from it what later comparisons need: its greedy answers to the fixed questions, its settings, its
  log.
- **What several builders need is made first and once:** the captured inputs, the program that replays a layer with
  the old and the new form, the judge with its cases (`kernel-tests.md`), a build script. One builder does it in the
  first hour; nobody else makes a harness of their own. Until it is there the cards are that builder's, and the others
  write and test on the processors: say so to an owner who wants every card at work.
- One builder = one idea = its own worktree and branch, its own library, its own switch (off by default), its own
  folder (`campaign.py builder NAME ...` makes them; the brief goes in as `BRIEF.md`). Two ideas in the same function
  go to one builder, or one after the other.
- **The brief gives the gap, not the solution:** what was measured, what the card allows, what holds it up, and what
  was tried. An idea for the solution is named as an idea: seven sessions that were told to build a named structure
  delivered nothing (UPSTREAM, NVIDIA's KDA).
- **A long task runs in rounds** (`rounds.py`; why: `kernel-building.md`, "A long job"): fresh sessions, everything on
  the disk. One that can only wait (for the judge, for a closed door) ends and says for what; start it again when that
  is there.
- As many builders as the owner allows and as there are ideas that stand on their own feet. When one finishes, the
  next idea starts the same minute.
- **Every free card works.** `cards.py status` shows who has which card, who waits and for what. An idle card while an
  idea is open is the owner session's fault, not the builders'. So is a processor so full that tests on the cards
  starve: see "Quiet processors" in `at-the-cards.md`.
- The owner session does not build. It reads progress files, takes deliveries, keeps the list, answers builders within
  minutes, answers the owner at once, and looks at the cards every quarter of an hour. A finding that others need goes
  into the common orders the moment it is made. A question to the owner never stops the other builders.
- **A helper that has been silent for twelve minutes hangs,** until you have seen the opposite. Look at the time of
  the last line in its transcript, not at its status. Stop it, and wake it with its state in the message: the commit,
  the open files, what is left. One of ours stood for three and a half hours at a command that never came back,
  another at a question of its own tool that only a person could answer. So every command has a time limit, and no
  helper gives one that asks.

## Stage 3: prove one switch alone

In this order; each step is cheap and catches what would spoil the next.

1. **The rule, before the data** (`templates/RULE.md`): what it changes, `same` or `moves`, the size and its
   arithmetic, the test, the line that means PASS, the prediction, and what would refute it. A wrong prediction stays.
2. **On the processors:** the loops with buffers of exact size, so that a wrong address is found there and not by a
   card error.
3. **First contact with a card:** under `memcheck`, smallest and largest shape, every wait with a limit after which it
   ends; `racecheck` and `synccheck` once, where blocks wait for each other or share memory.
4. **The answers** (`kernel-tests.md`). `same`: every word equal to what serves today, on inputs captured from the
   real model and on drawn ones. `moves`: the error against an FP32 (or finer) sum of the same inputs is no larger
   than that of what serves today. Five or more faults made on purpose are each caught by the same test, and the test
   shows that it *saw* something: how many words it compared, with the library that serves.
5. **Time, in laps** (`speed_band.py laps`): old and new in turn in one process, three or more laps, many replays a
   lap, in a **whole replayed layer** (or a whole step of the prompt), not the kernel alone.
6. **The off path** is unchanged, and the switch says in the server's log, at its first real work, that it ran
   (`FAST_GATE ran: 6 rows`). A switch that does nothing passes every test for the same answers.
7. **Card memory,** read from the card with and without the switch, on every board, **after everything that the server
   loads before it, in the same order.** A saving measured with one part alone on the card was a loss in the server.
   What the switch replaces must really be gone: all the tests above pass while a replaced weight stays on the card.

**What goes in**

| The switch | Shown | Then |
|---|---|---|
| `same`, shorter in every lap by more than the old form's own spread | faster | in, **however small**. There is no percentage below which a gain is refused: thirty times 0.3 % is 9 %, and an exact change costs nothing |
| `moves`, error no larger than today's, shorter in every lap | faster | in; quality is judged on the whole, at stage 5 |
| shorter in most laps, or on average | not shown | out for now, with what would show it: more replays a lap, a whole layer instead of a kernel, another length |
| exact and not slower, but another switch needs it | - | in with that one |
| makes answers worse | - | out, at any speed |
| takes card memory | - | in while it fits the room the owner gave; beyond it the owner decides, with megabytes and seconds side by side |

When the owner asks about the cutoff, that is the answer, with what the laps can show today in numbers. Others found
the same: a loop that asked for 3 % let few changes in, because most gained less (1.5 to 3 % on one kernel), and
dropped the bar ([2610.38329](https://arxiv.org/abs/2610.38329)).

**Delivering.** The builder writes `DELIVERY.json` (commit, switches, libraries with their sha256, memory, what it
needs, what it refuses, the evidence, the promised milliseconds, doubts), runs `take_delivery.py check` and reports.
The builder does not merge.

## Stage 4: merge at once, read, rehearse

- `take_delivery.py take` merges a delivery the hour it comes: whole or not at all. A conflict goes back to the
  builder. Then the CPU tests of what it touched, on a **frozen copy** (`frozen_test.sh`): a merge must not change the
  files under a running test.
- `switches.py check` keeps the list launchable at any moment: needs, conflicts, libraries, memory together. **No
  launch for one switch:** that is what stage 3 was for.
- When the list is nearly whole, **somebody who built none of it reads the joined engine**, with one question: what
  breaks because of the others? Which switch takes another's branch away? Which test used a stand-in value where the
  served profile has another? Which switch is on and never reached? Does the start refuse, and after how many minutes?
  Ours found that the launch with everything on would have refused its own start. The same reader goes through "Code
  you would sign" in `taking-over.md`: a dozen builders leave the same helper three times and switches that a later
  one made useless. What is found goes back to its builder and is repaired before the launch.
- **Try every launch file without a card** (`switches.py dry`): the engine's own start check runs on each of them,
  also on one with a needed switch left out, which it must refuse; and every kernel library is opened the way a worker
  opens it. What a switch needs comes from the engine's own refusals, a line for each (over seventy in our campaign).
- **Rehearse without cards:** the whole CPU suite on the frozen copy against the failures the untouched engine has too
  (`suite.py --base`), and the server's real start path with the *served profile's real values*, as far as it goes
  without a card. The checking tools too, with the new form of everything they read.
- The tests of a dozen builders fill every processor there is. The owner session clears the line for those that decide
  the next merge.
- Meanwhile write `LAUNCHES.md`: for each launch the command, the minutes, what PASS, FAIL and INCONCLUSIVE mean, the
  prediction, and what would refute it.

## Stage 5: launch everything together

All builders' tests are off the cards the launch needs. **Between two launches the cards and the files stay yours:**
in a pause of 40 seconds other builds took two of our boards for up to five minutes. `cards.py give CARD main/launch`
for each card before the running launch ends, and `--who launch` in the launches' own commands (others are refused
until `cards.py share CARD`). Read a launch's files ahead (`cat FILES > /dev/null`: 125 GB in 74 seconds when nobody
else read there); one launch was given up because another program had pushed its files out of the machine's memory.
Nobody else lays large files into memory until the bench is over.
The drive is free before a launch that saves to it.

0. **Start from a frozen copy** of the engine and the list, so that merging goes on while a launch runs. Put a newer
   copy in place only between two launches: a line `end` in the queue's list holds it.
1. **Only the `moves` switches** (`all-on-moves.env` from `switches.py arms`). A short answer and a long read are
   sensible, `server_checks.py` passes, and its greedy answers to the fixed questions are kept: they are the measure,
   and the way back when the next launch fails.
2. **Everything on** (`all-on.env`). Its greedy answers must equal those of launch 1 word for word. This one
   comparison proves that every `same` switch keeps its promise, together with all others and in the real server. In
   the same launch `server_checks.py` again, for several chats that write at once go where a lone one never comes.
   - **Every switch shows in the log that it did some work** (`switches.py said`). In our launch with 200 switches on,
     53 did; of the others the log could not tell. One that is on and never reached harms nothing, so no test of
     answers finds it.
   - **Ask the server the way your users' program asks it.** `server_checks.py` knows `/v1/chat/completions` only.
     Ours speaks `/v1/messages`, with tools and in a chat that grows, and two switches had never run in any check. An
     hour's work: two chats side by side over six turns, every turn asked three times, the second and the third answer
     equal.
   - **And at every length.** A kernel for few rows and one for many meet somewhere. `server_checks.py` asks for a
     made-up name back at every fourth length up to 300 tokens and every fortieth up to 1,400; add a few lengths
     around each limit of your kernels. Where the name does not come back, read what was said before you look for a
     fault: a model that declines to repeat a locker code is no fault.
3. **Room, early and not last:** lay the memory lines of the log beside those of the last launch that passed, then
   fill every place to its longest chat, with memory and heat watched on every card. The line is the owner's. A
   shortage shows at once, and not months later with every chat full, if the log says at fixed places (after the dense
   weights, the experts, the warm-up, every long text) what the allocator has given out, what it has taken and what
   the card has free, and if the allocator's limit counts every chat as full from the first minute.
4. **A launch that fails.** First look at what differs from the last one that passed: the list of switches, and the
   two logs line by line. That took five minutes when our card memory ran out. Differing answers are halved:
   `switches.py halve` names the next launch from the results so far. 32 switches need five or six launches for one
   culprit, and it also finds two that fail only together. The culprit goes out of the list (off, not deleted) and
   back to its builder with what was seen: which questions differ, from which token on, in which launch. What has been
   cleared stays on in every later launch, so that nothing runs without a switch it needs.
5. **The `moves` group as a whole:** closeness to the original arithmetic at fixed positions, and scores on public
   question sets against the original model with the same settings. Name the sets, the number of questions and the
   spread between two runs of one model. Measure first how far apart two builds with the *same* weights are through
   rounding alone, and judge on many long texts and by written answers (`testing-method.md`, section 4).

   **The rule is written before its data, and it can say no to a finished build.** Then it is neither bent nor
   repeated until it says yes. The owner decides openly, writes down why, and the public page says it too. Ours
   refused the build because one long text of eight had come out farther from the full model; twelve long texts then
   showed a small and real loss, +0.0006 nat a token, a fifth of the line of +0.003. It went in for the speed, and the
   refusal, the loss and the decision stand on the build's page.
6. **Restart:** stop as the launcher stops it, see every card empty and no process left, start again, go on in an old
   chat. A stored conversation written by other arithmetic must not be read back as if it were the same.
7. **Before anything is timed,** one text and one turn of every size a user can send: the first launch of a program
   waits until the card is empty, and that time must not stand in a figure. Then a first look at speed. If it is far
   less than the parts promised, find which part is not reached before benching.
8. **The package, as a stranger starts it,** before the bench and not after it, for a fault that is found later costs
   the bench: a fresh copy, empty caches, cold files, no network (`phases/10-publish.md`, step 4). It found two faults
   that no test in our work folder could find.

**Switches that move the drafter's guesses** (only with speculative decoding) belong to neither group. They change no
greedy word, but much around it: a drawn answer becomes another draw, and a chat is taken up a few rows elsewhere. Our
judge took thirteen such answers for faults.

- *Answers:* start old, new, **only the movers**, new, old. The start in the middle guesses as the new list does, so
  every answer (drawn ones too), every row where a chat is taken up and every saved byte have to be equal. Of the old
  list only greedy answers count, with the same prompt and taken up at the same row.
- *Speed:* the time of a round is not enough. Count the rounds for the same greedy texts with and without the switch:
  a hundred answers of 300 words, seven minutes a start. One of ours made a round 0.5 % shorter and cost 1.7 % more
  rounds. It stays only if it saves more time than it costs rounds.
- *Its test before the launch:* the guesses of one round hang on each other, and so do rounds from one captured place.
  Take the error from the spread between captures: ours said 0.2 points where 0.5 was true. What was fitted on some
  texts is judged on others.

A finished switch that arrives now waits for the next pair, unless it only touches what has not been judged yet.

## Stage 6: the formal bench

`upstream.py sweep` once more, an hour before: what fits and is quickly proven goes in first, the rest is named on the
page. Then one bench, on the finished build, once. `cards.py quiet on` pauses every other build, test and compile on
the machine, `bench.py run` measures reads, turns, writing by kind of text and several chats at once, twice, the
second time in the opposite order, with power, clock, heat and memory of the same seconds. `quiet off` opens the door
again. Nothing that is measured while others work is published. If somebody asks for numbers earlier: say that it has
not been benched, and give what a launch happened to show, with its conditions.

**A quiet block** has four steps: say it ten minutes ahead, with its latest end; stop everything of your own; look,
until no other program takes more than a fifth of a hardware thread; then time. Copies that other machines make from
this one's drives need the word too. A disturbed cell is judged by its repeat: every cell is planned twice, ours
agreed within 1 to 3 %, so nothing was measured again. When the last cell is in, the cards are handed on in the same
minute.

## Stage 7: publish

Phase 10. In short: the pages are filled from the one results file by `fill_page.py`; a mark still open stops the
push; a fresh clone is built and started; the weights' page and the code's page link to each other; an older version
stays reachable in the same repository under a branch and a tag; one public post may cover two builds, and then waits
for both benches.

## Stage 8: hand the cards on

Stop the server, see the cards empty, run `cards.py healthy` (is every card as well as on the first day?), move the
next build to the front of `builds` in the settings, and write the handover. The next build runs the same stages. See
`many-builds.md`.

## How small it can be

One person, one card, three ideas: keep the order, drop the crowd. The sweep, for it may be all that is needed; the
list with sizes; one switch at a time through stage 3; merged when proven; one launch with all of them; the pair; a
bench. The door is still worth having: it knows how to end a test without hurting the card. With an engine that runs
on one card the launch itself is short, but even then prove the switch in laps first: the launch cannot show 1 %.

## What the launches of one campaign showed

MEASURED on eight V100-SXM2-32GB cards, December 2026: about fifteen builders delivered some forty switches in less
than five hours, on top of 160 from earlier rounds; then thirty launches in six hours. The third and the fourth told
in half an hour what forty deliveries had not. **Nothing that stopped a launch was a kernel:**

- *Tools of ours, four times.* A checker and a recorder did not know a new layout or a new name; the heat watcher
  ended two good launches because the driver had said nothing for three to six seconds, while another build was
  pinning host memory.
- *Card memory, three times.* A switch that lays all expert weights in one piece had given memory back in its own
  test, with the experts alone on the card; in the server the dense weights come first and leave holes that one large
  piece cannot fill, and it took 84 MiB more. Another never gave back the matrices it had replaced: seen when three
  start logs lay side by side.
- *A list, once:* it lacked a switch that another one needs. `switches.py dry` finds that without a card.
- *One switch, once,* in its Python: two chats that write at once reached a line that a lone one never does. Its
  stand-in on the processors had given the last board something that the real one does not have. Two chats writing
  belong into the first launch with everything on.
- *The public package* lacked a library.

No halving was needed. The parts' promises cannot be added up, for several shorten the same wait: the cards' own work
in a round fell by a quarter, 16.3 to 12.2 ms. Write a prediction for the whole, for reading and for writing, before
the first launch. The bench took 28 minutes: three starts, every cell twice.
