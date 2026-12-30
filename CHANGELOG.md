# Changelog

What changed for somebody who uses the skill. The version stands in `.claude-plugin/plugin.json`; `./install.sh --check` shows which one is
installed.

## 0.7.0 (2026-12-30)

**What an engine of our own taught.** We used this skill to build the [V100 Megaspeed Honeypot engine](https://github.com/ProprietaryLegal/V100-MegaSpeed-Honeypot-Engine).
We went through what we had used of it, what we had built again by hand, and what nobody had ever opened. What was built again
by hand is a tool now, what nobody used is gone, and what the work taught stands in the pages. The whole is shorter by an
eighth.

**New**

- **`whole_pass.py`: where a whole pass goes.** It reads a recording by NVIDIA's `nsys` of a prompt or a round of writing,
  holds each program against what the card allows, and ranks them by what could be saved; it shows what waits for another
  card, how many blocks an SM gets, and one recording beside another.
- **`by_turns.py`: old against new.** It runs both in changing order, programs or whole servers, and gives the word:
  shown, not shown, or nothing to decide by.
- **`machine_code.py`: what the compiler really made.** Registers, stack, length of the text, loads behind a choice;
  whether two builds are the same or another; whether a layer's programs fit together into 128 KB.
- **`lanes.py`: agents at work.** Begins one on its order (not before what others have about it is judged), tells it
  something while it runs, lists how all stand, closes what has ended and is merged.
- **`volta_probe.cu product`:** a whole product of two matrices, part after part, as a share of what the tensor cores can
  do. It shows which part of the usual form costs what.
- **`references/own-engine.md`:** a serving engine of one's own: when it pays, in which order, one definition from which
  both sides of a call are made.
- In `references/kernel-building.md`: the limit of a product, long passes against short rounds, one load of keys and
  values for many rows, why much that wins alone loses in the round, and the card's own counters before a kernel is built
  again, with the profiler that still reads a V100.

**Better**

- **`SKILL.md` says which page to open at which moment.** After a compaction it is the only page that comes back; now it
  says so, and what a summary has to carry.
- **An answer to the owner** has a form: what is done, what is left, tokens a second as they are today beside the new
  (`references/requests.md`).
- `make_broken.py` tries your test on every broken form and says caught, missed or not tried, and refuses a broken form
  whose machine code and tables are those of the good one.
- `bench.py` ends with 3 and one sentence when no server answers, in place of a traceback and the code for failed figures.
- **Two rules say more.** The gate for publishing names pull requests, issues and comments in other people's repositories
  too, and a finished server goes on serving when no other build waits for its cards.
- `cards.py run --cards 8/9/10` takes one of these cards, in this order.
- `upstream.py check --about WORDS` asks about one kind of work only, and `judge` takes one reason for many rows: with
  thousands of open rows the gate could not be passed.
- `server_checks.py --keep FILE` keeps the greedy answers of a launch (`--drawn`: drawn ones with fixed seeds), and
  `identity_judge.py` lays those of two launches side by side: the pair that proves a whole list needed a script of your
  own until now.
- `switches.py halve` leaves on what has passed. A list of 32 is searched in six launches, also for two switches that fail
  only together, which had taken up to 55; a suspect that a switch outside the suspects needs could cost a hundred.
- `fill_page.py places` compares every place that shows a figure with the bench's file; `fill` lets a mark called TONIGHT
  stand, which says what is still missing; and `bench.py` writes into `results.json` what a page has to say beside a
  figure: date, machine, length of the chats.
- The pages for agents (`templates/ORDERS.md`, the briefs, `AGENTS.md`) are short, and hold what an agent must know
  without opening another page.

**Gone:** `speed_band.py`, for `by_turns.py` has taken it over, and nine tools that no campaign had ever used.

| It was | Take |
|---|---|
| `speed_band.py` | `by_turns.py judge`: the same word on the same laps |
| `kernel_judge.py` | a test program of your own, tried by `make_broken.py` |
| `take_delivery.py`, and `builder` of `campaign.py` | `lanes.py start` and `close` |
| `launch_queue.py` | lines of `cards.py run` joined by `&&` |
| `timebudget_parse.py` | `whole_pass.py` |
| `mem_sampler.py` | one line of `nvidia-smi` (`references/at-the-cards.md`, "Whole launches") |
| `suite.py` | pytest behind `frozen_test.sh` |
| `window_driver.sh`, `serving_record.py`, `hill_climb.py` | your own start script, with `by_turns.py run` around it |

`templates/state.json` is gone: no tool read it, and `BUILD-STATE.md` says the same. `references/decision-table.md` is
part of `references/lessons.md`, `references/workload-weighting.md` part of `references/phases/05-time-budget.md`. In
`campaign.json` the part `lanes` stands in place of `engine`, and an agent's folder is `lanes/NAME`, not
`builders/NAME`. In the middle of a campaign stay on 0.6.0 (`git checkout f5add0f`) until it is over.

**Repaired**

- `cards.py`: the owner's standing word covers a program's own fault on healthy cards, and nothing more. After any other
  card error, or with a card that is ill, the door closes now as it does without that word; it had let the other cards
  go on.
- The page of `rounds.py` told kernel builders to use Codex's sandbox `workspace-write`. In it an agent sees no card and
  cannot commit.
- `volta-facts.md`: the 48 KB of shared memory that a program may declare are a limit of the assembler and not of the
  card.

## 0.6.0 (2026-12-29)

**A kernel is held against what the card allows, not against its last version.** In December NVIDIA published how its
agents write kernels (Kernel Design Agents, KDA), with the whole repository. This version takes from it what holds for
one builder, a few old cards and their power limit, and adds what our own kernel builders measured on V100s this
month. What needs newer cards or a hundred agents stayed out.

**New**

- **The limit comes first** (`references/kernel-building.md`, rewritten): the least time a card could need, worked out
  from measured ceilings before the first line of code. `speed_band.py laps --floor` says how near a kernel is to it
  and calls a single lap clearly below it, old or new, INCONCLUSIVE. With it: how to find what holds a kernel
  up (leave parts out, hold one up on purpose), a budget of clocks, and a rule for stopping: 95 % of the limit, or
  each missing part explained and measured.
- **The judge is made and frozen before the kernel** (`references/kernel-tests.md`). `kernel_judge.py freeze` writes
  down the rule, what the list says of each case, and a fingerprint of every reference and mutant. New kinds of cases:
  inputs overwritten in the same buffers, inputs that the writer never had, NaN and infinity in their places. A right
  answer to the question before is called what it is. `--final` asks for all of them. Your lists from before still run,
  but four things that passed are INCONCLUSIVE now: a field the tool does not know, two cases of one name, a mutant
  whose output has another size, one file in two parts of a case.
- **`rounds.py`: a long job in fresh sessions.** Each begins when the last has ended, reads the order and the page
  that says where the work stands, and does one step. It ends when the job is done, when the hours are over, when a
  session wrote nothing down, or when it can only wait for somebody. What a session has started ends with it, but for
  its runs at the door to the cards. `campaign.py builder` puts that page (`PROGRESS.md`) into every builder's folder.
- **`probes/volta_probe.cu`** measures what your own card gives, in under a minute: reads, caches, tensor cores,
  single instructions, empty launches, and what a small kernel waits for. The figures of the V100 it ran on are in
  `references/volta-facts.md`.
- **How a V100's memory answers** (`references/volta-facts.md`): 830 GB/s for loops that ask for whole lines of 128
  bytes, 520 to 760 for those that ask for halves; in which order loads come back; what `prefetch` does not do; what a
  written result costs once more; how one block leaves a word for another so that no old number is read; what an
  instruction costs.
- `references/engine-gains.md`: what paid in other engines outside the big kernels, and what of it may hold here.
- `references/requests.md`: what to do with "he says his kernel is at its limit", "twice as fast and it passes
  everything, put it in" and "the same thing over and over".
- Three requests more in `evals/`; all eighteen ran on the new pages.

**Shorter**

- The campaign by a quarter, the rules by more than a quarter, the lessons by half, the README by a fifth. What had
  cost us something is still told once; what another page says as well went out.
- One page where there were two: `references/hill-climb-loop.md` is part of
  `references/phases/06-optimization-loop.md`, and `references/phases/07-kernels.md` part of
  `references/kernel-building.md`. If a page of your build names one of the old ones, change the line.
- The kernel brief has lines that stay and fields for about 400 words of yours: its writer reads it again in every
  round.

**Repaired**

- `cards.py run`: an agent's tool whose time is over ends everything below the command it started, and that struck the
  program on the card in the middle of its work. Now it reaches only the door, which first lets the cards finish what
  they hold. A closed terminal ends nothing.
- `references/upstream-sources.md`: the line that brings somebody's pull request to your disk showed none of its
  commits, for it compared upstream's main with itself. The two git lines of that page run in a test now.
- `boundary_check.py` took the `.git` file of a worktree for a page of the tree.
- Publishing: the commands for the push run once against an empty repository on your own disk. In a trial a forgotten
  `git add` would have put the new tag on the old version.

## 0.5.3 (2026-12-28)

**Switches that move the drafter's guesses** have their own part in stage 5 of the campaign: a start in the middle that guesses alike, counting the
rounds of the same text and not only the time of a round, and an error taken from the spread between captures. Two rows more on the lessons page say
what it cost not to know that.

## 0.5.2 (2026-12-28)

Two engines more to read before a kernel of one's own, lapilli-v100 and basalt, and two traps from the first. The DeepSeek builds have their new names.

## 0.5.1 (2026-12-28)

- **`cards.py quiet on --nobody`:** for a launch whose driver starts the server itself. `quiet on` lets the `--timed` runs of its own build in, and
  one of ours took a card between the question whether the cards are empty and the start of the server. With `--nobody` nothing at all starts, and
  the command comes back when every card is free. A run already on its way is waited for: it holds its card from before it asks a last time.

## 0.5.0 (2026-12-28)

**What is taken over is improved, not only copied.** The owner of the builds this skill comes from: "improve on other builds is also important ...
Like code quality". Until now the skill said to sweep, take in and measure, and stopped there.

- **New page: `references/taking-over.md`.** Five steps for every change that comes from elsewhere, an upstream pull request or a sibling build:
  read it as a reviewer who did not write it, bring over the form that is right on these cards, prove it, improve it once with its own form as the
  measure, say what was changed. With it a short list, "Code you would sign", for our own code too.
- It is in the first section of `SKILL.md`, in phase 1, in stages 1 and 4 of the campaign, in the common orders and in the briefs for builders,
  kernels and reviewers. The reader of the joined engine looks at the code's quality now, not only for faults.
- `references/requests.md`: what to do with "do not only copy the others, improve on it" and "is that good code?".
- The verdict `in` waits until the change is taken in, measured **and improved**; until then the row is `later`.
- **`upstream.py sweep` reads eight repositories side by side.** Nine of them one after the other had not come to their end after a quarter of an
  hour, and the two largest stood last. Each reading works on its own copy, so that one that fails takes nothing from the others.
- **A branch could be missing without a word:** when its last commit was also the head of a request elsewhere on the list that is not ours by its
  files. It is shown now. And a commit that a request and a branch show is asked about once, whichever was read first.

## 0.4.0 (2026-12-28)

**What others have comes first, and now something stops who forgets it.** A build of ours swept upstream once, at its start, and then wrote
kernels that others had opened hours before (`references/lessons.md`, "Kernels built that others had already"). The page had said "upstream
first" all the time. The rule is the first thing in `SKILL.md` now: swept, taken in and measured before anything of our own is built, and swept
again before every builder and before the bench.

- **New: `upstream.py`.** It reads the repositories on the build's list (`templates/upstream.json`): pull requests of every state, the main
  branch, branches, issues with figures for the model, and the branches of whoever has a pull request for it. Every row needs a verdict with a
  reason, at its commit; when the head moves the row is open again. A repository that could not be read is INCONCLUSIVE, exit 3, never "nothing
  new". It needs `gh` with a login and only reads.
- **`campaign.py builder` refuses** until `upstream.py check` passes: every repository read within the last two hours, no row without a verdict.
  **For a campaign that is under way:** put the part `upstream` from `templates/campaign.json` into your `campaign.json` and fill in
  `templates/upstream.json`. Everything else takes the old file as it is.
- Stage 1 of the campaign is "take in, then collect". The briefs (`KERNEL-BRIEF.md`, `LANE-BRIEF.md`) have a field that must be filled: the
  nearest work of others, swept when and up to which commit, and why ours is still needed.
- `references/requests.md`: what "optimize it", "kernel by kernel" and "deploy two builders" ask for. The first act is the sweep, not a brief.
- `references/upstream-sources.md`: 1CatRT is the engine for these cards now, with a licence of its own.
- The description asks to be loaded before any work on the speed of a model server.
- The walk-through shows the sweep and the refusal, on recorded answers of GitHub.
- `boundary_check.py`: a line of the list of private names with a second column (a tab, then an example) found nothing and the tree was called
  clean. Such a list is INCONCLUSIVE now, exit 3.

## 0.3.1 (2026-12-26)

Repairs of 0.3.0. **A test window made from its templates never found a healthy server:** `window_driver.sh` did not tell the health command
its port, so that it asked port 80. Every arm ended with "no health", and at the end the chain said that nothing serves while the build was up.
Whoever made a window with them should take this version, and so should whoever uses `suite.py`, `boundary_check.py` or `hill_climb.py`.

**If you copied files of 0.3.0 into your build**

| Your copy of | What to do |
|---|---|
| `window_driver.sh`, `serving_record.py`, the judges | replace them; nothing of yours is in them |
| `chain.sh` | take the new one, and put your folder and your arms in again |
| `window.conf` | copy the new lines `XID_COUNT_CMD`, `CARDS_EMPTY_CMD` and `HEALTH_CMD` |
| `arms/*.lines` | in place of `&&` before a judge, write what stands in the new `arms/off.lines` |
| `OPERATIONS.md`, `PRIVACY.md` | take section 4 of the one and the four commands of the other again |

**The templates, filled in and run for the first time**
- `window_driver.sh`: the health command and the boot checks get the port, and `stop` gets the public one. Nothing is booted where something
  answers already; it would have been judged in the arm's place. `check` wants all that the way back needs, and the files of the arms it is
  given, before anything is stopped. A card error between two phases counts now, and one while the build starts to serve.
- `chain.sh` called a card error a failed stop or a failed boot when it came while an arm stopped or the build started to serve, and it said
  NOTHING SERVES where a server may still run. It works from any folder now.
- `OPERATIONS.md`: its command to stop what serves did not stop it, and two scripts that it named do not exist.
- `PRIVACY.md`: given a second time, its commands looked at the commit messages of the first time and said clean.
- `arms/off.lines`: a capture that broke off was a FAIL of the arm; it is INCONCLUSIVE now. `window.conf`: a server that takes the call and
  says nothing is not waited for without end, and no proxy is asked.
- `tests/test_templates.py` fills in every template that a program reads, and runs it.

**Wrong verdicts**
- `hill_climb.py`: an `adopt` that ended INCONCLUSIVE, because of somebody else's traffic for example, threw away the changes that had passed
  alone. They stay for the next `adopt` now. And a measure command that ended with an error was a failed boot whenever its output held the word
  "boot"; now only its JSON line can say that.
- `speed_band.py` ended with a traceback for figures of 0, and called a `nan` within the band. It takes neither for a figure now.

**A judge that has seen nothing is no longer a pass**
- `suite.py` ran no test and ended with 0, as if all had passed, when pytest's settings (`PYTEST_ADDOPTS`, the engine's `addopts`) held a `-q` or
  `-v` of their own; its output then says `0 tests in 0 chunks`. Which tests there are and what became of each is now written down by a small
  pytest plugin of its own, and pytest's print is no longer read. No list of the tests, none that ran, or one without a result: INCONCLUSIVE,
  exit 3. A test whose clearing up fails has not passed, nor has one with a failing subtest. A known failure no longer hides another test whose
  name begins like its own. No process is started without a name any more; pytest would run the whole folder.
