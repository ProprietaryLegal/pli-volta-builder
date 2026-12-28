# The staged campaign: many optimizations, one launch

How to make a working build as fast as it can be when there are many ideas. Every idea is proven alone on one card (or
one board), finished ones are merged at once, and the whole model is launched only when everything is on. The tools
are in `at-the-cards.md`, several builds on one machine in `many-builds.md`, what to do with a short message from the
owner in `requests.md`.

**Use it when** the server works and its answers are accepted (phases 0 to 4), there are more than a handful of ideas,
and most of them are kernels or other changes whose effect one card can show. **Use `hill_climb.py` instead** for the
few settings that only a whole server can judge (chunk size, cache limits, scheduler settings): one change a launch.

**Why it works.** A launch of a large model takes every card for ten to thirty minutes, and two launches of the same
bytes do not give the same figures (MEASURED: a round within 0.6 % between two launches on twelve V100s; the cells of
the bench at the end of this page by 1 to 3 %). So a launch cannot show a gain of half a percent, and thirty launches
show thirty times nothing. One card, with the old and the new form in turn in one process, shows 0.3 % in a minute,
thirty builders can do that at the same time, and the sum of thirty small gains is large.

## Contents
Stage 0 Ground rules · 1 Take in, then collect · 2 Fan out · 3 Prove one switch alone · 4 Merge, read, rehearse · 5 Launch
everything · 6 The formal bench · 7 Publish · 8 The next build · How small it can be · What a campaign gave

| Stage | It ends when | Tools and templates |
|---|---|---|
| 0 Ground rules | the owner's standing permissions are written, the cards are healthy, the door stands | `cards.py setup`, `healthy`; `templates/campaign.json`, `ORDERS.md` |
| 1 Take in, then collect | what others have is in and improved, or judged with a reason; then every idea of our own has a row with its size in seconds of the user's task | `upstream.py`, `templates/upstream.json`, `IDEAS.md`, `workload-weighting.md` |
| 2 Fan out | no idea waits while a card is idle | `templates/LANE-BRIEF.md`, `KERNEL-BRIEF.md`; `cards.py watch` |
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
   quality is shown to hold; may work go on after a card error line that a test of ours caused; how many builders; who
   else uses the cards; publish at the end or ask again. Write the answers with their dates into `BUILD-STATE.md`.
   Never ask again what is answered there.
2. **The door.** `cards.py setup campaign.json --state STATE` reads the boards and today's health; from now on nobody
   starts anything on a card except through `cards.py run`. Correct in the file who goes first, the longest a test may
   take, and the heat limit.
3. **The unit.** Write down the user's mean task from real use: tokens read cold, turns and their new tokens, tokens
   written, tokens kept a round. Then every idea has one size: `seconds a task = ms per round x rounds + ms per turn x
   turns + ms per 1,000 tokens read x thousands read`, over 1,000.
4. **One engine, one owner.** One worktree is the engine that will be launched; only the owner session merges into it.
   All builders branch from the same commit of it.
5. **One page of common orders** (`templates/ORDERS.md`) that every builder reads first and again when told. A rule
   that changes is changed there, with the time, and told to every builder at once; a rule that lives in ten briefs is
   ten different rules by evening.

## Stage 1: what others have, then what they do not have

**1a. Sweep** (`phases/01-upstream.md`): `upstream.py sweep`, and a verdict for every row. By the owner session itself, in
the first hour; it is reading, no builder and no card.

**1b. Take in, and improve.** What fits goes into the one engine, largest first, and is measured there: the same answers,
old and new in laps; then it is made better than its source (`taking-over.md`). If the owner has named builders, these are
their first tasks. Only then is it clear what is left to build.

**1c. Our own ideas.** Fill `IDEAS.md`. Sources, in this order:

- the build's own list: open, dropped and failed. What was dropped only because it was small comes back in: size only
  orders the work;
- **every optimization of each sibling build,** one row each with its fate there (serving, failed and why, never
  tried) and its fate here (there already, carries over, does not and why: another number of cards, stages, row counts
  or weight format). Do this one by one from their records. An answer in general terms is not an answer; the owner
  will ask for the list;
- what 1a left open: `later` rows, a pull request of which half fits, a better figure of somebody else that nobody can
  explain yet (that one comes first);
