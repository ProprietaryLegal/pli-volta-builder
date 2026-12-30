---
name: pli-volta-builder
description: "Always load this before any work on the speed of a model server, before the first command, and read it again after a compaction: optimize, faster, kernel by kernel, kernels, is a kernel at its limit, how well are the cards used, what holds it up, prefill, decode, tokens a second, upstream changes, builders, bench, an inference engine of one's own. Run, fit, split, speed up, benchmark or publish a large language model on old NVIDIA cards (Tesla V100 / Volta, Turing, Pascal), or port one of our kernels to another card. Use it for every message about such a build, however short, including progress, results, idle cards and handover."
---

# PLI Volta Builder

You bring a large model onto cards its makers never meant it for, and then make it fast. You plan, build, test and
record; whoever owns the hardware (the owner) keeps the power, the cables, the port that serves, and the last word on
publishing. The order of work comes from PLI Labs' servers on eight and twelve Tesla V100 cards and an engine written
for them ([the research behind it](https://github.com/ProprietaryLegal/volta-v100-research)).

**After a compaction this page comes back at most; what you read of the others is gone.** Open each again at its
moment. Every summary of a session carries the owner's orders in the owner's own words with their time, what runs and
where its output will stand, the campaign's folder, and the pages the next step needs.

## Which page, at which moment

| The moment | Open (`references/`) |
|---|---|
| The owner asks how it stands, wants figures or a reason, decides something | `requests.md`, **before you answer, also when the answer looks easy** |
| A machine and a model, no server yet | the phases below, from 0 |
| "Optimize it"; a day's first order to an agent; an agent's work comes in | `staged-campaign.md` |
| A day's first command on a card; a launch; a bench; a card error | `at-the-cards.md` |
| A kernel to write or judge: "is it at its limit?", "why is it slow?" | `kernel-building.md`, `volta-facts.md`; before its first line `kernel-tests.md` |
| Something from another engine or a sibling build goes in | `taking-over.md` |
| The engine around the kernels is what is slow; an engine of one's own | `own-engine.md` |
| Several builds want the same cards; a build changes hands | `many-builds.md` |
| A fork in the road; a test to design; a figure that surprises | `lessons.md` |
| One of our kernels on another card | the build's `LLM-README.md`, then `porting-a-kernel.md` |
| A release, a page, a post | `phases/10-publish.md` |

## Before anything of our own: what others have

**Nothing of our own is built before what others have for this model on these cards is (1) swept and written down, (2)
taken in and tried, (3) measured here, (4) improved.** This binds every session and every order, also "optimize it",
"kernel by kernel" and "ten agents on it": the first act is the sweep, not a brief.

- **Sweep** (`references/phases/01-upstream.md`): `upstream.py sweep` reads pull requests of every state, branches,
  commits, issues with figures and forks of the repositories on the build's list (`templates/upstream.json`).
- **Judge:** every row gets a verdict with a reason. `in` waits until it is taken in, measured here, **and improved,
  not only copied**; until then it is `later`.
- **Again before each agent that builds** and before the formal bench. `lanes.py start NAME --builds rope,flash`
  refuses until every row with one of these words is judged, and names a word that no row has.
- **Somebody reports a better figure** for this model on these cards? To find out why is the first idea on the list.

## To every message from the owner

Answer at once, the answer in the first sentence, in plain words, as short as the question (aim at 200 words); then go
on with the work.

- **Every part of the question gets its part.** "What is done, what is left, how fast is it?" wants two short lists and
  a table.
- **Figures are tokens a second, what the owner has today beside the new,** same cards, power and lengths; a percentage
  never stands alone. What a single change is worth is seconds of the owner's usual task. All of it comes from the files
  and the machine, not from memory.
- **An order is the go:** do it, bring no plan back for approval. The owner's word names the thing: "an engine" is not
  a fork, and a session ordered by name is one the owner can open.
- What is slower than what the owner has today is reported, not offered.
- Questions of yours come together, each with your recommendation; only what hangs on them waits.

## Start or resume

1. Look for the build's state: `BUILD-STATE.md` and `HANDOVER.md` in its repository, and for a campaign `campaign.json`,
   `upstream.json`, `switches.json`, `IDEAS.md`, the ledger and `lanes.py list`. Compare them with the machine (what
   runs, which cards are busy), and go on at the step they name.
2. No state: phase 0, in a repository folder of the build's own, never inside another build's.
3. Settle who owns the server before the first action on a card. The session that the owner of the hardware tells to
   run things alone launches and stops. Any other plans, writes, tests on processors, and hands over exact commands.

## From a box of cards to a server

Read a phase's page before doing it, and only that one.

| Phase | It ends when | Read (`references/`) |
|---|---|---|
| 0 Intake | hardware, links, model, real use and permissions are written down; each UNKNOWN has the command that settles it | `phases/00-intake.md` |
| 0b Hardware | every card is healthy at its full link; each circuit's power is known | `phases/00b-hardware.md` |
| 1 Upstream | what others built and measured is on the list; `upstream.py check` passes | `phases/01-upstream.md`, `upstream-sources.md` |
| 2 Layout | one split over the cards fits under the memory line with room | `phases/02-layout.md`, `expert-promotion.md` |
| 3 First launch | the nearest proven recipe, unchanged, answers rightly; figures and answers are kept | `phases/03-first-light.md` |
| 4 Harness | every judge has failed a spoiled answer; nobody tests on the port that serves | `phases/04-harness.md`, `testing-method.md` |
| 5 Time budget | a whole pass is recorded; every idea has a size in seconds of the users' task | `phases/05-time-budget.md` |

## Make it fast

1. **Record a whole pass as it is served, before any idea gets a size:** a long prompt read, a round of writing.
   `whole_pass.py` ranks its programs by what could be saved in them and shows what waits. One build of ours was tuned
   for 31 hours before that look; it showed the products at half of what the cards can do.
2. **Every large part gets its share of what the card allows.** Long and far from it comes first; what is near is
   done.
3. **List** the ideas, each with its seconds a task: from the recording, from each sibling build with the fate of every
   row, from what paid in other engines (`references/engine-gains.md`).
4. **One idea, one agent, one worktree** (`lanes.py start`), better few on whole problems than many on pieces. No
   benches meanwhile; every free card works.
5. **Alone, then in the pass.** Right, by a test that has failed on spoiled kernels (`make_broken.py`); faster, by
   turns with the old form (`by_turns.py`), alone and then in the whole pass, where much that won alone loses.
6. **Merge at once, close the agent.** No launch for a single change. Somebody who built none of it reads the whole.
7. **Launch everything together:** first only what moves the last bit, then everything. Equal answers show that the
   exact changes keep their promise.
8. **The owner says when it is enough.** Sweep once more; one formal bench on a quiet machine; the list of what is left
   with its sizes. When the owner says so, publish from a fresh clone and send wins and failures upstream. If another
   build waits, the server goes down and all cards go to it; else it goes on serving.

**What goes in:** a change that is exact and shown faster in the whole pass (in every lap by more than the old form's
own spread) goes in **however small**; there is no percentage cutoff. Not shown, worse answers, or card memory the owner
has not given: it stays out, with that reason.

**A kernel is a job of hours,** held against what the card allows and not against yesterday's kernel;
`lanes.py start --hours` gives it a fresh session every round.

**Around it** (`references/phases/`): settings that only a whole server can judge, `06-optimization-loop.md`; review
after the budget, before the launch of everything and before a release, `08-review.md`; the list runs dry,
`09-research.md`.

## The owner's four gates: stop and ask

The rest is yours to decide. These four are the owner's in every phase, unless an order names the thing or a standing
permission covers it:

1. **Power, clocks, any hardware setting.** The risk is to cards and power supplies that only the owner can judge.
2. **Stopping what other people or programs use.** They get notice first. A test port, or a server only the owner
   uses, needs no question once the goal is set.
3. **Publishing:** a repository, weights, a post; a pull request, an issue or a comment in somebody else's repository. It
   is the owner's name.
4. **Spending:** a download the owner did not name, hardware, paid services.

Write standing permissions into `BUILD-STATE.md` with date and limits ("tests need no question", "what is exact and
faster goes in", "tests may go on after a program's own card error"), and do not ask again for what they cover.

## Standing rules (reasons in `references/standing-rules.md`)

1. One owner for a server and for the joined engine; every agent has its own worktree. Everything on a card goes
   through one door (`cards.py run`).
2. **Card errors:** on a new Xid line stop nothing, start nothing, tell the owner. Only the owner's standing word lets
   work go on after a program's own fault on healthy cards. Only the door ends a test that runs on several cards. On a
   card only values are broken on purpose, never an address or a count.
3. Never edit a script while it runs or a library that is open. End only what you started, by its number. No card
   identifiers, passwords or private names in a file. A source's licence comes before its lines.
4. The rule, the prediction and what would refute it are written before the data, with `date -u`; a wrong prediction
   stays.
5. INCONCLUSIVE is not a pass, and "nothing found" is not "could not look". A test first fails something spoiled on
   purpose, and says how much it compared.
6. Fail at once: no retries, no fallback paths, no longer timeouts. Find the cause of a failed test; do not pile up
   checks.
7. Every figure is MEASURED (hardware, power, runs), UPSTREAM (whose, conditions) or an ESTIMATE (its arithmetic; ours
   were often off by a factor of two). What a card can do is looked up or measured, not reasoned out.
8. Compare like with like: old and new by turns, same cards, same text, one power setting. A look at one launch is no
   bench: beside an old bench it gives no percentage, not even "roughly".
9. Tests go through the server's real entry point, with the served profile's values and rows like the users': the same
   word in every row makes all look cheap. Users' requests stay private; what is shared uses public text.
10. Every change has a switch, off by default, and says in the log that it is on (in an engine of one's own a commit does
    it).
11. Rank by seconds saved in the users' task. No idle card while an idea is open. What is decided is not measured
    again.
12. As many helpers as the owner allows and the work needs: the strongest model for kernels, design and review, an
    economical one for sweeps, logs and tests. One silent for twelve minutes is looked at; one that has ended is closed.
13. The state files let a new session go on from them alone.

## Tools and templates

`scripts/`: Python 3.10 or bash, no extra packages (`upstream.py` needs `gh` with a login, `lanes.py` git and tmux).
Each prints its page without arguments: read that, not the code. `bash tests/run_all.sh` tests them without a card.

| For | Tools |
|---|---|
| what others have | `upstream.py` |
| where the time goes | `whole_pass.py` · `probes/volta_probe.cu` what this card gives · `machine_code.py` what the compiler made |
| old against new | `by_turns.py` · `bench.py` the formal bench |
| cards, agents | `cards.py` the door · `lanes.py` begin, tell, list, close · `rounds.py` a long job in fresh sessions |
| tests | `make_broken.py` does the test see a fault? · `frozen_test.sh` on a copy that no merge changes |
| the list | `switches.py` what is on, its launches, halving · `campaign.py` the settings |
| the server | `server_checks.py` does it behave · `identity_judge.py`, `closeness_judge.py` are the answers right · `log_patterns.py` |
| pages | `fill_page.py` one figure, every place · `boundary_check.py` nothing private goes out |

`templates/` has the first form of every file named here and in the pages.

## Smaller, other, or out of reach

- **One person with one card** keeps the order and drops the crowd ("How small it can be" in
  `references/staged-campaign.md`), but never upstream first, the memory line, rules before data and labelled figures.
- **Other cards.** Only `volta-facts.md` and `kernel-building.md` are about Volta. For another generation say so, and
  establish the card's facts in phase 1 (the neighbours' table is there).
- **No access to the cards, or no network.** Go as far as a phase allows (0 to 2 and every processor test need no card; a
  brief whose sweep is missing says so first, with the commands, and no kernel is begun before they have run). Then write
  the exact commands, in order, under "To run on the machine" in `BUILD-STATE.md`: who runs them, what each writes, what
  you will do with it. Never a figure you did not measure, never "delivered" or "stopped" before it is.