- `suite.py --rest` goes on only at the same commit, with nothing changed and no file that git does not know. A run from which it will not be
  able to go on says so, and needs no git.
- `boundary_check.py` called a folder that is not there clean, and a list of private names without a name checked. Both are INCONCLUSIVE now,
  exit 3, and CLEAN says how many files it read. A text in UTF-16, in which it can find no name, is a hit and no longer clean. New: it looks at the
  names of files for card identifiers, e-mail addresses and tokens too, and it finds links that lead out of the tree.
- `templates/window.conf`: two commands gave the good answer when they saw nothing: no card error for a user who may not read the kernel's log,
  and empty cards when `nvidia-smi` names none.
- `window_driver.sh` said that every line passed when there was no line, when one had no command, when the last one had no end, and when a command
  that reads its input (`ssh` does) had swallowed the lines below it. The first two are INCONCLUSIVE now, the others are judged. Without one boot
  check nothing is booted.
- Also INCONCLUSIVE now, exit 3: `fill_page.py check` where there is no page; `serving_record.py` for a configuration that names nothing or has a
  misspelled field; `mem_sampler.py judge` after a single look at the cards; `identity_judge.py` and `closeness_judge.py` when the reference
  answered nothing; `log_patterns.py` on a log of empty lines or with two patterns of one name; `timebudget_parse.py` when the marker matches
  nothing (it summed the whole trace) or the trace holds no work of a card; `launch_queue.py` and `switches.py` with an empty list, and
  `switches.py said` when nothing was on; `bench.py` without a figure. A file that a judge cannot read is 3 too; it was 1, as if the thing had
  failed.