- a profile of the build as it stands: what grew, which cards wait, what runs once per layer and need not.

Each row: what it does; where from; `same` (the answers stay to the last bit) or `moves`; seconds a task, with the
arithmetic; card memory; the one test on a card that would decide it; state. Say of an idea that it is not promising
only with a number or a reason that the next reader can check. The list is alive: builders find new ideas while they
work, and those are often the best.

## Stage 2: fan out

- **Sweep again before every new builder's brief.** `campaign.py builder` refuses when the last sweep is older than two
  hours or a row has no verdict. What somebody opened meanwhile is taken in, not built. The brief names the nearest work
  of others and why ours is still needed.
- **Stop measuring the old build.** A bench of something that changes tonight decides nothing. The cards belong to the
  builders. Before the old server goes down, take from it what later comparisons need: its greedy answers to the fixed
  questions, its settings, its log. Afterwards that costs a launch.
- **What several builders need comes first:** the harness that replays a captured layer, the captured inputs, a build
  script. One builder makes it in the first hour; the others begin with what does not need it. Tell the owner of such
  a dependence, it decides how fast the first hours go.
- One builder = one idea = its own worktree and branch, its own library, its own switch (off by default), its own
  folder with `RULE.md`, `PROGRESS.md` and `REPORT.md` (`campaign.py builder NAME ...` makes worktree and folder). Two
  ideas in the same function go to one builder, or one after the other.
- As many builders as the owner allows and as there are ideas that stand on their own feet. When one finishes, the
  next idea starts the same minute: with the same builder if it is close to what they just learned, else with a fresh
  one.
- **Every free card works.** `cards.py status` shows who has which card, who waits and for what. An idle card while an
  idea is open is the owner session's fault, not the builders'. So is a processor so full that tests on the cards
  starve: see "Quiet processors" in `at-the-cards.md`.
- The owner session does not build. It reads progress files, takes deliveries, keeps the list, answers builders within
  minutes, answers the owner at once, and looks at the cards every quarter of an hour. Builders tell it a finding that
  others need the moment they have it; it writes the finding into the common orders.
- A question to the owner never stops the other builders. It is asked with a recommendation, and work goes on with
  everything else.
- **A helper that has been silent for twelve minutes hangs,** until you have seen the opposite. Look at the time of
  the last line in its transcript, not at its status. Stop it, and wake it with its state in the message: the commit,
  the open files, what is left. One of ours stood for three and a half hours at a command that never came back;
  another stood at a question of its own tool (may I delete this?) that only a person could answer. So every command
  has a time limit, and no helper gives one that asks.

## Stage 3: prove one switch alone

In this order; each step is cheap and catches what would spoil the next.

1. **The rule, before the data** (`templates/RULE.md`): what it changes, `same` or `moves`, the size and its
   arithmetic, the test, the line that means PASS, the prediction, and what would refute it. A wrong prediction stays
   in the file.
2. **On the processors:** the loops compiled for the CPU with buffers of exact size, so that a wrong address is found
   there and not by a card error.
3. **First contact with a card:** under `memcheck`, smallest and largest shape, every wait loop with a limit after
   which it ends.
4. **Bytes.** `same`: every word equal to what serves today, on inputs captured from the real model and on drawn ones.
   `moves`: the error against an FP32 (or finer) sum of the same inputs is no larger than the error of what serves
   today.
5. **Broken on purpose** (`make_broken.py`): five or more faults, each caught by the same test. A test that passes a
   broken kernel shows nothing. The test must also have *seen* something: count the words compared, and compare with
   the library that serves, never two new forms with each other.
6. **`racecheck` and `synccheck`** once, where blocks wait for each other or share memory.
7. **Time, in laps** (`speed_band.py laps`): old and new in turn in one process, three or more laps, many replays a
   lap. In a **whole replayed layer** (or a whole step of the prompt), not the kernel alone: small programs win there
   and lose alone, because a layer's programs compete for the instruction cache and the memory (`kernel-building.md`,
   "What a layer does to a kernel").
8. **The off path** is unchanged, and the switch says in the server's log, at its first real work, that it ran
   (`FAST_GATE ran: 6 rows`). A switch that does nothing passes every test for the same answers.
