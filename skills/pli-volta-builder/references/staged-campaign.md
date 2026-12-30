# The staged campaign: many optimizations, one launch

How to make a working build as fast as it can be when there are many ideas. Each is proven alone on one card and then
in a whole pass, merged at once, and the whole model is launched only when everything is on. The door and its tools are
in `at-the-cards.md`, several builds on one machine in `many-builds.md`.

**Use it when** the server works and its answers are accepted (phases 0 to 4), and most ideas are kernels or other
changes that one card or one recorded pass can judge. For the few settings that only a whole server can judge:
`phases/06-optimization-loop.md`.

**Why it works.** A launch of a large model takes every card for ten to thirty minutes, and two launches of the same
bytes do not give the same figures (MEASURED: a round within 0.6 % on twelve V100s). It cannot show a gain of half a
percent. One card with the old and the new form by turns shows 0.3 % in a minute, and thirty small gains are a large
one.

## Contents
Stage 0 Ground rules · 1 Take in, then collect · 2 Agents at work · 3 Prove one change · 4 Merge, read, rehearse · 5
Launch everything · 6 Bench, publish, hand on · How small it can be · What the launches of one campaign showed

| Stage | It ends when | Tools and templates |
|---|---|---|
| 0 Ground rules | the owner's permissions are written, the cards are healthy, the door stands | `cards.py setup`; `templates/campaign.json`, `ORDERS.md` |
| 1 Take in, then collect | others' work is in and improved, or judged with a reason; every idea of ours has a size in seconds of the users' task | `upstream.py`, `whole_pass.py`; `templates/IDEAS.md` |
| 2 Agents at work | no idea waits while a card is idle | `lanes.py`; `templates/LANE-BRIEF.md`, `KERNEL-BRIEF.md` |
| 3 Prove one change | each is merged, or closed with its numbers | `make_broken.py`, `by_turns.py`, `machine_code.py`; `templates/RULE.md` |
| 4 Merge, read, rehearse | one list of what is on, read by somebody who built none of it, rehearsed without cards | `switches.py`, `frozen_test.sh` |
| 5 Launch everything | the pair, the scores, the memory and the behaviour have passed; the package starts as a stranger starts it | `server_checks.py`, `switches.py halve`; `templates/LAUNCHES.md` |
| 6 Bench, publish, hand on | each figure measured twice on a quiet machine; a stranger can run it; the cards belong to the next build, if one waits | `bench.py`, `fill_page.py`; `phases/10-publish.md` |

## Stage 0: ground rules (an hour, once)

1. **Ask the owner once, everything together, each question with your recommendation,** and go on with whatever does
   not hang on an answer: may the serving build go down, and when; which cards; how much card memory the new things may
   take; must answers stay the same to the last bit, or may the last bit move if quality is shown to hold; may work go
   on after a card error that a test of ours caused; how many agents, and what they may do on the machine (stage 2);
   who else uses the cards; publish at the end or ask again. The answers go with their dates into `BUILD-STATE.md`, and
   are not asked again.
2. **The door** (`at-the-cards.md`, "Set up"): from now on nobody starts anything on a card except through it.
3. **The unit.** Write down the users' mean task from real use: tokens read cold, turns and their new tokens, tokens
   written, tokens kept a round. Then every idea has one size:
   `seconds a task = (ms per round x rounds + ms per turn x turns + ms per 1,000 tokens read x thousands read) / 1,000`.
   Microseconds of one layer count once for each layer that has them. Nothing recorded? Assume a task, and say so.
4. **One engine, one owner.** One worktree is the engine that will be launched; only the owner session merges into it,
   and all agents branch from it.
5. **One page of common orders** (`templates/ORDERS.md`). A rule that lives in ten briefs is ten different rules by
   evening.

## Stage 1: what others have, then what they do not have

**Sweep** (`phases/01-upstream.md`), with a verdict for every row: by the owner session itself, in the first hour. **Take
in and improve:** what fits goes into the one engine, largest first, is measured there and made better than its source
(`taking-over.md`). If the owner has named agents, these are their first tasks. Only then is it clear what is left to
build.

**Then record a whole pass** (`whole_pass.py`, `phases/05-time-budget.md`) and fill `IDEAS.md`, from these sources in
this order:

- the pass: the parts that are long and far from what the card allows, the cards that wait, what runs once a layer and
  need not;