- `make_broken.py` without a fault and `hill_climb.py` without a metric refuse to work, `server_checks.py --callers` asks for two or more, and
  `cards.py` knows journalctl's `-- No entries --` for what it is.

**The tools' own tests keep away from what belongs to whoever runs them**
- `./install.sh --test` and `check.sh` failed for somebody whose git signs every commit or has hooks, or who has options of their own for pytest;
  and when a git hook started them they made their commits in the repository it belongs to. They have a git of their own now, and
  `tests/run_all.sh` starts every test with somebody else's settings.
- `campaign.py builder`, `take_delivery.py`, `frozen_test.sh` and the walk-through name a missing git in one sentence.
- The tools start where `PYTHONSAFEPATH` is set.

## 0.3.0 (2026-12-26)

The staged campaign: many exact improvements, each proven alone on one card by its own builder, all launched together once.

**New**
- `references/staged-campaign.md`: the eight stages, from the first idea to the cards of the next build.
- `references/requests.md`: what an owner writes in the middle of a campaign (what is done, is it benched, how small a gain still counts, more
  agents on it, what did the other build try, hand it over, publish it), what to do for each, and how to answer: at once, first the answer, as
  short as the question.
- `references/many-builds.md`: several builds on one machine: who goes first, lending idle cards, the pause for a bench, handovers.
- `references/at-the-cards.md`: the commands of all tools, card errors, times that count, quiet processors.
- Tools, all tested without a card: `cards.py` (one door to the cards for many programs and several builds; `healthy` compares every card with
  the day of setup), `campaign.py` (one settings file; a worktree and a folder for each builder), `launch_queue.py`, `switches.py` (the list of what is on, its
  pair of launches, halving to a culprit; `dry`: would every launch start, asked without a card; `said`: which switches does a server's log
  not show at work?), `take_delivery.py`, `make_broken.py`, `frozen_test.sh`, `suite.py` (a large suite in parallel; goes on
  where it was ended), `bench.py`, `chat.py`, `server_checks.py` (does a server behave, at every length of a short prompt too), `fill_page.py`.
