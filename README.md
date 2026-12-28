# PLI Volta Builder

![PLI Volta Builder: new models on old cards. An agent skill for Claude Code and Codex](https://raw.githubusercontent.com/ProprietaryLegal/ProprietaryLegal/main/assets/builder.png)

**An agent skill that puts a large language model on old NVIDIA cards and then makes it fast.** You own the cards; an
agent (Claude Code, Codex, or another one that reads `SKILL.md`) does the engineering: what fits, how to split it, the
first launch, tests that catch a wrong answer, kernels for the card, a campaign with many builders at once, one honest
bench, and the pages for GitHub and Hugging Face.

It comes from PLI Labs' servers for DeepSeek-V4.1-Flash on eight and twelve Tesla V100 cards. It holds their method,
the tools that carried it, and what went wrong on the way.

**For whom:** somebody with one to a dozen V100s (Turing and Pascal with care, newer cards for the method alone) who
wants a bigger model or more tokens a second out of them. You need not be an engineer: the agent asks what only you
can decide and tells you the rest in plain words.

Contents: [Install](#install) · [What to say](#what-to-say) ·
[A campaign from the first idea to the page](#a-campaign-from-the-first-idea-to-the-page) ·
[The tools alone](#the-tools-without-an-agent) · [What is where](#what-is-where) ·
[What it will not do on its own](#what-it-will-not-do-on-its-own) · [How far to trust it](#how-far-to-trust-it) ·
[Tests, evals, changes](#tests-evals-changes)

## Install

From a clone, for Claude Code, for Codex, or for both:

```bash
git clone https://github.com/ProprietaryLegal/pli-volta-builder && cd pli-volta-builder
./install.sh --both          # or --claude, or --codex
```

| Later | Command |
|---|---|
| bring every installed copy up to date | `git pull && ./install.sh --update` |
| is what I have installed the same as this clone? on several machines? | `./install.sh --check` prints a fingerprint; equal fingerprints are equal copies |
| see what would be written | `./install.sh --both --dry-run` |
| test what is installed (no card needed, about three minutes) | `./install.sh --test` |
| remove it | delete `~/.claude/skills/pli-volta-builder` and `~/.codex/skills/pli-volta-builder` |

A copy that you changed by hand, or a folder of the same name that this script did not write, is never overwritten
without `--force`, and then goes to `~/.local/state/pli-volta-builder/`. A copy from before 0.3.0 does not show whether
you changed it: the update replaces it and puts it there too.

As a Claude Code plugin instead:

```text
/plugin marketplace add ProprietaryLegal/pli-volta-builder
/plugin install pli-volta-builder@pli-volta-builder
```

Any other agent: point it at `skills/pli-volta-builder/SKILL.md`. Everything else is Markdown that it opens when it
needs it, and scripts. The scripts need Linux, Python 3.10 or later and bash. Four things need git too, and say so where
it is missing: the builders' places (`campaign.py builder`), `take_delivery.py`, `frozen_test.sh` and the walk-through.
`upstream.py`, which reads what others have built, needs [`gh`](https://cli.github.com) with a login, and it only reads.
`suite.py` needs pytest (tried with 6.2, 7.4 and 9), and git only to go on after a suite that was ended. The template of a
test window asks the server for its health with `curl`. Nothing runs on a card until you or your agent start it there.

## What to say

Start a new session in the folder of your build and write as you would to a colleague. In Claude Code the skill loads
by itself, or say `/pli-volta-builder`; in Codex `$pli-volta-builder`.

| You write | It does |
|---|---|
| "I have eight V100s on two boards and 512 GB of memory. Get DeepSeek-V4.1-Flash running on them. I read long documents, one at a time." | takes stock, reads what others have built for these cards, does the arithmetic of what fits, launches the nearest proven recipe, keeps a first set of figures and answers |
| "Make it faster, kernel by kernel." "Find the next optimization." | first reads what others have built for your model on these cards, takes in what fits, measures it and improves on it; then sees where the time of *your* task goes, sizes the ideas that are left in seconds, builds the largest |
| "Stop testing, put ten agents on it, use every card." | one builder an idea, one door to the cards, nothing launched as a whole until everything is in |
| "What is done, what is left, did it help?" | three short lists, and the gains in seconds of your task, promised and measured kept apart |
| "Is it benched?" | yes or no first, then the figures with their conditions |
| "What did the other build try that this one never had?" | goes through that list row by row |
| "Finish this one, then the others get the cards." | the order in the settings, idle cards lent now, everybody paused during the bench |
| "Take over this build." / "Write the handover." | goes on from the state files alone, or writes the page from which another session can |
| "Publish it, with a model card. Keep the old version in there." | complete pages, every figure from the bench's file, a check for private names; the push waits for your word |

The whole table with the right behaviour for each:
[`references/requests.md`](skills/pli-volta-builder/references/requests.md).

## A campaign from the first idea to the page

The heart of the skill is a **staged campaign**: many small exact improvements, each proven alone on one card, all of
them launched together once. A launch of a whole model takes many minutes and cannot show half a percent; a card can,
in seconds.

| Stage | What happens |
|---|---|
| 1 Take in, then collect | what others have built for this model and these cards is swept, judged row by row, taken in, measured, and then made better than its source; no builder starts before, and it is swept again before each one. Then every idea that is left: your own list, everything a sibling build tried with its fate; each sized in seconds of the users' real task |
| 2 Fan out | no more benchmarks; one builder, one idea, one worktree, one switch; every free card works; when one ends the next idea starts |
| 3 Prove alone | the rule before the data; the same bytes, or an error no larger than today's; kernels broken on purpose are caught; the three checkers; faster in every lap of a whole replayed layer |
| 4 Merge at once | one list of everything that is on; an independent reader goes over the joined engine; the processors rehearse it |
| 5 Launch together | first only the switches that may move the last bit, then everything: the answers of the two must be equal. If not, halving finds the culprit in a few launches. Then memory with every place filled, scores, restart, and the package as a stranger starts it: a fresh copy, empty caches |
| 6 One bench | on a quiet machine, everybody else paused, every cell twice |
| 7 Publish | code page and weights page, linked both ways, running from a fresh clone |
| 8 Hand on | the server comes down, all cards go to the next build |

```mermaid
flowchart LR
  A["1 Take in what others have,<br/>then ideas with sizes"] --> B["2 Fan out:<br/>one builder an idea"]
  B --> C["3 Prove alone,<br/>on one card"]
  C -- "delivered, or closed:<br/>sweep again" --> B
  C -- "exact and faster" --> D["4 Merge<br/>into one list"]
  D --> E["5 Launch everything,<br/>twice"]
  E -- "answers differ" --> H["halve down<br/>to the culprit"] --> C
  E -- "answers equal" --> F["6 One bench,<br/>all else still"] --> G["7 Publish"] --> I["8 Cards to the<br/>next build"]
```

**See it run, without a card, in half a minute:**

```bash
python3 examples/walkthrough.py            # or with a folder's name: the campaign stays there to be looked at
```

It plays all stages with the real tools on a pretended machine (only the cards, the engine and the builders' times are
made up; what GitHub says is a recording of real answers). Some of what it prints, shortened:

```text
==== Stage 1: what others have, then what they do not have
$ upstream.py sweep
  16 rows are not judged:
    1CatAI/1CatRT#2341  model, request, open, ...: a sampled round multiplies by the output head once, 2 to 4% off a round

==== Stage 2: one door to the cards, one builder an idea
$ campaign.py builder gate rope tiles hop sums
  REFUSED: no builder before what others have is swept and judged <- nobody builds what somebody else has already
$ upstream.py check
  UPSTREAM IS READ AND JUDGED: 1 on the list and 3 forks; 1 in, 0 have, 15 no, 0 later
$ campaign.py builder gate rope tiles hop sums
  gate: builders/gate, engine in worktrees/gate (branch exp/gate at 99af21faec)
$ cards.py run --who gate --tag bytes -- sleep 6 &
$ cards.py run --build four --who scores --cards board --tag layer -- sleep 3 &
$ cards.py status
  card 0   board A  four/scores layer, 2 of at most 120 s        <- the second build works on idle cards
  card 4   board B  eight/rope bytes, 4 of at most 290 s
  card 6   board B  free

==== Stage 3: each switch proven alone
$ python3 builders/gate/test_gate.py builders/gate/gate.py
  EQUAL: 54 numbers compared
$ python3 builders/gate/test_gate.py builders/gate/broken/last-row/gate.py
  DIFFERENT at 1 rows                                            <- the test sees a kernel broken on purpose
$ speed_band.py laps --old 341.2,341.0,341.4,341.1 --new 337.0,336.8,337.1,336.9
  SHOWN FASTER: median 341.15 -> 336.95, saves 4.2 (1.23 %) a lap; ... spread of the old form 0.4
$ speed_band.py laps --old 341.0,342.4,340.6,341.9 --new 340.1,341.0,341.2,340.0
  NOT SHOWN: ... shorter in 3 of 4 laps                          <- out for now, and not because it is small

==== Stage 4: merged when finished, never launched one by one
$ take_delivery.py take builders/gate/DELIVERY.json
  TAKEN: the engine is d86b6e0a1b, 1 switches are on

==== Stage 5: everything on, launched together
$ switches.py dry switches.json arms -- python3 engine/serve.py --check
  PASS     all-on.env                                            <- it would start; found without a card
  and it refuses KEY_TILES without ROPE_ONCE, as it should ...   <- and the check is able to refuse
$ identity_judge.py answers/all-on-moves.json answers/all-on.json
  IDENTITY FAIL: identical 0 of 3                                <- one of the exact switches is not
$ switches.py halve switches.json halving.json same
  NEXT LAUNCH 1: halving-1.env
    off: DIRECT_HOP, KEY_TILES
...
  DECIDED after 3 launches: leave out KEY_TILES. The other 4 passed together.

==== Stage 6: one bench, on the finished build, with everybody else paused
$ cards.py quiet on --why 'the formal bench'
$ cards.py run --build four --who scores --no-wait -- sleep 1
  REFUSED: not now: eight is measuring

==== Stage 7: publish
$ fill_page.py fill pages/README.template.md bench/results.json facts.json --out release/README.md
  NOT WRITTEN:
  line 4: no file gives a figure named licence                  <- no page goes out with a hole in it
$ boundary_check.py release --deny deny.txt
  README.md:4: deny kestrel                                     <- nor with a private name
```

**What goes in:** whatever is exact and shown to be faster, however small. "Shown" means faster in every lap, old and
new in turn, by more than the old form's own spread. There is no percentage below which a gain is refused; thirty
times 0.3 % is 9 %. What is not shown, makes answers worse, or takes card memory you have not given stays out.

One person with one card keeps the order and drops the crowd: the page says how.

## The tools without an agent

They are plain programs; each prints its own page when started without arguments.

```bash
cd my-campaign; S=/path/to/pli-volta-builder/skills/pli-volta-builder/scripts
$S/upstream.py sweep                                               # what is new for my model and my cards, everywhere on my list
$S/cards.py setup campaign.json --state state                      # one settings file, from what the machine shows
$S/cards.py run --who me --tag try --tool memcheck -- ./my_test    # waits for a card, watches heat, time and card errors, frees it
$S/speed_band.py laps --old 341.2,341.0,341.4 --new 337.0,336.8,337.1
$S/bench.py run --url http://127.0.0.1:8000 --out bench/today      # reading, turns, writing, several chats; twice
```

The door (`cards.py`) lets a dozen programs share the cards: it queues them, keeps a board free for tests that need
linked cards, stops a test without hurting the others, compares the kernel's log before and after, and lets nobody
start while something is being timed.

## What is where

`skills/pli-volta-builder/` is the skill; the rest of the repository is about it.

| Read first | |
|---|---|
| [`SKILL.md`](skills/pli-volta-builder/SKILL.md) | what was asked → where to go; the phases; the campaign; the owner's four gates; the rules |
| [`references/requests.md`](skills/pli-volta-builder/references/requests.md) | what an owner writes in the middle of a campaign, and what to do |
| [`references/staged-campaign.md`](skills/pli-volta-builder/references/staged-campaign.md) | the eight stages in full, with what goes in and how small it can be |
| [`references/many-builds.md`](skills/pli-volta-builder/references/many-builds.md) | several builds on one machine: order, lending, bench pause, handover |
| [`references/at-the-cards.md`](skills/pli-volta-builder/references/at-the-cards.md) | commands of all tools, card errors, times that count, quiet processors |

| When needed | |
|---|---|
| [`references/phases/`](skills/pli-volta-builder/references/phases) | one page a phase: intake, hardware, upstream, layout, first launch, harness, time budget, loop, kernels, review, research, publishing |
| [`references/volta-facts.md`](skills/pli-volta-builder/references/volta-facts.md), [`kernel-building.md`](skills/pli-volta-builder/references/kernel-building.md) | what the V100 has and lacks; how to write a kernel for it, what a layer does to it, how to time it |
| [`references/porting-a-kernel.md`](skills/pli-volta-builder/references/porting-a-kernel.md), [`KERNEL-ENTRY.md`](skills/pli-volta-builder/templates/KERNEL-ENTRY.md) | Port one kernel using the installed build’s LLM-README.md and record its proof on the new card. |
| [`references/testing-method.md`](skills/pli-volta-builder/references/testing-method.md), [`decision-table.md`](skills/pli-volta-builder/references/decision-table.md), [`lessons.md`](skills/pli-volta-builder/references/lessons.md), [`standing-rules.md`](skills/pli-volta-builder/references/standing-rules.md) | tests that can fail; what to do at a fork; what went wrong and what it cost; every rule with its reason |
| [`references/upstream-sources.md`](skills/pli-volta-builder/references/upstream-sources.md), [`taking-over.md`](skills/pli-volta-builder/references/taking-over.md) | whom to read before building, with licences; what to put on the list of `upstream.py`; how to take over their work and leave it better, and what code we would sign |
| [`references/workload-weighting.md`](skills/pli-volta-builder/references/workload-weighting.md), [`expert-promotion.md`](skills/pli-volta-builder/references/expert-promotion.md), [`hill-climb-loop.md`](skills/pli-volta-builder/references/hill-climb-loop.md) | ranking by the users' real task; which experts get the better format; one change a launch, automated |

| Scripts | |
|---|---|
| what others have | `upstream.py` (pull requests, branches, commits and issues of every repository on your list, a verdict for each at its commit) |
| the cards | `cards.py`, `campaign.py` (the settings; a worktree and a folder for each builder), `launch_queue.py` |
| the switches | `switches.py` (the list, its launches, halving), `take_delivery.py`, `hill_climb.py` |
| is it right? | `make_broken.py`, `kernel_judge.py`, `identity_judge.py`, `closeness_judge.py`, `server_checks.py` |
| is it faster? | `speed_band.py`, `bench.py`, `timebudget_parse.py` |
| the processors | `frozen_test.sh`, `suite.py` |
| serving and pages | `window_driver.sh`, `serving_record.py`, `log_patterns.py`, `mem_sampler.py`, `fill_page.py`, `boundary_check.py` |

`templates/` has the pages a build and a campaign need (state, plan, orders for all builders, briefs, rule, delivery,
launches, handover, the code's page, model card, post, privacy list), `tests/` the tests of the tools and of the
templates, `agents/openai.yaml` the words Codex shows. In the repository: `examples/` the walk-through, `evals/`
requests the skill was tried on, `install.sh`, `check.sh`, [CHANGELOG.md](CHANGELOG.md), [CREDITS.md](CREDITS.md),
[NOTICE](NOTICE).

The research behind it, the architecture of the card and every optimization of the builds with its fate:
**https://github.com/ProprietaryLegal/volta-v100-research**.

## What it will not do on its own

Four things wait for your word unless you have ordered them by name or given a standing permission: power, clocks and
other hardware settings; stopping a server that others use; publishing; spending money or downloading what you did not
name. On a new card error (an Xid line in the kernel's log) it starts nothing and tells you; you may allow work to go
on after a program's own mistake on healthy cards. It writes no password, card identifier or private name into a page.

## How far to trust it

- **Measured:** the facts and figures marked MEASURED, on V100-SXM2-32GB cards, one host with two or three boards of
  four, a vLLM-family engine, one mixture-of-experts model. Each says its conditions. UPSTREAM figures are other
  people's, ESTIMATE is arithmetic.
- **Experience:** the order of the stages, the size of the crowd, the hours. It worked in our campaigns; we have not
  compared it with another order.
- **The tools** are general versions of the scripts we used. They are tested without a card (stand-ins for
  `nvidia-smi`, the kernel's log and the server); in this general form they have not carried a campaign yet. Start with
  one small test through `cards.py`.
- **Not covered:** training; image or speech models; kernels for cards newer than Volta (the method carries over, the
  numbers do not); Windows. AMD and other makers' cards: the campaign and its judges only, the door reads `nvidia-smi`.
- It does not know your engine. The script that starts your server is yours; the templates show the form.

## Tests, evals, changes

```bash
./check.sh quick          # a minute: every tool's own test, the installer, links, open marks, private names
./check.sh                # about four minutes: also the door with several builds at once, a test window, the bench, the walk-through
```

[`evals/`](evals/README.md) holds realistic requests with what a good answer must contain, and how the skill did on
them. To change the skill: edit in a clone, run `./check.sh`, try the requests your change touches in a fresh session
with the old and the new version, note it in the changelog. A lesson belongs into the page where somebody will need
it, with its number and its conditions.

## The builds it comes from

- [Volta sPLIt](https://github.com/ProprietaryLegal/V100-MegaSpeed-Honeypot-V-8-DeepSeek-V4.1-Flash-1214-EXL3-8x32GB-PP2xTP4/tree/volta-split-1017): eight V100s, two stages.
- [Volta Max uPLIft](https://github.com/ProprietaryLegal/Volta-Max-uPLIft-FP4-DeepSeek-V4.1-Flash-1017-NVFP4-8xV100-SXM2-PP2xTP4): eight V100s, as much routed work as fits at NVFP4.
- [Volta Full NVFP4](https://github.com/ProprietaryLegal/Volta-Full-NVFP4-DeepSeek-V4.1-Flash-8xV100): eight V100s, every routed expert at NVFP4, the less-used from host memory.
- [DeepSeek Megaspeed Honeypot V-12](https://github.com/ProprietaryLegal/V100-MegaSpeed-Honeypot-V-12-DeepSeek-V4.1-Flash-1214-NVFP4-12x32GB-PP3xTP4): twelve V100s, three stages, every routed expert at NVFP4 on the cards.
- [DeepSeek Megaspeed Honeypot V-8](https://github.com/ProprietaryLegal/V100-MegaSpeed-Honeypot-V-8-DeepSeek-V4.1-Flash-1214-EXL3-8x32GB-PP2xTP4): eight V100s, two stages, all routed experts on the cards: nearly half in the model's own 4-bit form, the others in EXL3 at 2.4 bits a weight on average. The build of the staged campaign.

Credits: [CREDITS.md](CREDITS.md). Licence: Apache-2.0 ([LICENSE](LICENSE)).

Built by **Nick Mermiges, Esq.**, founder of [PLI Labs](https://proprietarylegal.ai/labs.html) · [proprietarylegal.ai](https://proprietarylegal.ai)