9. **Card memory,** read from the card with and without the switch, on every board, **after everything that the server
   loads before it, in the same order.** A saving measured with one part alone on the card was a loss in the server
   (launch 4 at the end of this page). What the switch replaces must really be gone: all the tests above pass while a
   replaced weight stays on the card.

**What goes in**

| The switch | Shown | Then |
|---|---|---|
| `same`, shorter in every lap by more than the old form's own spread | faster | in, **however small**. There is no percentage below which a gain is refused: thirty times 0.3 % is 9 %, and an exact change costs nothing |
| `moves`, error no larger than today's, shorter in every lap | faster | in; quality is judged on the whole, at stage 5 |
| shorter in most laps, or on average | not shown | out for now, with what would show it: more replays a lap, a whole layer instead of a kernel, another length |
| exact and not slower, but another switch needs it | - | in with that one |
| makes answers worse | - | out, at any speed |
| takes card memory | - | in while it fits the room the owner gave; beyond it the owner decides, with megabytes and seconds side by side |

When the owner asks about the cutoff, that is the answer, and in numbers what the laps can show today (a few tenths of
a percent of a layer).

**Delivering.** The builder writes `DELIVERY.json` (commit, switches, libraries with their sha256, memory, what it
needs, what it refuses, the evidence, the promised milliseconds, doubts), runs `take_delivery.py check` and reports.
The builder does not merge.

## Stage 4: merge at once, read, rehearse

- `take_delivery.py take` merges a delivery the hour it comes: whole or not at all. A conflict goes back to the
  builder. Then the CPU tests of what it touched, on a **frozen copy** (`frozen_test.sh`): a merge must not change the
  files under a running test.
- `switches.py check` keeps the list launchable at any moment: needs, conflicts, libraries, memory together.
- **No launch for one switch.** That is what stage 3 was for.
- When the list is nearly whole, **somebody who built none of it reads the joined engine**, with one question: what
  breaks because of the others? Which switch takes another's branch away? Which test used a stand-in value where the
  served profile has another? Which switch is on and never reached? Does the start refuse, and after how many minutes?
  In the campaign this page comes from, that reader found that the launch with everything on would have refused its
  own start, and a switch that does nothing until the second start (it prepares itself from what the first run saw).
  The same reader goes through "Code you would sign" in `taking-over.md`: a dozen builders leave the same helper three times
  and switches that a later one made useless. What is found goes back to its builder and is repaired before the launch.
- **Try every launch file without a card** (`switches.py dry`): the engine's own start check runs on each of them,
  also on one with a needed switch left out, which it must refuse; and every kernel library is opened the way a worker
  opens it. What a switch needs comes from the engine's own refusals, a line for each (over seventy in our campaign,
  15 to 50 seconds a file). It would have saved us the second launch.
- **Rehearse without cards:** the whole CPU suite on the frozen copy against the failures the untouched engine has too
  (`suite.py --base`), and the server's real start path with the *served profile's real values*, as far as it goes
  without a card. The checking tools too, with the new form of everything they read: our first launch with everything
  on loaded, warmed up, and was then stopped by a tool that knew only the old layout of the weights.
- The tests of a dozen builders fill every processor there is. The owner session clears the line for those that decide
  the next merge.
- Meanwhile write `LAUNCHES.md`.

## Stage 5: launch everything together

**Before the first launch** the list of launches is written (`templates/LAUNCHES.md`): for each one the command, the
minutes, what PASS, FAIL and INCONCLUSIVE mean, the prediction, and what would refute it. All builders' tests are off
the cards the launch needs.

**Between two launches** the cards and the files stay yours. In a pause of 40 seconds other builds took two of our
boards for up to five minutes: `cards.py give CARD main/launch` for each card before the running launch ends, and
`--who launch` in the launches' own commands (others are refused until `cards.py share CARD`). And launches push each
other's files out of the machine's memory: one had 177 of 183 GB to read again at 0.1 GB a second, because another
program had locked the memory meanwhile, and was given up. Read a launch's files ahead (`cat FILES > /dev/null`: 125
GB in 74 seconds when nobody else read there); nobody else lays large files into memory until the bench is over; and
the drive is free before a launch that saves to it.

0. **Start from a frozen copy** of the engine and the list, so that merging goes on while a launch runs. Put a newer
   copy in place only between two launches: a line `end` in the queue's list holds it.