- Templates: settings, list of switches, delivery, ideas, common orders, rule, launches, handover, the code's page, model card, post, privacy
  list.
- What the campaign behind these pages gave, told to its end in `references/staged-campaign.md`: thirty launches with what stopped each, the
  bench against what the parts had promised, a rule of our own that said no; and its lessons, each as a rule with its figure where it is needed
  (rounding between two builds with the same weights, a stranger's first start, a quiet block, files that fall out of memory, a silent helper).
- `examples/walkthrough.py`: a whole campaign with the real tools on a pretended machine, in half a minute.
- `check.sh`, `tests/`, this changelog, thirteen eval cases with files and the sentences a good answer must fulfil, and how the skill did on
  them against the version before (`evals/README.md`).

**Changed**
- **No percentage cutoff any more.** A change that is exact and shown to be faster goes in however small; "shown" is faster in every lap by
  more than the old form's own spread. `speed_band.py` has a judge for laps and one for blocks on a running server; `--cutoff-pct` is 0 unless
  you set one. `hill_climb.py` follows.
- Time is judged in a whole replayed layer or step, not on a kernel alone: programs compete for the instruction cache and the memory.
- `SKILL.md` leads from what was asked to the right page. The description names the short messages of a campaign too, so that the skill loads
  for them, and is still under 300 characters.
- `install.sh`: `--update`, `--check` with a fingerprint, `--test` for what is installed; copies changed by hand are never overwritten without
  `--force` and then kept; a copy from before this version is replaced and kept.
- Kernel page: what a layer does to a kernel, first contact with a card, waits between cards, tests that show that they saw something.
- Facts of the card: what a launch, a load, a wait, a real function call and a program made at its first use cost; the memory clock; processor
  sleep.
- Every tool prints its page when started without arguments. Where a command prints the cards' identifiers
  (`nvidia-smi -L`, `nvidia-smi nvlink`), the page says so.
- Upstream list: new projects, renamed ones, and what each licence allows.
- Publishing in the order in which it works, with a stranger's start before the bench; figures only from the bench's file; an old version stays as a branch and a tag; notes with private
  paths lie outside the folder that goes out; commits carry the publishing account's name.

## 0.2.0 (2026-12-23 to 2026-12-25)

- Kernels: a brief (`templates/KERNEL-BRIEF.md`), a judge that first asks for broken kernels (`kernel_judge.py`), the lessons of KernelBench,
  the builds of December.
- Publishing: push the complete package. Links to Volta sPLIt lead to its branch.

## 0.1.0 (2026-11-17 to 2026-11-24)

- First version: the phases, the references, the scripts with self-tests, templates and evals; the same day the hill-climb loop (design by
  0xSero), `install.sh` for Claude Code and Codex, the owner's four gates, ranking by the workload, hardware readiness, expert promotion,
  standing permissions, handovers.
- One adoption cutoff of 1.8 % in the judges and the texts (gone since 0.3.0).