- the build's own list: open, dropped and failed. What was dropped only because it was small comes back in;
- **every optimization of each sibling build,** one row each with its fate there (serving, failed and why, never tried)
  and here (there already, carries over, does not and why), one by one from their records;
- what the sweep left open: `later` rows, a pull request of which half fits, a better figure of somebody else that
  nobody can explain yet (that one comes first);
- what has paid in other engines: `engine-gains.md`.

Each row: what it does; where from; `same` (the answers stay to the last bit) or `moves`; seconds a task with the
arithmetic; card memory; the one test that would decide it; state. An idea is not promising only with a number or a
reason that the next reader can check. Agents find new ideas while they work, and those are often the best.

## Stage 2: agents at work

**One idea, one agent, one worktree, one switch** (off by default). `lanes.py start NAME --builds WORDS` begins it in a
terminal that stays, with the common orders and `lanes/NAME/BRIEF.md`, and refuses while something of others about those
words has no verdict. Its diary, its report and every word it said lie in the same folder.

- **Fewer, on whole problems.** Of 79 agents in one campaign of ours, a handful with a whole problem each (a model on
  its cards, the products, the engine's own overhead) brought most of the gain; many small ones brought a check or a
  trial. Two ideas in one function go to one agent. Look at the list before you begin another: two of ours worked on
  one cause.
- **The brief gives the gap, not the solution:** what was measured, what the card allows, what holds it up, what was
  tried. An idea for the solution is named as an idea: seven sessions that were told to build a named structure
  delivered nothing (UPSTREAM, NVIDIA's KDA).
- **What every agent must know stands in the orders,** not in a page it may not open. That a queue waits and never a
  program stood in this skill; the agent had not read it, and a round took 12.9 ms in place of 4.8 until somebody found
  out why (`lessons.md`).
- **What several need is made first and once:** the captured inputs, the program that replays a layer or a pass, the
  build script. Until it is there the others write and test on the processors. With one builder at a time the test of a
  kernel is made by you, or by an agent that ends before the kernel's begins.
- **Tell it something:** `lanes.py say NAME "..."`. A running agent finds it as an `OWNER` line in its diary, where it
  looks before each new step; one that has ended goes on in its thread. One that says "done" and is not gets the missing
  points this way; one that has turned in circles begins afresh (`lanes.py start` again). A finding that others need
  goes into the common orders the moment it is made.
- **See how all stand:** `lanes.py list`, every quarter of an hour. Do not read it off an old run's last line: three
  agents of ours were begun twice that way.
- **Silent for twelve minutes means it hangs,** until you have seen the opposite. One of ours stood for three and a half
  hours at a command that never came back, another at a question that only a person could answer. So every command has a
  limit, and none asks.
- **Close what has ended** the hour it ends: `lanes.py close` takes its worktree away when its work is merged, or with
  `--lost WHY` when it is not wanted. The next idea starts the same minute.
- **The week's allowance** of the agents' accounts stands at the foot of the list. Look before you plan the days with
  it.
- **Their rights.** Nobody is there to be asked, so the start command itself allows what the job needs. An agent that
  builds commits and uses cards; in Codex's sandbox `workspace-write` it can do neither (MEASURED, codex-cli 0.180,
  Linux: no card to be seen, `.git` read-only). The template therefore gives it whatever your user may do. Ask the owner
  once, or give the agents a user or a container of their own.
- **Every free card works.** Not more agents at the cards than cards that are free for them; the others get processor
  work or another generation's card for everything but times. Whole-model runs come in blocks, for each holds every card.
- **A long job runs in rounds:** `lanes.py start --hours 8` (`kernel-building.md`, "A long job").
- **Stop measuring the old build.** Before its server goes down take from it what comparisons need: greedy answers
  (`server_checks.py --keep`), its settings, its log. A recorded pass takes a start under the recorder: once, and the
  owner is told.
- **The owner session does not build.** It reads diaries, merges, keeps the list, answers agents within minutes and the
  owner at once.

## Stage 3: prove one change

In this order; each step is cheap and catches what would spoil the next.

1. **The rule, before the data** (`templates/RULE.md`): what it changes, `same` or `moves`, the size, the test, the line
   that means PASS, the prediction, what would refute it.
2. **On the processors:** the loops with buffers of exact size, so that a wrong address is found there and not by a card
   error.
3. **First contact with a card:** under `memcheck`, smallest and largest shape, every wait with a limit; `racecheck` and
   `synccheck` once, where blocks wait for each other or share memory.
4. **Is anything different?** `machine_code.py compare OLD NEW --want other`. Three times an agent of ours tested the
   old program, because a copied object file was newer than its source. "It brought nothing" needs this proof as well.
5. **The answers** (`kernel-tests.md`). `same`: every word equal to what **serves** today, on inputs captured from the
   real model and on drawn ones. `moves`: the error against an FP32 (or finer) sum of the same inputs is no larger than
   today's. Five or more faults made on purpose are each caught by the same test (`make_broken.py`), and it says how many
   words it compared.
6. **Time alone, by turns** (`by_turns.py`): a whole replayed layer or a step of the prompt, not the kernel alone, with
   rows like the server's.
7. **Time in the pass.** The same by turns with the whole round or the whole read, and everything that is merged
   switched on in both. This is the last word: what is faster alone and slower there stays out (`kernel-building.md`,
   "Alone faster, in the round slower"). How small a gain it can show is the old form's own spread, which `by_turns.py`
   prints; more rounds in a lap make it smaller.
8. **The off path** is unchanged, and the switch says in the server's log, at its first real work, that it ran
   (`FAST_GATE ran: 6 rows`). A switch that does nothing passes every test for the same answers.
9. **Card memory,** read from the card with and without it, on every board, **after everything that the server loads
   before it, in the same order.** A saving measured with one part alone on the card was a loss in the server. What it
   replaces must really be gone.

**What goes in**

| The change | Then |
|---|---|
| `same`, the pass shorter with it in every lap by more than the old form's own spread | in, **however small**. Thirty times 0.3 % is 9 %, and an exact change costs nothing |
| `moves`, error no larger than today's, shorter in every lap | in; quality is judged on the whole, at stage 5 |
| shorter in most laps, or on average | not shown: out for now, with what would show it (more work in a lap, a whole layer, another length) |
| exact and not slower, but another needs it | in with that one |
| makes answers worse | out, at any speed |
| takes card memory | in while it fits the room the owner gave; beyond it the owner decides, megabytes and seconds side by side |

Others found the same: a loop that asked for 3 % let few changes in, because most gained less (1.5 to 3 % on one
kernel), and dropped the bar ([2610.38329](https://arxiv.org/abs/2610.38329)).

**Finished** means committed on its branch, built by the engine's own build for the card (one of ours reported ready
with half of it compiled), and a page in the diary: verdict, commit, switch, memory, what it needs and refuses, promised
milliseconds, evidence, doubts. The agent does not merge.

## Stage 4: merge at once, read, rehearse

- **Merge the hour it comes:** the CPU tests of what it touched on a **frozen copy** (`frozen_test.sh`), the merge, its
  row in `switches.json`, `lanes.py close`. A conflict goes back to its builder. **No launch for one switch.**
- `switches.py check` keeps the list launchable: needs, conflicts, libraries, memory together. `switches.py dry` runs
  the engine's own start check on every launch file without a card, also on one with a needed switch left out, which it
  must refuse.
- When the list is nearly whole, **somebody who built none of it reads the joined engine,** with one question: what
  breaks because of the others? Which switch takes another's branch away? Which test used a stand-in value where the
  served profile has another? Which switch is never reached? Ours found that the launch with everything on would have
  refused its own start. The same reader goes through "Code you would sign" in `taking-over.md`.
- **Rehearse without cards:** the whole CPU suite on the frozen copy against the failures the untouched engine has too,
  and the server's real start path with the *served profile's real values* as far as it goes without a card.
- Meanwhile write `LAUNCHES.md`: for each launch the command, the minutes, what PASS, FAIL and INCONCLUSIVE mean, the
  prediction, and what would refute it.

## Stage 5: launch everything together

**Between two launches the cards and the files stay yours:** `cards.py give CARD main/launch` for each card before the
running launch ends, and `--who launch` in the launches' own commands; in a pause of 40 seconds other builds took two of
our boards for five minutes. Read the weights ahead (`cat FILES > /dev/null`). Start from a frozen copy of the engine
and the list, so that merging goes on.

1. **Only the `moves` switches** (`all-on-moves.env` from `switches.py arms`). A short answer and a long read are
   sensible, and `server_checks.py --keep answers/moves.json` passes. The greedy answers it has kept are the measure, and
   the way back.
2. **Everything on** (`all-on.env`), with `--keep answers/all.json`. `identity_judge.py` lays the two files side by side:
   equal word for word, that proves every `same` switch, together and in the real server. In the same launch:
   - The other checks of `server_checks.py`: several chats that write at once go where a lone one never comes.
   - `switches.py said`: every switch shows in the log that it did some work. One that is on and never reached harms
     nothing, so no test of answers finds it.
   - Ask the way your users' program asks. Ours speaks `/v1/messages`, with tools and in a chat that grows, and two
     switches had never run in any check: two chats side by side over six turns, every turn asked three times, the
     second and the third answer equal. Where users' words are drawn and not greedy, `--keep` once more with `--drawn`.
   - At every length: a kernel for few rows and one for many meet somewhere. Add a few lengths around each limit of
     your kernels to `--sizes`.
3. **Room, early and not last:** fill every place to its longest chat, with memory and heat watched on every card, and
   lay the log's memory lines beside those of the last launch that passed.
4. **A launch that fails.** First what differs from the last one that passed: the list, and the two logs line by line;
   that took five minutes when our card memory ran out. Differing answers are halved: `switches.py halve` names the next
   launch and keeps the record. 32 switches need six launches, also for two that fail only together; twelve when two spoil
   it each by itself. The culprit goes off the list and back to its builder with what was seen: which questions, from
   which token on.
5. **The `moves` group as a whole:** closeness to the original arithmetic at fixed positions, and scores on public
   question sets against the original model with the same settings (`testing-method.md`, section 4). **The rule is
   written before its data, and it can say no to a finished build.** Then it is neither bent nor repeated until it says
   yes. The owner decides openly, and the public page says it too.
6. **Restart:** stop as the launcher stops it, see every card empty and no process left, start again, go on in an old
   chat. A stored conversation written by other arithmetic must not be read back as if it were the same.
7. **Before anything is timed,** one text and one turn of every size a user can send: the first launch of a program waits
   until the card is empty. If the first look is far less than the parts promised, find the part that is not reached
   before benching.
8. **The package, as a stranger starts it,** before the bench: a fresh copy, empty caches, cold files, no network
   (`phases/10-publish.md`). It found two faults that no test in our work folder could find.

**Switches that move the drafter's guesses** (speculative decoding) belong to neither group. They change no greedy word,
but a drawn answer becomes another draw. *Answers:* start old, new, **only the movers**, new, old; the middle one guesses
as the new list does, so every answer has to be equal there. *Speed:* the time of a round is not enough: count the
rounds for the same greedy texts, a hundred answers of 300 words. One of ours made a round 0.5 % shorter and cost 1.7 %
more rounds. *Before the launch:* take the error from the spread between captured places; ours said 0.2 points where 0.5
was true.

## Stage 6: bench, publish, hand on

`upstream.py sweep` once more; what fits and is quickly proven goes in first. Then one bench, on the finished build,
once, on a quiet machine (`at-the-cards.md`, "The bench"). If somebody asks for numbers earlier: say that it has not
been benched, and give what a launch happened to show, with its conditions. Publish by `phases/10-publish.md`. If
another build waits, its turn begins as in `many-builds.md` ("The cards move on"): server down, cards seen empty,
`cards.py healthy`, `cards.py share CARD` for each card that was given to the launches, the next build at the front of
`builds`. If none waits, the server goes on serving. Then the handover.

## How small it can be

One person, one card, three ideas: keep the order, drop the crowd. The sweep, for it may be all that is needed; a
recorded pass and the list with sizes; one change at a time through stage 3; merged when proven; one launch with all of
them; the pair; a bench. The door is still worth having: it knows how to end a test without hurting the card.

## What the launches of one campaign showed

MEASURED on eight V100-SXM2-32GB cards, December 2026: about fifteen builders brought some forty switches in less than
five hours, on top of 160 from earlier rounds; then thirty launches in six hours. **Nothing that stopped a launch was a
kernel.** Tools of ours, four times: a checker did not know a new layout, a heat watcher took a silent driver for heat.
Card memory, three times: a saving measured alone was a loss behind the dense weights. A list without a switch that
another needs, once. One switch, in its Python: two chats that write at once reached a line that a lone one never does.
The public package lacked a library.

The parts' promises cannot be added up, for several shorten the same wait: the cards' own work in a round fell by a
quarter, 16.3 to 12.2 ms. Write a prediction for the whole, for reading and for writing, before the first launch.