1. **Only the `moves` switches** (`all-on-moves.env` from `switches.py arms`). A short answer and a long read are
   sensible, `server_checks.py` passes, and its greedy answers to the fixed questions are kept: they are the measure.
   It is the way back too. When the next launch fails, the difference is the exact switches alone, in our campaign
   about thirty of two hundred.
2. **Everything on** (`all-on.env`). Its greedy answers must equal those of launch 1 word for word. This one
   comparison proves that every `same` switch keeps its promise, together with all others and in the real server. In
   the same launch `server_checks.py` again: several chats that write at once go where a lone one never comes, and one
   of our switches ended the server there, at the twelfth launch. Every switch shows in the log that it did some work
   (`switches.py said`). One that is on and never reached harms nothing, so no test of answers finds it: in our launch
   with 200 switches on, 53 showed a launch of theirs, 55 said nothing at all, and most of the others said only that
   they were set; for all of those the log could not tell.

   **Ask the server the way your users' program asks it.** `server_checks.py` knows `/v1/chat/completions` only. No
   check of ours had asked `/v1/messages`, which our own program speaks, with tools and in a chat that grows, so two
   switches had never run in any check; `said` showed it. A check of your own for that is an hour's work: two chats
   side by side over six turns, every turn asked three times, the second and the third answer equal.

   **And at every length.** A kernel for few rows and one for many meet at some length, and no check of ours had ever
   asked a prompt of 128 to 256 tokens. `server_checks.py` now asks for a made-up name back at every fourth length up
   to 300 tokens and every fortieth up to 1,400; put a few lengths around each limit of your kernels on its list.
   Where the name does not come back, read what was said before you look for a fault: the two wrong answers that led
   us here came from a model that had declined to repeat a locker code. Two builds searched forty minutes for a fault
   that was not there.
   **Switches that move the drafter's guesses** (only with speculative decoding) belong to neither group. They change
   no greedy word, but much around it: a drawn answer becomes another draw; an answer behind it in the same chat has
   another prompt; a chat is taken up a few rows elsewhere, because the round before ended elsewhere, and a prompt cut
   elsewhere rounds otherwise. Our judge took thirteen such answers for faults and went looking for a guilty switch.
   - *Answers:* start old, new, **only the movers**, new, old. The start in the middle guesses as the new list does,
     so every answer (drawn ones too), every row where a chat is taken up and every saved byte have to be equal. Of
     the old list only greedy answers count, with the same prompt and taken up at the same row.
   - *Speed:* the time of a round is not enough. Count the rounds for the same greedy texts with and without the
     switch: a hundred answers of 300 words, seven minutes a start. One of ours made a round 0.5 % shorter and cost
     1.7 % more rounds. It stays only if it saves more time than it costs rounds.
   - *Its test before the launch:* the guesses of one round hang on each other, and so do rounds from one captured
     place. Take the error from the spread between captures, not from the number of guesses: ours said 0.2 points
     where 0.5 was true. What was fitted on some texts is judged on others.
3. **Room, early and not last:** lay the memory lines of the log beside those of the last launch that passed, then
   fill every place to its longest chat, with memory and heat watched on every card. The line is the owner's. Two
   things make a shortage show at once and not months later with every chat full:
   - the server's log says at fixed places (after the dense weights, after the experts, after the warm-up, after every
     long text) three figures a card: what the allocator has given out, what it has taken, what the card has free;
   - the allocator has a limit that counts every chat as full from the first minute, and the log says how near it
     came.
4. **A launch that fails.** First look at what differs from the last one that passed: the list of switches, and the
   two logs line by line. That took five minutes when our card memory ran out. Differing answers are halved:
   `switches.py halve` names the next launch from the results so far. 32 switches need five or six launches for one
   culprit, and it also finds two that fail only together. The culprit goes out of the list (off, not deleted) and
   back to its builder with what was seen: which questions differ, from which token on, in which launch. The rest goes
   on; what has been cleared stays on in every later launch, so that nothing runs without a switch it needs. The door
   to the other cards stays open meanwhile.
