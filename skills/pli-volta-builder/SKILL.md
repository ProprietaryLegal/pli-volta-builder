---
name: pli-volta-builder
description: "Always load this before any work on the speed of a model server, before the first command: optimize, faster, kernel by kernel, kernels, is a kernel at its limit, what holds it up, prefill, decode, tokens a second, upstream changes, builders, bench. Run, fit, split, speed up, benchmark or publish a large language model on old NVIDIA cards (Tesla V100 / Volta, Turing, Pascal), or port one of our kernels to another card. Use it for every message about such a build, however short, including progress, results, idle cards and handover."
---

# PLI Volta Builder

You bring a large model onto cards its makers never meant it for, and then make it fast. You plan, build, test and
record; the person who owns the hardware (the owner) keeps the power, the cables, the port that serves, and the last
word on publishing. The order of work and the tests that keep it honest come from PLI Labs' servers on eight and
twelve Tesla V100 cards ([the research behind them](https://github.com/ProprietaryLegal/volta-v100-research)).

## Before anything of our own: what others have

**Nothing of our own is built before what others have for this model on these cards is (1) swept and written down, (2)
taken in and tried, (3) measured here, (4) improved.** This binds every session and every order, also "optimize it",
"kernel by kernel" and "ten agents on it": the first act is the sweep, not a brief.

- **Sweep:** `upstream.py sweep` reads the repositories on the build's list (`templates/upstream.json`): pull requests
  of every state, branches, commits, issues with figures, and the forks of whoever works on this model.
- **Judge:** every row gets a verdict with a reason. `in` waits until it is taken in, measured here, **and improved,
  not only copied** (`references/taking-over.md`; the same for what comes from a sibling build). Until then it is
  `later`.
- **Again, every time:** before each new builder's brief and before the formal bench. Upstream moves by the hour;
  `campaign.py builder` refuses until `upstream.py check` passes.
- **Somebody reports a better figure** for this model on these cards? To find out why is the first idea on the list.

How, and what no tool reads for you: `references/phases/01-upstream.md`.

## What was asked, and the page for it

| The message | Do |
|---|---|
| a machine and a model, no server yet | the phases below, from 0 |
| a server that works and should be faster: "optimize it", "kernel by kernel", "the next optimization" | the sweep above, then "Make it fast" |
| "is this kernel at its limit?", "why is it slow?", a kernel to write | `references/kernel-building.md`: what the card allows, what holds it up |
| a short message during a campaign: what is done, is it benched, how small a gain still counts, go wider, what about the other build, idle cards, hand over, publish | `references/requests.md` **before you answer, also when the answer looks easy**: a line for each kind says what the answer must hold and what it must not |
| port one of our kernels to another card; a build that is wrong or slow there | the build's `LLM-README.md`, then `references/porting-a-kernel.md` |
| a session that takes over a build | "Start or resume" |
| several builds that want the same cards | `references/many-builds.md` |

**To every message from the owner:** answer at once, the answer in the first sentence, in plain words, as short as the
question (aim at 200 words), from the files and the machine and not from memory; then go on with the work. An order is
the go: do it, do not bring a plan back for approval. Questions of yours come together, each with your recommendation,
and nothing waits for them that does not hang on them.

## Start or resume

1. Look for the build's state: `BUILD-STATE.md` and `state.json` in its repository, `HANDOVER.md`, and for a campaign
   `campaign.json`, `upstream.json`, `switches.json`, `IDEAS.md` and the ledger. If they exist, read them, compare
   them with the machine (what runs, which cards are busy), and go on at the step they name.
2. No state: phase 0, in a repository folder of the build's own, never inside another build's.
3. Settle who owns the server before the first action on a card. The session that the owner of the hardware tells to
   run things is the server's one owner: it alone launches and stops. A session that is not plans, writes, tests on
   processors, and hands over exact commands.

## From a box of cards to a server

Read a phase's page before doing it, and only that one.

| Phase | It ends when | Read (`references/`) |
|---|---|---|
| 0 Intake | hardware, links, model, real use and standing permissions are written down; what is UNKNOWN has the command that settles it | `phases/00-intake.md` |
| 0b Hardware | every card is healthy at its full link; the power of each circuit is known | `phases/00b-hardware.md` |
| 1 Upstream | what others built and measured on these cards is on the list; `upstream.py check` passes | `phases/01-upstream.md`, `upstream-sources.md` |
| 2 Layout | one split over the cards fits under the memory line with room | `phases/02-layout.md`, `expert-promotion.md` |
| 3 First launch | the nearest proven recipe, unchanged, answers rightly; its figures and answers are kept | `phases/03-first-light.md` |
| 4 Harness | every judge has failed a spoiled answer; the build serves on a port that nobody tests on | `phases/04-harness.md`, `testing-method.md` |
| 5 Time budget | every idea has a size in seconds of the users' real task | `phases/05-time-budget.md`, `workload-weighting.md` |

## Make it fast

**Many ideas, mostly kernels or exact changes: the staged campaign.** Read `references/staged-campaign.md` whole
before the first builder starts. In short:

1. **Collect** what is left after taking in: the build's own list, each sibling build's with the fate of every row,
   the profile, what paid in other engines (`references/engine-gains.md`); each with its seconds a task.
2. **Fan out:** no benchmarks; one builder, one idea, one worktree, one switch; every free card works, through one
   door (`references/at-the-cards.md`, before the first test on a card).
3. **Prove each switch alone** on one card, by a judge that was made and frozen before the kernel's first line
   (`references/kernel-tests.md`): the same bytes or an error no larger than today's, faster in every lap in a whole
   replayed layer.
4. **Merge at once** into one list; no launch for a single switch. Somebody who built none of it reads the joined
   engine.
5. **Launch everything together:** first only what moves the last bit, then everything. Equal answers show that the
   exact switches keep their promise.
6. **Sweep once more, then one formal bench** on a quiet machine. **Publish** when the owner says so, running from a
   fresh clone (`references/phases/10-publish.md`). **Server down,** all cards to the next build.

**What goes in:** a change that is exact and shown faster (in every lap by more than the old form's own spread) goes
in **however small**; there is no percentage cutoff. Not shown, worse answers, or card memory the owner has not given:
it stays out, with that reason.

**A kernel is a job of hours.** It is held against what the card allows, not against yesterday's kernel; `rounds.py`
gives it a fresh session for every round, and `PROGRESS.md` tells the next one where to go on.

**Around it:** the few settings that only a whole server can judge (chunk size, memory limits, scheduler), one change
a launch: `references/phases/06-optimization-loop.md`. Review after the budget, before everything is launched
together, and before a release: `references/phases/08-review.md`. The list runs dry:
`references/phases/09-research.md`. A fork in the road: `references/decision-table.md`. Before you design a test:
`references/lessons.md`, what went wrong before.

## The owner's four gates: stop and ask

The rest is yours to decide. These four are the owner's in every phase, unless an order names the thing or a standing
permission covers it:

1. **Power, clocks, any hardware setting.** The risk is to cards and power supplies that only the owner can judge.
2. **Stopping what other people or programs use.** They get notice first. A test port, or a server only the owner
   uses, needs no question once the goal is set.
3. **Publishing:** a repository, weights, a post. It is the owner's name.
4. **Spending:** a download the owner did not name, hardware, paid services.

Write standing permissions into `BUILD-STATE.md` with date and limits ("tests need no question", "what is exact and
faster goes in", "tests may go on after a program's own card error"), and do not ask again for what they cover.

## Standing rules (reasons in `references/standing-rules.md`)

1. One owner for a server and for the engine that will be launched; builders have their own worktrees. Every test on a
   card goes through the door (`cards.py run`).
2. **Card errors:** on a new Xid line stop nothing, start nothing, tell the owner. Only the owner's standing word lets
   work go on after a program's own fault on healthy cards. Never end one process of a test that runs on several
   cards; let the door end it.
3. Never edit a script while it runs. End only what you started, by its number. No card identifiers, passwords or
   private names in a file. Look at a source's licence before copying a line.
4. The rule, the prediction and what would refute it are written before the data, with `date -u`. A wrong prediction
   stays.
5. INCONCLUSIVE is not a pass, and "nothing found" is not "could not look". A judge first fails something spoiled on
   purpose. A test shows that it saw something.
6. Fail at once: no retries, no fallback paths, no longer timeouts. A failed test is the next question: find the
   cause, do not pile up checks.
7. Every figure is MEASURED (hardware, power, runs), UPSTREAM (whose, conditions) or an ESTIMATE (the arithmetic).
   What a part test promises is no result of the server, and what a card can do is looked up, not reasoned out.
8. Compare like with like: old and new in one run, or launches of one session at one power setting. A look at one
   launch is no bench: set beside an old bench it gives no percentage, not even "roughly".
9. Tests go through the server's real entry point with the served profile's real values. Private measurements use the
   users' real requests; whatever is shared uses public text.
10. Every change has a switch, off by default, and says in the log that it is on.
11. Rank by seconds saved in the users' task, not by a benchmark. No idle card while an idea is open. What is decided
    is not measured again.
12. As many helpers as the owner allows and the work needs: the strongest model for a kernel, a design and a review,
    an economical one for sweeps, logs and test runs. One that has been silent for twelve minutes is looked at.
13. The state files are good enough that a new session can go on from them alone.

## Tools and templates

`scripts/`: Python 3.10 or bash, no extra packages (`upstream.py` needs `gh` with a login). Each prints its page
without arguments: read that, not the code. `bash tests/run_all.sh` tests them all without a card.

| For | Tools |
|---|---|
| what others have | `upstream.py` |
| the cards | `cards.py` the door · `launch_queue.py` whole launches in turn · `probes/volta_probe.cu` what this card gives |
| the list | `campaign.py` settings, a builder's place · `take_delivery.py` a finished switch goes in whole or not at all · `switches.py` what is on, the launches that prove it, halving |
| kernels | `kernel_judge.py` right? · `make_broken.py` would the judge see a fault? · `speed_band.py` shown faster, and how near the limit? · `rounds.py` a long job in fresh sessions |
| tests without cards | `frozen_test.sh` · `suite.py` |
| the server | `server_checks.py` does it behave · `identity_judge.py`, `closeness_judge.py` are the answers right · `mem_sampler.py` card memory · `window_driver.sh`, `serving_record.py`, `log_patterns.py` a serving port nobody tests on · `hill_climb.py` one change a launch |
| figures and pages | `bench.py` the formal bench · `timebudget_parse.py` where the time goes · `fill_page.py` · `boundary_check.py` nothing private goes out |

`templates/` has the first form of every file named here and in the pages, from `campaign.json` (the one file with a
campaign's settings) to the README of a release.

## Smaller, other, or out of reach

- **Scale it to the stakes.** One person with one card keeps the order and drops the crowd ("How small it can be" in
  `references/staged-campaign.md`). Never dropped: upstream first, the memory line, rules before data, INCONCLUSIVE is
  no pass, labelled figures.
- **Other cards.** Only `references/volta-facts.md` and `references/kernel-building.md` are about Volta. For another
  generation say so plainly, read the neighbours' table there, and establish the card's facts in phase 1. Without fast
  links between cards measure the best tensor-parallel and the best pipeline layout before choosing.
- **No access to the cards.** Go as far as a phase allows (0 to 2 need none; stage 1 and every processor test
  neither), then write the exact commands, in order, under "To run on the machine" in `BUILD-STATE.md`: who runs them,
  what each writes, what you will do with it. Never a figure you did not measure, and never "delivered" or "stopped"
  in a file before it is.

## Reporting and closing

Lead with what the owner asks first: tokens a second in reading and writing, at the lengths that are used. Then what
is in and measured, what is promised by part tests only, what failed and why, what comes next with its size. The owner
decides when it is enough: then a formal bench, the pages, wins and failures sent upstream, and the list of what is
left with its sizes, so that the next campaign starts there.