5. **The `moves` group as a whole:** closeness to the original arithmetic at fixed positions, and scores on public
   question sets against the original model with the same settings. Name the sets, the number of questions and the
   spread between two runs of one model. Measure first how far apart two builds with the *same* weights are through
   rounding alone, and judge on many long texts and by written answers (`testing-method.md`, section 4).

   **The rule is written before its data, and it can say no to a finished build.** Then it is neither bent nor
   repeated until it says yes. The owner decides openly, writes down why, and the public page says it too. Ours
   refused the build of this page because one long text, one of eight kinds, had come out farther from the full model
   (+0.0022). Twelve long texts, a million places, then showed a small and real loss, +0.0006 nat a token (0.0003 to
   0.0009): a fifth of the line of +0.003, half of it from one switch. It went in for the speed. The refusal, the loss
   and the decision stand on the build's page.
6. **Restart:** stop as the launcher stops it, see every card empty and no process left, start again, go on in an old
   chat. A stored conversation written by other arithmetic must not be read back as if it were the same.
7. **Before anything is timed,** one text and one turn of every size a user can send: the first launch of a program
   waits until the card is empty, and that time must not stand in a figure. Then a first look at speed, to see that
   the sum is about what the parts promised. If it is far less, find which part is not reached before benching.
8. **The package, as a stranger starts it,** before the bench and not after it, for a fault that is found later costs
   the bench: a fresh copy, empty caches, cold files, no network (`phases/10-publish.md`, step 4). It found two faults
   that no test in our work folder could find.

A finished switch that arrives now waits for the next pair, unless it only touches what has not been judged yet.

## Stage 6: the formal bench

`upstream.py sweep` once more, an hour before: what fits and is quickly proven goes in first, the rest is named on the
page. Then one bench, on the finished build, once. `cards.py quiet on` pauses every other build, test and compile on the machine,
`bench.py run` measures reads, turns, writing by kind of text and several chats at once, twice, the second time in the
opposite order, with power, clock, heat and memory of the same seconds. `quiet off` opens the door again. Nothing that
is measured while others work is published. If somebody asks for numbers earlier: say that it has not been benched,
give what a launch happened to show, with its conditions.

**A quiet block** has four steps: say it ten minutes ahead, with its latest end; stop everything of your own; look,
until no other program takes more than a fifth of a hardware thread; then time. Copies that other machines make from
this one's drives need the word too: we had forgotten two, 8 to 31 MB a second beside the first cells. A disturbed
cell is judged by its repeat: every cell is planned twice, ours agreed within 1 to 3 %, so nothing was measured again,
and it is written down. When the last cell is in, the cards are handed on in the same minute: ours were 28 minutes
before the end that had been named.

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

One person, one card, three ideas: keep the order, drop the crowd. The sweep, for it may be all that is needed; the list with sizes; one switch at a time through
stage 3; merged when proven; one launch with all of them; the pair; a bench. The door is still worth having: it knows
how to end a test without hurting the card. With an engine that runs on one card the launch itself is short, but even
then prove the switch in laps first: the launch cannot show 1 %.

## What a campaign gave

MEASURED on eight V100-SXM2-32GB cards (two boards, December 2026). In the last round about fifteen builders delivered
some forty new switches in less than five hours, on top of about 160 from earlier rounds. Then the whole model was
launched: thirty times in less than six hours, and then the bench (one more launch only read scores for a switch that
was still off):

| Launch | On | What happened |
|---|---|---|
| 1 | only what may move the last bit | loaded, warmed up, then stopped by a checking tool of ours that knew only the old layout of the weights |
| 2 | the same | refused by the engine before loading: this list lacked a switch that another one on it needs |
| 3 | the same | passed: ready after four minutes, seven long answers kept as the measure |
| 4 | everything, with each exact switch's own check | the short answers equal to launch 3's; then the first board ran out of card memory in the second long text. A switch that lays all expert weights of a card in one piece had given 28 to 78 MiB a card back in its own test, with the experts alone on the card. In the server the dense weights come first and leave holes. The experts' small pieces had filled them, one large piece cannot: 84 MiB more on that board |
| 5 | everything but that switch | passed: the seven long answers equal to launch 3's to the last bit, four more chats read back with the same words |
| 6 | the same, turns of many lengths in long chats | out of card memory on that board, in a turn of 3,675 tokens |
| 7 | the same, every place filled | the same. A switch from an earlier round never gave back the matrices it had replaced; it showed when the start logs of three launches were laid side by side, and was repaired within a quarter of an hour |
| 8 | the same, repaired | 117 to 131 MiB a card lighter. Ended by our heat watcher before the first answer: another build was pinning host memory, and for six seconds the driver told nobody how warm the cards were |
| 9 | the same, every place filled | three of the four longest chats read to the end and the fourth begun, no shortage. Then the same watcher again: 3.4 seconds without a word from the driver, at 66 C |
| 10 | the same, with everything added since launch 5 | passed: the seven long answers equal to those of launches 3 and 5 to the last bit |
| 11 | the same, with a recorder of every launch on the cards | the server was well. The recorder stopped: it did not know the new name of a program |
| 12 | the same, turns of many lengths, two chats side by side | the server ended by itself: the first real fault of a switch, in its Python and not in a kernel. A lone chat never comes to that place, nor do several that only read, so every launch before had passed it; and its stand-in on processors had given the last board something that the real one does not have. One line |
| 13 | the same, the recorder repaired | a whole recording |
| 14 | the same, launch 12's fault repaired | every server check passed: two, three and four chats at once, callers who hang up, three that write beside two long reads (29,000 tokens compared, none different). Then turns of all sizes, four laps, the last three without a program that the cards had not seen |
| 15, 16 | a new `moves` switch for long texts on, then off | the same 120 questions on texts of 60,000 to 250,000 tokens, none lost: in |
| 17 | two switches on and off in turn in one server | neither stays. Processors kept awake: nothing. The waiting threads at the highest priority: nothing on a quiet machine, and beside other programs a round of 15.3 ms became 19.5, in four pairs of four, though its own test with two processes had promised much |
| 18 to 20 | scores, words a round, a search for unwritten memory | the first on another commit than the one it was to be compared with; the second never came up, its files had left the machine's memory; the third was ended by a hook of ours |
| 21, 22 | the last commit: `moves` alone, then everything with every place filled | the new measure; four chats of 524,000 tokens read to the end, the fullest card 111 MiB under its line |
| 23 | **the public package, as a stranger starts it** | failed: a library was missing in it |
| 24 to 26, 28 | scores | the new weights alone pass, everything on does not, by one long text; then twelve long texts (step 5 of stage 5) |
| 27, 30 | the package again, its first and its second start | up after 500 seconds, then after 397; at the second start the seven long answers were asked too: equal to the build's own in every probability |
| 29 | the saved build | every server check passed, five and a half hours after launch 1 |

No halving was needed: when launch 4 failed, 28 switches lay between it and launch 3, and the two logs side by side
named the one. None of the nine stops in the first twelve was a kernel: they were tools of ours four times, card
memory three times, a list once, and once a switch that had never met two chats writing. Nor was any of the later
ones. Nothing of that shows when a switch is tested alone for its answers and its time. Launches 3 and 4 told in less
than half an hour what forty deliveries had not. Launches 1 and 2 could have been spared: the tools rehearsed with the
new form, every list tried without a card. And the fault of launch 12 would have shown in launch 4, had two chats been
writing there.

**The bench** (MEASURED 2026-12-26 on the finished build, three starts in 28 minutes, every cell twice; 230 W a card
on the board that reads first, 185 W on the other, memory at 1,053 MHz, a quiet machine): a new text of 128,000 tokens
has its first word after 11.3 seconds, a question of 900 tokens in a chat of that length after 0.33. One chat writes
239 tokens a second at 11.7 ms a round (mean of prose, law, code and reasoning), four at once 340 to 350 in sum. Two
runs of a cell differ by 1 to 3 %, but for one thing the page has to say: the same long read takes 13.4 seconds beside
three very long chats, whose memory the second board would have used to help.

**Against what the parts had promised.** Their figures cannot be added up: several shorten the same wait. What can be
said: the cards' own work in a round fell by a quarter in the last round of building, 16.3 to 12.2 ms (one recording
before it, one after, both on a busy machine). For reading there was a prediction for the whole, 9.9 to 11.3 seconds
for 131,000 tokens, refuted above 11.8; the bench comes to about 11.5: slower than expected, not refuted. Write such a
line for writing too, before the first launch.

The rest is EXPERIENCE from one campaign, not proof that the order is the best possible: proving a switch alone took
between twenty minutes and a few hours, most of it not on the card.
